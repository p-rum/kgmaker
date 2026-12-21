# Record the merged JVM discovery verification gate

- Task: [T048-S09 / T048-R03 / T048-AC11](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff), integration checkpoint for [T046-S03 revision 7 / T046-AC09](../tasks/46_addTemplatesTestsAndTraceability.md#revision-7--jvm-test-discovery) and affected T046-AC03.
- Date: 2026-12-21.
- Base: actual main merge `8c6be70a21a058803712124fb28d50a34d6bebc5`.
- Delivery: documentation-only checkpoint; receipt PR pending independent review and merge.

## Problem and changes

The revision-7 specification requires the current classifier to be merged
before promoting the historical T046-S03 step verdict. PR #281 therefore
intentionally left T046-S03 MERGED/PARTIAL and current AC09 NOT_RUN until
its own product changes merged. The existing S16 verified-dependency gate
correctly refused to dispatch while either prerequisite was unmet.

[PR #281](https://github.com/p-rum/kgmaker/pull/281) is now merged. Its
[independent T045 verdict](https://github.com/p-rum/kgmaker/pull/281#pullrequestreview-6434707325)
was APPROVE on base `8c81aa04022481a41e19dd7e264de356f10572f7` and
head `f61d95302db1c6a86b12b2736a743aab7ad32934`, published as COMMENT
because GitHub disallows formal own-PR approval. The actual merge
`8c6be70a21a058803712124fb28d50a34d6bebc5` has those exact two parents
and its tree equals the approved head. Verified against local Git fetched
from origin/main, and the actual GitHub review.

The [step inventory](../production-analysis-progress.md#atomické-položky)
and [acceptance inventory](../acceptance-inventory.md#real-project-audit-criteria)
now record MERGED/VERIFIED_IN_SCOPE and current AC09 VERIFIED_IN_SCOPE,
respectively, binding both to this merged revision and approved head. They
retain the original merge, historical checks, and limitations.
[Change296](296_discoverJvmTestsByModule.md) gains an actual merge receipt
and retains all prior pre-merge evidence. The change index links both records.

No runtime code, packet schemas, CLI behavior, task IDs, prerequisite
definitions or target artifacts change. No new product result or overall
T046 certification is claimed. The scope is supported static JVM discovery,
module-specific framework selection, affected AC03 ambiguity and rejection
regressions, and the pinned source evidence. S16 and S17 remain distinct
unimplemented work; S16 still requires the host's current evidence review.

## Verified evidence

The exact integrated tested product tree
`c0b7301e00722ffe97b35f53b066995f61ec9d01` belongs to
`625b517ad1489738019e72ddbad08c15aa46abba` and remote product candidate
`f4a25aecd92176c5b5d627ad9c65a3553c5cb26e`. Only the three evidence
documents differ on the approved head; the merge tree equals that head.
The independent review records **74 focused PASS**, clean diff and no
unresolved review findings. It confirms 156 scoped PASS, 227 expanded PASS
with 14 SKIP and one expected XFAIL, 3358 full PASS with 1443 SKIP and one
expected XFAIL, the isolated pinned Petclinic Kotlin wheel citation with
graph fingerprint version 2, the 20-seed S14 pinned matrix PASS, and 62
pre-merge planner PASS. Exact commands, hashes and reasons for omitted
native/Windows checks are in [Change296](296_discoverJvmTestsByModule.md).
GitHub workflows were queued/pending at the independent review; no CI PASS
or real target JVM execution is inferred.

- **PASS**, isolated copies of the actual task specifications and inventories
  from the #281 merge and the proposed receipt; using the existing
  `kgmaker.completion.plan(root, jobs=32)` Python API, before/after:
  T046-S03 MERGED/PARTIAL to MERGED/VERIFIED_IN_SCOPE. T047-S16 previously
  had blocker `T046-S03: MERGED/PARTIAL; VERIFIED_IN_SCOPE required`;
  afterward its action is implement, blockers empty and present in dispatch.
  T047-S01 remains MERGED/PARTIAL (ordinary dependency), and T047-S17
  remains blocked by T047-S16 PLANNED/NOT_RUN. No work was dispatched or
  KGMAKER invoked on its own checkout. Serialized plan SHA-256 before
  `e0e6ebf6e6735edccac1c06345685243ea2b7211ad5c4fcd99f4ef3b1118f2d8`,
  after `379d96b447c285d83215c46bc064269457209f5f13f5765c486b81098d92b5a8`.
- **PASS**, `PYTHONPATH=src python -m pytest -q tests/test_completion.py tests/test_completion_handoff.py`
  — 62 PASS, 0 SKIP, 0 FAIL in 3.03 s, log SHA-256
  `05f09afe4595c778b5ed8b33387efd3522661b423efb611f8023accf4670eb6f`.
- **PASS**, all 10 newly added relative links and their anchors resolve;
  actual GitHub review anchor confirmed above; `git diff --check` passes.
  Product and tests are byte-identical to the merged base. Full product
  suite not rerun for this receipt (no product changes); previous product
  evidence is scoped as above. Independent receipt review remains pending.
