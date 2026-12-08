# Campaign workflow and ownership

For a current reproduction/policy note on an imported record, use the optional
checksummed README supplement in [record-format.md](record-format.md). The
[common lcls2 guide](https://github.com/slac-lcls/lcls2/blob/9363faed0e85c636b2507d2e00c090da29f20e5f/psana/psana/gpu/docs/performance/templates/pr-regression.md)
defines the compact publication policy. The workflow below describes the existing
bundle-based new-campaign format; new compact campaign support is described below, addressing
[lcls2#390](https://github.com/slac-lcls/lcls2/issues/390). Do not copy a full bundle
merely to add a supplement to an existing import.

The maintained execution toolkit lives together in `slac-lcls/lcls2`, currently on
`results/psana2-gpu-scaling` under `psana/psana/gpu/scripts/performance/regression/`.
The maintained handoff and templates live under `psana/psana/gpu/docs/performance/templates/`.
The branch is a discovery location: record the full toolkit SHA before using it.
Do not assume lcls2 master contains this toolkit. Helpers in other lcls2 paths,
including task-note directories, have the same ownership and pinning requirements.

`psana-performance` owns published records, exact frozen execution bundles and
archive validation. Its historical copies of templates/runners are not the source
for starting new runs. Do not execute relocated historical launchers directly.

1. Start from the maintained lcls2 handoff. Pin toolkit commit H and runtime
   baseline A/candidate B independently. Keep campaign-specific runner/profile
   changes in a dedicated lcls2 branch, review and commit them, and use the resulting
   H on both sides. Branch names and local dirty trees are not execution identities.
2. Build isolated A and B installations; freeze build/environment receipts and
   verify actual imports. Toolkit compatibility must be checked against both.
   If a private API changed, review an explicit compatibility adjustment; do not
   automatically use a different measurement script for each runtime.
3. Prepare one execution directory in site storage. Freeze the controller itself,
   adapter, worker, all transitive helpers, reviewed configuration and inputs.
   The current controller copies explicitly listed artifacts and stores its own
   hash; it does not automatically copy itself or discover dependencies. Preserve
   source hierarchy/import names, and resolve absolute execution paths during
   preparation. Check with mutable source checkouts absent from the import path.
4. Record each bundle file's origin (repository, full SHA, original path) and
   SHA256. All required scripts, including those currently under lcls2 notes/, must
   be accounted for. Do not copy an entire runtime installation into the bundle.
   Runtime install receipts identify separately retained native builds.
5. Retain existing qualification gates, independent review, correctness -> A/A ->
   A/B, same observer code/settings, and per-site allocation rules. Neither template
   migration nor a schema pass qualifies the native workload. No new job is
   authorized by this document.
6. Export one record under `campaigns/<site>/<workload>/<date>-<study>/` in a working
   checkout of psana-performance. Copy the exact prepared controller and dependency
   bundle into `bundle/`, and compact receipts into `evidence/`. Preserve their bytes
   and the original execution paths inside receipts. Record export paths separately
   in the manifest, with hashes. These are archival paths, not runnable relocated
   commands. Include original `profile.json`, `plan.json`, both runtime receipts,
   source-to-bundle mapping and implementation/results review records as evidence.
7. Add the catalog entry, run the offline checker and independent results review,
   then publish within the campaign's authorization. Do not also append the report
   to the old lcls2 results catalog. Keep source/runtime changes in lcls2.

The bundled `campaign` schema supports paired regression campaigns. For compact
scaling, application and diagnostic studies, use `compact_campaign` below. Imported
records retain their original schemas and limits. Full raw artifacts stay outside Git with
owner, retention/access information, hashes, and unavailable-data declarations.

A rerun gets a new campaign ID. Corrections preserve original receipts and reviews
and are recorded as explicit dated errata or separately identified derivative
records. A historical review does not approve a later analysis or changed bundle.
No permanent shared baseline index is required: pin baseline identity per campaign.

## Publishing a compact campaign

Use the `compact_campaign` format in [record-format.md](record-format.md) for a
new compact study, including multi-candidate scaling experiments. This implements
the compact publication part of lcls2#390. The bundle workflow above remains for
existing bundled records; do not fabricate a profile or export a full workspace
to make an older campaign fit it.

1. Preserve the actual campaign source identities and cohort history. Link external
   upstream code at immutable commits and explain adaptations. Record local-only
   history honestly; the schema does not require campaign-specific code in lcls2.
   Reusable templates may continue on `results/psana2-gpu-scaling`; cleaning that
   branch is independent of publishing measurements here.
2. Distill a report, recipe, sample table, configuration, cohort list and summaries.
   Include unsuccessful/unsubmitted cohorts, exclusions, missing checks and
   protocol deviations. Separate target outcome from execution and correctness.
3. Inventory/hash the compact files and register the manifest. Run
   `python3 -B tools/check_records.py` and
   `python3 -B -m unittest discover -s tests -v`. The checker verifies arithmetic
   from all included samples without running campaign code or accessing the site.
4. Independently review scientific claims and source/evidence mapping. Identify
   the reviewed commit and preserve findings/responses; subsequent review-only
   additions do not retroactively change the reviewed implementation. Record
   remaining limitations and link follow-up issues. Publish within authorization.

No benchmark run, source/runtime merge, raw-log export or deletion is implied.
