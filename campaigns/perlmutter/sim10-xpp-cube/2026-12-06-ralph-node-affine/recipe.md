# Recipe and source identities

## Replay the published numbers

From a checkout of this psana-performance record, with Python 3.11+:

```bash
python3 -B tools/check_records.py
python3 -B -m unittest discover -s tests -v
```

No psana, CUDA, data access or scheduler is required. The compact checker groups
all `included` CSV rows by cohort/stage, derives each rate as work/seconds, then
recomputes medians, sample rate CV and all ratios in summary.json. It checks file
hashes and original imported archives too. It does not execute the command stored
in the manifest. The analysis implementation is tools/compact_records.py in this
checkout, introduced by the companion compact-format PR; its Git history pins
numerical behavior. Rate comparisons divide total event rates; divide by node
count for per-node rates or scaling efficiency.

These calculations reproduce the tables. They do not validate the completeness
of unpublished native logs or generate another agent's optimization trajectory.

## Upstream Ralph and our adaptations

Upstream attribution to Amanda's Ralph-loop repository remains **unconfirmed**:
no URL, revision or derivation from that upstream is asserted here. The executed
controller and cohort harnesses are pinned independently below. Confirming upstream
credit remains a follow-up; it is not a prerequisite for offline numerical replay.

The retained task repository was imported from an earlier campaign at SLAC's SDF
computing facility, at `sdf-import-base` commit
`bfd7d5e79173be2ab99ecf3db4cd37d8106d9b41`. The original source-import receipt and
Git bundle path/size/SHA256 are indexed in [source-import.json](evidence/source-import.json).
The retained Git history confirms that this import base is an ancestor of every
recorded cohort harness revision and of `ralph-final`; it is not the executed
revision for every allocation and is not Amanda's confirmed upstream revision.

Our adaptations were the XPP/Jungfrau stage workload, Perlmutter Slurm launches,
16 BDs/node, GPU-resident 25-bin cube, input/cache/network/memory/numerical gates,
a 20-iteration limit, sequential 1/2/4-node cohorts and the 3.8× ECC/no-regression
target. The loop journal, prompt and controller are retained at the `ralph-final`
source pin. Each allocation's `harness-*` pin is its actual prepared source commit;
the final source or current templates do not replace those historical identities.
The model/agent transcript is not a deterministic replay specification.

Retained task repository (NERSC access required):

```text
/pscratch/sd/m/monarin/agent-work/psana-gpu-kernel-campaign/xpp-cube-pm16-20261204
```

Important paths at its recorded commits:

- `ralph/XPP_PM_PROMPT.md`, `ralph/XPP_PM_PROGRESS.md`: instructions and history.
- `pm/controller.py`: agent iteration management and target verification.
- `pm/prepare.py`, `pm/collect.py`: frozen execution preparation and collection.
- `pm/config16.py`, `pm/overlay16.py`: configuration and runner adaptation.
- `pm/candidate_affine/apply_patch*.py`: candidate construction history.

The `sources` map in manifest.json includes full SHAs and explicit availability.
The candidate revisions have not been published to lcls2 by this work. For each
candidate, evidence/patches contains the complete Git diff from runtime baseline
`5bd5c7ba300cf0a0894b5b904d3975d5ba0b3cad`; all these runtime changes are in
`psana/psana/psexp/node.py`. Applying a patch reconstructs those changed source
bytes, not the original commit metadata or native installation. The source-changes
index binds patch hashes, candidate identities and retained build receipts.

## Reproduce native measurements as a new campaign

Native reruns require the retained harness source and build/environment receipts,
the specified original XTC/SMD/calibration inputs, and a new authorized allocation.
The source repository has no established public mirror. This is an access limit,
not evidence that an arbitrary current runner can reproduce the historical run.

1. Resolve the desired cohort in cohorts.json and its runtime/harness pins. Obtain
   the retained Git histories and verify those SHAs. Use a fresh workspace; do not
   execute relocated historical launchers or mutate accepted receipts in place.
2. Build/reuse the corresponding isolated runtime using its recorded build receipt;
   verify actual imports. For a candidate, verify the node.py patch against the
   baseline. No candidate merge into the maintained runtime is required.
3. Verify original payload and SMD identities, Configure/detector mapping and
   calibration selection from configuration.json. Inputs are the simulated
   prjdatpsana run4, streams 005–009, 400,000 qualified original events, on Lustre
   with stripe count 2 and 1 MiB stripe size. Local file locations/hashes and
   calibration references are recorded there; experiment data are not in Git.
4. Match the frozen settings: 16 BDs/node, four BDs per A100 40GB GPU, one Smd0 and
   one EB; batch50, one GPU stream, 2 GiB framework budget/BD; four BDs share a
   GPU-local group of 12 physical cores. Helpers use separate cores. The cube is
   25 FP32 bins/BD over all 32 panels, ordinal modulo24, with bin24 empty.
   KvikIO26.10 uses POSIX compatibility, four reader threads, 1 MiB tasks, 16 MiB
   bounce/thread, bulk ON/512 KiB target and automatic direct I/O OFF; output
   pinned budget is 64 MiB/BD. MPI GPU support and optional derived/geometry sharing
   are OFF; CPU math threads=1. See [setup-provenance.json](evidence/setup-provenance.json) for the per-cohort
   frozen runtime.sh, runner.py and dependency receipt paths/hashes. runtime.sh sets
   the environment; runner.py sets bulk/direct/pinned behavior.
5. Preserve original timing and observer behavior: separate acceptance, three
   rotated stage repeats with S anchors, fresh MPI per case, compile/setup outside
   timing, owner-scoped cache eviction (two zero-residency scans, at most three
   attempts/180s), shared run4 input lock and node RX evidence. There is no separate
   per-primary full-payload warmup. Backend cache remains uncontrolled.
6. Use the historical preparation/collection entry points at the cohort's harness
   revision to generate a *new* bounded campaign workspace. Review site settings
   and paths first. Original allocations used lcls_g, premium, exclusive
   gpu&hbm40g nodes, scratch license and 03:16:00 limits; these are historical
   settings, not a new authorization or a guarantee of current site availability.
   Each submitted cohort's launch-command.json is hashed in setup-provenance.json;
   it records the actual sbatch arguments.
   Preserve required qualification and predecessor checks before 1→2→4 nodes.
7. Retain every attempt and report the target and gates without relaxation. Treat
   an agent-loop rerun as a new study: it may produce different candidates and
   should not inherit the historical continuation-gate override as permission.

## Publication and availability limits

Raw reports, acceptance/scheduler receipts, installs and data stay in retained
site storage, with locations and SHA256 in evidence. Scratch is not a guaranteed
long-term archive. No source history or working files were deleted. Campaign-wide
source availability and native qualification must be rechecked for a rerun.
This record publishes compact results, not a full execution bundle. Reusable
campaign templates remain on lcls2's results/psana2-gpu-scaling branch pending its
separate cleanup. See [lcls2 issue #390](https://github.com/slac-lcls/lcls2/issues/390) for the compact-publication format work.
