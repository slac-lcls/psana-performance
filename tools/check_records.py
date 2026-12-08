#!/usr/bin/env python3
"""Offline archive integrity checks; never native performance acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

SHA = re.compile(r'[0-9a-f]{40}')
DIGEST = re.compile(r'[0-9a-f]{64}')
IDENT = re.compile(r'[a-z0-9][a-z0-9-]*')
KINDS = {'scaling', 'regression', 'application', 'diagnostic'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def path_in(root, relative):
    require(isinstance(relative, str) and relative, 'empty/non-string path')
    path = Path(relative)
    require(not path.is_absolute() and '..' not in path.parts, 'unsafe path: ' + relative)
    target = root / path
    require(target.resolve().is_relative_to(root.resolve()), 'path escapes repository: ' + relative)
    for part in (target, *target.parents):
        if part == root:
            break
        require(not part.is_symlink(), 'symlink forbidden: ' + relative)
    require(target.exists(), 'missing path: ' + relative)
    return target


def hashed_file(root, item):
    require(set(item) >= {'path', 'bytes', 'sha256'}, 'incomplete file receipt')
    target = path_in(root, item['path'])
    require(target.is_file(), 'not a file: ' + item['path'])
    data = target.read_bytes()
    require(type(item['bytes']) is int and item['bytes'] >= 0 and len(data) == item['bytes'], 'file size mismatch: ' + item['path'])
    require(isinstance(item['sha256'], str) and DIGEST.fullmatch(item['sha256']), 'invalid SHA256')
    require(hashlib.sha256(data).hexdigest() == item['sha256'], 'file hash mismatch: ' + item['path'])
    return target


def source_pin(pin):
    require(set(pin) == {'repository', 'commit'}, 'source pin requires repository and commit')
    require(isinstance(pin['repository'], str) and pin['repository'].startswith('https://github.com/'), 'source repository must be an explicit GitHub URL')
    require(isinstance(pin['commit'], str) and SHA.fullmatch(pin['commit']), 'source commit must be a full SHA')


def check_import(root):
    source = read(root / 'migration/source.json')
    require(type(source['schema_version']) is int and source['schema_version'] == 1, 'unknown import schema')
    source_pin({k: source[k] for k in ('repository', 'commit')})
    require(source['archive_root'] == 'archives/legacy/' + source['commit'], 'archive root/SHA mismatch')
    archive = path_in(root, source['archive_root'])
    seen = set()
    for item in source['files']:
        require(item['path'] not in seen, 'duplicate imported file')
        seen.add(item['path'])
        target = hashed_file(archive, item)
        data = target.read_bytes()
        blob = hashlib.sha1(('blob ' + str(len(data)) + '\0').encode() + data).hexdigest()
        require(blob == item['git_blob'], 'source Git blob mismatch: ' + item['path'])
        require(item['mode'] in ('100644', '100755'), 'unsupported source file mode')
        require(bool(target.stat().st_mode & 0o111) == (item['mode'] == '100755'), 'executable bit changed: ' + item['path'])
    actual = {p.relative_to(archive).as_posix() for p in archive.rglob('*') if p.is_file() or p.is_symlink()}
    require(actual == seen, 'import inventory differs from archive files')
    legacy_catalog = read(archive / 'psana/psana/gpu/docs/performance/catalog.json')
    require(type(legacy_catalog['schema_version']) is int and legacy_catalog['schema_version'] == 2, 'unknown legacy catalog schema')
    expected = {row['id']: row for row in legacy_catalog['campaigns']}
    require(len(expected) == len(legacy_catalog['campaigns']), 'duplicate legacy ID')
    return source, archive, expected


def check_legacy(root, manifest, record, source, archive, expected):
    fields = {'schema_version', 'type', 'id', 'archive_root', 'legacy_record'}
    require(set(record) in (fields, fields | {'supplement'}),
            'legacy wrapper has duplicate scientific or unsupported metadata')
    entries = {'manifest.json'}
    if 'supplement' in record:
        receipt = record['supplement']
        require(isinstance(receipt, dict) and set(receipt) == {'path', 'bytes', 'sha256'},
                'supplement requires only path, bytes and sha256')
        target = hashed_file(root, receipt)
        require(target == manifest.parent / 'README.md', 'supplement must be the wrapper README.md')
        entries.add('README.md')
    require({p.name for p in manifest.parent.iterdir()} == entries,
            'unexpected legacy wrapper directory entries')
    ident = record['id']
    require(ident in expected, 'legacy ID not in imported catalog')
    require(record['archive_root'] == source['archive_root'], 'legacy archive mismatch')
    original = path_in(root, record['legacy_record'])
    require(original == archive / expected[ident]['manifest'], 'legacy manifest mapping mismatch')
    old = read(original)
    require(old['id'] == ident and old['kind'] in KINDS, 'legacy ID/kind mismatch')
    suffix = Path(expected[ident]['manifest']).relative_to('psana/psana/gpu/docs/performance')
    require(manifest.relative_to(root) == suffix, 'legacy wrapper placement mismatch')
    require(suffix.parts[1:3] == (old['site'], old['workload']), 'legacy taxonomy mismatch')
    report = path_in(root, original.with_name('README.md').relative_to(root).as_posix())
    require(report.is_file(), 'campaign report missing')


def check_campaign(root, manifest, record):
    require(set(record) == {'schema_version', 'type', 'id', 'kind', 'site', 'workload', 'sources',
                            'lifecycle', 'bundle', 'artifacts', 'profile', 'plan', 'runtime_receipts'}, 'new record fields mismatch')
    parts = manifest.relative_to(root).parts
    require(len(parts) == 5 and parts[0] == 'campaigns' and parts[-1] == 'manifest.json', 'new record placement')
    require(parts[1:3] == (record['site'], record['workload']) and record['kind'] == 'regression', 'new paired regression record taxonomy')
    require(set(record['sources']) == {'framework_baseline', 'framework_candidate', 'harness'}, 'three independent source pins required')
    for pin in record['sources'].values():
        source_pin(pin)
    require(record['sources']['harness']['repository'] == 'https://github.com/slac-lcls/lcls2', 'maintained harness belongs in lcls2')
    require(set(record['lifecycle']) == {'execution', 'correctness', 'results_review', 'archive_verification'}, 'lifecycle axes required')
    states = {'planned', 'pending', 'running', 'complete', 'pass', 'fail', 'failed', 'inconclusive', 'unavailable', 'not-performed'}
    require(all(isinstance(v, str) and v in states for v in record['lifecycle'].values()), 'unknown lifecycle state')
    directory = manifest.parent
    report = path_in(root, (directory / 'README.md').relative_to(root).as_posix())
    require(report.is_file(), 'campaign report missing')
    require({p.name for p in directory.iterdir()} == {'README.md', 'manifest.json', 'bundle', 'evidence'}, 'unexpected campaign directory entries')
    bundle = record['bundle']
    require(set(bundle) == {'root', 'controller', 'files'}, 'bundle fields mismatch')
    bundle_root = path_in(root, bundle['root'])
    require(bundle_root == directory / 'bundle' and bundle_root.is_dir(), 'bundle must be inside campaign')
    require(bool(bundle['files']), 'empty execution bundle')
    seen = set()
    for item in bundle['files']:
        target = hashed_file(root, item)
        require(target.is_relative_to(bundle_root), 'bundle member outside bundle')
        require(item['path'] not in seen, 'duplicate bundle member')
        seen.add(item['path'])
    actual = {p.relative_to(root).as_posix() for p in bundle_root.rglob('*') if p.is_file() or p.is_symlink()}
    require(actual == seen, 'unlisted/missing bundle files')
    require(bundle['controller'] in seen, 'controller not frozen in bundle')
    artifacts = set()
    receipts = {item['path']: item for item in bundle['files']}
    for item in record['artifacts']:
        target = hashed_file(root, item)
        require(target.is_relative_to(directory / 'evidence'), 'artifact outside campaign evidence')
        require(item['path'] not in artifacts, 'duplicate artifact')
        artifacts.add(item['path'])
        receipts[item['path']] = item
    actual_evidence = {p.relative_to(root).as_posix() for p in (directory / 'evidence').rglob('*') if p.is_file() or p.is_symlink()}
    require(actual_evidence == artifacts, 'unlisted/missing evidence files')
    require(set(record['runtime_receipts']) == {'baseline', 'candidate'}, 'both runtime receipts required')
    for value in (record['profile'], record['plan'], *record['runtime_receipts'].values()):
        require(value in artifacts, 'profile/plan/runtime receipt not hashed')
    # These are archived receipts with original execution paths, not relocated commands.
    profile = read(path_in(root, record['profile']))
    plan = read(path_in(root, record['plan']))
    require(plan['controller_sha256'] == hashlib.sha256(path_in(root, bundle['controller']).read_bytes()).hexdigest(), 'controller differs from prepared plan')
    canonical = json.dumps(profile, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    require(plan['profile_sha256'] == hashlib.sha256(canonical).hexdigest(), 'profile differs from prepared plan')
    prepared = profile.get('artifacts')
    require(isinstance(prepared, dict) and {'adapter', 'baseline_runtime', 'candidate_runtime'} <= set(prepared), 'prepared artifact identities missing')
    published_hashes = {item['sha256'] for item in receipts.values()}
    bundle_hashes = {item['sha256'] for item in bundle['files']}
    code_artifacts = {'adapter', 'native_worker', 'native_contract', 'sdf_rank', 'native_site'}
    for key, item in prepared.items():
        require(isinstance(item, dict) and isinstance(item.get('sha256'), str) and DIGEST.fullmatch(item['sha256']), 'invalid prepared artifact hash: ' + key)
        require(item['sha256'] in published_hashes, 'prepared artifact not preserved: ' + key)
        if key in code_artifacts:
            require(item['sha256'] in bundle_hashes, 'prepared code artifact missing from bundle: ' + key)
    for side in ('baseline', 'candidate'):
        require(receipts[record['runtime_receipts'][side]]['sha256'] == prepared[side + '_runtime']['sha256'], 'runtime receipt differs from prepared profile: ' + side)
        receipt = read(path_in(root, record['runtime_receipts'][side]))
        require(receipt['commit'] == record['sources']['framework_' + side]['commit'], 'runtime/source revision mismatch')
        require(profile['runtimes'][side]['commit'] == receipt['commit'], 'profile/runtime revision mismatch')


def check(root, replay=True):
    root = root.resolve()
    source, archive, expected = check_import(root)
    catalog = read(root / 'catalog.json')
    require(set(catalog) == {'schema_version', 'campaigns'} and type(catalog['schema_version']) is int and catalog['schema_version'] == 1, 'unknown catalog format')
    ids, manifests, legacy_ids = set(), set(), set()
    for row in catalog['campaigns']:
        require(set(row) == {'id', 'manifest'}, 'catalog entries hold ID and pointer only')
        require(isinstance(row['id'], str) and IDENT.fullmatch(row['id']), 'unsafe campaign ID')
        require(row['id'] not in ids, 'duplicate campaign ID')
        ids.add(row['id'])
        manifest = path_in(root, row['manifest'])
        require(manifest not in manifests, 'duplicate manifest path')
        manifests.add(manifest)
        record = read(manifest)
        require(type(record.get('schema_version')) is int and record['schema_version'] == 1 and record.get('id') == row['id'], 'manifest schema/ID mismatch')
        if record.get('type') == 'legacy':
            check_legacy(root, manifest, record, source, archive, expected)
            legacy_ids.add(record['id'])
        elif record.get('type') == 'campaign':
            check_campaign(root, manifest, record)
        elif record.get('type') == 'compact_campaign':
            from compact_records import check_compact
            check_compact(root, manifest, record)
        else:
            raise ValueError('unknown record type')
    require(legacy_ids == set(expected), 'legacy catalog coverage changed')
    require(manifests == set((root / 'campaigns').glob('*/*/*/manifest.json')), 'unindexed campaign manifest')
    result = {'status': 'pass', 'campaigns': len(ids), 'imported_files': len(source['files']),
              'scope': 'Archive integrity and declared provenance only; no native qualification or scientific acceptance'}
    if replay:
        checker = archive / 'psana/psana/gpu/scripts/performance/analysis/check_catalog.py'
        completed = subprocess.run([sys.executable, '-B', str(checker), '--repository', str(archive)],
                                   cwd=archive, check=True, text=True, capture_output=True)
        legacy = json.loads(completed.stdout)
        require(legacy == read(root / 'migration/source-validation.json'), 'frozen checker output differs from source')
        result['legacy_replay'] = legacy
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(json.dumps(check(args.repository), indent=2))


if __name__ == '__main__':
    main()
