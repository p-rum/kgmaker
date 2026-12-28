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

## Current main integration, 2026-12-28

The draft at `c305c1cebd8279023bef73f04746efe8577f3434` was combined in Cloud
with main `b4fdee5ab695995ff82b77ffef1fee6f1570e767` after
[#322](https://github.com/p-rum/kgmaker/pull/322) merged. The sole conflict
was the [change record index](README.md). It retains 346, 337, 333 and 332
in descending order. The merged T047-S08 inventory and acceptance rows
are preserved.

The previous integration tree `d968d88fc4e54134e366ccd5a62adcbeb10f8ed0`
passed the isolated K1/K2 selector and all 17 symbol-identity tests with
zero skips and raw exit 0. Its source, worker, test and fixture trees
match this integration. The fresh Linux replay also verified the pinned
worker artifact hashes before rerunning both native cases.

- PASS with 2 cases, zero skips and raw exit 0 for
  `tests/test_symbol_identity.py::test_native_removing_preceding_declaration_preserves_logical_key`.
- PASS with 63 cases, zero skips and raw exit 0 for
  `tests/test_completion.py tests/test_completion_handoff.py` using isolated targets.
- PASS for the indexed diff check and the exact patch replay on current main.
- NOT_RUN for the full standard suite, Windows and hosted checks on this
  integration. T047-AC02 remains `PARTIAL`. The pull request remains a draft.

## Integration after the TypeScript launcher merge, 2026-12-28

Main `95936172841f67548bdc702f0c619a3cf5cfe804` includes #320, #332,
#334 and #333. The only conflict was the changelog index. The index keeps
records 349, 348, 347, 346 and 337 in descending order. The merged S05,
S08 and T061-S02 ledger entries are preserved. The draft's test file
retains its published bytes.

On current source/test tree `9cf524014519092757ad8ca2e31dbd549054792a`,
all 17 native symbol-identity tests passed in Cloud with zero skips and
raw exit 0. Both deletion cases ran with actual pinned K1 and K2 and
JDK 21. The final docs-inclusive candidate passed 63 completion and
handoff cases with zero skips and raw exit 0. The indexed diff passed.
Broader T047-AC02 remains PARTIAL. The full standard suite and hosted
verification for this integration are unrun. The PR stays in draft.

## Verification after the nested report and receipt merges, 2026-12-28

The integration on main `1a5827b50916a5d3b628c11d27543ecfff522da5` after
[#327](https://github.com/p-rum/kgmaker/pull/327) retained the published
symbol-identity test file. The sole conflict was the changelog index.
It keeps change 346 before 344 and 342.

The full standard suite on tested tree
`8954f3a9e2899d0866cc5a351e3b7a91cc8f629d` passed 3,830 cases with
1,472 skips, one expected XFAIL and raw exit 0. In a separate Cloud run
on those same source and test bytes, all 17 native symbol-identity tests
passed without skips, raw exit 0. The native run verified the pinned
K1 and K2 artifacts against their recorded hashes and used JDK 21.

Current main `9f921969341f909efed53e15a682110e3604c38b` adds five
documentation files through [#336](https://github.com/p-rum/kgmaker/pull/336).
All source, test, fixture, worker and configuration bytes are identical
to the tested tree. The broader T047-AC02 criterion remains partial.

## Verification after the paired-review merge, 2026-12-28

Main `535b760ad6cfca2d9d0c978b7359cd4ce5fdc1dc` includes the actual
[#330](https://github.com/p-rum/kgmaker/pull/330) and
[#325](https://github.com/p-rum/kgmaker/pull/325) merges. Its product and
test files match the combined Cloud test tree
`15e0704da6d5e1afd00133929c88d2925cf7c705` with the Kotlin regression
applied. The final T039 dependency and verification records are present.

The full standard suite passed 3,836 tests with 1,472 skips, one expected
XFAIL and raw exit 0. The isolated Kotlin deletion selector passed both
native backends without skips, raw exit 0, with pinned K1/K2 and JDK 21.
The documentation differences since the test run consist of the T039
verification and dependency records and this receipt. Broader T047-AC02
remains partial.

## Actual merge receipt, 2026-12-28

[#331](https://github.com/p-rum/kgmaker/pull/331) merged as
`071d7c3ff99b44f2cbb7d487c698b495ba693f04` with approved head
`aa1c237b56ff0618922008aa0ca73c66ca1a444d` and exact tree
`fa4d60df0c4ee9075ff42529957e19654e1deeed`.
The actual merge retains the pinned Kotlin deletion checks. Broader T047-AC02 remains partial.
[Independent T045 review](https://github.com/p-rum/kgmaker/pull/331#pullrequestreview-6525648758).
