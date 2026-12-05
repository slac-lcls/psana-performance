# PR331 reproduction and retention supplement

Current guidance, recorded December 5, 2026. The [historical report](../../../../archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/notes/master_sync_20261117/performance_20261124.md),
[sample timings](../../../../archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/notes/master_sync_20261117/performance_20261124/samples.csv),
[results](../../../../archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/notes/master_sync_20261117/performance_20261124/results.json) and
[provenance](../../../../archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/notes/master_sync_20261117/performance_20261124/provenance.json) remain unchanged.
This supplement adds no measurements and does not change their review status.

## Source identities

| Role | lcls2 commit |
| --- | --- |
| Measured baseline | `546764e0338225d026faa29627297a4a390d3396` |
| Measured candidate | `5bd5c7ba300cf0a0894b5b904d3975d5ba0b3cad` |
| Historical template anchor, with documented local adaptations | `9f809fb08468c232e208dcfeb4d8a1a745f5fc96` |
| Reviewed common toolkit for new studies | `9363faed0e85c636b2507d2e00c090da29f20e5f` |

Use the [common campaign guide](https://github.com/slac-lcls/lcls2/blob/9363faed0e85c636b2507d2e00c090da29f20e5f/psana/psana/gpu/docs/performance/templates/pr-regression.md)
and [controller instructions](https://github.com/slac-lcls/lcls2/blob/9363faed0e85c636b2507d2e00c090da29f20e5f/psana/psana/gpu/scripts/performance/regression/README.md)
for a new study. Its [review closeout](https://github.com/slac-lcls/lcls2/blob/aa9d283d758e42bc68d65aaac22fbae77a9d3559/notes/unified_performance_template_20261204/conclusion.md)
records offline verification; it is not a new hardware qualification. The common
toolkit consolidates the lessons of PR331 rather than preserving parallel local
controller/recovery variants. A new run is a methodological reproduction, not
byte-for-byte replay of the original controller. The old timings predate the
later MPI cleanup fixes and are not measurements of the current PR331 head.

## Replay the published numbers

From this repository root, with Python 3.9+:

```bash
python -B archives/legacy/328d46f57dbed910e44fd3d06ce85c65469ac282/psana/psana/gpu/notes/master_sync_20261117/performance_20261124/verify.py
python -B tools/check_records.py
```

The PR331 verifier checks compact-file hashes, 70 measured rows (10 correctness,
60 A/B), 30 pairs and all 20 case/metric summaries. Separate 200-event warmups are
not included in those 70 rows. These commands launch no MPI/GPU workload.

## Reproduce the comparison

Obtain access to original Jungfrau `mfx100848724` run 51. Select the first 10,000
events and streams 3/5/7/8/9, totaling 335,571,760,000 requested datagram bytes per
sample. Event-selection SHA256:
`2034208363befd6a797f889cbbff997a4c28d7297cf136de15e6b775a0597f17`.
This is not Sim10 or the later run-1 correctness fixture. Dataset access and a
verified private staging copy are prerequisites; this repository distributes no
experiment inputs and guarantees no continued availability of old scratch paths.

Follow the pinned common guide to prepare isolated baseline/candidate installs,
input/event-reference records, runtime manifests and allocation-local placement.
The archived provenance gives per-case contracts, bindings, launch argv and
original artifact identities. Substitute new paths and job IDs; old receipts
cannot qualify a new run. Freeze the actual toolkit and configuration used.

Historical settings to reproduce:

- Cases: GPU events with 1/2 BDs; CPU events with 1/2 BDs; CPU steps with 1 BD.
  One EB, no service ranks; one Perlmutter node, one shared A100 for GPU cases.
- Six balanced adjacent A/B pairs per case within one allocation; 10k measured
  events/sample, separate 200-event warmup and verified client-cold input pages.
  Four physical CPU cores bound per rank; preserve the per-case recorded layout.
- Batch 20, SMD chunk 1000, one GPU stream/BD, 8 GiB/BD budget, 1 MiB bulk target;
  KvikIO workers 4, task size 1 MiB, bounce buffer 16 MiB, compatibility ON, GDS off.
  Raw input only: no calibration, user compute or output/D2H performance claim.
- Recorded baseline environment: Python 3.11.14, CuPy 14.0.1, KvikIO 26.10.00,
  CUDA runtime 12.9 and driver API 13.0. Cray MPICH with `srun --mpi=cray_shasta`,
  `MPICH_GPU_SUPPORT_ENABLED=0`. Record actual versions on both new installs;
  changing dependencies or hardware changes the comparison's scope.

PR331's accepted scope omitted A/A. To repeat that scope with the common toolkit,
predeclare `aa_policy: omitted` and a nonempty `aa_omission_reason` in the new
profile. After qualification, use the frozen controller inside the allocation:

```bash
python -B campaign.py prepare "$PROFILE" "$CAMPAIGN_ROOT"
python -B campaign.py execute "$CAMPAIGN_ROOT" correctness
python -B campaign.py execute "$CAMPAIGN_ROOT" ab
python -B campaign.py summarize "$CAMPAIGN_ROOT" ab
```

A/A is required by default for new profiles: execute `aa` between correctness and
`ab` when that is the declared policy. Do not omit A/A after inspecting its result.
Site preparation and the controller support interactive shells; smoke, cleanup,
accounting and overhead qualification drivers still require a batch shell.

## Interpretation and pitfalls

The historical paired change is `100 * (candidate / baseline - 1)`; positive
means slower. Its 95% interval uses rounded t critical value 2.571 for six pairs.
Three loop comparisons were equivalent at +/-5%; GPU events/1BD and CPU events/2BD
were inconclusive. Do not turn accepted uncertainty into equivalence, pool
separate cases/allocations, or infer scaling efficiency or end-to-end equivalence.

Interrupted job 61897961 was excluded as an incomplete cohort, not pooled with
recovery. CPU steps/1BD once received SIGSEGV in step 61664705.35; passing retries
did not establish a cause or fix: [lcls2#387](https://github.com/slac-lcls/lcls2/issues/387).
Other follow-ups: [broader workloads #330](https://github.com/slac-lcls/lcls2/issues/330),
[CPU test fixtures #351](https://github.com/slac-lcls/lcls2/issues/351), and
[float16 parity #349](https://github.com/slac-lcls/lcls2/issues/349).

Keep observer code/settings matched; its overhead is not proven to cancel.
Cold client pages do not prove cold server/media caches; node-wide NIC traffic
is not storage-only traffic. Keep diagnostics separate from clean timing samples.

## Current retention policy

Maintain reusable code and its commit history in lcls2. Publish results, original
sample timings and lightweight reproduction/pitfall notes in psana-performance.
Track unresolved problems as lcls2 issues. Intermediate logs, per-rank receipts,
scheduler/review transcripts, temporary installs/checkouts and caches support
campaign work; wholesale permanent publication is not required.

This supersedes PR331's former full-raw-retention requirement. The historical
`full_raw_retention_pending` wording remains an accurate record of the old policy;
it does not mean raw files have now been archived. The current requirement is
satisfied by the existing compact results and this supplement. No scratch cleanup,
fresh performance acceptance or merge approval follows from publication.

This supplement uses the checked legacy-wrapper extension. Support for compact
records for entirely new campaigns remains in
[lcls2#390](https://github.com/slac-lcls/lcls2/issues/390).
