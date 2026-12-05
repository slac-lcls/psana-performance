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

This supports compact supplements to existing imports. The general compact format
for new campaigns remains follow-up in
[lcls2#390](https://github.com/slac-lcls/lcls2/issues/390); the bundle-based format
below retains its existing validation requirements.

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
