"""Compact publication integrity/arithmetic tests; no native workload execution."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from compact_records import SAMPLE_FIELDS, calculate, check_compact, load_samples


class CompactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.d = self.root/'campaigns/test/raw/2026-12-08-test'
        (self.d/'evidence').mkdir(parents=True)
        self.m = self.d/'manifest.json'
        self.m.write_text('{}')
        for name in ('README.md', 'recipe.md'):
            (self.d/name).write_text('Fixture; no scientific claim.')
        self.cohorts = [dict(id='c1', nodes=1, runtime='runtime', harness='harness', execution='complete', note='Fixture')]
        self.rows = [dict(sample_id='s'+str(i), cohort='c1', case='ecc', order=str(i), status='included',
                          reason='', seconds=str(seconds), work='10000', unit='events') for i,seconds in [(1,10),(2,20)]]
        self.dump('cohorts.json', self.cohorts)
        self.dump('configuration.json', {'timing': 'fixture'})
        self.write_samples()
        groups = calculate(load_samples(self.d/'evidence/samples.csv', {'c1': self.cohorts[0]}))
        self.summary = dict(groups=groups, comparisons=[dict(id='self', numerator=dict(cohort='c1',case='ecc'),
                            denominator=dict(cohort='c1',case='ecc'),ratio=1.0)])
        self.dump('summary.json', self.summary)
        self.record = dict(schema_version=1, type='compact_campaign', id='compact-test', kind='scaling', site='test',workload='raw',
            sources={k:dict(repository='https://github.com/example/'+k, commit=c*40, availability='public', note='Fixture')
                     for k,c in [('runtime','a'),('harness','b')]},
            lifecycle=dict(execution='complete',correctness='not-performed',results_review='pending',archive_verification='pending'),
            target=dict(status='missed',criteria='Fixture target'), files=[], analysis=dict(method='median-rate-v1',command='offline checker',note='Fixture arithmetic'), limitations=['No native evidence'])
        for key,name in [('report','README.md'),('recipe','recipe.md'),('samples','evidence/samples.csv'),('summary','evidence/summary.json'),('configuration','evidence/configuration.json'),('cohorts','evidence/cohorts.json')]:
            self.record[key] = (self.d/name).relative_to(self.root).as_posix()
        self.refresh()

    def dump(self, name, value):
        (self.d/'evidence'/name).write_text(json.dumps(value))

    def write_samples(self):
        with (self.d/'evidence/samples.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=SAMPLE_FIELDS);w.writeheader();w.writerows(self.rows)

    def refresh(self):
        self.record['files']=[dict(path=p.relative_to(self.root).as_posix(),bytes=p.stat().st_size,
                                  sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                              for p in sorted(self.d.rglob('*')) if p.is_file() and p != self.m]

    def check(self):
        return check_compact(self.root,self.m,self.record)

    def reject_samples(self,pattern):
        self.write_samples();self.refresh()
        with self.assertRaisesRegex(ValueError,pattern):self.check()

    def test_valid_external_sources_and_target_miss(self):
        self.assertEqual(self.check(),dict(samples=2,groups=1,comparisons=1))
        self.assertEqual(self.record['target']['status'],'missed')
        self.assertEqual(self.record['lifecycle']['results_review'],'pending')

    def test_local_only_provenance_allowed(self):
        self.record['sources']['harness'].update(repository='/retained/local/repo',availability='local-only',note='Access limited')
        self.check()

    def test_corrupt_report(self):
        (self.d/'README.md').write_text('changed')
        with self.assertRaisesRegex(ValueError,'size mismatch|hash mismatch'):self.check()

    def test_missing_file(self):
        (self.d/'recipe.md').unlink()
        with self.assertRaisesRegex(ValueError,'missing path'):self.check()

    def test_unindexed_file(self):
        (self.d/'evidence/extra.txt').write_text('extra')
        with self.assertRaisesRegex(ValueError,'unlisted/missing'):self.check()

    def test_symlink_even_when_rehashed(self):
        p=self.d/'recipe.md';p.unlink();p.symlink_to(self.d/'README.md');self.refresh()
        with self.assertRaisesRegex(ValueError,'symlink'):self.check()

    def test_traversal(self):
        self.record['files'][0]['path']='../outside'
        with self.assertRaisesRegex(ValueError,'unsafe path'):self.check()

    def test_duplicate_inventory(self):
        self.record['files'].append(self.record['files'][0])
        with self.assertRaisesRegex(ValueError,'duplicate compact file'):self.check()

    def test_unknown_source(self):
        self.cohorts[0]['runtime']='missing';self.dump('cohorts.json',self.cohorts);self.refresh()
        with self.assertRaisesRegex(ValueError,'unknown cohort source'):self.check()

    def test_mutable_revision(self):
        self.record['sources']['runtime']['commit']='main'
        with self.assertRaisesRegex(ValueError,'full SHA'):self.check()

    def test_missing_status_axis(self):
        del self.record['lifecycle']['results_review']
        with self.assertRaisesRegex(ValueError,'lifecycle axes'):self.check()

    def test_unknown_method(self):
        self.record['analysis']['method']='run-arbitrary-code'
        with self.assertRaisesRegex(ValueError,'unsupported'):self.check()

    def test_unknown_cohort(self):
        self.rows[0]['cohort']='absent';self.reject_samples('unknown cohort')

    def test_duplicate_order(self):
        self.rows[1]['order']='1';self.reject_samples('duplicate sample order')

    def test_duplicate_sample(self):
        self.rows[1]['sample_id']='s1';self.reject_samples('duplicate sample ID')

    def test_invalid_measurements(self):
        for v in ['0','-1','nan','inf','no-number','']:
            with self.subTest(v=v):
                self.rows[0]['seconds']=v;self.reject_samples('finite and positive|invalid sample number|partial sample')

    def test_failure_is_not_rate(self):
        self.rows[0].update(status='failed',reason='timeout');self.reject_samples('cannot supply a rate')

    def test_exclusion_needs_reason(self):
        self.rows[0]['status']='excluded';self.reject_samples('needs reason')

    def test_wrong_arithmetic_even_when_rehashed(self):
        self.summary['groups'][0]['median_rate']=999;self.dump('summary.json',self.summary);self.refresh()
        with self.assertRaisesRegex(ValueError,'numerical mismatch'):self.check()

    def test_cannot_omit_slow_included_sample(self):
        self.summary['groups'][0]['sample_ids']=['s1'];self.dump('summary.json',self.summary);self.refresh()
        with self.assertRaisesRegex(ValueError,'membership'):self.check()

    def test_mixed_units(self):
        self.rows[1]['unit']='bytes';self.reject_samples('mixed units')

    def test_unknown_comparison(self):
        self.summary['comparisons'][0]['numerator']['cohort']='missing';self.dump('summary.json',self.summary);self.refresh()
        with self.assertRaisesRegex(ValueError,'unknown comparison'):self.check()

    def test_failed_cohort_cannot_supply_included_samples(self):
        self.cohorts[0]['execution']='failed';self.dump('cohorts.json',self.cohorts);self.refresh()
        with self.assertRaisesRegex(ValueError,'incomplete cohort'):self.check()

    def test_failed_attempt_retained_outside_summary(self):
        self.rows.append(dict(sample_id='s3',cohort='c1',case='ecc',order='3',status='failed',reason='timeout',seconds='',work='',unit='events'))
        self.write_samples();self.refresh();self.assertEqual(self.check()['samples'],3)

    def test_single_sample_cv_unknown(self):
        self.rows=self.rows[:1];self.write_samples()
        self.summary['groups']=calculate(load_samples(self.d/'evidence/samples.csv',{'c1':self.cohorts[0]}))
        self.dump('summary.json',self.summary);self.refresh();self.check()
        self.assertIsNone(self.summary['groups'][0]['cv_rate'])

    def test_catalog_dispatch_with_legacy_replay(self):
        import shutil
        import check_records
        from test_records import ImportTests
        fixture = ImportTests(methodName='test_valid_small_import_and_replay')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.m.write_text(json.dumps(self.record))
        dest = fixture.root / self.d.relative_to(self.root)
        shutil.copytree(self.d, dest)
        fixture.catalog['campaigns'].append(dict(id=self.record['id'], manifest=self.m.relative_to(self.root).as_posix()))
        fixture.write(fixture.root/'catalog.json', fixture.catalog)
        result = check_records.check(fixture.root)
        self.assertEqual(result['campaigns'], 2)
        self.assertEqual(result['legacy_replay']['status'], 'pass')

    def test_complete_cohort_needs_sample_rows(self):
        self.rows=[];self.summary=dict(groups=[],comparisons=[])
        self.dump('summary.json',self.summary)
        self.reject_samples('complete cohort missing sample rows')

    def test_unrun_cohort_can_have_empty_table(self):
        self.cohorts[0]['execution']='not-performed';self.dump('cohorts.json',self.cohorts)
        self.rows=[];self.write_samples();self.dump('summary.json',dict(groups=[],comparisons=[]))
        self.refresh();self.assertEqual(self.check()['samples'],0)

    def test_other_arithmetic_rejections(self):
        original=copy.deepcopy(self.summary)
        for key in ('median_seconds','cv_rate','ratio'):
            with self.subTest(key=key):
                bad=copy.deepcopy(original)
                if key=='ratio':bad['comparisons'][0][key]=2.0
                else:bad['groups'][0][key]=999.0
                self.dump('summary.json',bad);self.refresh()
                with self.assertRaisesRegex(ValueError,'numerical mismatch'):self.check()

    def test_single_sample_cannot_claim_zero_cv(self):
        self.rows=self.rows[:1];self.write_samples()
        self.summary['groups']=calculate(load_samples(self.d/'evidence/samples.csv',{'c1':self.cohorts[0]}))
        self.summary['groups'][0]['cv_rate']=0
        self.dump('summary.json',self.summary);self.refresh()
        with self.assertRaisesRegex(ValueError,'single-sample CV must be null'):self.check()

    def test_reordered_or_extra_groups(self):
        self.rows[0]['case']='ec';self.write_samples()
        groups=calculate(load_samples(self.d/'evidence/samples.csv',{'c1':self.cohorts[0]}))
        for bad,pattern in [(list(reversed(groups)),'membership'),(groups+groups[:1],'coverage')]:
            with self.subTest(pattern=pattern):
                self.summary['groups']=bad;self.dump('summary.json',self.summary);self.refresh()
                with self.assertRaisesRegex(ValueError,pattern):self.check()

    def test_comparison_unit_mismatch(self):
        self.rows[0].update(case='bytes',unit='bytes');self.write_samples()
        self.summary['groups']=calculate(load_samples(self.d/'evidence/samples.csv',{'c1':self.cohorts[0]}))
        self.summary['comparisons'][0]['numerator']['case']='bytes'
        self.dump('summary.json',self.summary);self.refresh()
        with self.assertRaisesRegex(ValueError,'comparison unit mismatch'):self.check()

    def test_indexed_file_outside_allowed_layout(self):
        (self.d/'unapproved.txt').write_text('not evidence');self.refresh()
        with self.assertRaisesRegex(ValueError,'compact files must be report, recipe or evidence'):self.check()

    def test_duplicate_references(self):
        self.record['samples']=self.record['report']
        with self.assertRaisesRegex(ValueError,'compact references must be distinct'):self.check()

    def test_indexed_evidence_outside_campaign(self):
        outside=self.root/'outside.json';outside.write_text('{}')
        self.record['files'].append(dict(path='outside.json',bytes=2,sha256=hashlib.sha256(b'{}').hexdigest()))
        self.record['configuration']='outside.json'
        with self.assertRaisesRegex(ValueError,'compact file outside record'):self.check()
