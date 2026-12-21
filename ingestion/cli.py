"""Offline-first GA360 extraction/loading. Network operations require explicit opt-in."""
import argparse
import base64
import datetime as dt
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import uuid
import urllib.parse
import urllib.request
from contextlib import contextmanager


class IngestionError(RuntimeError):
    pass


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, value):
    data = encoded(value)
    if path.suffix == '.gz':
        data = gzip.compress(data, mtime=0)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(name):
            os.unlink(name)


@contextmanager
def locked(directory):
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (directory / 'attempt.lock').open('a') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise IngestionError('Attempt already locked') from error
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def read(path):
    try:
        return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_bytes())
    except (OSError, ValueError) as error:
        raise IngestionError('Missing/corrupt private artifact; no automatic re-extraction') from error


def fingerprint(meta):
    return sha(encoded({k: meta[k] for k in ('id', 'etag', 'lastModifiedTime', 'numRows', 'schema')}))


def decode_record(record, fields):
    cells = record.get('f', [])
    if len(cells) > len(fields):
        raise IngestionError('Wire row exceeds source schema')
    result = {}
    for field, cell in zip(fields, cells):
        def decode(value):
            if value is None:
                return None
            if field['type'] in ('RECORD', 'STRUCT'):
                return decode_record(value, field['fields'])
            if isinstance(value, float):
                raise IngestionError('Unexpected float wire representation; preserve raw and review')
            return value  # INT64/NUMERIC strings remain strings, never float.
        value = cell['v']
        if field.get('mode') == 'REPEATED' and value is not None:
            result[field['name']] = [decode(item['v']) for item in value]
        else:
            result[field['name']] = decode(value)
    return result  # Missing cells remain absent, explicit NULL remains None.


class FixtureSource:
    def __init__(self, path):
        self.path = Path(path)

    def metadata_bytes(self):
        with (self.path / 'metadata.json').open('rb') as stream:
            return stream.read(getattr(self, 'response_limit', 2**31))

    def metadata(self):
        return json.loads(self.metadata_bytes())

    def page(self, token, size):
        if token is not None and not re.fullmatch(r'[0-9]+', token):
            raise IngestionError('Fixture token must be a numeric page index')
        with (self.path / ('page-' + (token or '0') + '.json')).open('rb') as stream:
            return stream.read(getattr(self, 'response_limit', 2**31))


class BigQuerySource:
    def __init__(self, table, token_file):
        self.url = ('https://bigquery.googleapis.com/bigquery/v2/projects/bigquery-public-data/'
                    'datasets/google_analytics_sample/tables/' + table)
        self.token_file = Path(token_file)

    def get(self, suffix):
        request = urllib.request.Request(self.url + suffix, headers={
            'Authorization': 'Bearer ' + self.token_file.read_text().strip()})
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read(getattr(self, 'response_limit', 2**31))

    def metadata_bytes(self):
        return self.get('')

    def metadata(self):
        return json.loads(self.metadata_bytes())

    def page(self, token, size):
        params = {'maxResults': size}
        if token is not None:
            params['pageToken'] = token
        return self.get('/data?' + urllib.parse.urlencode(params))


def validate_source(meta, table):
    if meta['id'] != 'bigquery-public-data:google_analytics_sample.' + table:
        raise IngestionError('Metadata source identity mismatch')
    fingerprint(meta)


PILOT_TABLES = {'ga_sessions_' + day for day in ('20160808', '20170630', '20170701', '20170801')}


class PilotSource:
    """One locked, durable budget across all days, attempts and metadata responses."""
    def __init__(self, source, root, limit):
        self.source, self.path = source, root / 'transfer-budget.json'
        if not self.path.exists() and (any(root.glob('*/manifest.json')) or any(root.glob('transfer-*.json.gz'))):
            raise IngestionError('Shared budget missing beside pilot evidence; refusing reset')
        self.state = read(self.path) if self.path.exists() else dict(limit=limit, used=0, pending=False)
        if self.state['limit'] != limit:
            raise IngestionError('Pilot budget cannot change on resume')
        if self.state['pending']:
            receipt = root / self.state['pending']
            if not receipt.exists():
                raise IngestionError('Uncertain transfer reservation: review before another request')
            packet = read(receipt)
            raw = base64.b64decode(packet['response'], validate=True)
            if sha(raw) != packet['sha256']:
                raise IngestionError('Corrupt transfer receipt')
            self.state['used'] += len(raw)
            self.state['pending'] = False
        atomic(self.path, self.state)

    def fetch(self, function):
        remaining = self.state['limit'] - self.state['used']
        if remaining <= 0:
            raise IngestionError('Shared pilot transfer budget exhausted')
        self.state['pending'] = 'transfer-' + uuid.uuid4().hex + '.json.gz'
        atomic(self.path, self.state)  # Crash/exception reserves all remaining bytes.
        self.source.response_limit = remaining
        raw = function()
        atomic(self.path.parent / self.state['pending'], dict(sha256=sha(raw), response=base64.b64encode(raw).decode()))
        self.state['used'] += len(raw)
        self.state['pending'] = False
        atomic(self.path, self.state)
        if len(raw) >= remaining:
            raise IngestionError('Transfer ceiling reached; do not assume response completeness')
        return raw

    def metadata(self):
        raw = self.fetch(self.source.metadata_bytes)
        return json.loads(raw)

    def page(self, token, size):
        return self.fetch(lambda: self.source.page(token, size))


def extract(source, directory, table, page_size=1000, max_bytes=2**31):
    if table not in PILOT_TABLES:
        raise IngestionError('Only the four pilot days are allowed')
    with locked(directory.parent):
        manifest = directory / 'manifest.json'
        if manifest.exists() and read(manifest)['state'] == 'COMPLETE':
            state = read(manifest)
            if state['table'] != table or state['page_size'] != page_size:
                raise IngestionError('Completed attempt specification mismatch')
            validate_artifacts(directory, read(manifest))
            return read(manifest)
        return _extract(PilotSource(source, directory.parent, max_bytes), directory, table, page_size)


def _extract(source, directory, table, page_size=1000):
    with locked(directory):
        manifest_path = directory / 'manifest.json'
        if manifest_path.exists():
            state = read(manifest_path)
            if state['table'] != table or state['page_size'] != page_size:
                raise IngestionError('Resume specification changed; retain existing attempt')
            validate_artifacts(directory, state)
            if state['state'] == 'COMPLETE':
                return state  # No metadata or data reread on completed attempts.
        else:
            if any(directory.glob('page-*')):
                raise IngestionError('Manifest missing beside evidence')
            meta = source.metadata()
            validate_source(meta, table)
            atomic(directory / 'metadata.json', meta)
            atomic(directory / 'schema.json', meta['schema'])
            state = dict(version=1, attempt_id=directory.name, table=table,
                         fingerprint=fingerprint(meta), schema_hash=sha(encoded(meta['schema'])),
                         page_size=page_size, pages=[], rows=0, bytes=0,
                         next_token=None, state='EXTRACTING',
                         started_at=dt.datetime.now(dt.timezone.utc).isoformat())
            atomic(manifest_path, state)
        # Unstable/expired source/token: fail closed; never silently restart a day.
        current = source.metadata()
        validate_source(current, table)
        if fingerprint(current) != state['fingerprint']:
            raise IngestionError('Source changed; existing attempt retained')
        if state['state'] != 'LANDING_COMPLETE':
            while True:
                path = directory / ('page-%06d.json.gz' % len(state['pages']))
                if path.exists():
                    envelope = read(path)  # Adopt durable response after checkpoint crash.
                else:
                    raw = source.page(state['next_token'], page_size)
                    envelope = dict(request_token=state['next_token'], sha256=sha(raw),
                                    response=base64.b64encode(raw).decode())
                    atomic(path, envelope)
                raw, page = response(envelope, state['next_token'])
                if int(page['totalRows']) != int(current['numRows']):
                    raise IngestionError('Page/source count disagreement')
                token = page.get('pageToken') or None
                if token is not None and token in [p['request_token'] for p in state['pages']] + [state['next_token']]:
                    raise IngestionError('Repeated page token')
                for row in page.get('rows', []):
                    decode_record(row, current['schema']['fields'])
                state['pages'].append(dict(file=path.name, file_hash=sha(path.read_bytes()),
                                           request_token=state['next_token']))
                state['rows'] += len(page.get('rows', []))
                state['bytes'] += len(raw)
                state['next_token'] = token
                if token is None:
                    state['state'] = 'LANDING_COMPLETE'
                atomic(manifest_path, state)
                if token is None:
                    break
        if state['rows'] != int(current['numRows']):
            raise IngestionError('Incomplete extraction; no completion marker')
        final = source.metadata()
        validate_source(final, table)
        if fingerprint(final) != state['fingerprint']:
            raise IngestionError('Source changed during extraction; no publication')
        state['state'] = 'COMPLETE'
        state['completed_at'] = dt.datetime.now(dt.timezone.utc).isoformat()
        atomic(manifest_path, state)
        return state


def response(envelope, token):
    raw = base64.b64decode(envelope['response'], validate=True)
    if envelope['request_token'] != token or sha(raw) != envelope['sha256']:
        raise IngestionError('Page checksum/token mismatch')
    return raw, json.loads(raw)


def validate_artifacts(directory, state):
    meta = read(directory / 'metadata.json')
    validate_source(meta, state['table'])
    if fingerprint(meta) != state['fingerprint'] or sha(encoded(read(directory / 'schema.json'))) != state['schema_hash']:
        raise IngestionError('Metadata/schema corruption')
    rows = size = 0
    token = None
    for p in state['pages']:
        path = directory / p['file']
        if sha(path.read_bytes()) != p['file_hash']:
            raise IngestionError('Page corruption; do not re-extract automatically')
        raw, page = response(read(path), token)
        token = page.get('pageToken') or None
        rows += len(page.get('rows', []))
        size += len(raw)
    if (rows, size, token) != (state['rows'], state['bytes'], state['next_token']):
        raise IngestionError('Checkpoint coverage mismatch')


DDL = '''CREATE TABLE IF NOT EXISTS bronze.ga_sessions_raw (
 source_table String, source_date Date, source_fingerprint String, schema_hash String,
 attempt_id String, row_number UInt64, page_number UInt64, row_in_page UInt64,
 payload String, wire_row String, payload_hash String, loaded_at DateTime64(6, 'UTC')
) ENGINE=MergeTree PARTITION BY toYYYYMM(source_date)
ORDER BY (source_date, attempt_id, row_number)'''


class ClickHouseSink:
    def __init__(self, url, user, password):
        if url not in ('http://127.0.0.1:28123', 'http://clickhouse:8123'):
            raise IngestionError('Only dedicated local ClickHouse endpoints allowed')
        self.url, self.user, self.password = url, user, password

    def query(self, query, data=b''):
        request = urllib.request.Request(self.url + '/?query=' + urllib.parse.quote(query),
            data=data, headers={'Authorization': 'Basic ' + base64.b64encode(
                (self.user + ':' + self.password).encode()).decode()})
        with urllib.request.urlopen(request, timeout=60) as result:
            return result.read()

    def ensure(self):
        self.query(DDL)

    def existing(self, attempt, first, last):
        query = ("SELECT row_number, payload_hash, lower(hex(SHA256(payload))) actual_hash, count() n FROM bronze.ga_sessions_raw "
                 f"WHERE attempt_id='{attempt}' AND row_number BETWEEN {first} AND {last} "
                 "GROUP BY row_number, payload_hash, actual_hash FORMAT JSONEachRow")
        return [json.loads(line) for line in self.query(query).splitlines()]

    def publish(self, mapping):
        for table, attempt in mapping.items():
            if table not in PILOT_TABLES or not re.fullmatch(r'[a-f0-9]{32}', attempt):
                raise IngestionError('Invalid publication identity')
        pairs = ','.join("('%s','%s')" % item for item in sorted(mapping.items()))
        self.query('CREATE OR REPLACE VIEW bronze.ga_sessions_active AS SELECT * '
                   'FROM bronze.ga_sessions_raw WHERE (source_table,attempt_id) IN (' + pairs + ')')

    def total(self, attempt):
        return int(self.query("SELECT count() FROM bronze.ga_sessions_raw WHERE attempt_id='" + attempt + "'").strip())

    def insert(self, rows):
        self.query('INSERT INTO bronze.ga_sessions_raw FORMAT JSONEachRow',
                   b'\n'.join(encoded(r) for r in rows))


def load(sink, directory):
    with locked(directory.parent):
        journal = directory.parent / 'publication.json'
        catalog = read(journal) if journal.exists() else {'active': {}}
        if catalog.get('pending'):
            sink.publish(catalog['pending'])
            catalog = {'active': catalog['pending']}
            atomic(journal, catalog)
        count = _load(sink, directory)
        state = read(directory / 'manifest.json')
        mapping = dict(catalog['active'])
        mapping[state['table']] = state['attempt_id']
        atomic(journal, {'active': catalog['active'], 'pending': mapping})
        sink.publish(mapping)  # Atomic view replacement: readers see old or validated new attempts.
        atomic(journal, {'active': mapping})
        return count


def _load(sink, directory):
    with locked(directory):
        state = read(directory / 'manifest.json')
        if state['state'] != 'COMPLETE':
            raise IngestionError('Only completed stable landing attempts can load')
        if not re.fullmatch(r'[a-f0-9]{32}', state['attempt_id']) or state['attempt_id'] != directory.name:
            raise IngestionError('Invalid attempt ID')
        validate_artifacts(directory, state)
        schema = read(directory / 'schema.json')['fields']
        sink.ensure()
        number = 0
        for page_number, entry in enumerate(state['pages']):
            _, page = response(read(directory / entry['file']), entry['request_token'])
            batch = []
            for offset, wire in enumerate(page.get('rows', [])):
                payload = encoded(decode_record(wire, schema)).decode()
                batch.append(dict(source_table=state['table'], source_date=dt.datetime.strptime(
                    state['table'][-8:], '%Y%m%d').date().isoformat(),
                    source_fingerprint=state['fingerprint'], schema_hash=state['schema_hash'],
                    attempt_id=state['attempt_id'], row_number=number,
                    page_number=page_number, row_in_page=offset, payload=payload,
                    wire_row=encoded(wire).decode(), payload_hash=sha(payload.encode()),
                    loaded_at=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S.%f')))
                number += 1
            if not batch:
                continue
            known = sink.existing(state['attempt_id'], batch[0]['row_number'], batch[-1]['row_number'])
            hashes = {r['row_number']: r['payload_hash'] for r in batch}
            seen = set()
            for row in known:
                key = int(row['row_number'])
                if key in seen or int(row['n']) != 1 or hashes.get(key) != row['payload_hash'] or row['actual_hash'] != row['payload_hash']:
                    raise IngestionError('Conflicting/duplicate Bronze rows; no automatic deletion')
                seen.add(key)
            missing = [row for row in batch if row['row_number'] not in seen]
            if missing:
                sink.insert(missing)
            verified = sink.existing(state['attempt_id'], batch[0]['row_number'], batch[-1]['row_number'])
            if sorted((int(r['row_number']), r['payload_hash'], r['actual_hash'], int(r['n'])) for r in verified) != sorted(
                    (key, value, value, 1) for key, value in hashes.items()):
                raise IngestionError('Load acknowledgement uncertain; resume by inspecting Bronze')
            atomic(directory / 'load-checkpoint.json', dict(attempt_id=state['attempt_id'],
                   verified_through=number, state='LOADING'))
        if sink.total(state['attempt_id']) != state['rows']:
            raise IngestionError('Unexpected attempt-wide Bronze row count')
        atomic(directory / 'load-checkpoint.json', dict(attempt_id=state['attempt_id'],
               verified_through=number, state='LOADED', rows=number))
        return number  # Not an active-snapshot publication or Silver build.


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['extract', 'load'])
    parser.add_argument('--attempt', required=True, help='32 lowercase hex characters; reuse to resume')
    parser.add_argument('--table', default='ga_sessions_20170630')
    parser.add_argument('--fixture-dir', type=Path)
    parser.add_argument('--allow-network', action='store_true')
    parser.add_argument('--token-file', type=Path)
    parser.add_argument('--client-config', type=Path)
    parser.add_argument('--page-size', type=int, default=1000)
    parser.add_argument('--max-bytes', type=int, default=2**31)
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[a-f0-9]{32}', args.attempt):
        parser.error('Invalid attempt ID')
    if not re.fullmatch(r'ga_sessions_[0-9]{8}', args.table):
        parser.error('Exactly one daily table required')
    date = dt.datetime.strptime(args.table[-8:], '%Y%m%d').date()
    if not dt.date(2016, 8, 1) <= date <= dt.date(2017, 8, 1):
        parser.error('Date outside approved source window')
    if not 1 <= args.page_size <= 1000 or args.max_bytes <= 0:
        parser.error('Invalid page/byte ceiling')
    directory = Path(__file__).resolve().parents[1] / 'private' / 'ingestion' / args.attempt
    if args.command == 'extract':
        if args.fixture_dir:
            source = FixtureSource(args.fixture_dir)
        elif args.allow_network and args.token_file:
            source = BigQuerySource(args.table, args.token_file)
        else:
            parser.error('Offline by default: provide --fixture-dir; network needs explicit opt-in and token file')
        result = extract(source, directory, args.table, args.page_size, args.max_bytes)
        print('Landing state:', result['state'], 'rows:', result['rows'])
    else:
        if not args.allow_network or not args.client_config:
            parser.error('Loading requires explicit network opt-in and private client config')
        import xml.etree.ElementTree as ET
        config = ET.parse(args.client_config).getroot()
        print('Verified Bronze rows:', load(ClickHouseSink('http://127.0.0.1:28123',
              config.findtext('user'), config.findtext('password')), directory))


if __name__ == '__main__':
    try:
        main()
    except (IngestionError, OSError, ValueError, KeyError) as error:
        raise SystemExit('Ingestion stopped safely; inspect private evidence. ' + type(error).__name__)
