"""Actual local HTTP transport and essential recovery/schema checks; artificial fixtures only."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import urllib.error
import uuid
import xml.etree.ElementTree as ET
from ingestion import cli as m
from test_ingestion import Source,TABLE


@unittest.skipUnless(os.environ.get('RETAIL_CLICKHOUSE_INTEGRATION')=='1','local integration opt-in')
class HTTPReadinessIntegration(unittest.TestCase):
    def test_http_schema_and_recovery(self):
        database='m13_http_'+uuid.uuid4().hex
        def admin(sql):
            p=subprocess.run(['docker','compose','-f','compose.yaml','-p','retail-intelligence','exec','-T',
                'clickhouse','clickhouse-client','--config-file=/run/secrets/clickhouse_client','--multiquery'],
                input=sql.encode(),capture_output=True)
            if p.returncode:raise RuntimeError('Local admin test failed: '+p.stderr.decode())
            return p.stdout
        class HTTP(m.ClickHouseSink):
            def query(self,query,data=b''):
                query=query.replace('bronze.ga_sessions_',database+'.ga_sessions_').replace("database='bronze'","database='"+database+"'")
                return super().query(query,data)
        def client(name):
            cfg=ET.parse(Path('private/clickhouse')/(name+'.xml')).getroot()
            return HTTP('http://127.0.0.1:28123',cfg.findtext('user'),cfg.findtext('password'))
        writer=client('client')
        admin('CREATE DATABASE '+database)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);directory=root/('d'*32)
                m.extract(Source(),directory,TABLE)
                self.assertEqual(m.load(writer,directory),2)
                self.assertEqual(m.load(writer,directory),2)
                self.assertEqual(writer.query('SELECT count() FROM bronze.ga_sessions_active').strip(),b'2')
                (root/'publication.json').unlink()
                with self.assertRaises(m.IngestionError):m.load(writer,directory)
                self.assertEqual(m.recover_publication(writer,root),{TABLE:'d'*32})
                admin('ALTER TABLE '+database+'.ga_sessions_raw ADD COLUMN incompatible String')
                with self.assertRaises(m.IngestionError):m.load(writer,directory)
        finally:
            admin('DROP DATABASE '+database+' SYNC')
