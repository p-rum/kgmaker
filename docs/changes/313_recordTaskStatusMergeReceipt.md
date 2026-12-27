# Record the merged current-task continuation checkpoint

- Task: [T048-S09 / T048-R03 / T048-AC11](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff), integration checkpoint for [T051-S05 / T051-R07 / T051-AC07](../tasks/51_connectProjectWorkflows.md#t051-s05--show-one-current-task-and-next-action).
- Date: 2026-12-21.
- Base: actual merged main `afa3e938cbb84e822fbacd5b112faa73a98f79b4`.
- Delivery: documentation-only checkpoint. Receipt PR pending independent review and merge; no product or test changes.

## Actual merge and canonical records

[Change312](312_resumeCurrentTaskStatus.md) recorded PR_OPEN /
VERIFIED_IN_SCOPE for the read-only continuation projection.
[PR #298](https://github.com/p-rum/kgmaker/pull/298) is now closed and merged
(Git merge commit timestamp 2026-12-21 09:53:21 UTC). The
[independent final T045 APPROVE verdict](https://github.com/p-rum/kgmaker/pull/298#pullrequestreview-6438029191)
was recorded as a GitHub review COMMENT, not the formal APPROVED state,
because formal own-PR approval was unavailable. It binds exact base
`add218d4860224e571cedd3656a5bcdeb6a96bdf` and approved head
`d5f625b7b2576ae2be1dc462bbd708952132afc4`. Actual main merge
`afa3e938cbb84e822fbacd5b112faa73a98f79b4` has those exact parents and tree
`e9fd4d66bfdce980d59b9fd2cfcbdf9b96e8f615`, equal to the approved head.
Actual PR merged status, main and Git objects corroborate this receipt;
it does not treat an unmerged draft or test result as a merge.

The [step inventory](../production-analysis-progress.md#atomické-položky)
now records S05 MERGED / VERIFIED_IN_SCOPE with actual PR #298 and tested
product, merge/head identities. The [acceptance inventory](../acceptance-inventory.md#real-project-audit-criteria)
binds the same AC07 scope to the verified actual merge.
[Change312](312_resumeCurrentTaskStatus.md#actual-merge-receipt) retains its
historically correct pre-merge candidate and adds the actual receipt. The
[task's S05 section](../tasks/51_connectProjectWorkflows.md#t051-s05--show-one-current-task-and-next-action)
already links Change312 and the canonical acceptance row; the change index
links this receipt. T051's identity, specification content/revision,
dependencies and paths remain unchanged; no registry entry change is
needed. The README, workflow/CLI and installation guides, implementation
and tests remain unchanged; their scoped behavior was documented in Change312.

## Verified scope and remaining work

Exact previously tested integrated product
`d4aa4d4a7b99da3827e682926785cb46f263f23f` / tree
`e82e81fad998d9c0fb4dd5dc90cab7688d1a35ce` is byte-identical to frozen
local `191541bb36cc754b1de3c0aa37e499b4b2907e34` on actual base
`add218d4860224e571cedd3656a5bcdeb6a96bdf`. The approved head differs from
that product only in six documentation files. Full source-default 3,565
PASS / 1,446 SKIP / 1 expected XFAIL, final relevant native focus 364
PASS / 1 SKIP, actual installed wheel 7 PASS (including real Surefire),
and actual Maven reactor PASS are recorded with exact scope and provisioning
corrections in Change312.

AC07 establishes fresh-process text/JSON parity, an exact human-sourced
current answer and outstanding question owner, historical plan link reuse
without transferring old approvals, and explicit feature/test/snapshot
selection including stale/missing/conflicting evidence. The read-only
projection and its gates share one runner observation; actual persistence
independently rechecks it, as established by the saved-report deletion
regression. Installed reads on the existing isolated pinned Angular fixture
at the recorded PATH distinguish a current saved seven-test PASS from an
optional completed task without eligible execution; a changed PATH marks
the captured PASS stale. Both terminal tasks had no next action; no source,
journal or other recorded evidence files changed during the successful
read-only comparison. These results do not authorize a new test or
implementation on a real project. Conservative revalidation remains required
where graph/compiler freshness cannot be established; S06 routing, S07
actual-diff review, T061 release workflow and T048 overall handoff remain
separate. Local declarations and imported reports are not authenticated
independent authority.

At the actual merge observation the tested product
[Test run 50772355818](https://github.com/p-rum/kgmaker/actions/runs/50772355818)
had five of nine successes (Python 3.12/3.13, both Excel jobs and rendering);
compiler-workers and Windows user-install running, Python 3.11 and Gradle
queued. Final approved evidence-head CI was queued; no concrete hosted
failure was observed then. Under T045 revision 2 the required exact local
gates and independent verdict were completed with pending hosted limitations
retained. No full current-head hosted, broad native or unsupported-platform
matrix coverage is asserted.

## Receipt verification

- **PASS**: pure `kgmaker.completion.plan(root, jobs=32)` on isolated copies
  of the actual merged specifications and inventory before and after the
  proposed receipt; no management command on the KGMAKER checkout, no target
  writes and no work dispatched. All 154 IDs and dependency, conditional
  dependency, verification-dependency, specification path/fingerprint,
  owner, verification and PR fields unchanged. S05 delivery changes
  PR_OPEN → MERGED, action resume → none, priority 1 → 5, evidence records
  actual merge; verification remains VERIFIED_IN_SCOPE. S06's sole S05
  blocker is removed; S05 leaves dispatch and S06 enters dispatch. T061-S01
  loses only the S05 blocker and remains blocked on S07 PLANNED/NOT_RUN.
  All other item fields and dispatch ordering are preserved. Both isolated
  plans reproduce exactly with file SHA-256 unchanged. Sorted indented
  UTF-8 plan SHA-256 (final LF): before
  `ff6cbeb964318e74e9620f3748758c2ce8e982da90fd6c59ec4e1eb1f438a5d6`, after
  `2b90055a5c04e00815aff08332cd5ccfd24235e791b303f580a684c3f8c1c5bd`.
  Raw inventory fingerprints before
  `303ff232fc7bd1fddba3e0a31bd5ace45691d38db9a465bdf8f57f370d5523b8`, after
  `78142456b70989cd91c48e65b5674f7dd42217c0e663046da36803c8fd49824a`.
  Planner comparison log SHA-256
  `5e946fdc8fb12cd5208ed28827cfa8edbda896a88fdc48fcfe5609fc83e6698d`.
- **PASS**: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" ../testenv/bin/python -B -m pytest -p no:cacheprovider -q tests/test_completion.py tests/test_completion_handoff.py` — 63 PASS, 0 SKIP, 0 FAIL in 4.00 s, raw exit 0. Test log SHA-256 `d6c75653210bcef3c82b73cace91252a3bbcbd38811c52b40e1dccc9934c33af`.
- **PASS**: relative links and anchors, `git diff --check`, and product,
  tests and historical fixture evidence byte-identical to actual merged main.
  Full product, native and wheel suites are not rerun on this documentation-only
  checkpoint; the actual evidence and limitations are retained in Change312.
- Numbering: actual main's greatest change-note number is 312; reserved
  next number 313; repeat collision check against target and PRs before publishing.
