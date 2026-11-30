# Response to initial implementation review

Reviewed commit: c4a742999ea061837266ae27f4043c0618b4a46d.
All six findings accepted. The lcls2 patch remains unchanged at
4b9bd37e3bf90dbf4825949ff3a16505239ba4d6.

| Finding | Response |
| --- | --- |
| R1-F1 | Fixed: all prepared-profile artifact hashes must appear in indexed bundle/evidence files; runtime receipts must match the exact side-specific prepared hash. Tests cover swapped adapters and substituted same-commit receipts, including when the original receipt remains elsewhere. |
| R1-F2 | Fixed: small synthetic legacy repository exercises complete check/import/replay paths and rejects schema, coverage, mapping, mode/blob, inventory, placement and replay corruption. No generic infrastructure added. |
| R1-F3 | Fixed interim rule: README links the exact updated lcls2 handoff commit, names its task branch, disclaims merge, and prohibits following the old publication handoff before adoption. The selected GitHub origin will be connected once the user answers the pending owner/visibility question; no remote creation or publication before that answer. |
| R1-F4 | Fixed: evidence directory must match its complete inventory; unexpected campaign-root files are rejected. Added rejection tests. |
| R1-F5 | Clarified: harness H and source-origin mapping are reviewer-checked source provenance. Offline checks verify declared pin formats and prepared-byte identities, not remote source membership. |
| R1-F6 | Fixed required part: CI explicitly selects Python 3.11 with setup-python. Action tag pinning remains conventional checkout@v4/setup-python@v5; immutable action-SHA pinning is deferred as a non-blocking hardening choice. |

The initial clean detached checkout also passed the 11 tests and full replay;
this was completed after round-one context preparation. Revised checks now have
31 tests. No archived bytes or measured values were changed.
