import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ingestion import cli as m
from test_ingestion import Source, Sink, TABLE, META


class ReadinessTests(unittest.TestCase):
    def test_documented_rest_requests_and_wire_responses(self):
        with tempfile.TemporaryDirectory() as tmp:
            token = Path(tmp)/'fake-token'; token.write_text('artificial-token')
            adapter = m.BigQuerySource(TABLE,token)
            responses = [m.encoded(META),m.encoded({'totalRows':'0','pageToken':'opaque +/=', 'rows':[]})]
            calls=[]
            def fake(request,timeout):
                calls.append(request)
                self.assertEqual(request.get_method(),'GET')
                self.assertIsNone(request.data)
                self.assertEqual(request.get_header('Authorization'),'Bearer artificial-token')
                return io.BytesIO(responses[len(calls)-1])
            with patch.object(m.urllib.request,'urlopen',side_effect=fake):
                self.assertEqual(json.loads(adapter.metadata_bytes()),META)
                self.assertEqual(json.loads(adapter.page('opaque +/=',17))['totalRows'],'0')
            self.assertTrue(calls[0].full_url.endswith('/tables/'+TABLE))
            self.assertIn('maxResults=17',calls[1].full_url)
            self.assertIn('pageToken=opaque+%2B%2F%3D',calls[1].full_url)

    def test_response_ceiling_with_large_artificial_body(self):
        with tempfile.TemporaryDirectory() as tmp:
            token=Path(tmp)/'fake';token.write_text('fake')
            adapter=m.BigQuerySource(TABLE,token);adapter.response_limit=2**20
            body=b'x'*(8*2**20)
            stream=io.BytesIO(body)
            with patch.object(m.urllib.request,'urlopen',return_value=stream):
                self.assertEqual(len(adapter.get('')),2**20)

    def test_journal_loss_corruption_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);directory=root/('a'*32);sink=Sink()
            m.extract(Source(),directory,TABLE);m.load(sink,directory)
            journal=root/'publication.json'
            for broken in [None,b'bad JSON',b'{}']:
                if broken is None:journal.unlink()
                else:journal.write_bytes(broken)
                with self.assertRaises(m.IngestionError):m.load(sink,directory)
                self.assertEqual(m.recover_publication(sink,root),{TABLE:'a'*32})
            sink.rows[0]['payload']='tampered'
            journal.write_bytes(b'bad JSON')
            with self.assertRaises(m.IngestionError):m.recover_publication(sink,root)
            self.assertEqual(journal.read_bytes(),b'bad JSON')

    def test_uncertain_transfer_stays_reserved_then_receipt_reconciles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=Source();budget=m.PilotSource(source,root,10000)
            with self.assertRaises(OSError):budget.fetch(lambda: (_ for _ in ()).throw(OSError()))
            state=m.read(root/'transfer-budget.json');receipt=state['pending']
            with self.assertRaises(m.IngestionError):m.PilotSource(source,root,10000)
            raw=b'artificial response'
            import base64
            m.atomic(root/receipt,{'sha256':m.sha(raw),'response':base64.b64encode(raw).decode()})
            resumed=m.PilotSource(source,root,10000)
            self.assertEqual(resumed.state['used'],len(raw));self.assertFalse(resumed.state['pending'])

    def test_schema_incompatibility_rejected(self):
        sink=m.ClickHouseSink('http://127.0.0.1:28123','fake','fake')
        with patch.object(sink,'query',return_value=m.encoded({'data':[{'name':'bad','type':'String'}]})):
            with self.assertRaises(m.IngestionError):sink.validate_schema()
