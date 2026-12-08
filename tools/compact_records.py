"""Compact evidence validation and deterministic median/rate arithmetic, offline only."""
import csv
import math
import statistics
from pathlib import Path

from check_records import DIGEST, IDENT, KINDS, SHA, hashed_file, path_in, read, require

STATES = {'planned', 'pending', 'running', 'complete', 'pass', 'fail', 'failed',
          'inconclusive', 'unavailable', 'not-performed'}
SAMPLE_FIELDS = ['sample_id', 'cohort', 'case', 'order', 'status', 'reason', 'seconds', 'work', 'unit']


def text(value):
    return isinstance(value, str) and bool(value.strip())


def ident(value):
    return isinstance(value, str) and IDENT.fullmatch(value)


def positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def same_number(actual, expected, label):
    require(type(actual) in (int, float) and math.isfinite(actual)
            and math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-12),
            'numerical mismatch: ' + label)


def calculate(samples):
    """All included samples, grouped by cohort/case; no data-selected subsets."""
    grouped = {}
    for sample in samples:
        if sample['status'] == 'included':
            grouped.setdefault((sample['cohort'], sample['case']), []).append(sample)
    result = []
    for (cohort, case), rows in sorted(grouped.items()):
        require(len({r['unit'] for r in rows}) == 1, 'mixed units within summary group')
        seconds = [r['seconds'] for r in rows]
        rates = [r['work'] / r['seconds'] for r in rows]
        require(all(positive(rate) for rate in rates), 'nonfinite derived rate')
        result.append(dict(cohort=cohort, case=case, sample_ids=[r['sample_id'] for r in rows],
                           unit=rows[0]['unit'] + '/s', median_seconds=statistics.median(seconds),
                           median_rate=statistics.median(rates),
                           cv_rate=statistics.stdev(rates) / statistics.mean(rates) if len(rates) > 1 else None))
    return result


def load_samples(path, cohorts):
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == SAMPLE_FIELDS, 'sample CSV header mismatch')
        rows = list(reader)
    ids, positions = set(), set()
    for row in rows:
        require(set(row) == set(SAMPLE_FIELDS) and all(v is not None for v in row.values()), 'malformed sample row')
        require(ident(row['sample_id']) and row['sample_id'] not in ids, 'invalid/duplicate sample ID')
        ids.add(row['sample_id'])
        require(row['cohort'] in cohorts and ident(row['case']), 'unknown cohort/invalid case')
        require(row['order'].isdigit() and int(row['order']) > 0, 'invalid sample order')
        position = (row['cohort'], int(row['order']))
        require(position not in positions, 'duplicate sample order in cohort')
        positions.add(position)
        require(row['status'] in {'included', 'excluded', 'diagnostic', 'failed', 'not-run'}, 'unknown sample status')
        require(row['status'] == 'included' or text(row['reason']), 'nonincluded sample needs reason')
        require(text(row['unit']), 'sample unit missing')
        for key in ('seconds', 'work'):
            try:
                row[key] = float(row[key]) if row[key] else None
            except ValueError:
                raise ValueError('invalid sample number: ' + key) from None
            require(row[key] is None or positive(row[key]), 'sample values must be finite and positive')
        require((row['seconds'] is None) == (row['work'] is None), 'partial sample measurement')
        if row['status'] in {'included', 'diagnostic'}:
            require(row['seconds'] is not None, 'measured sample missing numbers')
        if row['status'] in {'failed', 'not-run'}:
            require(row['seconds'] is None, 'failed/not-run sample cannot supply a rate')
        if row['status'] == 'included':
            require(cohorts[row['cohort']]['execution'] == 'complete', 'included sample from incomplete cohort')
    covered = {row['cohort'] for row in rows}
    require(all(key in covered for key, cohort in cohorts.items() if cohort['execution'] == 'complete'),
            'complete cohort missing sample rows')
    return rows


def check_compact(root, manifest, record):
    fields = {'schema_version', 'type', 'id', 'kind', 'site', 'workload', 'sources', 'lifecycle',
              'target', 'files', 'report', 'recipe', 'samples', 'summary', 'configuration',
              'cohorts', 'analysis', 'limitations'}
    require(set(record) == fields, 'compact record fields mismatch')
    require(type(record['schema_version']) is int and record['schema_version'] == 1
            and record['type'] == 'compact_campaign' and ident(record['id']), 'compact identity mismatch')
    parts = manifest.relative_to(root).parts
    require(len(parts) == 5 and parts[0] == 'campaigns' and parts[-1] == 'manifest.json'
            and parts[1:3] == (record['site'], record['workload']) and record['kind'] in KINDS,
            'compact placement/taxonomy mismatch')
    require(isinstance(record['lifecycle'], dict) and set(record['lifecycle']) ==
            {'execution', 'correctness', 'results_review', 'archive_verification'}, 'compact lifecycle axes required')
    require(all(isinstance(v, str) and v in STATES for v in record['lifecycle'].values()), 'unknown lifecycle state')
    require(isinstance(record['target'], dict) and set(record['target']) == {'status', 'criteria'}
            and record['target']['status'] in {'met', 'missed', 'inconclusive', 'not-evaluated'}
            and text(record['target']['criteria']), 'target outcome/criteria required')
    require(isinstance(record['limitations'], list) and all(text(x) for x in record['limitations']), 'invalid limitations')
    sources = record['sources']
    require(isinstance(sources, dict) and sources, 'source identities required')
    for key, pin in sources.items():
        require(ident(key) and isinstance(pin, dict) and set(pin) == {'repository', 'commit', 'availability', 'note'},
                'compact source fields mismatch')
        require(text(pin['repository']) and isinstance(pin['commit'], str) and SHA.fullmatch(pin['commit']),
                'source repository and full SHA required')
        require(pin['availability'] in {'public', 'restricted', 'local-only', 'unavailable'} and text(pin['note']),
                'source availability and note required')
    directory = manifest.parent
    require(isinstance(record['files'], list) and record['files'], 'compact inventory required')
    seen = set()
    for receipt in record['files']:
        require(isinstance(receipt, dict) and set(receipt) == {'path', 'bytes', 'sha256'}, 'compact receipt fields')
        target = hashed_file(root, receipt)
        require(target.is_relative_to(directory) and target != manifest, 'compact file outside record or self-indexed manifest')
        relative = target.relative_to(directory)
        require(relative.as_posix() in {'README.md', 'recipe.md'} or relative.parts[0] == 'evidence',
                'compact files must be report, recipe or evidence')
        require(receipt['path'] == target.relative_to(root).as_posix() and receipt['path'] not in seen,
                'noncanonical/duplicate compact file')
        seen.add(receipt['path'])
    for path in directory.rglob('*'):
        require(not path.is_symlink(), 'symlink forbidden in compact record')
    actual = {p.relative_to(root).as_posix() for p in directory.rglob('*') if p.is_file() and p != manifest}
    require(actual == seen, 'unlisted/missing compact files')
    for key in ('report', 'recipe', 'samples', 'summary', 'configuration', 'cohorts'):
        require(isinstance(record[key], str) and record[key] in seen, 'unindexed compact reference: ' + key)
    require(path_in(root, record['report']) == directory/'README.md'
            and path_in(root, record['recipe']) == directory/'recipe.md', 'report/recipe placement')
    require(len({record[k] for k in ('report', 'recipe', 'samples', 'summary', 'configuration', 'cohorts')}) == 6,
            'compact references must be distinct')
    for key in ('samples', 'summary', 'configuration', 'cohorts'):
        require(path_in(root, record[key]).is_relative_to(directory/'evidence'), 'data outside evidence')
    require(isinstance(read(path_in(root, record['configuration'])), dict), 'configuration must be an object')
    cohort_rows = read(path_in(root, record['cohorts']))
    require(isinstance(cohort_rows, list) and cohort_rows, 'cohort list required')
    cohorts = {}
    for cohort in cohort_rows:
        require(isinstance(cohort, dict) and set(cohort) == {'id', 'nodes', 'runtime', 'harness', 'execution', 'note'},
                'cohort fields mismatch')
        require(ident(cohort['id']) and cohort['id'] not in cohorts, 'invalid/duplicate cohort')
        require(type(cohort['nodes']) is int and cohort['nodes'] > 0, 'positive cohort node count required')
        require(cohort['runtime'] in sources and cohort['harness'] in sources, 'unknown cohort source')
        require(isinstance(cohort['execution'], str) and cohort['execution'] in STATES and text(cohort['note']), 'invalid cohort status/note')
        cohorts[cohort['id']] = cohort
    analysis = record['analysis']
    require(isinstance(analysis, dict) and set(analysis) == {'method', 'command', 'note'}
            and analysis['method'] == 'median-rate-v1' and text(analysis['command']) and text(analysis['note']),
            'unsupported/incomplete compact analysis')
    samples = load_samples(path_in(root, record['samples']), cohorts)
    summary = read(path_in(root, record['summary']))
    require(isinstance(summary, dict) and set(summary) == {'groups', 'comparisons'}, 'summary fields mismatch')
    expected = calculate(samples)
    require(isinstance(summary['groups'], list) and len(summary['groups']) == len(expected), 'summary group coverage mismatch')
    bygroup = {}
    for got, wanted in zip(summary['groups'], expected):
        require(isinstance(got, dict) and set(got) == set(wanted), 'summary group fields mismatch')
        for key in ('cohort', 'case', 'sample_ids', 'unit'):
            require(got[key] == wanted[key], 'summary membership/order/unit mismatch: ' + key)
        for key in ('median_seconds', 'median_rate', 'cv_rate'):
            if wanted[key] is None:
                require(got[key] is None, 'single-sample CV must be null')
            else:
                same_number(got[key], wanted[key], key)
        bygroup[(got['cohort'], got['case'])] = got
    require(isinstance(summary['comparisons'], list), 'comparison list required')
    comparison_ids = set()
    for comparison in summary['comparisons']:
        require(isinstance(comparison, dict) and set(comparison) == {'id', 'numerator', 'denominator', 'ratio'}, 'comparison fields mismatch')
        require(ident(comparison['id']) and comparison['id'] not in comparison_ids, 'invalid/duplicate comparison ID')
        comparison_ids.add(comparison['id'])
        values = []
        for key in ('numerator', 'denominator'):
            ref = comparison[key]
            require(isinstance(ref, dict) and set(ref) == {'cohort', 'case'}, 'comparison reference fields')
            pair = (ref['cohort'], ref['case'])
            require(pair in bygroup, 'unknown comparison group')
            values.append(bygroup[pair])
        require(values[0]['unit'] == values[1]['unit'], 'comparison unit mismatch')
        same_number(comparison['ratio'], values[0]['median_rate']/values[1]['median_rate'], comparison['id'])
    return {'samples': len(samples), 'groups': len(expected), 'comparisons': len(comparison_ids)}
