# Change 389 — Verify Kotlin target-deletion publication parity

- Date: 2026-12-28
- Scope: `T047-S06`, `T047-AC06`, `T003-S10-W04-AC01` and `T003-S10-W04-AC04`
- Preparation base for the native evidence: #366, `5d68f4cefaaa2238281c865cdf67579e77af2e43`
- Current rejoin base: #369, `9ca0a01b2ea0f4da306e1e9f1295d9b026330d3f`
- Verification: PARTIAL

[Change 362](362_verifyKotlinPublicationParity.md) covers deletion of a preceding
declaration. [Change 385](385_verifyKotlinBodyPublicationParity.md) covers a
body-only edit. The [new fixture](../../tests/test_incremental_equivalence.py)
uses the existing [mutation oracle](../../fixtures/incremental-integrity/oracle.json)
to delete the file declaring the `String` overload used by `score("xy")`.
The caller and the separate declaration used by `missingScore()` stay unchanged.
The initial capture checks the resolved JVM owners, descriptors and source paths
for both calls.

The fixture calls `update --no-docs` and forbids subprocess launches. The old
compiler context becomes `STALE` with `STALE_COMPILER_CONTEXT`. It cannot be
selected as current, and its symbol, call, CFG and edge facts are absent from
the updated graph. Explicit JVM inspection then records the former target call
as `UNRESOLVED` with no declared target or dispatch candidates. The control
still resolves to `fixture.AddedKt.missingScore()I`. The test checks that the
removed file leaves no graph node or dangling edge. An independent clean
`scan --no-docs` and explicit capture at the same absolute path yield the
same canonical public graph after excluding the generation timestamp.

## Cloud verification

The historical #366 run used test-only tree
`73eab09aba3b21667bccb2804dbb1f4de917bc84` and test blob
`3455bc9fcb1db57eea2f3b2c729e0b7a0ef2c9b3`. Pytest selected
`tests/test_incremental_equivalence.py::test_s06_native_kotlin_target_delete_matches_independent_clean_oracle`
with `KGMAKER_REQUIRE_WORKERS=1` and `KGMAKER_REQUIRE_K2=1`. The isolated cap-free
run used CPython 3.13.18, Javac 21.0.6 and the locked Kotlin 2.1.10 K1 and K2
Analysis API workers. It reported 2 PASS, 0 SKIP and raw pytest exit 0. The direct
launcher exited 0. The separate outer Cloud wrapper reported exit 1 with an
unverified cause. The initial direct capability-drop setup exited 127 before
pytest. JUnit from the successful selector has SHA-256
`f967024e18b87c6c9289f4a93e3f4727a02eba2e9d392ae01b7aad2685d76e33`.
The source and locked worker byte checks passed before and after the run.

## Current verification on the #369 base

The exact tested tree was `ca6dc19f160f6b44351882f1ee8e9d9f05f9ce90`.
The first current pinned K1/K2 run reported 2 PASS, 0 SKIP and raw pytest,
direct launcher and source/worker check exits of 0. Its outer Cloud result
was 1, with no exit trace for that original native environment. A separate
non-login repeat used the same compiler artifacts and source bytes, plus a
fresh fixture directory. It reported 2 PASS, 0 SKIP and exits of 0 in pytest,
the direct child, the direct launcher, the outer Bash trap and the Cloud
session. Its JUnit SHA-256 is
`64cf412034e77bb511653d622cda8bfd8b73b45af681dc484dbe0b75a327f309`.
Readback confirmed both refreshed and clean captures resolved the control
and withheld the target and dispatch for the unresolved call.

The ordinary suite collected all 5,368 cases. The six inherited installed-worker
cases ran first with the other identities and relative ordering preserved.
It recorded 3,876 PASS, 1,491 SKIP and one expected XFAIL, with pytest, direct
child, launcher and source-check exits of 0. All 5,366 inherited outcome
statuses matched Change 388. For 81 TypeScript skips, only the temporary
worker path in the reason changed. The two additions skipped because the
ordinary environment lacked a supported JDK. The pinned native run covers
both. Ordinary JUnit SHA-256 is
`63f20ca65fc585e3acf34d8fe9f84a1ca8ce7849c9f8c86618841729f7aba98d`.
The outer Bash exit trap and Cloud session both reported 1. A bookkeeping-only
trace reproduced the login shell invoking `clear_console -q` after `exit 0`.
The same bookkeeping in a non-login shell exited 0.

The fixture covers one Kotlin file deletion in one production source set.
The remaining §7 mutation and environment matrix stays open. This test-only
change leaves the commands, API, graph schema, capability guides and examples
unchanged. Independent review had status NOT_RUN at preparation.
[T047-S06](../tasks/47_addReliableIncrementalContext.md) ·
[Shared owner T003-S10-W04](../tasks/T003-S10-04-filesystemMutationEquivalence.md).
