# Ralph node-affine dispatch campaign — Perlmutter, 2026-12-05/06

**The 3.8× ECC weak-scaling target was missed after 20 agent iterations.** v3 achieved the highest four-node/one-node ECC ratio (3.756×); the final v4b candidate achieved the highest absolute four-node ECC rate (10,518.6 events/s), but scaled 3.685× against its faster one-node result. These are different rankings.

The study used full-MPI psana with 16 BDs/node, four A100 40GB GPUs/node, batch50 and GPU-resident cube accumulation. It tested assigning consecutive batches to a host so that BDs on that host could reuse Lustre client readahead. Batches remained separate 50-event deliveries; grouping did not enlarge the GPU batch.

## Measured results

Total events/s, median of three clean full-stage samples in each accepted allocation. R4/R1 is weak scaling: work grows from 100k to 400k events, not fixed-work speedup. Cohorts used different hosts/times; this was not an interleaved same-allocation A/B experiment.

| Runtime / cohort | Nodes | ECC events/s | ECC rate CV | ECC scaling | Stage S events/s |
|:---|---:|---:|---:|---:|---:|
| Control | 1 | 2840.077 | 3.38% | 1.000× | 3017.905 |
| Control | 2 | 3947.406 | 1.12% | 1.390× | 4274.570 |
| Control | 4 | 6533.509 | 1.33% | 2.300× | 6905.996 |
| v2, fixed 16 | 1 | 2736.379 | 2.45% | 1.000× | 3013.428 |
| v2, fixed 16 | 2 | 4768.883 | 2.91% | 1.743× | 5245.860 |
| v2, fixed 16 | 4 | 9712.499 | 0.34% | 3.549× | 10426.417 |
| v3, fixed 64 | 1 | 2772.691 | 0.68% | 1.000× | 2931.250 |
| v3, fixed 64 | 2 | 5282.833 | 0.86% | 1.905× | 5594.774 |
| v3, fixed 64 | 4 | 10413.407 | 0.81% | 3.756× | 11111.044 |
| v4b, guided 16–128 | 1 | 2854.664 | 1.08% | 1.000× | 2985.995 |
| v4b, guided 16–128 | 2 | 5411.148 | 1.69% | 1.896× | 5825.006 |
| v4b, guided 16–128 | 4 | 10518.617 | 1.35% | 3.685× | 11318.658 |

v4b improves four-node ECC throughput by 61.0% over control and has no median-rate regression at one or four nodes. Its Stage S ratio is 3.791×; S is staging only and must not be substituted for ECC target acceptance.

The full target required both 3.8× scaling and no median regression against control at one and four nodes. v2 and v3 also fail the one-node no-regression criterion (3.7% and 2.4% below control). v4b passes the two no-regression comparisons but misses scaling.

| Candidate | ECC R4/R1 (required ≥3.8) | n01 / control (required ≥1) | n04 / control (required ≥1) | Target |
|:---|---:|---:|---:|:---|
| v2 | 3.549 | 0.9635 | 1.4866 | Missed |
| v3 | 3.756 | 0.9763 | 1.5938 | Missed |
| v4b | 3.685 | 1.0051 | 1.6099 | Missed |

The published CSV contains 384 planned case slots across 24 cohorts: 156 included primary samples, 52 acceptance/anchor diagnostics, 28 measured samples excluded with their failed allocations, and 148 cases not run. The valid v1 one-node cohort is retained in the machine-readable samples and summaries even though it did not lead to an accepted multi-node comparison. No missing case is a zero-rate observation.

## Candidate progression and all attempts

- **v1:** reserve consecutive batch runs per host. Treating every transition as a barrier prevented useful grouping because this dataset has frequent SlowUpdates.
- **v2:** retain per-BD transition history and make only non-SlowUpdate transitions barriers. Fixed runs of 16 batches.
- **v3:** increase the fixed run length to 64 batches to reduce host-boundary readahead spill.
- **v4 (unsubmitted):** prepared a guided variant with maximum 256 batches, then superseded it before submitting any allocation.
- **v4b:** guided maximum 128, starting around 64 and tapering toward 16 as input is claimed. Individual BDs pull one batch from their host queue; per-BD order is preserved, with restricted stealing at barriers/end of input.

| Cohort | Nodes | Job | Outcome |
|:---|---:|:---|:---|
| control16-01-n01 | 1 | 62701086 | complete |
| control16-01-n02 | 2 | 62703255 | complete |
| control16-01-n04 | 4 | 62706024 | complete |
| candidate16-affine-01-n01 | 1 | 62713058 | failed |
| candidate16-affine-01-n02 | 2 | — | not-performed |
| candidate16-affine-01-n04 | 4 | — | not-performed |
| candidate16-affine-02-n01 | 1 | 62713993 | complete |
| candidate16-affine-02-n02 | 2 | 62714954 | failed |
| candidate16-affine-02-n04 | 4 | — | not-performed |
| candidate16-affine-03-n01 | 1 | 62717241 | failed |
| candidate16-affine-03-n02 | 2 | — | not-performed |
| candidate16-affine-03-n04 | 4 | — | not-performed |
| candidate16-affine-04-n01 | 1 | 62718204 | complete |
| candidate16-affine-04-n02 | 2 | 62720487 | complete |
| candidate16-affine-04-n04 | 4 | 62723024 | complete |
| candidate16-affine-05-n01 | 1 | 62726158 | complete |
| candidate16-affine-05-n02 | 2 | 62727706 | complete |
| candidate16-affine-05-n04 | 4 | 62729506 | complete |
| candidate16-affine-06-n01 | 1 | — | not-performed |
| candidate16-affine-06-n02 | 2 | — | not-performed |
| candidate16-affine-06-n04 | 4 | — | not-performed |
| candidate16-affine-07-n01 | 1 | 62733100 | complete |
| candidate16-affine-07-n02 | 2 | 62734401 | complete |
| candidate16-affine-07-n04 | 4 | 62735768 | complete |

Three allocations failed the S-anchor drift gate: affine-01/n01, affine-02/n02 and affine-03/n01. Their available measurements remain excluded, and subsequent fresh cohorts are separate records. Qualification before the loop also had two failures: job 62614257 failed during launch; job 62614645 exposed shared-constant memory-accounting differences. Later qualification jobs 62615135/62615364 passed. Preflight job IDs/outcomes and their retained source receipts are indexed in validation.json; they supply no primary throughput.

The retained prompt required preserving failures and forbade resubmission of an existing intent, but specified no fixed retry count or predeclared rule for selecting fresh retries. Same-runtime retries after gate failures were adaptive decisions (journal iterations 7 and 10). Accepted medians therefore describe allocations that passed the quality gates; adaptive retries and candidate selection limit confirmatory inference, alongside the continuation override below.

**Protocol deviation:** before v4b n04, the agent overrode its n02 continuation rule. n02 ECC/node was about 2706 rather than the required 2712 events/s, and ECC RX/input reached 1.087 against a 1.08 threshold. The agent cited variability and remaining iteration budget. The n04 results are retained as exploratory continuation; this is not a claim that the gate passed. The final 3.8× criterion remained unchanged and failed. See [deviations](evidence/deviations.json).

## Measurement and qualification limits

S=read/H2D/GPU parsing; E adds expansion; EC adds calibration; ECC adds cube accumulation. Each primary processes 100,000 original events/node, five Jungfrau datagrams and 3,358,200 logical payload bytes/event, all 32 panels. Each allocation has a separate numerical acceptance case (16,003 events/node), followed by three repeats of S/E/EC/ECC with S anchors and rotated compute-stage order.

The processing timer includes the event loop, final GPU drain and MPI barrier and reports the maximum rank duration. Setup, kernel compilation, owner-scoped eviction and network snapshots are outside it. Every case uses fresh MPI processes. Unlike the later batch-size A/B experiment, Ralph primaries do not use a separate full-payload warmup in the same processes. Acceptance is a separate case. Backend storage caches are uncontrolled.

Original collection required numerical acceptance, exact event/read-range/byte accounting, active BDs, placement, memory and drain checks, terminal scheduler success, and 5% time-CV/anchor-drift limits. Native acceptance uses sampled numerical checks plus full cube finite/occupancy checks; it is not full exported-cube pixel equality. Full primaries keep the cube on the GPU. The CSV-derived rate CV above differs from the original time CV, retained separately in validation.json. A dedicated paired A/A study is not established; anchors are not relabeled as one.

CXI counters measure node receive traffic including MPI, protocol and unrelated traffic. Cold client pages do not prove cold media/backend caches. The loop associated improved same-host adjacency with lower RX overhead; its boundary-loss models and MPI-polling explanation remain diagnostic/model-based hypotheses, not proven causal exclusions or a performance ceiling. This compact record does not rely on those fits to establish the target miss.

## Evidence and reproduction

[Recipe](recipe.md), [samples](evidence/samples.csv), [summaries](evidence/summary.json), [cohort history](evidence/attempt-history.json), [configuration](evidence/configuration.json), [validation](evidence/validation.json), [source changes](evidence/source-changes.json), [external artifacts](evidence/external-artifacts.json). The manifest pins the actual cohort runtime/harness identities and hashes the published files. Candidate patches are archival evidence, not maintained campaign templates.

The campaign source history and native artifacts remain in site scratch with access/durability limits. This publication adds no code to lcls2 and no runtime merge. The later stripe-2/stripe-32 batch-size studies used different settings and original dispatch; their measurements are not pooled here. Compact archive/numerical verification and independent results review are distinct from the historical machine collection checks. Independent [results review](evidence/results-review.json) passed on commit `5402978b229a3e524a9d774e8b7b1328b657a9af`; subsequent review evidence and lifecycle updates are recorded separately. [Finding dispositions](evidence/review-disposition.json) retain the unconfirmed upstream-credit follow-up and review limitations.
