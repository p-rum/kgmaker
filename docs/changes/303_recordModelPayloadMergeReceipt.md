# Record the merged model payload checkpoint

- Task: [T048-S09 / T048-R03 / T048-AC11](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff), integration checkpoint for [T047-S17 / T047-R17 / T047-AC17](../tasks/47_addReliableIncrementalContext.md#t047-s17--separate-audit-inventory-from-the-model-budget).
- Date: 2026-12-21.
- Base: actual main merge `fe593b9cb2fbb44988f1b2fae84cb58863c4ced5`.
- Delivery: documentation-only checkpoint; receipt PR pending independent review and merge.

## Problem and changes

The pre-merge S17 verification correctly recorded PR_OPEN/VERIFIED_IN_SCOPE.
[PR #287](https://github.com/p-rum/kgmaker/pull/287) has now merged.
The [independent T045 verdict](https://github.com/p-rum/kgmaker/pull/287#pullrequestreview-6435333130)
approved exact base `b1803e7927bacf482b6c88270498451b0deea30d` and head
`8209d71459ee07456b445fe238aa27ad14fff453` (published as COMMENT because
GitHub disallows formal own-PR approval). The actual merge
`fe593b9cb2fbb44988f1b2fae84cb58863c4ced5` has those exact parents and its
tree `c62f6119265af71204ed4dea25d4f0b764182bf2` equals the approved head.
Confirmed from fetched origin/main and the actual GitHub review.

The [step inventory](../production-analysis-progress.md#atomické-položky)
now records S17 MERGED/VERIFIED_IN_SCOPE and the
[acceptance inventory](../acceptance-inventory.md#real-project-audit-criteria)
binds AC17 to the merged revision without broadening its evidence.
[Change302](302_boundModelPayload.md) records the dated actual merge receipt;
the change index links this record. All other items, prior S14/S15/S16
evidence and dependency declarations are unchanged. No product code,
tests, schema, CLI behavior or target artifact changes. This is the
T048 human priority handoff checkpoint, not a new planner prerequisite.

## Verified evidence and limits

Exact tested product `fb24c77f369d245d3d08e5fc9f063a498dabf083`, tree
`87aac79bf00e1c59eea7b3007fa30d1578e0d8be`, differs from the approved
head only in five documentary evidence files. The independent review
records 166 PASS, 1 SKIP, 18 subtests, clean diff and link checks. It confirms
3385 full PASS, 1444 SKIP, 1 expected XFAIL; supplementary real JVM 3 PASS;
and all four exact installed-wheel SOURCE_ONLY pinned captures and two
8k read-only identical reopens. The actual named byte estimator
`utf8-json-ceil4-v1` measures the final emitted JSON plus LF; it is not a
model tokenizer. The [recorded pinned evidence](../validation/t047-s17-modelPayloadEvidence.json)
verifies exact required role source citations, source hashes and bindings,
independent inventory/payload/template digests and local addressability.

| Pinned target | Budget | Exact rendered bytes | Estimated tokens |
|---|---:|---:|---:|
| Kotlin Petclinic | 8000 | 31853 | 7964 |
| Kotlin Petclinic | 64000 | 125924 | 31481 |
| Spring Kafka | 8000 | 31832 | 7958 |
| Spring Kafka | 64000 | 255732 | 63933 |

Both 8k captures contain implementation and caller plus separately cited
relevant tests, identical required role selections at 64k, and no target
build, tests or runtime execution. Legacy read compatibility, budget
underflow without mutation and stale-evidence rejection retain the scope and
limitations described in [Change302](302_boundModelPayload.md). No new guard
extraction, comprehensive runtime/availability proof, actual model dispatch
or controlled S18/W06 performance evidence is inferred.

Historical hosted Python 3.12 job 156553560709 on the original S17 head
failed exactly two old budget-contract tests (3381 PASS, 1443 SKIP, 1
expected XFAIL); both corrected and independently rerun. The corrected
product's eight non-compiler [Test jobs](https://github.com/p-rum/kgmaker/actions/runs/50735151964)
and [PR Review Agent Test Status](https://github.com/p-rum/kgmaker/actions/runs/50735152054)
passed, confirmed by the independent review. Broader compiler-worker and
final docs-head CI were pending at review; no overall current-head CI PASS
is claimed. Historical CI limitations in Change302 remain intact.

**Later #285 corrective CI update (observed 2026-12-21 05:40:21 UTC):**
all nine jobs of [run 50729986850](https://github.com/p-rum/kgmaker/actions/runs/50729986850)
are completed/successful, including [compiler-workers job 156541424997](https://github.com/p-rum/kgmaker/actions/runs/50729986850/job/156541424997),
whose verified log records 1457 PASS, 1 SKIP in 2477.29 s. This confirms
the five historical pre-#285 native failures corrected on that exact
corrective revision; historical failing jobs remain FAIL. Compiler-worker
runs for #284, #286 and #287 remain pending at this observation, not
certified by the #285 result.

- **PASS**, isolated copies of merged task specifications and inventories,
  before and after the proposed receipt, using the existing
  `kgmaker.completion.plan(root, jobs=32)` API. Before S17 was
  PR_OPEN/VERIFIED_IN_SCOPE with action resume and in dispatch. After,
  S17 is MERGED/VERIFIED_IN_SCOPE with action none and absent from dispatch.
  All other items, including S14–S16 and S18/S19, and all dependencies are
  identical. No direct hard downstream S17 dependency is added; the T048
  human priority checkpoint is recorded. No work dispatched and no KGMAKER
  invoked on its own checkout. Serialized plan SHA-256 before
  `a3edebf4a0444d787785e9be23380533f1134b1102c42f8ba8b9b77e07a7f0c6`,
  after `64fb222ed660a6ae0a9bd59d514b041fc4c01248719fca0f3bf0bd8381ab7b97`.
- **PASS**, `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m pytest -p no:cacheprovider -q tests/test_completion.py tests/test_completion_handoff.py`
  — 63 PASS, 0 SKIP, 0 FAIL in 3.80 s; log SHA-256
  `e6f7fca6ca246039340a764d3939b7e64249edf730bcd4b194d871a1d36b0c4c`.
- **PASS**, all 10 newly added relative links and their anchors resolve;
  actual GitHub review anchor confirmed above. `git diff --check` passes.
  Product and tests are byte-identical to the merged base. The full product
  suite was not rerun for this docs-only checkpoint; prior product results
  retain their exact scope.
