# Record format (version 1)

All manifest paths are repository-root-relative. Paths must stay inside the
repository and may not traverse symlinks or `..`. Hashes use SHA256 and byte sizes.
JSON source commit fields are full 40-character Git SHAs, with repository URLs.

`catalog.json` contains `schema_version: 1` and `campaigns`, a list of objects with
only `id` and `manifest`. IDs are unique lowercase letters/digits/hyphens. Each
entry points to `campaigns/<site>/<workload>/<date>-<study>/manifest.json`.
Every campaign manifest must be indexed. Unknown versions/types fail.

## Imported records

A legacy wrapper has these required fields:

- `schema_version: 1`, `type: "legacy"`, and the original `id`.
- `archive_root`: `archives/legacy/<source-sha>`.
- `legacy_record`: the complete repository-relative path to the original manifest.

The original manifest alone supplies measured values, taxonomy, lifecycle and
scientific review status. Wrappers never duplicate or upgrade these values. Their
site/workload/date-study placement is checked against the original manifest/path.
Without a supplement, each wrapper directory contains only its manifest. The report is the regular
`README.md` beside the archived manifest referenced by `legacy_record`; campaign
links point directly to that report, without an intermediate landing page.
`migration/source.json` records the exact imported path, Git blob, mode, byte size
and SHA256 inventory. `migration/source-validation.json` records the original
checker's result; replay must match it. The source branch remains maintained in
lcls2, so its current HEAD is never an archive identity.

### Optional current supplement

A legacy wrapper may additionally contain `README.md` for current reproduction
instructions, policy clarifications and issue links. Add exactly one optional
`supplement` object to its mapping manifest with `path` (repository-root-relative
path to that same directory's README.md), `bytes` and `sha256`. The checker verifies
the file, size and digest and rejects symlinks, missing/unindexed files, a different
path or extra receipt fields. No other wrapper files are allowed.

The supplement is separate from the archived report. It must link to that report,
preserve measured source identities and distinguish newer toolkit recipes from
historical execution. It can explain an updated retention policy, but cannot
rewrite historical outcomes or claim raw data were archived or a rerun passed.
The wrapper still cannot add scientific values or lifecycle/status overrides;
those remain solely in the frozen original record. Integrity checking does not
verify the scientific truth of prose or fetch external links.

This supports compact supplements to existing imports. The compact format for new campaigns is defined below, addressing
[lcls2#390](https://github.com/slac-lcls/lcls2/issues/390); the bundle-based format
retains its existing validation requirements.

## New paired regression campaigns

New records keep their report in `README.md` beside `manifest.json`.

The following exact fields are required by `tools/check_records.py`:

| Field | Contract |
| --- | --- |
| `schema_version`, `type` | `1`, `"campaign"` |
| `id`, `kind`, `site`, `workload` | Unique ID; kind `regression`; site/workload match directory |
| `sources` | `framework_baseline`, `framework_candidate`, `harness`; each has `repository` and `commit`. Harness repository is `https://github.com/slac-lcls/lcls2`. |
| `lifecycle` | Separate `execution`, `correctness`, `results_review`, `archive_verification` states. Values: planned, pending, running, complete, pass, fail, failed, inconclusive, unavailable, not-performed. |
| `bundle` | `root` is this campaign's `bundle/`; `controller` is an indexed file; `files` lists every bundle file with `path`, `bytes`, `sha256`. No extra unlisted files. |
| `artifacts` | All compact files in this campaign's `evidence/`, each with `path`, `bytes`, `sha256`; unindexed files are rejected. |
| `profile`, `plan` | Paths of the original prepared profile and plan, both indexed in artifacts. Their hashes and controller hash must match the prepared plan. |
| `runtime_receipts` | `baseline` and `candidate` paths, indexed in artifacts; commit values must match profile and source pins. |

Every artifact digest in the original prepared profile must match an indexed
bundle file or evidence file. Code artifacts (`adapter`, `native_worker`,
`native_contract`, `sdf_rank`, `native_site`) must match files inside `bundle/`.
The key-to-path mapping within that bundle is checked by reviewers.
In particular, the two exported runtime receipts
must match the profile's `baseline_runtime` / `candidate_runtime` artifact hashes,
not merely contain the same commit. This binds the exported adapter/helpers and
receipts to the prepared execution profile without rewriting its original paths.
The campaign directory contains only README.md, manifest.json, bundle/ and evidence/;
put per-case tables, figures and other compact outputs in indexed evidence/ files.

The harness SHA H and source-to-bundle origin mapping are **reviewer-checked source
provenance**: the offline checker validates declared pin formats and prepared byte
identities, but does not fetch Git objects or prove that a bundle file came from H.
Independent review compares that mapping with the pinned lcls2 sources.

Store source-to-bundle origin mapping, qualification and review receipts in
`evidence/` and index them as artifacts. The archive checker validates identity and
bytes; independent review must assess dependency completeness, native correctness,
acceptance gates and interpretation. A `pass` from this tool is never a scientific
verdict and does not assert that external files are still available.

A new record is assembled from actual campaign output, not from invented default
receipts. Publish report findings, per-case CSV/JSON and timing definitions as
appropriate. Preserve failures and missing metrics explicitly. Numerical summaries
must be reviewed with their generating analysis revision and original evidence.

## Compact campaigns

`type: "compact_campaign"`, `schema_version: 1` is a separate format for compact
scaling, regression, application or diagnostic results. Existing `legacy` and
bundle-based `campaign` validation is unchanged. This format does not require an
original profile, an execution bundle, or code publication in lcls2. It records
what actually ran, including external or locally retained source history.

Place a record at `campaigns/<site>/<workload>/<date>-<study>/manifest.json` and
index it in `catalog.json`. All file references are repository-root-relative.
The exact manifest fields are:

| Field | Contract |
| --- | --- |
| `schema_version`, `type`, `id`, `kind`, `site`, `workload` | Version/type above, catalog ID, one of the four study kinds, directory-matching site/workload |
| `sources` | Nonempty map of source IDs to `{repository, commit, availability, note}`; full 40-character SHA; repository URL or original local repository location; availability `public`, `restricted`, `local-only`, or `unavailable`; nonempty note |
| `lifecycle` | Separate `execution`, `correctness`, `results_review`, `archive_verification` axes using the states listed for bundled records |
| `target` | `{status, criteria}`; status `met`, `missed`, `inconclusive`, or `not-evaluated`; explicit nonempty criteria |
| `files` | Complete inventory of published regular files except this manifest; each has exactly `{path, bytes, sha256}` |
| `report`, `recipe` | Indexed paths to this directory's `README.md` and `recipe.md` |
| `samples`, `summary`, `configuration`, `cohorts` | Four distinct indexed files inside `evidence/`; CSV samples and JSON for the others |
| `analysis` | `{method, command, note}`; method `median-rate-v1`; nonempty replay command and method/interpretation note |
| `limitations` | List of explicit limitations; empty only when none are declared |

Only README.md, recipe.md and files below evidence/ may be indexed. No unlisted
files, symlinks, escaping paths or self-hash of the manifest. Additional compact
review records, patches or diagnostic excerpts belong in evidence/ and must be
indexed. Configuration is a JSON object whose workload-specific meaning is
reviewer-checked. Review records do not need to hash themselves or the final
manifest: identify the reviewed implementation commit and any subsequent
review-evidence-only commit separately.

`cohorts` is a nonempty JSON array. Each row has exactly `{id, nodes, runtime,
harness, execution, note}`: unique ID, positive integer node count, two source IDs,
a lifecycle execution state and a nonempty note. Separate source pins per cohort
allow a multi-candidate optimization study. Failed/excluded/unsubmitted attempts
belong in the cohort history even when no sample result was produced. Additional
configuration, job IDs and failure details can be indexed in other evidence.

`samples.csv` has this exact header:

```csv
sample_id,cohort,case,order,status,reason,seconds,work,unit
```

IDs/case names use lowercase letters, digits and hyphens. `order` is a positive
integer unique within its cohort. Status is `included`, `excluded`, `diagnostic`,
`failed` or `not-run`; all except included require a reason. Measured included
and diagnostic rows need finite positive seconds/work. Excluded rows may retain
a positive measurement or leave both blank. Failed/not-run rows leave both blank;
never encode failure as zero throughput. Included rows require a complete cohort.
`unit` describes work (for example `events` or `bytes`); rate is work/seconds.
Pairing, stage semantics, timing brackets, work definition, sample-selection rule
and deviations belong in the recipe/configuration, not inferred from column names.
Every complete cohort must have at least one sample row of any status. Coverage
of all expected cases/repeats within each cohort remains reviewer-checked. An empty
table is allowed only when no cohort is marked complete.

`median-rate-v1` groups **all** included rows by `(cohort, case)`, sorted by that
key. Samples within each group remain in CSV order. The exact summary JSON is:

```json
{
  "groups": [{
    "cohort": "candidate-n04", "case": "ecc",
    "sample_ids": ["candidate-n04-r1-ecc", "candidate-n04-r2-ecc"],
    "unit": "events/s", "median_seconds": 15.0,
    "median_rate": 750.0, "cv_rate": 0.4714045207910317
  }],
  "comparisons": [{
    "id": "example-self-ratio",
    "numerator": {"cohort": "candidate-n04", "case": "ecc"},
    "denominator": {"cohort": "candidate-n04", "case": "ecc"},
    "ratio": 1.0
  }]
}
```

The illustrative group corresponds to 10,000 events taking 10 and 20 seconds.
Rates are calculated per sample before taking their median. CV uses sample
standard deviation / mean and is null for one sample. Groups have one work unit;
comparisons divide group median rates and must have matching units. The checker
recomputes every group and comparison (relative tolerance 1e-9, absolute 1e-12),
rejects omitted/duplicated group members, and never executes the recorded command
or fetches sources. More analysis methods require an explicit format extension;
paired uncertainty estimates or scientific model fits are not validated by this
method. Published extra analyses must identify their own inputs/method/limitations.

A source SHA and an availability label are declarations, not proof the source is
retrievable or matches the execution. Review checks source provenance, native
correctness evidence, completeness of cohort history, selection rationale and
interpretation. If only local source exists, preserve needed history under the
campaign's retention policy and provide a compact patch or honest access limit.
A recipe may link an upstream agent-loop repository and document adaptations;
prose alone does not reconstruct unavailable implementation changes. Numerical
replay reproduces the tables, not a new agent trajectory or native performance.
No missing A/A check, review, failed target or unavailable evidence becomes a pass
because archive checks succeed. Raw logs, installs and datasets need not enter Git.
