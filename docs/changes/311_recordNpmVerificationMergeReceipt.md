# Record the merged approved Angular/Vitest verification checkpoint

- Task: [T048-S09 / T048-R03 / T048-AC11](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff), integration checkpoint for [T047-S19 / T047-R19 / T047-AC19](../tasks/47_addReliableIncrementalContext.md#t047-s19--captured-npm-and-vitest-runs).
- Date: 2026-12-21.
- Base: actual merged main `e7dc30467f7b81acc86c151f87923513c06f325c`.
- Delivery: documentation-only checkpoint. Receipt PR pending independent review and merge; no product or test changes.

## Actual merge and canonical records

[Change310](310_captureApprovedNpmVerification.md) correctly recorded
PR_OPEN / VERIFIED_IN_SCOPE for the constrained, source-bound npm capture.
[PR #295](https://github.com/p-rum/kgmaker/pull/295) is now closed and merged
(2026-12-21 09:34:54 UTC according to PR metadata; Git merge commit timestamp
09:34:53 UTC). The [independent final T045 APPROVE verdict](https://github.com/p-rum/kgmaker/pull/295#pullrequestreview-6437785910)
was recorded as a GitHub review COMMENT, not the formal APPROVED state,
and bound to exact base `b251e8e209a562ed8240b90646ff1b01fbd049ed` and
approved head `0b1c409af2cdc4212da388c05c321ce4f452c990`. Actual main merge
`e7dc30467f7b81acc86c151f87923513c06f325c` has those exact parents and tree
`e950fa8a750c6d32cce0932a33fab79da23f2afd`, identical to the approved head.
The Git objects, actual main and PR/review metadata corroborate this receipt;
it binds the **actual merged generation**, not a draft or an unmerged candidate.

The [step inventory](../production-analysis-progress.md#atomické-položky)
records S19 MERGED / VERIFIED_IN_SCOPE and its actual PR #295 in the
canonical field, with the original tested product and actual merge/head.
The [acceptance inventory](../acceptance-inventory.md#real-project-audit-criteria)
now binds the same exact AC19 scope to the actual merge. [Change310](310_captureApprovedNpmVerification.md#actual-merge-receipt)
retains its historically correct pre-merge candidate and adds the actual
receipt. The [task's S19 section](../tasks/47_addReliableIncrementalContext.md#t047-s19--captured-npm-and-vitest-runs)
and [change index](README.md) link the new checkpoint. T047's identity,
revision, dependency declarations and specification paths remain unchanged;
no registry entry change is needed. The existing README, workflow/CLI and
architecture/compiler guides, examples, schema, implementation and tests
are unchanged; their scoped behavior was documented in Change310.

## Verified scope and remaining work

Exact previously tested product `b2c8e5fbd1ef276ff9de00da58729c55deedf206` /
tree `1b1301788bad67fdcec2073dbecb84d4e7c75f1e` is byte-identical to frozen
local `664d0f92853b61ca4b0d10d640f609892dee77e2` on the actual base.
The approved head differs from that product only in five documentation and
synthetic-fixture evidence files. The [sanitized actual pinned observations](../validation/t047-s19-vitestEvidence.json)
(SHA-256 `7e2845f881f61dd57c85990b482278cc90eb49b7b2f4d5df2631ddd33eb9bb27`)
bind the wheel, exact distinct approved-plan/receipt identities and case
outcomes. On the prepared installed wheel and actual pinned Angular checkout,
the six original cases passed, the seventh decoded query test alone failed,
value-only encoding plus the missing-value case produced seven passes, and
the retained source revision required a fourth distinct seven-pass run.
Each receipt was RUNNER_CAPTURED and CURRENT at its own capture; previous
reports did not substitute for the latest result. Stale source, spec, script
and configuration edits rejected both handoff transition and direct save;
required handoff succeeded only after the rerun. Policy-off no-run completion
remained visibly UNVERIFIED. Local fixture consent was explicitly simulated;
actual test execution is real, but this is not authenticated human identity.

The full 3,559 PASS / 1,446 SKIP / 1 expected XFAIL, focused 123 PASS / 3 SKIP,
actual Maven Surefire and reactor tests both PASS, installed 48 PASS, and four
real Angular outcomes remain recorded in Change310. A second full JDK was
unavailable; no broad native/runtime/unsupported-platform matrix coverage
is inferred. Approved plans are detached from caller-owned mutable input,
consent and tool identity are rechecked at each bounded launch, and only
eligible current local evidence qualifies. The constrained `LOCAL_TRUSTED`
execution snapshot is not a security sandbox; arbitrary npm scripts,
unsupported runners/platforms and unauthenticated grants are not certified.
Existing external/imported/declared-result distinctions, conservative freshness
and optional default policy remain intact. S07 actual diff review, T048 overall
handoff and adjacent work items retain their independent scope.

At the actual merge observation the tested product hosted CI had eight of
nine jobs successful, compiler-workers pending. The final approved evidence
head's hosted CI was queued; no concrete CI failure was observed then.
There is no claim of an all-current-head hosted CI PASS or broader native
coverage. Under T045 revision 2 the mandatory exact local gates and independent
verdict were completed, with pending hosted CI limitations retained.

## Receipt verification

- **PASS**: pure `kgmaker.completion.plan(root, jobs=32)` on two isolated copies
  of the actual merged specifications and inventory before and after the
  proposed receipt; no KGMAKER management operation on its development
  checkout, no target writes and no work dispatched. All 154 IDs and
  dependency, conditional dependency, verified-dependency, specification path,
  owner, verification and PR fields unchanged. S19 delivery changes only
  PR_OPEN → MERGED, action resume → none, priority 1 → 5, evidence now
  records the actual merge, verification stays VERIFIED_IN_SCOPE, and it
  leaves dispatch. There are no direct, conditional or verified-dependency
  consumers of S19 in this inventory. The released bounded dispatch slot
  admits T003-S08-W03; all prior other dispatch ordering and blockers remain
  unchanged. S19 and the other 18 T047 item specification fingerprints
  change only because of the new reciprocal evidence links in the shared
  specification. All unrelated semantic fields remain exactly unchanged.
  Sorted indented serialized plan SHA-256 (UTF-8 with final LF): before
  `48c883072642633dfdddfe8cd753a4594e35406768a1a3e14336f4cc78a8816b`, after
  `b09ae919e0eee51e10ec75b84897419dbdc9ac934204fb4c6380031aa9245c50`.
  Raw inventory fingerprints before
  `cc8659d52deeeb9c8933f0c9cea972d621311c362a937911f8894897d0be0e5c`, after
  `675a43925a0134ae156615729fe6fdb478c4201140c1b87d9ee08a4622a8bd09`.
  Planner comparison log SHA-256
  `a595ab86465fdc37f48190363796e0e9bd2de418feb70337ffd6019587a50e16`.
- **PASS**: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" ../testenv/bin/python -B -m pytest -p no:cacheprovider -q tests/test_completion.py tests/test_completion_handoff.py`
  — 63 PASS, 0 SKIP, 0 FAIL in 4.10 s, raw exit 0. Test log SHA-256
  `234dd4dcda08d6dd23806db4aef129cbeee3219bf7ffef7639e26ea7355f7745`.
- **PASS**: new relative links and anchors, `git diff --check`, and product,
  tests and historical fixture evidence byte-identical to actual merged main.
  Full product, native and wheel suites are not rerun on this documentation-only
  checkpoint; the actual evidence and limitations are retained in Change310.
- Numbering: actual main's greatest change-note number is 310; next reserved
  number 311, recheck current main and open PRs before publication.
