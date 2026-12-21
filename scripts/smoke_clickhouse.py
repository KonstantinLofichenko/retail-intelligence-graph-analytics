"""Local-only connectivity/isolation/recreation smoke test. No source data used."""
import base64
import json
from pathlib import Path
import socket
import subprocess
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ['docker', 'compose', '-f', str(ROOT / 'compose.yaml'), '-p', 'retail-intelligence']


def command(args, check=True):
    result = subprocess.run(args, capture_output=True, text=True, cwd=ROOT)
    if check and result.returncode:
        raise RuntimeError('Local smoke command failed; inspect private server logs.')
    return result


def sql(query, extra=None):
    return command(COMPOSE + ['exec', '-T', 'clickhouse', 'clickhouse-client',
                             '--config-file=/run/secrets/clickhouse_client']
                   + (extra or []) + ['--query', query]).stdout.strip()


def http(query, credentials=None):
    headers = {}
    if credentials:
        headers['Authorization'] = 'Basic ' + base64.b64encode(credentials.encode()).decode()
    request = urllib.request.Request('http://127.0.0.1:28123/', data=query.encode(), headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read().decode().strip()
    except urllib.error.HTTPError as error:
        return error.code, ''  # Never echo credential-bearing request objects.


def main():
    client = ET.parse(ROOT / 'private/clickhouse/client.xml').getroot()
    credentials = client.findtext('user') + ':' + client.findtext('password')
    assert http('SELECT 1', credentials) == (200, '1')
    assert http('SELECT 1')[0] in (401, 403)
    assert http('SELECT 1', 'retail_admin:deliberately-invalid')[0] in (401, 403)
    assert http('SELECT 1', 'default:')[0] in (401, 403)
    assert sql('SELECT currentUser()') == 'retail_admin'
    assert sql('SELECT 1', ['--host', 'clickhouse']) == '1'
    # Exercise the published native host port, not merely the in-container port.
    assert sql('SELECT 1', ['--host', 'host.docker.internal', '--port', '29000']) == '1'
    rejected = command(COMPOSE + ['exec', '-T', 'clickhouse', 'clickhouse-client',
                                 '--user', 'default', '--query', 'SELECT 1'], check=False)
    assert rejected.returncode != 0
    for port in (28123, 29000):
        with socket.create_connection(('127.0.0.1', port), timeout=5):
            pass
    identifier = command(COMPOSE + ['ps', '-q', 'clickhouse']).stdout.strip()
    info = json.loads(command(['docker', 'inspect', identifier]).stdout)[0]
    assert set(info['NetworkSettings']['Networks']) == {'retail-intelligence-network'}
    assert info['HostConfig']['Memory'] == 8 * 2**30
    assert info['HostConfig']['NanoCpus'] == 4 * 10**9
    for port, target in [('8123/tcp', '28123'), ('9000/tcp', '29000')]:
        assert info['HostConfig']['PortBindings'][port] == [{'HostIp': '127.0.0.1', 'HostPort': target}]
    names = {mount.get('Name') for mount in info['Mounts'] if mount['Type'] == 'volume'}
    assert names == {'retail-intelligence-clickhouse-data', 'retail-intelligence-clickhouse-logs'}
    image = json.loads(command(['docker', 'image', 'inspect', info['Image']]).stdout)[0]
    assert image['Architecture'] == 'arm64'
    assert sql('SELECT version()') == '26.3.81.11'
    assert sql("SELECT count() FROM system.databases WHERE name IN ('bronze','silver','gold')") == '3'
    assert sql("SELECT count() FROM system.tables WHERE database IN ('bronze','silver','gold')") == '0'
    assert sql("SELECT count() FROM system.databases WHERE name='m1_smoke'") == '0', 'Inspect interrupted smoke database before rerunning'
    sql('CREATE DATABASE m1_smoke ENGINE = Atomic')
    try:
        # Fail rather than overwriting evidence from a previously interrupted smoke run.
        sql('CREATE TABLE m1_smoke.persistence (value UInt8) ENGINE=MergeTree ORDER BY value')
        sql('INSERT INTO m1_smoke.persistence VALUES (42)')
        command(COMPOSE + ['up', '-d', '--force-recreate', '--wait', '--wait-timeout', '180', 'clickhouse'])
        replacement = command(COMPOSE + ['ps', '-q', 'clickhouse']).stdout.strip()
        assert replacement != identifier
        assert sql('SELECT sum(value) FROM m1_smoke.persistence') == '42'
        assert http('SELECT 1', credentials) == (200, '1')
        assert http('SELECT 1')[0] in (401, 403)
    finally:
        sql('DROP DATABASE m1_smoke SYNC')
    assert sql("SELECT count() FROM system.tables WHERE database IN ('bronze','silver','gold')") == '0'
    print('PASS: HTTP/native authentication, default-user denial, service DNS, loopback bindings,')
    print('ARM64/version, CPU/memory, dedicated network/volumes and recreation persistence.')
    print('Bronze/Silver/Gold remain empty; temporary local smoke database removed.')


if __name__ == '__main__':
    main()
