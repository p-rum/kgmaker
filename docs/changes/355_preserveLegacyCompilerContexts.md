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
three TypeScript selection lineages. This correction requires focused native
verification on the candidate and the standard suite before merge.
