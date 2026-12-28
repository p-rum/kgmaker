# Change 366 — Verify the pinned Kotlin MVC corpus resets

2026-12-28 · `T003-S11-W05` / `T003-S11-W05-AC05` · PARTIAL.

[W05-AC05](../tasks/T003-S11-05-benchmarkCorpus.md#revision-2--independent-fixtures-and-ground-truth)
requires repeatable source hashes and expected sets. This receipt covers the
Kotlin MVC SOURCE_ONLY case. The separate Angular importer check is recorded in
[Change 365](365_verifyPinnedAngularCorpusOmission.md).

## Pinned inputs and two resets

The two isolated Cloud targets each reset to [the Kotlin MVC commit](https://github.com/spring-petclinic/spring-petclinic-kotlin/tree/c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae)
`c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`, tree
`9ca83ee0d10f5f4235261241d61ddafd9fc787c9`. The official GitHub commit,
tree and blob data gave 108 paths, 105 Git mode `100644` and three mode
`100755`. Both tracked checkouts were clean and verified every file
byte and Git mode. Their canonical path, mode, Git blob and source SHA-256
manifest hash was
`ed1d327b0fe61831323b3274395991530fcdbe00a4c74e0f1c8b5d7b84577525`.
For `messages_de.properties`, the connector served a UTF-8 conversion.
Reversing the encoding recovered the official 299 bytes, verified by the Git
blob hash `124bee48b2c863f62b80367890392fb0775efcfd` before either reset.

The local pin preflight rejected an absent pin as `MISSING_PIN` and a request
for the different official parent `326d803d115fe63a06230f2daac73bbb8dd50b97`
as `PIN_MISMATCH`. Both refusals preceded KGMAKER invocation and graph creation.

The exact [KGMAKER #348 product](https://github.com/p-rum/kgmaker/pull/348)
was `992f8b7f7abe2cb2f0c8ceb39f2fa2815e79d04f`, tree
`f918a2081699289d87ab2ca9755f219312e612df`. Python 3.13.18 built and installed
the wheel offline, with SHA-256
`0e1d949d714d091e6f91e0567f9206c8d015e1c12ec85d26d755a644474a411f`.
Actual documentation base [#349](https://github.com/p-rum/kgmaker/pull/349)
`707b04f02c1cb41f4469598ec39f5ef55b5bb511`, tree `b7c5366718462dc1887bb5defbc952c8edac495e`,
differs from the tested tree only in four documentation paths.

## Existing CLI and frozen labels

Each target ran the following commands with the installed wheel and its own
fresh repository. The seeds were 21 and 22. Expected source locations were
fixed in the [manual Kotlin oracle](../validation/t047-s16-frozenOracle.md#query-2--ownerrepositoryfindbylastname)
before running the queries. [Change 299](299_unifyContextRanking.md) records
the earlier distinct ranking measurements.

```sh
python -m kgmaker scan --root "$TARGET"
python -m kgmaker query --root "$TARGET" --scope production --limit 5 OwnerRepository.findByLastName
python -m kgmaker query --root "$TARGET" --scope test --limit 10 OwnerRepository.findByLastName
python -m kgmaker check --root "$TARGET"
```

All eight commands exited 0 with empty stderr. Corresponding stdout files
matched byte for byte. Each scan indexed 70 files and 430 relationships.
The two graph files differed only in `generated_at`. Each target's graph
and generated documentation stayed byte-identical across its reads.

| Frozen label | Actual result |
| --- | --- |
| O-D0 | Production rank 1, `OwnerRepository.kt:44`, exact declaration of `findByLastName`. |
| O-C1 | Production rank 2, `OwnerController.kt:71`, `processFindForm`. The source call is at line 73. The query labels it `SYNTAX_CANDIDATE`. |
| Primary JUnit test | Explicit test rank 7, `OwnerRepositoryTest.kt:12`, `shouldFindOwnersByLastName`, `text_only`. Direct calls are at lines 13 and 16. Test paths are absent from production results. |

In an initial setup attempt, `scan --no-docs` exited 0 and the follow-up
`check` exited 2 with the expected request for `GRAPH.md`. Both final
normal scans generated the documentation and passed `check`.

Kotlin compiler evidence, target builds and tests, runtime, timing, and memory
measurements are unverified here. The other pinned cases and corpus-wide
controls remain open. [W06](../tasks/T003-S11-06-regressionBudgets.md)
retains its W05 dependency.
