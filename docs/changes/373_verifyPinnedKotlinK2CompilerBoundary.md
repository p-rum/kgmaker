# Change 373 — Verify the pinned Kotlin K2 compiler boundary

- Date: 2026-12-28
- Scope: `T003-S11-W05`, `T003-S11-W05-AC04` and `T003-S11-W05-AC05`.
  Delivery stays IN_PROGRESS and verification stays PARTIAL.
- Documentation base: `223fb414d1fb0add970157a93a8b70d6ddf8498d`, merged [#356](https://github.com/p-rum/kgmaker/pull/356).

## Exact inputs

[Kotlin MVC](https://github.com/spring-petclinic/spring-petclinic-kotlin/tree/c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae)
commit `c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`, tree
`9ca83ee0d10f5f4235261241d61ddafd9fc787c9`, supplied two separate disposable
targets. All 108 tracked paths matched the pinned bytes and modes.
The pinned `build.gradle.kts` declared Kotlin 2.5.0 and Java toolchain 17.
Its SHA-256 was
`d3eb2cc7ab412be592b4e2def70ee82c8eb19cfb67a4db48c37423c50ba22f18`.

The probes used the exact KGMAKER product from
[#354](https://github.com/p-rum/kgmaker/pull/354) `f4542dc23e1a01e04762bce0f775567e09cbbbba`,
tree `e1355e132066f6a05a2340db6352bd4c0c6230bf`. The offline-built wheel
was installed under CPython 3.12.14 from 178 verified package paths. Its SHA-256 was
`1b0e0e4cf6b28be2272aa72ef4cea2f6640f4e05e8988488c6de7c65176a8e4f`. The measured
product differs from this documentation base only under `docs/`.

## Declared Kotlin version

`TARGET` is the first isolated target. `MISSING_WORKER_HOME` is a private path
that does not exist.

```sh
python -B -m kgmaker scan --root "$TARGET"
python -B -m kgmaker inspect code --scope production --kotlin-backend k2 \
  --kotlin-version 2.5.0 --worker-home "$MISSING_WORKER_HOME" --root "$TARGET"
python -B -m kgmaker check --root "$TARGET"
```

Scan and check exited 0. Inspection exited 2 with JSON `INVALID_INPUT`,
empty stderr and the pinned 2.1.10 compiler diagnostic. A separate audit-hook
replay produced identical stdout and the same exit. It observed zero process
launch events. Each attempt preserved all 112 target files by SHA-256, mode,
nanosecond mtime and size. The saved source-only graph stayed at SHA-256
`364642985036edb019cb6c1e2b2cb0db0edbaa1f26b57d0828711023481e0501`.
The [manifest's compact gate evidence](../validation/t003-s11-w05-corpus.json)
reconstructs the original receipt as compact UTF-8 JSON with sorted keys and
one trailing LF. Receipt SHA-256
`0a7b03b03f687c70392cd1053728f10c63ceffed531af480daec3e3356aabd88`.

## Supported worker source probe

The exact K2 2.1.10 worker built offline with Temurin 21.0.6, exit 0.
The worker JAR SHA-256 was
`107b77904b0a912b86434a2cf3633ae24b8f3ed1e128064a8d8c7c82e7562291`.
`TARGET` is the second exact target and `K2_WORKER_HOME` selects that worker.

```sh
python -B -m kgmaker scan --root "$TARGET"
python -B -m kgmaker inspect code --scope production --strict --kotlin-backend k2 \
  --kotlin-version 2.1.10 --worker-home "$K2_WORKER_HOME" --root "$TARGET"
```

Scan exited 0. Strict inspection exited 4 with `PARTIAL` and empty stderr.
It analyzed all 24 selected production inputs and returned 16 call sites,
five `SYMBOL_RESOLVED` and 11 unresolved, plus 118 diagnostics.
`K2_SOURCE_MODEL_PARTIAL`, `K2_SOURCE_CFG_UNSUPPORTED` and
`K2_PROPERTY_ACCESS_UNSUPPORTED` each occurred 24 times. The manifest
records the full diagnostic counts. One `SOURCE_NOT_ANALYZED` diagnostic
referred to the pinned Latin-1 message resource. The context was `BUILD_IMPORT`,
`CONTENT_VERIFIED` and `LOCAL_COMPILER_INPUTS` under Java 21. It used an empty
target classpath and no imported target build manifest.

The [frozen O-C1 label](../validation/t047-s16-frozenOracle.md#query-2--ownerrepositoryfindbylastname)
identifies lexical `OwnerController.processFindForm` at line 71 and its source
call to `findByLastName` at line 73. The report retained the lexical declaration.
Parsing all 16 compiler call sites found zero in `OwnerController.kt`.
O-C1 remains unverified as a compiler caller. The caller CLI was NOT_RUN.

Strict inspection preserved all 112 target files. The saved source-only graph
stayed at SHA-256
`ef04081ce629cd8fd97a892dc3d3ec5bf812f7b10e1a4dbc07e01ab8799f95e7`.
The original 1,771,261-byte stdout report was captured in the isolated Cloud
executor. Its SHA-256 was
`710e9ee9dfddd7276278c5cd67facda3e4996aab4dd811444fa77aacb2acf0a9`.
The manifest retains the scoped observations and digest. The full report has
no separate durable copy.

## Verification and limits

The scoped PASS covers rejection of the declared compiler version before
worker launch, actual execution of the pinned worker, honest `PARTIAL`
coverage and both saved-graph fences. Target Gradle, dependency installation,
runtime and target tests were NOT_RUN. The corpus compiler matrix and the
remaining resource cases stay open.

The [progress record](../production-analysis-progress.md) and
[acceptance inventory](../acceptance-inventory.md) link the
[corpus receipt](../validation/t003-s11-w05-corpus.json). The evidence uses
existing commands and schema. Cloud `tests/test_completion.py` passed all
16 cases with zero skips. The full product suite was NOT_RUN for this
documentation change.
