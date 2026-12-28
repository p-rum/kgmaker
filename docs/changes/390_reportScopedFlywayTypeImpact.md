# Report scoped Flyway column-type impact

T047-S09 / T047-R09 / T047-AC09. The base is official [#370](https://github.com/p-rum/kgmaker/pull/370)
merge `275d88d05d7ed19b281770b891508ccb5ce63f02`, tree
`ed7e658aecd92d5203ac2f0a28bc541cadd65a23`. The exact product and test tree
for the final native runs is `4e43a26b912e7b668b6846349baa7360c3a4e44e`.

The read-only `impact --before-workspace` command now uses the existing
workspace replay and compiler compatibility proof for one later versioned
Flyway migration. The existing command arguments and OpenAPI behavior are
preserved. An explicit HTTP mapping for the requested path on either side
keeps HTTP handling authoritative. The Flyway path is considered for a selected
`.sql` migration when both captures have no such declaration.

[`flyway_impact.py`](../../src/kgmaker/flyway_impact.py) checks that the
workspace, repository and explicit persistence realm agree. It requires the
same replay prefix and one later migration with a sole `ALTER` that changes one column type.
The column retains its creation identity. The same compiler-bound JPA attribute
must be compatible with the earlier SQL type and conflict with the later one.
In the [example](../flyway-workspace-proofs.md#compare-one-later-flyway-column-type-change),
`public.money.amount` changes from `numeric(12,2)` to `text`. Exactly one
`JVM_PERSISTENT_ATTRIBUTE` is returned as `RECHECK`, with migration operation,
column and attribute evidence, plus both schema fingerprints and compiler context IDs.
The scope is static `PARTIAL`. Runtime stays `NOT_OBSERVED`. Deployment and
payload compatibility stay `UNKNOWN`. The comparison leaves an unresolved
frontier when the realm, target delta or typed proof is unproven.

The existing workspace snapshot entry point is reused in
[`contract_impact.py`](../../src/kgmaker/contract_impact.py). The CLI help
mentions both supported inputs. The [native regression](../../tests/test_schema_compatibility.py)
keeps the unchanged and unresolved cases alongside the exact positive path.
Broader Flyway migrations, Kafka impact and general dependency traversal stay
open. S09 remains `IN_PROGRESS / PARTIAL`.

## Verification

- Expected RED on official #369 with the new test only, test tree
  `2ff8ba578b5d1882997ea108fd2be2eb27120ea7`. The test failed on the missing
  scoped result. Its separate old-product public comparison exited 0 with no
  affected rows and two `CONTRACT_MAPPING_MISSING` frontiers. Native pytest,
  direct and outer exits were 1, with source and fixture fences intact. JUnit
  SHA-256 `70ff2bf5598f1c217815493602da05f59fa7dc2372a0f42924537dc73b36ea8d`.
- PASS for two native Flyway tests on the final product and test tree, with
  required Java/Javac 21.0.6 and Kotlin 2.1.10 K1. The scoped comparison and
  the existing Java/JPA type and later-target regression passed with no skips,
  failures or errors in 94.26 seconds. Pytest, direct launcher, outer shell
  and fences returned 0. `impact --help` independently returned 0. Native
  JUnit SHA-256 `88e98b2eb43dc7ffdc0c2e2aaeb819ed648868f93b74f2dd753e7a930ffb84cc`.
  The scoped test checks exact old/new fingerprint and evidence paths,
  an unchanged capture, and the empty affected set when the later target
  lacks its matching current context. Only read-only Git resolution is allowed
  during its comparison. No application, migration or database is run.
- Independent public comparison controls on `23497b00ae1b84932fc0728ae2fb65f0d6a3c0d4`,
  which has the same comparator blobs. Five invocations returned raw 0 and
  preserved their fixture. The exact case produced one recheck. An ambiguous
  realm, different workspace, reversed targets and unrelated selected script
  each produced zero affected rows and one scoped unresolved frontier. Receipt
  SHA-256 `dc0f1094b417163a36decbb64883c828fe74b68c006bc7664f33af80743e526a`.
- PASS for the independent unchanged native OpenAPI selector on the final tree
  with Javac 21.0.6, Kotlin 2.1.10 K1, TypeScript 5.7.3 and Node 24.22.3.
  One test passed in 86.11 seconds, with no skips or failures. Raw, direct,
  outer and source fence exits were 0. Re-pinning the edited required-property
  set identified exactly the Java handler and TypeScript caller. Two otherwise
  exact pairs with different release labels kept one unresolved comparison
  frontier and no affected rows. Both snapshots were preserved. JUnit SHA-256
  `cba06eb4c2d9a3bb25f0df2d098927aea5e6026a7a6ec4bca21dcd453df2cea5`.
  A separate initial setup attempt exited 1 before pytest because the default
  Maven cache lacked the locked JAR. The recorded test used the verified offline
  cache with all 10 HTTP JARs and 10 license POMs matched to the lock.
- Controlled independent negatives on the final tree kept the Flyway fallback
  closed for unproven, ambiguous, or one-sided HTTP mappings by using test-only
  stubs. A separate unsupported extra operation was injected in memory into
  an actual native Flyway snapshot. It produced
  `FLYWAY_COLUMN_TYPE_CHANGE_UNPROVEN` with no affected rows, change or captures.
  All 55 fixture files kept their bytes and mtimes. Receipt SHA-256
  `b87f85b09a5c5a1c1d55fd1a534dd155dc0cbf4ca63fd49bbb1a83ce699bba97`.
- PASS for the complete ordinary inventory on exact product and test tree
  `4e43a26b912e7b668b6846349baa7360c3a4e44e` in two sequential Linux
  sessions using `login:false`, the capability-free loopback guard, pinned
  Node 24.22.3 and Mermaid 11.4.1, and no attached native toolchains.
  The first session ran active ranks 1–2,718 with 1,833 PASS, 884 SKIP and one
  expected XFAIL. Its raw JUnit SHA-256 is
  `b07d8561d3ed7738e811b50576ee2ff020606f128847b7860771e00ae8fa2b1f`.
  The second ran ranks 2,719–5,369 with 2,043 PASS and 608 SKIP. Its raw JUnit
  SHA-256 is `6979d1f8da4f08ac07ea9a8e5da558c9829e4ef56cb144c02206dd6ebf0198cd`.
  Both sessions returned 0 for pytest, the direct launcher, child shell,
  outer shell and Cloud execution. Source and tool fences matched and returned
  0. The ordered selections were disjoint and covered every collected test.
  Only the same six installed-worker cases moved earlier. Each invocation
  reset session fixtures and process state, so this evidence does not
  establish a single-process run.
  The union was 3,876 PASS, 1,492 SKIP and one expected XFAIL, with no failures
  or errors. All 5,368 inherited outcomes matched the accepted #370 JUnit
  `63f20ca65fc585e3acf34d8fe9f84a1ca8ce7849c9f8c86618841729f7aba98d`.
  The one additional ordinary skip reported the unavailable full JDK 21+
  requirement. The same Flyway case passed in the separate prepared native
  run above. Union receipt SHA-256
  `32cc45d63482c62582874d1c06f2725c8c14062321334533d9d7fc1792ab5f65`.
- NOT_RUN for the final independent T045 review of this draft.
