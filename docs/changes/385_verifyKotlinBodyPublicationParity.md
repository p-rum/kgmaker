# Change 385 — Verify Kotlin body-only publication parity

- Date: 2026-12-28
- Scope: `T047-S06`, `T047-AC06`, `T003-S10-W04-AC01` and `T003-S10-W04-AC04`
- Preparation base: #365, `e9447396dfab8f9c99e2fd3b41ba76ba31948089`
- Verification: PARTIAL

[Change 362](362_verifyKotlinPublicationParity.md) covers a preceding
declaration deletion. This [regression](../../tests/test_incremental_equivalence.py)
changes only the body call in `Scoring.kt` from `prior(value)` to `later(value)`.
The declaration's logical key, JVM owner and descriptor, and source range
remain stable. The unchanged separate `Caller.kt` still resolves `score(1)`.
The test checks both call spans against literal Kotlin source and requires
`SYMBOL_RESOLVED` evidence in the selected compiler context.

The fixture prohibits subprocess launches during offline `update --no-docs`.
The update succeeds and marks the previous context `STALE` with
`STALE_COMPILER_CONTEXT`. That context cannot be
selected as current. An explicit JVM inspection publishes a fresh context
that resolves `later(value)`. For each Kotlin backend, the final canonical
graph matches an independent source-only scan and explicit JVM capture at
the same absolute checkout path, excluding only the generation timestamp.

## Cloud verification

The initial native run was on #364 (`3e2b043d2355f50807a7b38d398c15834a39d2ea`)
plus the one test path, tree `24e5a21bd9842460eaaefa30a141aa5fa4de6010`.
It used CPython 3.13.18, Temurin Java and Javac 21.0.6, and the locked
Kotlin 2.1.10 K1 and Analysis API K2 workers.

- `tests/test_incremental_equivalence.py::test_s06_native_kotlin_body_change_matches_independent_clean_oracle`:
  2 PASS, 0 SKIP, raw exit 0.
- `tests/test_incremental_equivalence.py::test_s06_native_kotlin_update_refresh_matches_independent_clean_oracle`:
  2 PASS, 0 SKIP, raw exit 0.
- Readback of both saved final captures confirmed the separate caller, new
  outgoing call, and equality with the independent clean capture.

The same test blob was carried to #365 and rerun on isolated tree
`a600ead241ddf859e509f5cd01147b2e3558aa42`. The two new body-only cases and
the two deletion controls each passed, with no skips and raw exits 0.
The readback independently confirmed the exact `score(1)` and `later(value)`
spans for each backend. Source, worker and publication index checks also
exited 0.

The complete ordinary suite on that tree reported 3,870 PASS, 1,489 SKIP,
one expected XFAIL, and raw exit 0. All 5,358 reconciled outcomes from
#365 were retained. The whole-suite fixture has no optional worker
attachments. Its two new K1/K2 cases report SKIP and correspond to the
two actual PASS results in the pinned native run above.

The ordinary run invoked `python -B -m pytest -q -rs -p no:cacheprovider`
with dedicated `--basetemp` and `--junitxml` paths and the renderer pinned
by the #365 lock. The focused run used the same pytest options with
explicit selectors and required the real Kotlin workers. The final
independent review had status NOT_RUN when these results were recorded.

This test-only slice covers one body edit in one production source set.
The remaining §7 mutation, source-set, environment and cache matrix stays open.
[T047-S06](../tasks/47_addReliableIncrementalContext.md)
[Shared owner T003-S10-W04](../tasks/T003-S10-04-filesystemMutationEquivalence.md)
