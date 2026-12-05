# psana-performance

Performance records and frozen execution bundles for LCLS2 psana.

**Maintained campaign templates, runners, adapters and their tests live in
[lcls2](https://github.com/slac-lcls/lcls2).** This repository holds the exact
bundles that produced reported results, compact evidence, and offline archive
checks. Archived scripts are historical evidence, not a maintained installation.

To start a new campaign, use the reviewed [common lcls2 guide](https://github.com/slac-lcls/lcls2/blob/9363faed0e85c636b2507d2e00c090da29f20e5f/psana/psana/gpu/docs/performance/templates/pr-regression.md)
and record the toolkit revision separately from measured runtimes. The current
policy favors compact results and reproduction notes. Existing bundle records
remain supported; compact formats for entirely new campaigns remain under
[lcls2#390](https://github.com/slac-lcls/lcls2/issues/390). See the
[record format](docs/record-format.md) for the supported legacy-supplement extension.

## Check the archive

Requires Python 3.11+ and its standard library; no psana, GPU or scheduler:

```bash
python3 -B tools/check_records.py
python3 -B -m unittest discover -s tests -v
```

These checks establish archived integrity and arithmetic where recorded. They do
not establish raw-data availability, native correctness or performance acceptance.
Execution, correctness, results review and archive verification remain separate.

## Historical campaigns

Imported without changing historical bytes from lcls2 commit
`328d46f57dbed910e44fd3d06ce85c65469ac282`. The original scientific statements and limitations remain in
the linked reports. The import is a snapshot, not a live mirror of the old branch.
Campaign links open the archived reports directly; import mappings remain in
`campaigns/` and are indexed by [catalog.json](catalog.json).

| Campaign | Kind |
| --- | --- |
| [sdf-sim10-staging-20261114](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/sdf/sim10-staging/2026-11-14-parameter-screen/README.md) | scaling |
| [perlmutter-cpp-stripes-20261111](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/cpp-read/2026-11-11-stripe-screen/README.md) | scaling |
| [perlmutter-psana-stripes-20261116](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/sim10-staging/2026-11-16-stripe-screen/README.md) | scaling |
| [perlmutter-psana-gpus-20261116](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/sim10-staging/2026-11-16-gpu-scaling/README.md) | scaling |
| [perlmutter-sim10-xpp-cube-20261115](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/sim10-xpp-cube/2026-11-15-baseline/README.md) | application |
| [sdf-pr187-pr208-20261028](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/sdf/pr187-pr208/2026-10-28-revision-study/README.md) | regression |
| [perlmutter-pr187-pr208-20261028](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/pr187-pr208/2026-10-28-startup-study/README.md) | regression |
| [multi-site-pr187-pr208-20261028](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/multi-site/pr187-pr208/2026-10-28-synthesis/README.md) | regression |
| [perlmutter-pr299-20261115](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/pr299-run51/2026-11-15-regression/README.md) | regression |
| [perlmutter-sim10-xpp-cube-20261116-100k](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/sim10-xpp-cube/2026-11-16-se-ec-ecc-100k/README.md) | application |
| [perlmutter-pr331-20261124](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/pr331-run51/2026-11-24-raw-ab/README.md) | regression |
| [perlmutter-sim10-scaleout-20261125](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/sim10-xpp-cube/2026-11-25-scaleout-closeout/README.md) | scaling |
| [perlmutter-cpp-single-node-mpi-20261125](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/cpp-read/2026-11-25-single-node-mpi/README.md) | scaling |
| [perlmutter-sim10-io-decoupling-20261128](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/campaigns/perlmutter/sim10-staging/2026-11-28-io-decoupling/README.md) | diagnostic |

See [the catalog](catalog.json), [import provenance](migration/README.md),
[historical overview](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/README.md),
and [dataset locations at import time](archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/docs/performance/datasets.md).
Historical dataset locations must be revalidated for each new campaign.

[PR331 reproduction and current retention supplement](campaigns/perlmutter/pr331-run51/2026-11-24-raw-ab/README.md)
accompanies its unchanged historical report.

## Ownership

- `lcls2`: live implementation, maintained campaign toolkit, profiles and execution
  templates; campaign-specific changes are developed/reviewed there.
- `campaigns/`: import mapping manifests with optional checked supplements;
  existing bundle-format records contain reports, metadata, `bundle/` and `evidence/`.
- `archives/legacy/`: byte-identical historical records, scripts and replay support.
  Copies of maintained lcls2 tools here are frozen snapshots only.
- `tools/`, `tests/`: offline archive checking and its tests.
- Record input access and availability limits. Raw working logs, profiler traces
  and installs are not blanket publication requirements under the compact policy.

No source scripts have been removed from lcls2, and its results branch has not
been frozen or deleted. Existing historical links remain available. New campaign
results and reproduction notes are published in this repository.
