# Record the merged negative lookup scope checkpoint

- Task: [T048-S09 / T048-R03 / T048-AC11](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff), integration checkpoint for [T003-S10-W03 / W03-AC01–04](../tasks/T003-S10-03-negativeLookupInvalidation.md), parent T003-AC10.
- Date: 2026-12-21.
- Base: actual merged main `b08030db3c14daa15cbb217186234537dbe0ef4b`.
- Delivery: documentation-only checkpoint. Receipt PR pending independent review and merge; no product/test changes.

## Actual merge and canonical records

[Change314](314_qualifyNegativeLookupScope.md) recorded PR_OPEN /
VERIFIED_IN_SCOPE for the bounded applied local negative lookup membership
contract. [PR #297](https://github.com/p-rum/kgmaker/pull/297) is now closed
and merged (Git merge timestamp 2026-12-21 10:04:10 UTC).
The [independent final T045 APPROVE verdict](https://github.com/p-rum/kgmaker/pull/297#pullrequestreview-6438170654)
was recorded as a GitHub review COMMENT, not the formal APPROVED state,
because formal own-PR approval was unavailable. It binds exact base
`31236a12caafd9b655553b0eb6a97ac46864b372` and approved head
`bc18c3c23cffe6a02c0e8a1c35341dd58dfa3ffd`. Actual main merge
`b08030db3c14daa15cbb217186234537dbe0ef4b` has those exact parents and tree
`f7efb8e9423e0a01c3f8de083ee7e71512cff4e6`, equal to approved head.
Actual PR merged status, main and Git objects corroborate this receipt;
it does not treat an unmerged draft or test result as a merge.

The [step inventory](../production-analysis-progress.md#atomické-položky)
and [acceptance inventory](../acceptance-inventory.md#t003-s10-w03--bounded-complete-local-negative-lookup-membership)
now bind the existing W03 AC01–04 scope and canonical PR #297 to actual
MERGED / VERIFIED_IN_SCOPE delivery. [Change314](314_qualifyNegativeLookupScope.md#actual-w03-merge-receipt)
preserves its dated candidate and links this actual receipt. The original
[task](../tasks/T003-S10-03-negativeLookupInvalidation.md) remains a
specification and links the delivery evidence. The note index records
this receipt. No task identity, dependency, owner, product, worker, test,
schema, CLI, fixture or example is changed.

## Verified scope and remaining work

Actual product `4bc2dcbb4f63683f8e14029c7f3104f3ae793111` / tree
`4e36bd37c3186a702a812b7c32859fe47e687ac0` is byte-identical to local tested
`e5baeaf6d2a45ccd189f1f58307b95b272f3209c` on actual base above. Approved
head differs from published product only in the four documentation
acceptance/receipt-preparation files. The [exact integrated evidence](314_qualifyNegativeLookupScope.md#actual-current-base-and-complete-product-equivalence-gate)
records the full 3,590 PASS / 1,446 SKIP / 1 expected XFAIL (exit 0) on
provisional product `2210d0a365aef04dbfdde5a202aa6fc4113740db`
whose full tracked product/test files are identical to the actual product:
all 1,083 other blob/mode entries unchanged, excluding only seven
S05 documentation metadata files; the changed documentation inventory was
independently checked. The actual current-base source focus had 259 PASS /
2 optional SKIP / 207 deselected (exit 0); both optional compiler query skips
rerun with real JDK/TypeScript passed (2 PASS), and real W02 publication
regressions 3 PASS with no skips. Fresh installed 25 PASS on the identical
provisional product (all 128 tracked Python modules byte-identical), current
completion/handoff 63 PASS, post-acceptance documentation completion/handoff
63 PASS; no hosted CI PASS is implied. At merge both product and final head
hosted Test workflows had all nine jobs queued; no concrete hosted failure
observed, hosted checks remain unverified under T045 revision 2.

A complete applied local NOT_FOUND_IN_SCOPE input is conservatively stale
when a supported new source is admitted into its exact captured inventory:
the valid immutable packet/receipt, explicit search fingerprint and graph
selection, exact path and newly observed raw bytes form a bounded historical
membership reason. Local scan and changed-source hook-context preserve
receipt and caller bytes; cold/full and incremental logical fingerprints
agree for the fixture. The final ordinary source-inventory guard detects
late membership or byte drift and preserves the previous generation.
Malformed or incomplete receipts and malformed optional history, unsupported
or unadmitted sources, ambiguity and unknown inputs cannot create stronger
availability or compiler authority. Graph v1/v2/v3 remain readable and
history does not alter logical graph identity. The report retains PARTIAL
coverage; negative availability is not symbol discovery, compiler
resolution, selective parsing, auto-revision, or a completeness claim.

This completes the direct W03 dependency for W04 (which still has its own
filesystem mutation and parity acceptance). Shared T047-S04 stays
PLANNED / NOT_RUN for its independent broader explicit compiler refresh,
resolver-realm/symbol/contract negative lookups, dirty closure, caller
re-resolution and cross-repository revalidation. Only the local applied
inventory membership and offline guard slice is evidenced by W03; no
duplicate delivery or broader T047-AC04 verification is claimed.
T003-AC10 remains PARTIAL; later W04, W05, W06, project matrix and
cross-repository work keep independent acceptance.

## Receipt verification

- **PASS**: pure `kgmaker.completion.plan(root, jobs=32)` on isolated copies
  of the actual merged specifications and inventory before and after the
  receipt (no product indexing or completion operation on the KGMAKER
  development checkout). All 154 IDs, declared/conditional/verified
  dependencies, owners and spec paths unchanged. W03 changes only its own
  PR_OPEN → MERGED while verification remains VERIFIED_IN_SCOPE, action
  resume → none and its dispatch slot is vacated; its canonical PR #297
  remains unchanged, evidence gains actual merge/approved head and its own
  spec fingerprint changes solely from the receipt link. W04 loses the
  direct `T003-S10-W03: PR_OPEN/VERIFIED_IN_SCOPE` blocker, remains
  PLANNED/NOT_RUN with action implement and enters dispatch. T003-S11-W05
  and W07 lose only their same direct W03 blocker, retaining their remaining
  W04/W05 and, for W07, S11-W06 prerequisites. T047-S04 stays
  PLANNED/NOT_RUN with shared local upstream owner W03; no separate
  acceptance is promoted. Every other delivery, verification, priority,
  action, evidence, PR and specification fingerprint unchanged. No work
  dispatched. Sorted indented serialized plan SHA-256 (UTF-8 with final LF):
  before `915fc10d883ebfb282b1b3080a33df0b5ebcb00886d9e62448a9d73e01a3e9b4`,
  after `bc37289889c33b9b76955257ebdbe489f4251534f926a520536500c7585f263d`.
  Raw inventory fingerprints before
  `52465b5c0a66bd0a87626a7987b0c2a62c318f8d3f3018919d78516b0a6d8901`,
  after `d7fdf03da2db1f743da56b5ff9c10268cd5e564291ec951714e60700cfb42c8e`.
- **PASS**: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" ../testenv/bin/python -B -m pytest -p no:cacheprovider -q tests/test_completion.py tests/test_completion_handoff.py`
  — 63 PASS, 0 SKIP, 0 FAIL in 3.99 s, raw exit 0. Test log SHA-256
  `4e44718ebe995c2d57abc37a2019155702fdccc85a47f2ffa8aee1177524a692`;
  isolated plan comparison log SHA-256
  `4b788d6b889cdb2ff4d4a16b7e0044b62eb1c1cea889d5b0ffbadc0734cfd2a5`.
- **PASS**: links and `git diff --check`; product/tests byte-identical to
  actual merge. Full product/native/installed suites are not rerun on this
  documentation-only checkpoint; exact prior evidence remains bounded.
- Numbering: actual main's greatest change note number is 314; next
  reserved number 315, recheck before publication.
