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
        self.profile = {'runtimes': {side: {'commit': char * 40} for side, char in [('baseline', 'a'), ('candidate', 'b')]}}
        plan = {'controller_sha256': hashlib.sha256(self.controller.read_bytes()).hexdigest(),
                'profile_sha256': hashlib.sha256(json.dumps(self.profile, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}
        for name, value in [('profile.json', self.profile), ('plan.json', plan),
                            ('baseline.json', {'commit': 'a' * 40}), ('candidate.json', {'commit': 'b' * 40})]:
            (self.evidence / name).write_text(json.dumps(value))
        def pin(char):
            return {'repository': 'https://github.com/slac-lcls/lcls2', 'commit': char * 40}
        self.record = {'schema_version': 1, 'type': 'campaign', 'id': 'test', 'kind': 'regression',
                       'site': 'test', 'workload': 'raw',
                       'sources': {'framework_baseline': pin('a'), 'framework_candidate': pin('b'), 'harness': pin('c')},
                       'lifecycle': dict.fromkeys(['execution','correctness','results_review','archive_verification'], 'not-performed'),
                       'bundle': {'root': self.rel(self.controller.parent), 'controller': self.rel(self.controller), 'files': [self.receipt(self.controller)]},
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

    def test_changed_bundle_bytes(self):
        self.controller.write_text('# different source\n')
        with self.assertRaisesRegex(ValueError, 'size mismatch|hash mismatch'):
            self.check()

    def test_rehash_cannot_hide_changed_prepared_controller(self):
        self.controller.write_text('# changed but rehashed\n')
        self.record['bundle']['files'] = [self.receipt(self.controller)]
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
        (self.evidence / 'baseline.json').write_text(json.dumps({'commit': 'd' * 40}))
        self.refresh_artifacts()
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


if __name__ == '__main__':
    unittest.main()
