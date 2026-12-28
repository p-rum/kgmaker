# Change 387 — Preserve current graph read proof during migration

- Date: 2026-12-28
- Scope: T047-S18 and T047-AC18.
- Initial preparation base: #366, `5d68f4cefaaa2238281c865cdf67579e77af2e43`.
- Current verification base: #367, `c782eea071e9f0d2716c99b9f2898b2b4fe3aeef`.
- Tested source and regression tree: `4201802bfd4a941baaa6a65170c02ef4c51467c4`.

An explicit source-only scan records a proof for validated local queries.
Previously, running graph migrate on an unchanged v2 graph rewrote the
index and removed that proof. Search results stayed byte-identical, while
the next query went from zero extractions to one conservative extraction
because the proof was missing. The same rewrite occurred with --strict.

For an already supported schema, graph migrate now verifies that the observed
publication generation remains current and returns the existing PARTIAL JSON.
Normal mode exits 0 and strict mode exits 4. The index and its proof stay
unchanged. A concurrent or interrupted publication still fails closed.
Actual v1-to-v2 migration still uses the existing guarded writer, retaining
UNKNOWN freshness and legacy declaration IDs.

## Verification

- Exact old product source with the new regression: 3 failed and 3 passed, raw exit 1.
  Both v2 modes lost their read proof. In v3, the successful no-op rewrote the
  index even though its content digest stayed the same.
- Both the #366 preparation and the #367 candidate passed 19 focused tests
  with no skips and raw exit 0. They cover actual v1 conversion, v1/v2
  publication races, held-marker refusal, and existing validated reads
  after same-size source edits.
- The ordinary offline probe on #367 returned 0 for default migration and
  4 for strict migration. Both preserved the index SHA256, inode,
  modification time and read proof. Query stdout stayed byte-identical
  and all four reads used zero extractions.
- The complete cap-free standard suite on the #367 candidate ran all
  5,365 collected cases with the six existing installed-worker cases
  moved to the front. It recorded 3,875 PASS, 1,489 SKIP, one expected
  XFAIL, and raw exit 0. All 5,359 inherited case IDs kept their
  outcomes. Six migration cases passed, with two parameterizations
  replacing the previous single migration race case.
- Final independent review had status NOT_RUN when this evidence was
  recorded.

[T047-S18](../tasks/47_addReliableIncrementalContext.md#t047-s18--fast-reads-with-validated-freshness).
