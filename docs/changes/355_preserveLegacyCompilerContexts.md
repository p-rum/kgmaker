# Preserve legacy compiler contexts

The graph-building entry point accepts previously supported compiler handoffs
that omit `language`. DOM POST materialization requires an explicit
TypeScript context. A missing language continues through the existing graph
pipeline without introducing HTTP evidence.

The TypeScript migration fixture now reconstructs the historical framework
rules before deriving recorded selection keys. Those captures predate the
additive DOM POST rule. The pre-K2, interim Kotlin-field and missing-key
cases still exercise native graph publication and reinspection. Each
requires exactly one current context, the current DOM POST rule and preserved
call-site context ownership. Persisted contexts still use the existing selector and freshness checks.

The hosted compiler steps for [#339](https://github.com/p-rum/kgmaker/pull/339)
and [#323](https://github.com/p-rum/kgmaker/pull/323) each reported seven
failures after the DOM POST integration. The relevant tests exercise the
four Kotlin default/bridge variants, JVM call-binding graph round trip and
three TypeScript selection lineages.

This correction covers [Kotlin default body mapping](../tasks/T003-S04-02-defaultBodySourceMapping.md),
[argument and parameter flow](../tasks/T003-S07-01-argumentParameterFlow.md)
and [TypeScript project references](../tasks/T003-S08-01-typescriptProjectReferences.md).
[Change352](352_captureTypedTypeScriptPost.md) records the adjacent DOM POST scope.

## Cloud verification

The current base was `19617b1722f6faba7085f2c21a8689336882e3fa`. The isolated original
source reproduced the seven hosted failures, with one passing control, zero
skips and raw pytest exit 1. JUnit SHA-256
`bc56d4c71eb9245729c70992e3510eb5d50715339f45f2fcec0b60fdb8c90334`.
The source-level probe verified the historical selector shapes and guarded
materialization separately from the native suite.

The exact corrected product tree `48b308161cf6615b710f4ac3392d04ae8af1165c`
passed the following checks on isolated Cloud copies.

| Check | Result | JUnit SHA-256 |
| --- | --- | --- |
| Real Kotlin K1/K2, Java call binding and TypeScript legacy selection | 8 passed, 0 skipped, raw exit 0 | `ee3be910c8257351baa058dbf218c235ce23e3208ce18a0a8486d03785e14648` |
| Pinned native DOM POST and GET coverage from #339 | 20 passed, 0 skipped, raw exit 0 | `1bdae448b996aee8b18b58ec5dad8f3041d663dec4bc8f1bee5035947d641068` |
| Standard CPython 3.13.18 and pytest 8.3.4 | 3,845 passed, 1,489 skipped, one expected XFAIL, raw exit 0 | `eb2fc407e114372b86f0a19682ca1965d2a8ef7365d0614e0a4a418c93cddb8f` |

The native checks required fresh offline K1 and K2 builds, Temurin 21.0.6+7,
Node 24.22.3 and TypeScript 5.7.3. The standard run used a separate archive
without optional worker links and recorded zero errors or unexpected failures.
The seven failures are resolved in the focused Cloud suite. Hosted
compiler-worker evidence for the corrective review revision remains pending.
