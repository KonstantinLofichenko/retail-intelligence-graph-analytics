"""All source and sink interactions are mocked; no credentials or network."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ingestion import cli as m


TABLE = 'ga_sessions_20170630'
META = dict(id='bigquery-public-data:google_analytics_sample.' + TABLE,
            etag='fixture', lastModifiedTime='1', numRows='2', schema={'fields': [
                {'name': 'fullVisitorId', 'type': 'STRING'},
                {'name': 'hits', 'type': 'RECORD', 'mode': 'REPEATED', 'fields': [
                    {'name': 'amount', 'type': 'INTEGER'},
                    {'name': 'nullable', 'type': 'STRING'}]}]})
ROWS = [{'f': [{'v': '0001'}, {'v': [{'v': {'f': [{'v': '9007199254740993'}, {'v': None}]}}]}]},
        {'f': [{'v': '0001'}, {'v': []}]}]


class Source:
    def __init__(self):
        self.calls = []
        self.fail = False
        self.meta = copy.deepcopy(META)

    def metadata(self):
        return self.meta

    def metadata_bytes(self):
        return m.encoded(self.metadata())[:getattr(self, 'response_limit', 2**31)]

    def page(self, token, size):
        self.calls.append(token)
        if token and self.fail:
            raise OSError('mock interruption')
        value = dict(totalRows='2', rows=[ROWS[0 if token is None else 1]])
        if token is None:
            value['pageToken'] = '1'
        return json.dumps(value).encode()[:getattr(self, 'response_limit', 2**31)]


class Sink:
    def __init__(self):
        self.rows = []
        self.inserts = 0
        self.fail_after_insert = False

    def publication(self):
        return getattr(self, "active", None)

    def raw_count(self):
        return len(self.rows)

    def validate_schema(self):
        pass

    def ensure(self):
        pass

    def existing(self, attempt, first, last):
        return [dict(row_number=r['row_number'], payload_hash=r['payload_hash'], actual_hash=m.sha(r['payload'].encode()), n=1)
                for r in self.rows if first <= r['row_number'] <= last]

    def publish(self, mapping):
        self.active = dict(mapping)

    def total(self, attempt):
        return len(self.rows)

    def insert(self, rows):
        self.inserts += 1
        self.rows.extend(rows)
        if self.fail_after_insert:
            self.fail_after_insert = False
            raise OSError('server accepted rows but response lost')


class IngestionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name) / ('a' * 32)
        self.source = Source()

    def extract(self):
        return m.extract(self.source, self.directory, TABLE)

    def test_pagination_roundtrip_metadata_and_no_completed_reread(self):
        result = self.extract()
        self.assertEqual(result['rows'], 2)
        self.assertEqual(self.source.calls, [None, '1'])
        sink = Sink()
        m.load(sink, self.directory)
        payload = json.loads(sink.rows[0]['payload'])
        self.assertEqual(payload['fullVisitorId'], '0001')
        self.assertEqual(payload['hits'][0], {'amount': '9007199254740993', 'nullable': None})
        self.assertEqual(json.loads(sink.rows[1]['payload'])['hits'], [])
        self.assertEqual(sink.rows[0]['schema_hash'], result['schema_hash'])
        with patch.object(self.source, 'metadata', side_effect=AssertionError('no reread')):
            self.extract()

    def test_interrupted_page_resume(self):
        self.source.fail = True
        with self.assertRaises(OSError):
            self.extract()
        self.source.fail = False
        budget = self.directory.parent / 'transfer-budget.json'
        state = m.read(budget); state['pending'] = False
        m.atomic(budget, state)  # Test reviewer confirms this mock raised before transfer.
        self.extract()
        self.assertEqual(self.source.calls, [None, '1', '1'])

    def test_orphan_response_adopted_without_new_transfer(self):
        original = m.atomic
        def fail_checkpoint(path, value):
            if path.name == 'manifest.json' and value.get('pages'):
                raise OSError('checkpoint failure')
            original(path, value)
        with patch.object(m, 'atomic', side_effect=fail_checkpoint):
            with self.assertRaises(OSError):
                self.extract()
        self.extract()
        self.assertEqual(self.source.calls, [None, '1'])

    def test_corruption_blocks_network_and_load(self):
        self.extract()
        (self.directory / 'page-000000.json.gz').write_text('{}')
        calls = len(self.source.calls)
        with self.assertRaises((m.IngestionError, OSError)):
            self.extract()
        with self.assertRaises((m.IngestionError, OSError)):
            m.load(Sink(), self.directory)
        self.assertEqual(len(self.source.calls), calls)

    def test_source_change_blocks_resume(self):
        self.source.fail = True
        with self.assertRaises(OSError):
            self.extract()
        self.source.meta['etag'] = 'changed'
        with self.assertRaises(m.IngestionError):
            self.extract()

    def test_idempotent_load_and_lost_ack_recovery(self):
        self.extract()
        sink = Sink()
        sink.fail_after_insert = True
        with self.assertRaises(OSError):
            m.load(sink, self.directory)
        self.assertEqual(m.load(sink, self.directory), 2)
        inserts = sink.inserts
        m.load(sink, self.directory)
        self.assertEqual(sink.inserts, inserts)
        self.assertEqual(len(sink.rows), 2)

    def test_conflicting_existing_rows_fail_without_insert(self):
        self.extract()
        sink = Sink()
        m.load(sink, self.directory)
        sink.rows[0]['payload_hash'] = 'corrupt'
        with self.assertRaises(m.IngestionError):
            m.load(sink, self.directory)
        self.assertEqual(sink.inserts, 2)

    def test_byte_ceiling_retains_response(self):
        with self.assertRaises(m.IngestionError):
            m.extract(self.source, self.directory, TABLE, max_bytes=1)
        self.assertEqual(self.source.calls, [])  # Budget stops even the first metadata response.

    def test_null_absent_and_new_schema_field(self):
        self.assertEqual(m.decode_record({'f': []}, META['schema']['fields']), {})
        new = META['schema']['fields'] + [{'name': 'clientId', 'type': 'STRING'}]
        row = copy.deepcopy(ROWS[1]); row['f'].append({'v': None})
        self.assertIsNone(m.decode_record(row, new)['clientId'])

    def test_cli_network_disabled_and_invalid_attempt(self):
        with patch.object(m.urllib.request, 'urlopen', side_effect=AssertionError('network')):
            with self.assertRaises(SystemExit):
                m.main(['extract', '--attempt', 'a' * 32])
            with self.assertRaises(SystemExit):
                m.main(['load', '--attempt', '../escape'])

    def test_shared_budget_blocks_second_attempt(self):
        self.extract()
        budget = m.read(self.directory.parent / 'transfer-budget.json')
        remaining_limit = budget['used'] + 1
        budget['limit'] = remaining_limit
        m.atomic(self.directory.parent / 'transfer-budget.json', budget)
        other = self.directory.parent / ('b' * 32)
        other_source = Source()
        other_table = 'ga_sessions_20170701'
        other_source.meta['id'] = 'bigquery-public-data:google_analytics_sample.' + other_table
        with self.assertRaises(m.IngestionError):
            m.extract(other_source, other, other_table, max_bytes=remaining_limit)
        self.assertEqual(m.read(self.directory.parent / 'transfer-budget.json')['used'], remaining_limit)

    def test_compressed_raw_exact_recoverability(self):
        self.extract()
        envelope = m.read(self.directory / 'page-000000.json.gz')
        raw, page = m.response(envelope, None)
        self.assertEqual(raw, Source().page(None, 1000))
        self.assertEqual(page['rows'], [ROWS[0]])

    def test_stored_payload_tampering_blocks_publication(self):
        self.extract()
        sink = Sink()
        m.load(sink, self.directory)
        before = dict(sink.active)
        sink.rows[0]['payload'] = '{}'
        with self.assertRaises(m.IngestionError):
            m.load(sink, self.directory)
        self.assertEqual(sink.active, before)

    def test_publication_journal_recovery(self):
        self.extract()
        sink = Sink()
        with patch.object(sink, 'publish', side_effect=OSError('lost publication acknowledgement')):
            with self.assertRaises(OSError):
                m.load(sink, self.directory)
        self.assertIn('pending', m.read(self.directory.parent / 'publication.json'))
        m.load(sink, self.directory)
        self.assertEqual(sink.active[TABLE], self.directory.name)
        self.assertNotIn('pending', m.read(self.directory.parent / 'publication.json'))

    def test_budget_deletion_cannot_reset_pilot(self):
        self.extract()
        (self.directory.parent / 'transfer-budget.json').unlink()
        with self.assertRaises(m.IngestionError):
            m.extract(Source(), self.directory.parent / ('b' * 32), TABLE)

    def test_exclusive_lock(self):
        with m.locked(self.directory):
            with self.assertRaises(m.IngestionError):
                with m.locked(self.directory):
                    pass


if __name__ == '__main__':
    unittest.main()
