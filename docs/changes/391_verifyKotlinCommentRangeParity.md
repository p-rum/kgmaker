# Change 391 — Verify Kotlin comment-range publication parity

- Date: 2026-12-28
- Scope: `T047-S06`, `T047-AC02`, `T047-AC06`, `T003-S10-W04-AC01` and `T003-S10-W04-AC04`
- Actual base: #371, `3d2f54ed12acbdce2bb43c72c292ad3e7b0feabf`
- Tested source and regression tree: `41abdc6d0c839ded7831a4e8d4532220ab8a70c0`
- Verification: PARTIAL

The existing [cold compiler oracle](../../tests/test_symbol_identity.py)
checks the logical identities and shifted line numbers of two Kotlin overloads
with publication disabled. The new [persisted fixture](../../tests/test_incremental_equivalence.py)
uses one production source set and inserts `// comment` with an LF before
`package`. The target file uses explicit ASCII and LF bytes in both independent
checkouts. The declaration, control and callers otherwise keep their source.

A worker-prohibited `update --no-docs` retires the original context as `STALE`
with `STALE_COMPILER_CONTEXT`. The published offline graph cannot select it or
retain its active symbols, calls, CFGs or edges. Explicit JVM inspection then
selects a fresh context. Both backends keep the independent expected Kotlin
logical key and move the `score` declaration by 11 bytes and one line. The
columns and declaration bytes in the captured range are unchanged. The two
unchanged call ranges still resolve to `score` and the separate `stable`
control. The fixture checks duplicate node and edge records and dangling
endpoints. Its independently scanned and refreshed checkout at the same absolute
path yields the same canonical public graph after excluding the generation time.

## Cloud verification

- Native selector `tests/test_incremental_equivalence.py::test_s06_native_kotlin_comment_shift_matches_independent_clean_oracle`:
  K1 and K2 both PASS, 0 SKIP. CPython 3.13.18, pytest 8.3.4, Javac 21.0.6
  and pinned Kotlin 2.1.10 workers. Required-worker flags and zero capabilities
  were checked. Pytest, the direct child and launcher, the outer Bash and Cloud
  session, and source/worker checks exited 0. JUnit SHA-256
  `1c58d3f866f02ff3b883f8a099354107ff8461dc21f5dbca9c11e14d290c1760`.
  Saved graph readback confirmed both caller/control bindings and matching
  refreshed and independently captured graphs on both backends.
- The first ordinary attempt reached a Cloud storage write failure. It exited
  1 with an empty JUnit. The original output was kept and contributed zero
  credited cases. The recovery used the same tree and three sequential
  module-aligned selections of 1,321, 1,399 and 2,651 cases. The full collection
  preserved all inherited markers and relative ordering, with the six existing
  installed-worker cases moved first as in the accepted run. A 16 MiB per-run
  receipt reserve was released before reporting. Each shard was configured to
  stop at the first unexpected failure. The three successful shards executed
  every selected case.
- The recovered ordinary union recorded 3,876 PASS, 1,494 SKIP and one expected
  XFAIL. All 5,369 inherited statuses matched #371. The two additions skipped
  because this ordinary environment lacks a supported JDK. The separate pinned
  native run covers both. All three raw pytest, direct, shell, Cloud and input-fence
  exits were 0. Union receipt SHA-256
  `2f4ecbefb763b669c3efdaca56dc427a8e7d125156ea59aaa6318e12155416f3`.

The fixture covers a single LF comment before one Kotlin declaration. The
wider mutation and environment matrix remains open, including the separate
expected failure for scanner-only declaration identity. The test-only scope
leaves runtime contracts, commands, capability guides and examples unchanged.
Independent review had status NOT_RUN at preparation.
[T047-S06](../tasks/47_addReliableIncrementalContext.md) ·
[Shared owner T003-S10-W04](../tasks/T003-S10-04-filesystemMutationEquivalence.md).
