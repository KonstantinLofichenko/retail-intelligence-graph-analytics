"""Generate private local credentials once. Never print or silently rotate them."""
import hashlib
import os
from pathlib import Path
import secrets


def main():
    root = Path(__file__).resolve().parents[1] / 'private' / 'clickhouse'
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    files = [root / 'client.xml', root / 'users.xml']
    if all(p.is_file() for p in files):
        print('Existing private ClickHouse credentials retained.')
        return
    if any(p.exists() for p in files):
        raise SystemExit('Partial credential files: recover the original pair; no rotation performed.')
    password = secrets.token_hex(32)
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    client = f'''<config>
    <host>localhost</host><port>9000</port>
    <user>retail_admin</user><password>{password}</password>
</config>
'''
    users = f'''<clickhouse>
    <profiles><default>
        <max_memory_usage>4294967296</max_memory_usage>
        <max_threads>4</max_threads>
    </default></profiles>
    <users>
        <default remove="remove"/>
        <retail_admin>
            <password_sha256_hex>{password_hash}</password_sha256_hex>
            <networks><ip>::/0</ip></networks>
            <profile>default</profile><quota>default</quota>
            <access_management>1</access_management>
        </retail_admin>
    </users>
</clickhouse>
'''
    for path, content, mode in [(files[0], client, 0o600), (files[1], users, 0o644)]:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
        with os.fdopen(descriptor, 'w') as stream:
            stream.write(content)
    print('Private ClickHouse credentials generated (values withheld).')


if __name__ == '__main__':
    main()
