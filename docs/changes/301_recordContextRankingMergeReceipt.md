# Record the merged context ranking checkpoint

- Task: [T048-S09 / T048-R03 / T048-AC11](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff), integration checkpoint for [T047-S16 / T047-AC16](../tasks/47_addReliableIncrementalContext.md#t047-s16--consistent-source-and-test-selection).
- Date: 2026-12-21.
- Base: actual main merge `3ec515fd12769e8e649fcf17ce7e3fac1eafb13f`.
- Delivery: documentation-only checkpoint; receipt PR pending independent review and merge.

## Problem and changes

The pre-merge S16 evidence correctly recorded PR_OPEN/VERIFIED_IN_SCOPE.
[PR #284](https://github.com/p-rum/kgmaker/pull/284) has now merged.
Its [independent T045 verdict](https://github.com/p-rum/kgmaker/pull/284#pullrequestreview-6435009195)
approved base `bcb39b5e5e58ee4a91ff95efadb90e4a1d619c39` and head
`4bf477f036e521c45a6f9434d35c248dd33c9eb9` (published as COMMENT because
GitHub disallows formal own-PR approval). The actual merge
`3ec515fd12769e8e649fcf17ce7e3fac1eafb13f` has those exact parents and its
tree `fb202a2e9400fa3942cdf07621cb96d311a868a7` equals the approved head.
Confirmed from fetched origin/main and the actual GitHub review.

The [step inventory](../production-analysis-progress.md#atomické-položky)
now records S16 MERGED/VERIFIED_IN_SCOPE and the
[acceptance inventory](../acceptance-inventory.md#real-project-audit-criteria)
binds AC16 to the actual merge while retaining its existing scope.
[Change299](299_unifyContextRanking.md) records a dated actual receipt
without changing historical evidence, and the change index links this record.
S14 and S15 retain their existing evidence and delivery. No other item,
prerequisite definition, product code, test, schema, or artifact changes.
The existing S17 dependency gate can now use S16 when this receipt is merged;
this does not implement S17 or its payload contract.

## Verified evidence and limits

The exact integrated product `54e3da59` (local tested commit `1c8a9338`,
tree `a75e3b00a9476eb36ff3a31b3867b7574fcbed3b`) differs from the approved
head only in documentary evidence. The independent review records 89
focused PASS, 41 added links/anchors verified and clean diff. It confirms
3377 full PASS/1444 SKIP/1 expected XFAIL, 240 K1/K2 native PASS, 5 actual
TypeScript/React PASS (including the five prior native integration
failures corrected after #285), a matching archived wheel, exact worker
digests, and repeated same-scope pinned source evidence. The frozen oracle
and [ranked IDs and reasons](../validation/t047-s16-integratedRankingEvidence.json)
show Kafka precision@5 0.4 to 1.0 and Kotlin Petclinic 0.0/0.2 to 0.4 across
store/context/task; actual feature symbol ranking 1.0/0.4 before budget.
The separate [native Java navigation probe](../validation/t047-s16-integratedNativeNavigation.json)
records a SYMBOL_RESOLVED caller in a PARTIAL BUILD_IMPORT capture.
Kotlin SOURCE_ONLY name-match remains distinct. Exact commands and omitted
toolchain cases are recorded in [Change299](299_unifyContextRanking.md).
Actual feature 8,000-token optional excerpts remain zero; S17 owns budget
rendering, not claimed as AC16. No runtime execution, wider native
certification or CI PASS is inferred. CI was queued/in progress at review.

- **PASS**, isolated copies of current merged task specifications and inventories
  before/after the proposed receipt, using the existing
  `kgmaker.completion.plan(root, jobs=32)` API. Before, T047-S17 had blocker
  `T047-S16: PR_OPEN/VERIFIED_IN_SCOPE`; after, S14 and S16 are both
  MERGED/VERIFIED_IN_SCOPE and S17's action is implement, blockers empty,
  present in dispatch. S14/S15 records and all prerequisite definitions
  unchanged; every other item except S16/S17 remains identical.
  No work dispatched and no KGMAKER invoked on its own checkout.
  Serialized plan SHA-256 before
  `32fb36af11584e5cfb614082ced91fc32b173c5a43954ceb3a30c12289de0068`,
  after `b2e365f9ee41a0adaae3f83440a38e43007d6e6127b1a129ff88ddf3cd0ed1dc`.
- **PASS**, `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m pytest -p no:cacheprovider -q tests/test_completion.py tests/test_completion_handoff.py`
  — 62 PASS, 0 SKIP, 0 FAIL in 3.02 s; log SHA-256
  `1b22b3bee59d7e07ef93da15be924307ea7c02fdc6234efb02de4d0010e1cd18`.
- **PASS**, all 11 newly added relative links and their anchors resolve;
  actual GitHub review anchor confirmed above. `git diff --check` passes.
  Product and tests are byte-identical to the merged base. Full product
  suite not rerun for this receipt (no product changes); current scoped
  evidence remains as above.

### Historical CI clarification

The compiler-workers job on the earlier #281 head completed after the
later #285 corrective merge: [job 156527111626, run 50725448571](https://github.com/p-rum/kgmaker/actions/runs/50725448571/job/156527111626).
It reported the same five pre-correction failures, 1452 PASS and 1 SKIP;
this is a historical FAIL, not a green CI claim. The exact #284 integrated
product qualification above rechecked all five affected cases after #285
(240 JVM PASS, 5 TS/React PASS). No additional failure was identified in
that historical job. New current-head CI completion is not claimed.
