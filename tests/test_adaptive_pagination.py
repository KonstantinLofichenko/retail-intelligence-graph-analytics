"""Essential pagination/budget regressions with artificial responses only."""
import base64
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ingestion import cli as m
from test_ingestion import Source, TABLE


class AdaptiveSource(Source):
    def __init__(self, threshold=10):
        super().__init__()
        self.threshold = threshold
        self.requests = []

    def page(self, token, size):
        self.requests.append((token, size))
        if token is not None and size > self.threshold:
            return b'x' * self.response_limit
        return super().page(token, size)


class AdaptivePaginationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.directory = self.root / ('a' * 32)

    def test_reduction_same_token_preserves_pages_and_resumes_orphan(self):
        source = AdaptiveSource()
        atomic = m.atomic

        def interrupted(path, value):
            if path.name == 'manifest.json' and value.get('rows') == 2:
                raise OSError('artificial checkpoint interruption')
            atomic(path, value)

        with patch.object(m, 'atomic', side_effect=interrupted):
            with self.assertRaises(OSError):
                m.extract(source, self.directory, TABLE, page_size=100, response_limit=512)
        first = (self.directory / 'page-000000.json.gz').read_bytes()
        state = m.read(self.directory / 'manifest.json')
        self.assertEqual((state['rows'], state['next_token'], state['current_page_size']),
                         (1, '1', 10))
        result = m.extract(source, self.directory, TABLE, response_limit=512)
        self.assertEqual(result['state'], 'COMPLETE')
        self.assertEqual(result['page_size'], 100)
        self.assertEqual(result['current_page_size'], 10)
        self.assertEqual(source.requests, [(None, 100), ('1', 100), ('1', 50),
                                           ('1', 25), ('1', 10)])
        self.assertEqual((self.directory / 'page-000000.json.gz').read_bytes(), first)
        receipts = [m.read(p) for p in self.root.glob('transfer-*.json.gz')]
        total = sum(len(base64.b64decode(p['response'])) for p in receipts)
        self.assertEqual(m.read(self.root / 'transfer-budget.json')['used'], total)
        self.assertEqual(sum(len(base64.b64decode(p['response'])) == 512
                             for p in receipts), 3)
        m.validate_artifacts(self.directory, result)

    def test_single_row_ceiling_stops_after_full_ladder(self):
        class Oversized(Source):
            def page(self, token, size):
                self.calls.append((token, size))
                return b'x' * self.response_limit

        for initial in (None, 1000):
            with self.subTest(initial=initial):
                source = Oversized()
                directory = self.root / ('b' * 32 if initial is None else 'c' * 32)
                options = {} if initial is None else {'page_size': initial}
                with self.assertRaisesRegex(m.IngestionError, 'Single-row'):
                    m.extract(source, directory, TABLE, response_limit=512, **options)
                sizes = (500, 250, 100, 50, 25, 10, 5, 1)
                if initial == 1000:
                    sizes = (1000,) + sizes
                self.assertEqual(source.calls, [(None, size) for size in sizes])
                state = m.read(directory / 'manifest.json')
                self.assertEqual((state['rows'], state['next_token'], state['current_page_size']),
                                 (0, None, 1))
                self.assertEqual(state['page_size'], initial or 500)
                self.assertFalse(m.read(self.root / 'transfer-budget.json')['pending'])

    def test_budget_boundary_does_not_trigger_reduction(self):
        source = Source()
        limit = 2 * len(source.metadata_bytes()) + 100
        with self.assertRaisesRegex(m.IngestionError, 'budget reached'):
            m.extract(source, self.directory, TABLE, max_bytes=limit, response_limit=512)
        self.assertEqual(source.calls, [None])
        self.assertEqual(m.read(self.root / 'transfer-budget.json')['used'], limit)
        self.assertNotIn('page_size_reductions', m.read(self.directory / 'manifest.json'))

    def test_unrelated_error_not_retried(self):
        source = Source()
        with patch.object(source, 'page', side_effect=OSError('artificial timeout')) as page:
            with self.assertRaises(OSError):
                m.extract(source, self.directory, TABLE)
            self.assertEqual(page.call_count, 1)
        self.assertTrue(m.read(self.root / 'transfer-budget.json')['pending'])

    def test_logging_progress_reductions_completion_and_safe_errors(self):
        from test_ingestion import Sink

        class PrivateSource(AdaptiveSource):
            def page(self, token, size):
                raw = super().page(token, size)
                if token is None:
                    page = json.loads(raw)
                    page['pageToken'] = 'PRIVATE_PAGINATION_TOKEN'
                    page['rows'][0]['f'][0]['v'] = 'PRIVATE_SOURCE_RECORD'
                    return m.encoded(page)
                return raw

        with self.assertLogs(m.LOGGER, level='INFO') as captured:
            m.extract(PrivateSource(), self.directory, TABLE, response_limit=512)
            m.load(Sink(), self.directory)
        logs = '\n'.join(captured.output)
        for expected in [TABLE, 'expected_rows=2', 'page=1 page_size=500 rows=1',
                         'completed=50.00%', 'completed=100.00%', 'response_bytes=',
                         'elapsed_seconds=', 'page_size=500 -> 250', 'used_bytes=',
                         'Extraction complete', 'Bronze loading complete',
                         'Bronze validation complete', 'Publication validation complete']:
            self.assertIn(expected, logs)
        self.assertNotIn('PRIVATE_PAGINATION_TOKEN', logs)
        self.assertNotIn('PRIVATE_SOURCE_RECORD', logs)
        with patch.object(m.logging, 'basicConfig') as configure:
            with patch.object(m, '_main', side_effect=OSError('PRIVATE_CREDENTIAL')):
                with self.assertLogs(m.LOGGER, level='ERROR') as errors:
                    with self.assertRaises(OSError):
                        m.main([])
            self.assertEqual(configure.call_args.kwargs['level'], m.logging.INFO)
            self.assertIs(configure.call_args.kwargs['stream'], m.sys.stderr)
            self.assertIn('%(asctime)s', configure.call_args.kwargs['format'])
            self.assertIn('%(levelname)s', configure.call_args.kwargs['format'])
        self.assertIn('OSError', errors.output[0])
        self.assertNotIn('PRIVATE_CREDENTIAL', errors.output[0])

    def test_month_reuses_completed_day_and_keeps_ledgers_separate(self):
        for scope, reused, new in [('july2017', '20170701', '20170702'),
                                    ('june2017', '20170630', '20170601')]:
            with self.subTest(scope=scope):
                root = self.root / scope
                directory = root / ('a' * 32)
                source = Source()
                table = 'ga_sessions_' + reused
                source.meta['id'] = 'bigquery-public-data:google_analytics_sample.' + table
                m.extract(source, directory, table, page_size=10)
                pilot = (root / 'transfer-budget.json').read_bytes()
                with patch.object(source, 'metadata_bytes', side_effect=AssertionError('no source reread')):
                    m.extract(source, directory, table, budget_scope=scope, max_bytes=16 * 2**30)
                self.assertFalse((root / ('budget-' + scope)).exists())
                other = root / ('b' * 32)
                table = 'ga_sessions_' + new
                source = Source()
                source.meta['id'] = 'bigquery-public-data:google_analytics_sample.' + table
                result = m.extract(source, other, table, budget_scope=scope, max_bytes=16 * 2**30)
                self.assertEqual(result['budget_scope'], scope)
                self.assertEqual((root / 'transfer-budget.json').read_bytes(), pilot)
                m.validate_mapping({table: other.name})
                ledger = root / ('budget-' + scope) / 'transfer-budget.json'
                self.assertEqual(m.read(ledger)['limit'], 16 * 2**30)
                with self.assertRaises(m.IngestionError):
                    m.extract(Source(), root / ('c' * 32), table,
                              budget_scope=scope, max_bytes=8 * 2**30)
                ledger.unlink()
                with self.assertRaisesRegex(m.IngestionError, 'refusing reset'):
                    m.extract(Source(), root / ('c' * 32), table,
                              budget_scope=scope, max_bytes=16 * 2**30)
                with self.assertRaises(m.IngestionError):
                    m.extract(Source(), root / ('c' * 32), 'ga_sessions_20170802',
                              budget_scope=scope, max_bytes=16 * 2**30)
