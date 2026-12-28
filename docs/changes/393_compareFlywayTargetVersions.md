# Compare Flyway target versions in the scoped impact check

- Scope: T047-S09, T047-R09 and T047-AC09
- Actual base: #373, `1323b22316e591f76e45870d3713e64dc396d9e8`
- Tested product and regression tree: `235c5d7151b2001cecf0dea3785b74218a37f386`
- Verification: PARTIAL

Flyway selects the same unique versioned migration for target `2.0` and
file `V2__type.sql`. The static impact comparator previously rejected the
complete capture before finding its matching compiler context. The
comparator now uses the replay planner's numeric version parser to compare
the selected migration with the explicit target. The manifest and the
compiler context must carry identical target strings.

The [workspace example](../flyway-workspace-proofs.md#compare-one-later-flyway-column-type-change)
can use an after target of `2` or `2.0` with a corresponding current
compiler capture. The archived operation still refers to migration version
`2` and its original path and hash. One static type recheck is returned for
the bound JPA attribute. A manifest-only change to the alternate spelling
fails closed with an unresolved frontier. The fixture also exercises the
existing prior-target mismatch.

## Verification

- Before the fix on #372, the real test-only tree
  `da913fbab3317b9210e1f9dd886b7698a5ce9baa` recorded `[2]` PASS and
  `[2.0]` FAIL at the exact after-side
  `FLYWAY_TARGET_CONTEXT_UNPROVEN` frontier. Pytest and launcher were 1,
  with zero source-fence exit. An earlier Git setup error occurred before
  pytest and contributed zero test cases.
- On the actual #373-based product tree, both compiler-backed Flyway target
  variants, the existing K1 JPA compatibility case and 17 replay and
  configuration controls passed. Total 20 PASS, zero SKIP, with raw pytest,
  shell, Cloud and input-fence exits 0. JUnit SHA-256 `d8ea73b3ae8f617b972fae21a79de1ee9e70d7602001878a6d23d7601bbc7809`. Exact
  native receipt SHA-256 `da72c1cd61c43e8b50e0e21f42f92d8716c9ab8eea7c9edf42d0da6acd20ff44`.
- The ordinary CPython 3.13.5 suite covered 5,373 named cases across six
  sequential, disjoint pytest sessions. It recorded 3,876 PASS, 1,496 SKIP
  and one expected XFAIL. All 5,372 inherited outcomes agree with #373,
  mapping the former unparameterized Flyway case to `[2]`. Its explicit
  `[2.0]` case adds one expected ordinary JDK skip. The two variants and
  their exact parameters are captured in the collection record. The
  separate pinned compiler run covers both. Two earlier ordinary attempts
  stopped in the installed-worker fixture during ensurepip setup and while
  copying a Python executable alias with ENOSPC, respectively. They
  contribute zero cases. The initial isolated T043 session also ran out
  of space while writing the 32,000,001-byte index fixture. Its results
  and data archive contribute zero credited cases. The same 38 T043 cases
  were rerun as 36 cases and then the two largest function-scoped fixtures.
  The recovered sessions used a 4 MiB reporting reserve. All credited raw pytest,
  launcher, shell, Cloud and input-fence exits were 0. Union receipt SHA-256
  `879394ac0da1ea8e58796d822ec2c7dc5efc11987e02717bba54d965b20d43cc`.

Other Flyway operations, other target deltas and wider dependency traversal
are outside this verification scope. T047-AC09 remains PARTIAL. The local
final T052 gate and an independent review are required before merge.
