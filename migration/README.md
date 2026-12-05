# Initial import

Imported from public `slac-lcls/lcls2` commit
`328d46f57dbed910e44fd3d06ce85c65469ac282`, published on
`results/psana2-gpu-scaling` when checked on 2026-11-30.

The selected roots are `psana/psana/gpu/docs/performance`, `psana/psana/gpu/notes`,
and `psana/psana/gpu/scripts`, plus `pyproject.toml` (legacy root-discovery marker)
and `LICENSE.md`. The snapshot retains historical runner copies and supporting
notes so old hashes and relative paths keep their meaning. It is not a standalone
psana installation and contains no maintained runtime implementation tree.
Maintained runner ownership remains lcls2; archive copies never become current.

[source.json](source.json) records all copied files, original Git blob IDs, modes,
byte sizes and SHA256s. Files were checked against the pinned Git objects before
copying. Source files outside the selected roots were not migrated. All 14 source
catalog IDs have wrappers with a one-to-one original-manifest mapping. No measured
value or historical review state was rewritten. Uncataloged material inside the
selected roots is retained as frozen support, not newly approved campaigns.

The campaign index now links directly to the archived reports. The redundant
landing READMEs were removed at import; each wrapper then retained only
`manifest.json` for the original-manifest mapping. Current supplements may be
added under the [record format](../docs/record-format.md), outside the frozen archive. Archived reports and their supporting files remain
at their imported paths with unchanged bytes.

The unchanged source checker passed with 14 campaigns, 2,584 hash checks and 275
arithmetic cases. [source-validation.json](source-validation.json) preserves that
output. `tools/check_records.py` checks the complete import inventory and then
runs that same frozen checker against the archive, requiring identical output.
This is archive verification, not a new raw-data audit or performance result.

[links.json](links.json) records mutable branch-reference links and unresolved
historical inline Markdown targets. Historical bytes remain unchanged. Some
pre-existing links reference unavailable notes or paths outside the retained
snapshot; these are explicit limits, not recovered evidence. Required legacy
checker targets resolve and replay passes. Branch-reference links remain mutable;
use the source SHA and original path for provenance. No branch/tag protection,
publication freeze, or deletion has been performed in lcls2.

This snapshot is not a live mirror. New campaigns publish in psana-performance
using the updated lcls2 handoff. If further old-branch records need importing,
reconcile them explicitly and review their mapping; never overlay newer bytes into
this SHA-named archive. External raw artifact retention was not revalidated.
