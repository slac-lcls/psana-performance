"""Corruption/rejection checks for archive validation; no native workloads."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import check_records as checks


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / 'campaigns/test/raw/2026-11-30-test'
        self.folder.mkdir(parents=True)
        self.manifest = self.folder / 'manifest.json'
        self.manifest.write_text('{}')
        (self.folder / 'README.md').write_text('Test fixture only')
        self.controller = self.folder / 'bundle/campaign.py'
        self.controller.parent.mkdir()
        self.controller.write_text('# immutable test controller\n')
        self.evidence = self.folder / 'evidence'
        self.evidence.mkdir()
        self.adapter = self.controller.parent / 'adapter.py'
        self.adapter.write_text('# immutable test adapter\n')
        for side, char in [('baseline', 'a'), ('candidate', 'b')]:
            (self.evidence / (side + '.json')).write_text(json.dumps({'commit': char * 40}))
        self.profile = {'runtimes': {side: {'commit': char * 40} for side, char in [('baseline', 'a'), ('candidate', 'b')]},
                        'artifacts': {'adapter': self.receipt(self.adapter),
                                      'baseline_runtime': self.receipt(self.evidence / 'baseline.json'),
                                      'candidate_runtime': self.receipt(self.evidence / 'candidate.json')}}
        plan = {'controller_sha256': hashlib.sha256(self.controller.read_bytes()).hexdigest(),
                'profile_sha256': hashlib.sha256(json.dumps(self.profile, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}
        for name, value in [('profile.json', self.profile), ('plan.json', plan)]:
            (self.evidence / name).write_text(json.dumps(value))
        def pin(char):
            return {'repository': 'https://github.com/slac-lcls/lcls2', 'commit': char * 40}
        self.record = {'schema_version': 1, 'type': 'campaign', 'id': 'test', 'kind': 'regression',
                       'site': 'test', 'workload': 'raw',
                       'sources': {'framework_baseline': pin('a'), 'framework_candidate': pin('b'), 'harness': pin('c')},
                       'lifecycle': dict.fromkeys(['execution','correctness','results_review','archive_verification'], 'not-performed'),
                       'bundle': {'root': self.rel(self.controller.parent), 'controller': self.rel(self.controller), 'files': [self.receipt(self.controller), self.receipt(self.adapter)]},
                       'artifacts': [self.receipt(p) for p in sorted(self.evidence.iterdir())],
                       'profile': self.rel(self.evidence / 'profile.json'), 'plan': self.rel(self.evidence / 'plan.json'),
                       'runtime_receipts': {side: self.rel(self.evidence / (side + '.json')) for side in ('baseline','candidate')}}

    def rel(self, path):
        return path.relative_to(self.root).as_posix()

    def receipt(self, path):
        data = path.read_bytes()
        return {'path': self.rel(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

    def check(self):
        checks.check_campaign(self.root, self.manifest, self.record)

    def refresh_artifacts(self):
        self.record['artifacts'] = [self.receipt(p) for p in sorted(self.evidence.iterdir())]

    def test_valid_frozen_comparison(self):
        self.check()

    def test_symlink_report(self):
        report = self.folder / 'README.md'
        report.unlink()
        report.symlink_to(self.manifest)
        with self.assertRaisesRegex(ValueError, 'symlink forbidden'):
            self.check()

    def test_missing_report(self):
        (self.folder / 'README.md').unlink()
        with self.assertRaisesRegex(ValueError, 'missing path'):
            self.check()

    def test_changed_bundle_bytes(self):
        self.controller.write_text('# different source\n')
        with self.assertRaisesRegex(ValueError, 'size mismatch|hash mismatch'):
            self.check()

    def test_rehash_cannot_hide_changed_prepared_controller(self):
        self.controller.write_text('# changed but rehashed\n')
        self.record['bundle']['files'] = [self.receipt(self.controller), self.receipt(self.adapter)]
        with self.assertRaisesRegex(ValueError, 'controller differs'):
            self.check()

    def test_unlisted_bundle_helper(self):
        (self.controller.parent / 'helper.py').write_text('# omitted\n')
        with self.assertRaisesRegex(ValueError, 'unlisted/missing'):
            self.check()

    def test_missing_bundle_member(self):
        self.controller.unlink()
        with self.assertRaisesRegex(ValueError, 'missing path'):
            self.check()

    def test_runtime_revision_mismatch(self):
        self.record['sources']['framework_baseline']['commit'] = 'd' * 40
        with self.assertRaisesRegex(ValueError, 'runtime/source'):
            self.check()

    def test_changed_profile_even_when_rehashed(self):
        self.profile['settings'] = {'batch_size': 999}
        (self.evidence / 'profile.json').write_text(json.dumps(self.profile))
        self.refresh_artifacts()
        with self.assertRaisesRegex(ValueError, 'profile differs'):
            self.check()

    def test_mutable_source_ref(self):
        self.record['sources']['harness']['commit'] = 'main'
        with self.assertRaisesRegex(ValueError, 'full SHA'):
            self.check()

    def test_harness_stays_in_lcls2(self):
        self.record['sources']['harness']['repository'] = 'https://github.com/example/psana-performance'
        with self.assertRaisesRegex(ValueError, 'harness belongs in lcls2'):
            self.check()

    def test_swapped_adapter_even_when_rehashed(self):
        self.adapter.write_text('# another adapter\n')
        self.record['bundle']['files'] = [self.receipt(self.controller), self.receipt(self.adapter)]
        with self.assertRaisesRegex(ValueError, 'prepared artifact not preserved: adapter'):
            self.check()

    def test_swapped_adapter_original_in_evidence(self):
        (self.evidence / 'old-adapter.py').write_bytes(self.adapter.read_bytes())
        self.adapter.write_text('# another adapter\n')
        self.record['bundle']['files'] = [self.receipt(self.controller), self.receipt(self.adapter)]
        self.refresh_artifacts()
        with self.assertRaisesRegex(ValueError, 'prepared code artifact missing from bundle: adapter'):
            self.check()

    def test_substitute_runtime_same_commit_different_bytes(self):
        runtime = self.evidence / 'baseline.json'
        # Keep the original hash available elsewhere to test the side-specific check.
        (self.evidence / 'old-runtime.json').write_bytes(runtime.read_bytes())
        runtime.write_text(json.dumps({'commit': 'a' * 40, 'install': '/different/install'}))
        self.refresh_artifacts()
        with self.assertRaisesRegex(ValueError, 'runtime receipt differs from prepared'):
            self.check()

    def test_unindexed_evidence(self):
        (self.evidence / 'unindexed.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'unlisted/missing evidence'):
            self.check()

    def test_unexpected_campaign_file(self):
        (self.folder / 'unindexed.csv').write_text('extra')
        with self.assertRaisesRegex(ValueError, 'unexpected campaign directory'):
            self.check()

    def test_traversal_and_symlink(self):
        with self.assertRaisesRegex(ValueError, 'unsafe path'):
            checks.path_in(self.root, '../outside')
        (self.root / 'alias').symlink_to(self.controller)
        with self.assertRaisesRegex(ValueError, 'symlink forbidden'):
            checks.path_in(self.root, 'alias')

    def test_legacy_wrapper_cannot_duplicate_status(self):
        record = {'schema_version': 1, 'type': 'legacy', 'id': 'test', 'archive_root': 'archives/legacy/' + 'a' * 40,
                  'legacy_record': 'example', 'status': 'pass'}
        with self.assertRaisesRegex(ValueError, 'duplicate scientific'):
            checks.check_legacy(self.root, self.manifest, record, {}, self.root, {})


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sha = 'e' * 40
        self.archive = self.root / 'archives/legacy' / self.sha
        self.base = 'psana/psana/gpu/docs/performance/'
        self.relative = 'campaigns/test/raw/2026-11-30-legacy/manifest.json'
        self.original = self.archive / self.base / self.relative
        self.write(self.original, {'schema_version': 2, 'id': 'legacy', 'kind': 'regression', 'site': 'test', 'workload': 'raw'})
        self.report = self.original.with_name('README.md')
        self.report.write_text('Archived report fixture')
        self.old_catalog = self.archive / self.base / 'catalog.json'
        self.write(self.old_catalog, {'schema_version': 2, 'campaigns': [{'id': 'legacy', 'manifest': self.base + self.relative}]})
        checker = self.archive / 'psana/psana/gpu/scripts/performance/analysis/check_catalog.py'
        checker.parent.mkdir(parents=True)
        checker.write_text('print(\'{"status": "pass", "cases": 1}\')\n')
        self.write(self.root / 'migration/source-validation.json', {'status': 'pass', 'cases': 1})
        self.source = {'schema_version': 1, 'repository': 'https://github.com/slac-lcls/lcls2', 'commit': self.sha,
                       'archive_root': 'archives/legacy/' + self.sha, 'files': []}
        self.refresh_inventory()
        self.wrapper_path = self.root / self.relative
        self.wrapper = {'schema_version': 1, 'type': 'legacy', 'id': 'legacy', 'archive_root': self.source['archive_root'],
                        'legacy_record': self.source['archive_root'] + '/' + self.base + self.relative}
        self.write(self.wrapper_path, self.wrapper)
        self.catalog = {'schema_version': 1, 'campaigns': [{'id': 'legacy', 'manifest': self.relative}]}
        self.write(self.root / 'catalog.json', self.catalog)

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def refresh_inventory(self):
        self.source['files'] = []
        for p in sorted(self.archive.rglob('*')):
            if p.is_file():
                data = p.read_bytes()
                self.source['files'].append({'path': p.relative_to(self.archive).as_posix(), 'bytes': len(data),
                                             'sha256': hashlib.sha256(data).hexdigest(),
                                             'git_blob': hashlib.sha1(('blob ' + str(len(data)) + '\0').encode() + data).hexdigest(),
                                             'mode': '100755' if p.stat().st_mode & 0o111 else '100644'})
        self.write(self.root / 'migration/source.json', self.source)

    def check(self):
        return checks.check(self.root)

    def test_valid_small_import_and_replay(self):
        self.assertEqual(self.check()['legacy_replay'], {'status': 'pass', 'cases': 1})

    def test_symlink_report(self):
        self.report.unlink()
        self.report.symlink_to(self.original)
        with self.assertRaisesRegex(ValueError, 'symlink forbidden'):
            self.check()

    def test_missing_archived_report(self):
        self.report.unlink()
        self.refresh_inventory()
        with self.assertRaisesRegex(ValueError, 'missing path'):
            self.check()

    def test_extra_legacy_wrapper_file(self):
        (self.wrapper_path.parent / 'extra.txt').write_text('unindexed')
        with self.assertRaisesRegex(ValueError, 'unexpected legacy wrapper directory'):
            self.check()

    def add_supplement(self):
        note = self.wrapper_path.with_name('README.md')
        note.write_text('Reproduction and current policy; historical results are unchanged.\n')
        data = note.read_bytes()
        self.wrapper['supplement'] = {'path': note.relative_to(self.root).as_posix(),
                                      'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        self.write(self.wrapper_path, self.wrapper)
        return note

    def test_hashed_supplement_preserves_import_and_replay(self):
        original = self.original.read_bytes()
        self.add_supplement()
        self.assertEqual(self.check()['legacy_replay'], {'status': 'pass', 'cases': 1})
        self.assertEqual(self.original.read_bytes(), original)

    def test_supplement_corruption_rejected(self):
        note = self.add_supplement()
        note.write_bytes(b'X' + note.read_bytes()[1:])
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            self.check()

    def test_missing_supplement_rejected(self):
        self.add_supplement().unlink()
        with self.assertRaisesRegex(ValueError, 'missing path'):
            self.check()

    def test_unindexed_readme_rejected(self):
        self.wrapper_path.with_name('README.md').write_text('unindexed')
        with self.assertRaisesRegex(ValueError, 'unexpected legacy wrapper directory'):
            self.check()

    def test_supplement_must_be_local_readme(self):
        note = self.add_supplement()
        other = self.root/'elsewhere.md'
        note.rename(other)
        self.wrapper['supplement']['path'] = 'elsewhere.md'
        self.write(self.wrapper_path, self.wrapper)
        with self.assertRaisesRegex(ValueError, 'wrapper README'):
            self.check()

    def test_supplement_symlink_rejected(self):
        note = self.add_supplement()
        other = self.root/'elsewhere.md'
        note.rename(other)
        note.symlink_to(other)
        with self.assertRaisesRegex(ValueError, 'symlink forbidden'):
            self.check()

    def test_supplement_cannot_add_status_metadata(self):
        self.add_supplement()
        self.wrapper['supplement']['lifecycle'] = {'results_review': 'pass'}
        self.write(self.wrapper_path, self.wrapper)
        with self.assertRaisesRegex(ValueError, 'supplement requires only'):
            self.check()

    def test_supplement_cannot_mask_changed_legacy_blob(self):
        self.add_supplement()
        self.original.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'size mismatch|hash mismatch'):
            self.check()

    def test_unknown_catalog_schema(self):
        self.catalog['schema_version'] = 42
        self.write(self.root / 'catalog.json', self.catalog)
        with self.assertRaisesRegex(ValueError, 'unknown catalog'):
            self.check()

    def test_unknown_import_schema(self):
        self.source['schema_version'] = 42
        self.write(self.root / 'migration/source.json', self.source)
        with self.assertRaisesRegex(ValueError, 'unknown import'):
            self.check()

    def test_unknown_legacy_catalog_schema(self):
        old = checks.read(self.old_catalog)
        old['schema_version'] = 42
        self.write(self.old_catalog, old)
        self.refresh_inventory()
        with self.assertRaisesRegex(ValueError, 'unknown legacy catalog'):
            self.check()

    def test_unknown_record_schema_and_type(self):
        for field, value in [('schema_version', 42), ('type', 'unexpected')]:
            record = dict(self.wrapper, **{field: value})
            self.write(self.wrapper_path, record)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'schema|unknown record type'):
                self.check()

    def test_unindexed_manifest(self):
        p = self.root / 'campaigns/test/raw/2026-12-01-extra/manifest.json'
        self.write(p, {})
        with self.assertRaisesRegex(ValueError, 'unindexed campaign'):
            self.check()

    def test_extra_imported_file(self):
        (self.archive / 'extra').write_text('extra')
        with self.assertRaisesRegex(ValueError, 'inventory differs'):
            self.check()

    def test_missing_imported_file(self):
        self.original.unlink()
        with self.assertRaisesRegex(ValueError, 'missing path'):
            self.check()

    def test_symlink_in_archive(self):
        (self.archive / 'alias').symlink_to(self.original)
        with self.assertRaisesRegex(ValueError, 'inventory differs'):
            self.check()

    def test_changed_imported_blob_receipt(self):
        self.source['files'][0]['git_blob'] = '0' * 40
        self.write(self.root / 'migration/source.json', self.source)
        with self.assertRaisesRegex(ValueError, 'Git blob mismatch'):
            self.check()

    def test_changed_imported_mode(self):
        self.original.chmod(0o755)
        with self.assertRaisesRegex(ValueError, 'executable bit changed'):
            self.check()

    def test_wrong_legacy_mapping(self):
        self.wrapper['legacy_record'] = self.source['archive_root'] + '/' + self.base + 'catalog.json'
        self.write(self.wrapper_path, self.wrapper)
        with self.assertRaisesRegex(ValueError, 'mapping mismatch'):
            self.check()

    def test_wrong_wrapper_placement(self):
        new = self.root / 'campaigns/test/raw/2026-12-01-wrong'
        self.wrapper_path.parent.rename(new)
        self.catalog['campaigns'][0]['manifest'] = (new / 'manifest.json').relative_to(self.root).as_posix()
        self.write(self.root / 'catalog.json', self.catalog)
        with self.assertRaisesRegex(ValueError, 'placement mismatch'):
            self.check()

    def test_replay_output_changed(self):
        self.write(self.root / 'migration/source-validation.json', {'status': 'pass', 'cases': 99})
        with self.assertRaisesRegex(ValueError, 'checker output differs'):
            self.check()

    def test_duplicate_catalog_id(self):
        self.catalog['campaigns'].append(dict(self.catalog['campaigns'][0]))
        self.write(self.root / 'catalog.json', self.catalog)
        with self.assertRaisesRegex(ValueError, 'duplicate campaign ID'):
            self.check()

    def test_missing_legacy_coverage(self):
        self.catalog['campaigns'] = []
        self.write(self.root / 'catalog.json', self.catalog)
        with self.assertRaisesRegex(ValueError, 'coverage changed'):
            self.check()


if __name__ == '__main__':
    unittest.main()
