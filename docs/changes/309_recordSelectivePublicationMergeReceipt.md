# Record the merged selective dependency publication checkpoint

- Task: [T048-S09 / T048-R03 / T048-AC11](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff), integration checkpoint for [T003-S10-W02 / W02-AC01–04](../tasks/T003-S10-02-reverseDependencyIndexes.md), parent T003-AC10.
- Date: 2026-12-21.
- Base: actual merged main `fd48e5dcdead13f8f24b5c9687894c5715b239b7`.
- Delivery: documentation-only checkpoint. Receipt PR is pending independent review and merge; no product or test change.

## Actual merge and canonical records

The previous [Change308](308_qualifyLocalDependencyPublication.md) correctly
recorded PR_OPEN / VERIFIED_IN_SCOPE for the bounded positive local write.
[PR #293](https://github.com/p-rum/kgmaker/pull/293) is now closed and merged
(2026-12-21 06:49:14 UTC). The [final independent T045 APPROVE verdict](https://github.com/p-rum/kgmaker/pull/293#pullrequestreview-6435969840)
was anchored to exact base `3e85406412ae9e84a1ac0436af7e9515b0f5bb0d`
and approved head `27210a3ff8c2b4745e39450c77e1bbf89a07ccdc`. Actual main
merge `fd48e5dcdead13f8f24b5c9687894c5715b239b7` has those exact parents
and tree `1697337f062822163cbc9e82e8c08ae5145c17f8`, identical to approved
head. This checkpoint binds the **actual merged generation**, not a draft.

The [step inventory](../production-analysis-progress.md#atomické-položky)
now records W02 MERGED / VERIFIED_IN_SCOPE and its actual PR #293 in the
canonical PR field. The [acceptance inventory](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy)
binds the existing exact AC01–04 scope to the actual merge. [Change308](308_qualifyLocalDependencyPublication.md#actual-w02-merge-receipt)
retains its historical candidate and adds the actual receipt; the task and
change index link the checkpoint. Prior merged read-only PARTIAL milestones
remain historical. T047-S18's actual merged receipt in Change308 is unchanged.
No dependency, owner, task identity, product, test, schema, CLI, example or
fixture is changed by this receipt.

## Verified scope and remaining work

The published product `a8eb7fb82a87e78532e8d394b0cc7e9d3d36a208` / tree
`89e53e37339018a240e0b300666089a08b2549d8` is byte-identical to tested local
`ccb6358d8b4c392644b860709953eaad1560ac5b` on that actual base. Approved
head differs only in eight documentation/evidence files. The exact integrated
3,511 full PASS / 1,446 SKIP / 1 expected XFAIL; 31 actual native PASS;
25 fresh installed-wheel PASS (all raw exit 0) remain recorded in Change308.
The [raw evidence](../validation/t003-s10-w02-localPublicationEvidence.json)
binds exact product/wheel SHA-256 and all 66 pinned installed warm processes
following second explicit scans of unchanged archived pins: zero extraction,
ordered stdout byte parity and unchanged target manifests. The actual positive
publication + S18 witness fixture uses an OpenAPI transition separately.
The shared host is not the W06 reference host. The documented product hosted
CI observation (06:44 UTC, Gradle/rendering green, other seven pending) is
supplementary under T045 revision 2, not an all-current-CI PASS claim.

Local positive historical compiler callers, Flyway/schema and OpenAPI/contract
projections plus captured exact direct/inherited feature receipt evidence are
qualified against the previous generation during the existing atomic local
write. Retire stale captured compiler authority, preserve independently
content-verified contexts, reject stale historical projections and late raw
input changes; malformed optional history cannot be current authority.
The previous graph SHA and replacement logical fingerprint identify the
historical event. Later unchanged graph/receipt history is not a freshness
proof; raw-only receipt details and captured receipt set are bounded, and new
concurrent receipts outside that set still require live validation. This is
selective **positive evidence invalidation**, not selective parsing, compiler
replay or automatic feature revision. Negative lookup W03, full/incremental
parity W04, selective feature revise W05, recovery W06 and cross-workspace
qualification remain separate. T003-AC10 is not closed by this receipt.

## Receipt verification

- **PASS**: pure `kgmaker.completion.plan(root, jobs=32)` on isolated copies
  of the actual merged specifications/inventory before and after this receipt
  (no product indexing or completion operation in KGMAKER development checkout).
  All 154 IDs, dependency/conditional/verified-dependency lists, owners and
  spec paths unchanged. W02 changes only own delivery PR_OPEN → MERGED,
  verification remains VERIFIED_IN_SCOPE, action resume → none, leaves dispatch;
  its PR list appends #293, evidence gets the actual merge, and its own spec
  fingerprint changes only from the new receipt link. W03 stays PLANNED / NOT_RUN
  with action implement; verified dependency blocker
  `T003-S10-W02: PR_OPEN/VERIFIED_IN_SCOPE` becomes empty and W03 enters dispatch.
  W04 and W05 retain W03 and W04 blockers respectively; T003-S11-W05/W07 lose
  only the direct W02 blocker and retain other prerequisites. T047-S03 remains
  shared, PARTIAL under W02 owner; its independent criteria do not change. All
  unrelated delivery, verification, priority, action, evidence and PR fields
  unchanged. No work dispatched. Sorted indented serialized plan SHA-256
  (UTF-8 with final LF): before
  `45c07366610e11d895ac2cfc7ca359e425a8963b384ac9ef77cb3609a942101d`, after
  `69be79f089694e04eb445437cae52d8ed1cc7fa3b79a4ceede37a008617d73eb`.
  Raw inventory fingerprints before
  `d5f9c07a33d7ef854959c7115842ca45e1d65983e8d6685c11d33c52c975a486`, after
  `3e0fb89b15452a7dc7e896ae5e3f78e6724afea37960288844ae49661f3c8abf`.
- **PASS**: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" ../testenv/bin/python -B -m pytest -p no:cacheprovider -q tests/test_completion.py tests/test_completion_handoff.py` — 63 PASS, 0 SKIP, 0 FAIL in 3.56 s, raw exit 0. Test log SHA-256 `62bd3afa9e48c0ae80413a1dfbc50d5b7c8c39960dc1dc6a94ee0b7bcbf8e45c`; isolated planner comparison log SHA-256 `6d8a99d3cc2739ce028a6b208e8e51c02a2dc296d9a757825700eca35eb9b387`.
- **PASS**: links and `git diff --check`; product/tests byte-identical to
  actual merge. Full product, native and wheel suites are not rerun on this
  docs-only checkpoint; prior exact evidence remains bounded.
- Numbering: actual main's greatest change-note number is 308; next reserved
  number 309, recheck prior to publication.
