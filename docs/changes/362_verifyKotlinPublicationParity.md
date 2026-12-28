# Change 362 — Verify published Kotlin incremental and clean graph parity

- Date: 2026-12-28
- Scope: `T047-S06`, `T047-AC06`, `T003-S10-W04-AC01` and `T003-S10-W04-AC04`
- Current base: `209116b0d952db604b245c48cb569317a51321dd`
- Verification: PARTIAL

[Change 346](346_verifyKotlinIdentityAfterDeletion.md) verifies that removing a
preceding Kotlin declaration preserves the logical key in unpublished captures.
The new [native regression](../../tests/test_incremental_equivalence.py)
applies the same edit to a published production source set for K1 and K2.

1. Publish an initial analysis of a Kotlin declaration and its caller in separate files.
2. Delete an unrelated preceding declaration, leaving `score(1)` and its caller bytes intact.
3. Run offline `update --no-docs` with subprocess creation prohibited. The previous
   context becomes STALE and its compiler symbols, call sites, CFGs and edges leave
   the current graph.
4. Run explicit JVM inspection. Check the surviving declaration against the expected
   logical key, JVM owner and descriptor, exact source hash, shifted range and resolved
   call span. The context and occurrence IDs change.
5. Scan and inspect an independent target that starts without an index or cache at the
   same absolute capture path. Compare the canonical public graphs with only their
   generation timestamp removed.

Production Python, worker code, CLI options and graph schemas are unchanged.
The example covers one production source set and one declaration deletion. The wider
T047-AC06 mutation, realm, environment and cache matrix remains open.

## Cloud verification

The focused source-only test change was measured on staged tree
`2ffa7bd5ad397ce538845f618074b4a77f604aca` against the earlier verified base
`f7bb6547d72911b07de5b015e32b7879b905fc95`.
Python 3.13.18, Temurin Java and Javac 21.0.6, and the locked Kotlin 2.1.10
K1 and Analysis API K2 builds were used.

```sh
python -m pytest -x -q -rs -p no:cacheprovider \
  tests/test_incremental_equivalence.py::test_s06_native_kotlin_update_refresh_matches_independent_clean_oracle \
  tests/test_symbol_identity.py::test_native_removing_preceding_declaration_preserves_logical_key
```

- Focused pytest: 4 PASS, 0 SKIP, raw exit 0. JUnit SHA-256
  `38bf9f370270ff7d9bf0bead1f4980d8d463173598d2c5623227643ba6bace4e`.
  The tracked Git index and worktree remained unchanged after the run.
- The focused command wrapper returned 1 after the test and Git checks completed.
  An independent minimal Cloud shell command reproduces that exit with the same
  `errexit` and explicit-exit combination. Disabling `errexit` only at explicit
  status forwarding restores the reported wrapper exit.
- Standard pytest on earlier candidate tree `acd79ad9484c9d8a94ee5f78a490c2541e4b4cc5`:
  3,845 PASS, 1,492 SKIP and one expected XFAIL. Pytest and wrapper both returned 0.
  The two new standard cases skipped without the prepared JVM tools and both passed
  in the separate native run above. Standard JUnit SHA-256
  `c44c5fbb8e0feca16413966df832e193c0103d66109fcf28adc98038ec9ccd2a`.
- Native plus completion recheck after documentation-only #344 on tree
  `717719cb7641c58d2e8b4eb46043d01ea034daea`: 18 PASS, zero SKIP, both raw exits 0.
  JUnit SHA-256 `9007535c75584f33aa8ff73c2adef409ea009c7fd01ff7a70f8b5dec356d134a`.
- Combined standard pytest on tree `39c40a7f533547c5b26e814c09c2859d5439d126`:
  3,845 PASS, 1,492 SKIP and one expected XFAIL. Pytest and wrapper both returned 0.
  The test used the exact published T039 topic tree, which became the accepted
  tree of [#345](https://github.com/p-rum/kgmaker/pull/345) while the run was active.
  Standard JUnit SHA-256
  `59da20f43cb7b6cba70af604ff36f23bc67c84d3b1d0db319a191dea74a7d319`.
  The final attribution and inventory retain identical non-document paths, modes
  and blobs. Current native and completion checks and independent review have
  their own receipts.

See [T047-S06](../tasks/47_addReliableIncrementalContext.md) and its existing
[W04 owner](../tasks/T003-S10-04-filesystemMutationEquivalence.md).
