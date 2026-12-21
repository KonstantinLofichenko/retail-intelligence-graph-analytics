"""Offline credential-generation tests; never touch actual local credentials."""
import contextlib
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

SPEC = importlib.util.spec_from_file_location('prepare_clickhouse', 'scripts/prepare_clickhouse.py')
prepare = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare)


class PrepareClickHouseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        replacement = self.root / 'scripts' / 'prepare_clickhouse.py'
        self.patcher = patch.object(prepare, '__file__', str(replacement))
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.credentials = self.root / 'private' / 'clickhouse'

    def generate(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            prepare.main()
        return output.getvalue()

    def test_password_hash_permissions_and_no_secret_output(self):
        output = self.generate()
        client = self.credentials / 'client.xml'
        users = self.credentials / 'users.xml'
        password = ET.parse(client).getroot().findtext('password')
        self.assertEqual(len(password), 64)
        self.assertNotIn(password, output)
        self.assertEqual(client.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.credentials.stat().st_mode & 0o777, 0o700)
        hashed = ET.parse(users).getroot().findtext('users/retail_admin/password_sha256_hex')
        self.assertEqual(hashed, hashlib.sha256(password.encode()).hexdigest())
        self.assertIsNotNone(ET.parse(users).getroot().find('users/default[@remove="remove"]'))

    def test_repeat_does_not_rotate_credentials(self):
        self.generate()
        before = {p.name: p.read_bytes() for p in self.credentials.iterdir()}
        self.generate()
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.credentials.iterdir()})

    def test_partial_pair_fails_without_overwriting(self):
        self.credentials.mkdir(parents=True)
        client = self.credentials / 'client.xml'
        client.write_text('existing evidence')
        with self.assertRaises(SystemExit):
            self.generate()
        self.assertEqual(client.read_text(), 'existing evidence')
        self.assertFalse((self.credentials / 'users.xml').exists())


if __name__ == '__main__':
    unittest.main()
