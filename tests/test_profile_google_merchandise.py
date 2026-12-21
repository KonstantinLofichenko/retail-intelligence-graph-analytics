"""No network: all BigQuery subprocess calls use a mocked CLI."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('profiler', 'scripts/profile_google_merchandise.py')
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class MockCLI:
    def __init__(self):
        self.calls = []
        self.sql = ''
        self.job = ''
        self.bad_status = None
        self.missing_billing = False
        self.invalid_query_result = False

    def __call__(self, command, **kwargs):
        self.calls.append(command)
        if command[0] == 'gcloud':
            return subprocess.CompletedProcess(command, 0, 'test-project\n', '')
        assert '--project_id=test-project' in command
        op = command[4]
        if op == 'query' and '--dry_run' in command:
            data = {'statistics': {'query': {'statementType': 'SELECT', 'totalBytesProcessed': '100'}}}
        elif op == 'query':
            self.sql = kwargs['input']
            self.job = next(x.split('=', 1)[1] for x in command if x.startswith('--job_id='))
            if self.invalid_query_result:
                return subprocess.CompletedProcess(command, 0, 'broken JSON', '')
            data = [{'count': '1'}]
        elif op == 'show' and '--job=true' in command:
            stats = {'statementType': 'SELECT', 'totalBytesProcessed': '100', 'totalBytesBilled': '100'}
            if self.missing_billing:
                del stats['totalBytesBilled']
            data = {'jobReference': {'projectId': 'test-project', 'jobId': self.job, 'location': 'US'},
                    'status': self.bad_status or {'state': 'DONE'},
                    'configuration': {'query': {'query': self.sql, 'destinationTable': {
                        'projectId': 'test-project', 'datasetId': 'anon', 'tableId': 'result'}}},
                    'statistics': {'query': stats}}
        elif op == 'show':
            data = {'numRows': '1'}
        elif op == 'head':
            data = [{'count': '1'}]
        else:
            raise AssertionError(command)
        return subprocess.CompletedProcess(command, 0, json.dumps(data), '')


class ProfilerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sql = self.root / '01_test.sql'
        self.sql.write_text('SELECT COUNT(*) AS count FROM source;')
        self.cli = MockCLI()
        self.mock = patch.object(m.subprocess, 'run', side_effect=self.cli)
        self.mock.start()
        self.addCleanup(self.mock.stop)
        self.prof = m.Profiler(self.root, m.BigQuery('test-project'))

    def execute(self):
        self.prof.run_query(self.sql, execute=True)

    def test_execution_dry_run_project_statistics_and_result(self):
        self.execute()
        entry = self.prof.entries[0]
        self.assertEqual(entry['project'], 'test-project')
        self.assertTrue(entry['job_validated'])
        self.assertEqual(entry['result_state'], 'PERSISTED')
        self.assertTrue(self.prof.result_valid(entry))
        self.assertIn('--dry_run', self.cli.calls[0])
        self.assertEqual(self.prof.used(), 100)

    def test_exclusive_lock(self):
        with m.exclusive_lock(self.root / 'lock'):
            with self.assertRaises(m.ProfileError):
                with m.exclusive_lock(self.root / 'lock'):
                    pass

    def test_atomic_failure_retains_original(self):
        path = self.root / 'file'
        path.write_bytes(b'original')
        with patch.object(m.os, 'replace', side_effect=OSError('failure')):
            with self.assertRaises(OSError):
                m.atomic_write(path, b'new')
        self.assertEqual(path.read_bytes(), b'original')
        self.assertFalse(list(self.root.glob('.file*')))

    def test_result_write_failure_keeps_completed_job(self):
        with patch.object(self.prof, 'persist', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.execute()
        entry = json.loads(self.prof.ledger_path.read_text())[0]
        self.assertEqual(entry['state'], 'DONE')
        self.assertEqual(entry['result_state'], 'PENDING')
        self.assertEqual(entry['billed'], 100)
        count = len(self.cli.calls)
        with self.assertRaises(m.ProfileError):
            self.execute()
        self.assertEqual(len(self.cli.calls), count)

    def test_missing_and_corrupt_results_do_not_rerun(self):
        self.execute()
        entry = self.prof.entries[0]
        path = self.root / entry['result_path']
        for payload in [None, b'not json', b'[]']:
            if payload is None:
                path.unlink()
            else:
                path.write_bytes(payload)
            count = len(self.cli.calls)
            with self.assertRaises(m.ProfileError):
                self.execute()
            self.assertEqual(len(self.cli.calls), count)

    def test_recover_existing_job_without_query_cost(self):
        self.execute()
        (self.root / self.prof.entries[0]['result_path']).unlink()
        self.cli.calls.clear()
        self.prof.run_query(self.sql, execute=True, recover=True)
        self.assertFalse(any(c[4] == 'query' for c in self.cli.calls))
        self.assertTrue(self.prof.result_valid(self.prof.entries[0]))
        self.assertEqual(len(self.prof.entries), 1)

    def test_changed_hash_preserves_history_and_budget(self):
        self.execute()
        old = self.root / self.prof.entries[0]['result_path']
        data = old.read_bytes()
        self.sql.write_text('SELECT 2;')
        self.execute()
        self.assertEqual(len(self.prof.entries), 2)
        self.assertEqual(old.read_bytes(), data)
        self.assertEqual(self.prof.used(), 200)

    def test_bad_job_or_missing_stats_retains_reservation(self):
        for status, missing in [({'state': 'RUNNING'}, False),
                                ({'state': 'DONE', 'errorResult': {'reason': 'failed'}}, False),
                                (None, True)]:
            with self.subTest(status=status, missing=missing):
                self.prof.entries = []
                self.cli.bad_status = status
                self.cli.missing_billing = missing
                with self.assertRaises(m.ProfileError):
                    self.execute()
                entry = self.prof.entries[0]
                self.assertEqual(entry['state'], 'RESERVED')
                self.assertEqual(self.prof.used(), entry['reservation'])

    def test_legacy_or_corrupt_ledger_not_silently_skipped(self):
        self.execute()
        entry = self.prof.entries[0]
        entry.pop('result_sha256')
        with self.assertRaises(m.ProfileError):
            self.execute()
        self.prof.ledger_path.write_text('broken')
        with self.assertRaises(m.ProfileError):
            self.prof.load()
        self.assertEqual(self.prof.ledger_path.read_text(), 'broken')

    def test_budget_limit_before_submission(self):
        self.prof.entries = [dict(estimate=m.TASK_LIMIT, billed=m.TASK_LIMIT, state='DONE', file='old', sha256='old')]
        with self.assertRaises(m.ProfileError):
            self.execute()
        self.assertEqual(len(self.cli.calls), 1)
        self.assertIn('--dry_run', self.cli.calls[0])

    def test_resolve_project_and_unmatched_filter(self):
        self.assertEqual(m.resolve_project(None), 'test-project')
        with self.assertRaises(SystemExit):
            m.main(['--only', 'nothing-matches-this-filter'])
        self.assertEqual(len(self.cli.calls), 1)

    def test_missing_ledger_beside_evidence_rejected(self):
        (self.root / 'old-result.json').write_text('[]')
        with self.assertRaises(m.ProfileError):
            self.prof.load()

    def test_job_identity_and_billing_validation(self):
        self.execute()
        entry = self.prof.entries[0]
        info = self.prof.client.call(['show', '--job=true', entry['job']])
        info['jobReference']['projectId'] = 'wrong-project'
        with self.assertRaises(m.ProfileError):
            m.validate_job(info, entry, 'test-project')
        info['jobReference']['projectId'] = 'test-project'
        info['statistics']['query']['totalBytesBilled'] = str(entry['reservation'] + 1)
        with self.assertRaises(m.ProfileError):
            m.validate_job(info, entry, 'test-project')

    def test_corrupt_result_preserved_during_recovery(self):
        self.execute()
        path = self.root / self.prof.entries[0]['result_path']
        path.write_bytes(b'corrupt evidence')
        self.prof.run_query(self.sql, execute=True, recover=True)
        files = list((self.root / 'quarantine').glob('*.json'))
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].read_bytes(), b'corrupt evidence')

    def test_invalid_cli_result_reservation_survives(self):
        self.cli.invalid_query_result = True
        with self.assertRaises(m.ProfileError):
            self.execute()
        self.assertEqual(self.prof.entries[0]['state'], 'RESERVED')
        self.assertEqual(self.prof.used(), self.prof.entries[0]['reservation'])


if __name__ == '__main__':
    unittest.main()
