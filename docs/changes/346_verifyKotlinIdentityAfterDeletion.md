# Verify Kotlin identity after deleting a preceding declaration

2026-12-27. [T047-S02 and T047-AC02](../tasks/47_addReliableIncrementalContext.md), mutation matrix §7.
Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`.

The native regression removes an unrelated declaration above `score(Int)`
within one Kotlin file. The target moves from line 3 to line 2. Its
compiler-attested logical key matches a literal signature oracle before and
after the edit. The occurrence and context IDs change, the removed
declaration disappears, and the unchanged caller retains its exact binding
to the current target. Each read preserves the fixture inputs and creates
no `.kgmaker` store.

A standalone fixture probe passed on both pinned Kotlin backends. The
explicit test passed on K1 and K2. The complete `tests/test_symbol_identity.py`
module passed 17 tests with zero skips on the exact main file tree with
the new test applied. Both pytest commands exited 0.

```sh
PYTHONPATH=src KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_symbol_identity.py::test_native_removing_preceding_declaration_preserves_logical_key
PYTHONPATH=src KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_symbol_identity.py
git diff --cached --check
```

The run used Linux Cloud and JDK 21.0.6 with freshly rebuilt pinned K1/K2
workers. This is a read-only compiler inspection test. The public CLI,
configuration, schemas and migration instructions require no changes.
The full suite, Windows and hosted checks are `NOT_RUN`. T047-AC02 stays
`PARTIAL`. Additional signatures, TypeScript, explicit legacy reindex
and incremental graph publication have separate verification scopes.
