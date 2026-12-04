# psana-performance

Performance records and frozen execution bundles for LCLS2 psana.

**Maintained campaign templates, runners, adapters and their tests live in
[lcls2](https://github.com/slac-lcls/lcls2).** This repository holds the exact
bundles that produced reported results, compact evidence, and offline archive
checks. Archived scripts are historical evidence, not a maintained installation.

To start a new campaign, use the [updated lcls2 campaign handoff](https://github.com/slac-lcls/lcls2/blob/4b9bd37e3bf90dbf4825949ff3a16505239ba4d6/psana/psana/gpu/docs/performance/templates/pr-performance-handoff.md)
at toolkit commit `4b9bd37e3bf90dbf4825949ff3a16505239ba4d6`, or a reviewed successor
that retains its two-repository publication procedure. This handoff is proposed on
`docs/psana-performance-handoff-20261130`; its merge is not assumed. Before it is
available/adopted, do not start a new publication workflow from the old handoff,
which still directs reports into lcls2. Resolve and record the full toolkit commit
actually selected before use. See [the two-repository workflow](docs/workflow.md)
and [new record format](docs/record-format.md).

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

## Ownership

- `lcls2`: live implementation, maintained campaign toolkit, profiles and execution
  templates; campaign-specific changes are developed/reviewed there.
- `campaigns/`: import mapping manifests; new records contain reports, metadata,
  `bundle/` and `evidence/`.
- `archives/legacy/`: byte-identical historical records, scripts and replay support.
  Copies of maintained lcls2 tools here are frozen snapshots only.
- `tools/`, `tests/`: offline archive checking and its tests.
- Large datasets, raw logs, profiler traces and installs remain in retained site
  storage with hashes, access/retention information and explicit availability limits.

No source scripts have been removed from lcls2, and its results branch has not
been frozen or deleted. Existing historical links remain available. New campaign
publication uses this repository once the lcls2 handoff update is adopted.
