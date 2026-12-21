# Record the merged requirement amendment checkpoint

- Task: [T048-S09 / T048-R03 / T048-AC11](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff), integration checkpoint for [T051-S04 / T051-R06 / T051-AC06](../tasks/51_connectProjectWorkflows.md#t051-s04--amend-a-requirement-in-place).
- Date: 2026-12-21.
- Base: actual main merge `f6cbffa594290bac77a2a113dc6c8ed58b475c9c`.
- Delivery: documentation-only checkpoint; receipt PR pending independent review and merge.

## Actual merge and canonical records

The pre-merge S04 evidence correctly recorded PR_OPEN/VERIFIED_IN_SCOPE.
[PR #291](https://github.com/p-rum/kgmaker/pull/291) is now closed and
merged (2026-12-21 06:18:05 UTC). Its
[independent final T045 verdict](https://github.com/p-rum/kgmaker/pull/291#pullrequestreview-6435663828)
approved exact base `faf6a72ee015ad392745f0688f02221461f8aedd` and head
`fecfb14bd12ba4087d78910d66c7be66703d5766` (recorded as COMMENT because
GitHub prohibits formal own-PR approval). Actual main merge
`f6cbffa594290bac77a2a113dc6c8ed58b475c9c` has those exact parents and
tree `f89386758677386aadaae749ae9c410d7c3b9422`, identical to the approved
head. Verified from fetched origin/main, GitHub PR metadata and review.

The [step inventory](../production-analysis-progress.md#atomické-položky)
now records T051-S04 MERGED/VERIFIED_IN_SCOPE;
[T051-AC06](../acceptance-inventory.md#real-project-audit-criteria) binds
the existing scoped evidence to that actual merge. [Change305](305_amendWorkflowRequirements.md#actual-merge-receipt)
retains the historical candidate record and appends the actual receipt.
The S04 specification links the merged implementation and this checkpoint;
the change index includes this note. No product code, tests, schema,
CLI behavior, examples, or target artifact change. Other step and
acceptance rows, including the previously merged T043-S06 record, are
unchanged. All dependency definitions remain unchanged.

## Verified evidence and limits

The exact tested product `0ef7fe95e7b5745d1a7d8011be515815aec585e7`, tree
`9b9eb9e2de4c47a5eff241934f2bc70ea44bdde0`, differs from the approved
head only in eight documentation/evidence files. The final independent
review verified 3,463 full PASS, 1,444 SKIP and 1 expected XFAIL (raw exit 0);
340 targeted PASS and 1 SKIP; 63 planner tests PASS; and the installed
wheel quote-age regression (83 observed CLI steps, including actual
old-source boundary failure then corrected source PASS, stale approval
rejection and same task's final done status). The
[installed observations](../validation/t051-s04-requestRevisionEvidence.json)
retain the precise wheel SHA-256 and raw log digest. One stable task ID,
immutable original request/profile, append-only v4 history and source
decisions survive an explicit authorized amendment. Local actor claims
remain LOCAL_DECLARED rather than authenticated; only positively current
evidence is retained. The old source-current runner receipt, historical
packetless response, prior capture approval, relink attempt and stale
packet publication cannot authorize or overwrite the new revision.
No automated model or external system execution, S05 next-action
projection, S06 routing, S07 independent actual diff review, or
native compiler/runtime coverage is inferred.

At the 2026-12-21 06:19 UTC observation, the product
[Test run 50740134807](https://github.com/p-rum/kgmaker/actions/runs/50740134807)
had eight successful non-compiler jobs and compiler-workers pending.
The approved evidence head's
[Test run 50741625459](https://github.com/p-rum/kgmaker/actions/runs/50741625459)
had four successful jobs (Windows user install, rendering, Excel Ubuntu
and Gradle export), five still in progress (three Python jobs, Excel
Windows and compiler-workers). Its separate PR Review Agent run
[50741625483](https://github.com/p-rum/kgmaker/actions/runs/50741625483)
was in progress at the check. No overall hosted current-head CI PASS
is asserted. Exact mandatory local evidence and independent review
satisfy the T045 revision 2 gate; published CI limitations are retained.

## Receipt verification

- **PASS**: `kgmaker.completion.plan(root, jobs=32)` on two isolated
  copies of the current specifications and inventories before/after the
  proposed receipt (no KGMAKER invoked on its development checkout).
  All 154 item IDs, dependency, conditional dependency, verified dependency,
  owner and PR fields unchanged. Before: S04 PR_OPEN/VERIFIED_IN_SCOPE,
  resume, in dispatch; S05 and S07 blocked solely on S04. After: S04
  MERGED/VERIFIED_IN_SCOPE, none, absent from dispatch; S05 and S07
  remain PLANNED/NOT_RUN with action implement, no blockers, and
  both appear in dispatch. Other items' semantic fields unchanged.
  The T051 specification's seven fingerprint fields change solely
  because of its new documentation link. S18 remains eligible;
  bounded dispatch ordering changes accordingly. No work dispatched.
  Sorted indented serialized plan SHA-256 (UTF-8 with final LF):
  before `d5253bf2d0c65ffeaf1a9592cbf5a1982f9e33126b2961b1088f0510f4a7c148`,
  after `71ba0589024315e93afd9f0eb296a1f4209858f710cac5b0f04f1c85754d9b80`.
  Raw inventory fingerprints:
  before `26bb82186ad166a1379a322966dd995dc5beb244e15280d502340b7fe8e18db8`,
  after `1c0fa51a8a5f8eadae6ba82caad85eecc857369a3dc21bc4a902fff6862a1014`.
- **PASS**: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" ../testenv/bin/python -B -m pytest -p no:cacheprovider -q tests/test_completion.py tests/test_completion_handoff.py`
  — 63 PASS, 0 SKIP, 0 FAIL in 3.64 s, log SHA-256
  `c23c44f2669dd2a644757823c5094f56206958fbcd6acdec9f6145e1ac6478f8`.
- **PASS**: new relative links and their anchors resolve; live PR/review
  and workflow run references checked. `git diff --check` passes. Product
  and tests are byte-identical to actual main. Full product tests and
  installed-wheel smoke were not rerun for this docs-only receipt;
  exact prior evidence retains its scope.
- Numbering: main's greatest change note was 305. The live open PRs
  #290, #118 and #4 had no note above 305 (only legacy notes 1–3
  in #4). Number 306 is next; recheck prior to publication.
