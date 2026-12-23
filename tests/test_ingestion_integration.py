"""Opt-in local ClickHouse integration; artificial data, no Google credentials/API."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid
from ingestion import cli as m
from test_ingestion import Source, TABLE


@unittest.skipUnless(os.environ.get('RETAIL_CLICKHOUSE_INTEGRATION') == '1', 'explicit local integration opt-in')
class LocalClickHouseIntegration(unittest.TestCase):
    def test_roundtrip_idempotency_integrity_and_publication(self):
        database = 'm13_test_' + uuid.uuid4().hex
        class LocalSink(m.ClickHouseSink):
            def __init__(self):
                pass

            def query(self, query, data=b''):
                query = query.replace('bronze.ga_sessions_', database + '.ga_sessions_').replace("database='bronze'", "database='"+database+"'")
                result = subprocess.run(['docker', 'compose', '-f', 'compose.yaml', '-p',
                    'retail-intelligence', 'exec', '-T', 'clickhouse', 'clickhouse-client',
                    '--config-file=/run/secrets/clickhouse_client', '--query', query],
                    input=data, capture_output=True)
                if result.returncode:
                    raise RuntimeError('Local integration SQL failed: ' + result.stderr.decode())
                return result.stdout
        sink = LocalSink()
        sink.query('CREATE DATABASE ' + database)
        try:
            with tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                first, second = root / ('a' * 32), root / ('b' * 32)
                m.extract(Source(), first, TABLE)
                self.assertEqual(m.load(sink, first), 2)
                self.assertEqual(m.load(sink, first), 2)
                self.assertEqual(sink.query('SELECT count() FROM bronze.ga_sessions_raw').strip(), b'2')
                self.assertEqual(sink.query('SELECT count() FROM bronze.ga_sessions_active').strip(), b'2')
                payload = json.loads(sink.query('SELECT payload FROM bronze.ga_sessions_active ORDER BY row_number LIMIT 1 FORMAT TSVRaw'))
                self.assertEqual(payload['hits'][0]['amount'], '9007199254740993')
                m.extract(Source(), second, TABLE)
                original_insert = sink.insert
                def corrupt_after_insert(rows):
                    original_insert(rows)
                    sink.query("ALTER TABLE bronze.ga_sessions_raw UPDATE payload='{}' WHERE attempt_id='" + 'b' * 32 + "' SETTINGS mutations_sync=2")
                sink.insert = corrupt_after_insert
                with self.assertRaises(m.IngestionError):
                    m.load(sink, second)
                self.assertEqual(sink.query('SELECT DISTINCT attempt_id FROM bronze.ga_sessions_active').strip(), b'a' * 32)
                # Preserve failed attempt evidence; use a fresh artificial replacement.
                sink.insert = original_insert
                third = root / ('c' * 32)
                m.extract(Source(), third, TABLE)
                m.load(sink, third)
                self.assertEqual(sink.query('SELECT DISTINCT attempt_id FROM bronze.ga_sessions_active').strip(), b'c' * 32)
                self.assertEqual(sink.query('SELECT count() FROM bronze.ga_sessions_active').strip(), b'2')
                self.assertEqual(m.read(root / 'publication.json')['active'][TABLE], 'c' * 32)
        finally:
            sink.query('DROP DATABASE ' + database + ' SYNC')
