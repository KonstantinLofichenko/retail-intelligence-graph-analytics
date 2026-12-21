"""Read-only GA360 profiler with durable accounting and recoverable results."""

import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import uuid

GIB = 2**30
MIB = 2**20
QUERY_LIMIT = 10 * GIB
TASK_LIMIT = 50 * GIB
MAX_ROWS = 10000


class ProfileError(RuntimeError):
    """An unsafe or incomplete profiling operation."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic_write(path, data):
    """Replace a file only after its complete contents reach stable storage."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def atomic_json(path, value):
    atomic_write(path, (json.dumps(value, indent=2) + '\n').encode())


@contextlib.contextmanager
def exclusive_lock(path):
    # Lock a stable sidecar inode; ledger replacements must not replace the lock.
    with Path(path).open('a') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ProfileError('Another profiler holds the exclusive ledger lock') from error
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def resolve_project(explicit):
    project = explicit
    if not project:
        result = subprocess.run(
            ['gcloud', 'config', 'get-value', 'project'],
            capture_output=True, text=True, check=True,
        )
        project = result.stdout.strip()
    if not project or project == '(unset)' or any(c.isspace() for c in project):
        raise ProfileError('An existing GCP project must be explicitly resolvable')
    return project


class BigQuery:
    def __init__(self, project):
        self.project = project

    def call(self, arguments, sql=None):
        result = subprocess.run(
            ['bq', '--project_id=' + self.project, '--location=US',
             '--format=prettyjson'] + arguments,
            input=sql, text=True, capture_output=True,
        )
        if result.returncode:
            # Do not echo arbitrary CLI payloads that may contain identities.
            raise ProfileError('bq failed: ' + arguments[0])
        try:
            return json.loads(result.stdout)
        except ValueError as error:
            raise ProfileError('bq returned invalid JSON') from error


def bytes_stat(value, name):
    if isinstance(value, bool) or not str(value).isdigit():
        raise ProfileError('Missing or invalid billing statistic: ' + name)
    return int(value)


def validate_job(info, entry, project):
    reference = info.get('jobReference', {})
    if (reference.get('projectId') != project
            or reference.get('jobId') != entry['job']
            or reference.get('location', '').upper() != 'US'):
        raise ProfileError('Job identity/location does not match the reservation')
    status = info.get('status', {})
    if status.get('state') != 'DONE' or status.get('errorResult'):
        raise ProfileError('Job is unfinished or failed; reservation retained')
    query = info.get('configuration', {}).get('query', {})
    if digest(query.get('query', '').encode()) != entry['sha256']:
        raise ProfileError('Job SQL hash does not match the reservation')
    stats = info.get('statistics', {}).get('query', {})
    if stats.get('statementType') != 'SELECT':
        raise ProfileError('Completed job is not SELECT')
    processed = bytes_stat(stats.get('totalBytesProcessed'), 'processed')
    billed = bytes_stat(stats.get('totalBytesBilled'), 'billed')
    if max(processed, billed) > min(QUERY_LIMIT, entry.get('reservation', QUERY_LIMIT)):
        raise ProfileError('Job exceeds reserved limits; manual accounting required')
    return processed, billed, stats.get('cacheHit')


class Profiler:
    def __init__(self, output, client):
        self.output = Path(output)
        self.client = client
        self.ledger_path = self.output / 'budget.json'
        self.entries = []

    def load(self):
        if not self.ledger_path.exists() and any(
                p.name != 'budget.lock' for p in self.output.iterdir()):
            raise ProfileError('Ledger missing beside historical evidence; refusing to reset budget')
        if self.ledger_path.exists():
            try:
                self.entries = json.loads(self.ledger_path.read_text())
                if not isinstance(self.entries, list):
                    raise ValueError('not an array')
                for entry in self.entries:
                    for key in ('file', 'sha256', 'job', 'state'):
                        if not isinstance(entry[key], str):
                            raise ValueError('invalid ledger entry')
                    for key in ('estimate', 'billed'):
                        bytes_stat(entry[key], key)
            except (ValueError, KeyError, TypeError) as error:
                raise ProfileError('Ledger is corrupt; refusing to reset it') from error

    def save(self):
        atomic_json(self.ledger_path, self.entries)

    def used(self):
        return sum(max(e.get('estimate', 0), e.get('processed', 0),
                       e.get('billed', 0),
                       e.get('reservation', 0) if not e.get('job_validated')
                       and e['state'] != 'DONE' else 0)
                   for e in self.entries)

    def result_valid(self, entry):
        if not entry.get('result_path') or not entry.get('result_sha256'):
            return False
        path = self.output / entry['result_path']
        try:
            data = path.read_bytes()
            return (digest(data) == entry['result_sha256']
                    and isinstance(json.loads(data), list))
        except (OSError, ValueError):
            return False

    def persist(self, entry, rows):
        if not isinstance(rows, list):
            raise ProfileError('Result is not a JSON row array')
        path = Path('history') / entry['sha256'] / (entry['job'] + '.json')
        data = (json.dumps(rows, indent=2) + '\n').encode()
        previous = self.output / path
        if previous.exists() and previous.read_bytes() != data:
            old = previous.read_bytes()
            atomic_write(self.output / 'quarantine' / (entry['job'] + '-' + digest(old) + '.json'), old)
        atomic_write(previous, data)
        entry.update(result_path=str(path), result_sha256=digest(data),
                     result_state='PERSISTED')
        self.save()
        # Convenience output is not the authoritative historical evidence.
        atomic_write(self.output / (Path(entry['file']).stem + '.json'), data)

    def finish_job(self, entry):
        info = self.client.call(['show', '--job=true', entry['job']])
        processed, billed, cached = validate_job(info, entry, self.client.project)
        entry.update(state='DONE', job_validated=True, processed=processed,
                     billed=billed, cacheHit=cached, result_state='PENDING')
        self.save()  # Job completion is durable before attempting result storage.
        return info

    def recover(self, entry):
        if entry.get('project') not in (None, self.client.project):
            raise ProfileError('Recovery requires the recorded project')
        info = self.finish_job(entry)
        entry['project'] = self.client.project
        self.save()
        destination = info.get('configuration', {}).get('query', {}).get('destinationTable')
        if not destination:
            raise ProfileError('Anonymous result expired/unavailable; no query resubmitted')
        table = (destination['projectId'] + ':' + destination['datasetId']
                 + '.' + destination['tableId'])
        metadata = self.client.call(['show', table])
        count = bytes_stat(metadata.get('numRows'), 'result row count')
        if count > MAX_ROWS:
            raise ProfileError('Result exceeds row limit; no partial evidence persisted')
        rows = self.client.call(['head', '--max_rows=' + str(MAX_ROWS), table])
        if not isinstance(rows, list) or len(rows) != count:
            raise ProfileError('Incomplete recovered results')
        self.persist(entry, rows)

    def run_query(self, path, execute=False, recover=False):
        sql = path.read_text()
        sha = digest(sql.encode())
        matches = [e for e in self.entries if e['file'] == path.name and e['sha256'] == sha]
        if matches and execute:
            entry = matches[-1]
            if self.result_valid(entry) and entry.get('job_validated'):
                print('verified historical result:', path.name, flush=True)
                return
            if recover:
                self.recover(entry)
                return
            raise ProfileError('Existing job/result needs --recover-results; no new query submitted')
        if execute and recover:
            raise ProfileError('No matching historical job to recover; no query submitted')
        unresolved = [e for e in self.entries if e['state'] != 'DONE']
        if execute and unresolved:
            raise ProfileError('Resolve outstanding reservations before new queries')
        dry = self.client.call(['query', '--use_legacy_sql=false', '--dry_run'], sql)
        stats = dry.get('statistics', {}).get('query', {})
        if stats.get('statementType') != 'SELECT':
            raise ProfileError('SELECT only')
        estimate = bytes_stat(stats.get('totalBytesProcessed'), 'estimate')
        if estimate > QUERY_LIMIT:
            raise ProfileError('10 GiB query limit: approval required')
        print(path.name, 'estimated bytes:', estimate, flush=True)
        if not execute:
            return
        cap = min(QUERY_LIMIT, max(10 * MIB, ((estimate + MIB - 1) // MIB) * MIB + 10 * MIB))
        if self.used() + cap > TASK_LIMIT:
            raise ProfileError('50 GiB cumulative limit: approval required')
        entry = dict(file=path.name, sha256=sha, estimate=estimate,
                     reservation=cap, billed=cap, project=self.client.project,
                     job='gm_m0_' + uuid.uuid4().hex, state='RESERVED',
                     result_state='NOT_FETCHED',
                     utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        self.entries.append(entry)
        self.save()  # Reserve before submission; any uncertain failure retains it.
        rows = self.client.call([
            'query', '--use_legacy_sql=false', '--use_cache=false',
            '--max_rows=' + str(MAX_ROWS), '--maximum_bytes_billed=' + str(cap),
            '--job_id=' + entry['job'],
        ], sql)
        info = self.finish_job(entry)
        destination = info.get('configuration', {}).get('query', {}).get('destinationTable')
        if not destination:
            raise ProfileError('Missing result metadata; use recovery, never resubmit automatically')
        table = destination['projectId'] + ':' + destination['datasetId'] + '.' + destination['tableId']
        count = bytes_stat(self.client.call(['show', table]).get('numRows'), 'result row count')
        if count > MAX_ROWS or not isinstance(rows, list) or len(rows) != count:
            raise ProfileError('Result incomplete; job accounting retained, no automatic rerun')
        self.persist(entry, rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--recover-results', action='store_true',
                        help='Recover existing job results through metadata/head; never submit queries')
    parser.add_argument('--only', default='*')
    parser.add_argument('--project', help='Existing project; otherwise resolve gcloud configuration')
    args = parser.parse_args(argv)
    paths = sorted(Path('sql/profiling/google_merchandise').glob(args.only + '.sql'))
    if not paths:
        parser.error('Query filter matched no SQL files')
    if args.recover_results and not args.execute:
        parser.error('--recover-results requires --execute')
    project = resolve_project(args.project)
    output = Path('reports/google-merchandise-profile-results')
    output.mkdir(parents=True, exist_ok=True)
    with exclusive_lock(output / 'budget.lock'):
        profiler = Profiler(output, BigQuery(project))
        profiler.load()
        # Preserve the pre-hardening files byte-for-byte, before any convenience replacement.
        archive = output / 'legacy-before-robustness'
        archive.mkdir(exist_ok=True)
        for path in output.glob('*.json'):
            if not (archive / path.name).exists():
                atomic_write(archive / path.name, path.read_bytes())
        print('Resolved existing GCP project:', project, flush=True)
        for path in paths:
            profiler.run_query(path, args.execute, args.recover_results)


if __name__ == '__main__':
    try:
        main()
    except (ProfileError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error))
