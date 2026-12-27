# Verify the exact nested process node budget

Date 2026-12-27. [T043](../tasks/T-043_bound-view-performance.md) steps S02,
S04 and S05. Scoped T043-AC01, T043-AC04 and T043-AC05. Base
`3eee721a8e9e63f3b70e045f841a51bba70b258c`.

The public process view already admits a statically admissible nested CFG
when it exactly fits the remaining visible-node budget. Restore the vetted
R2 regression for that boundary using the existing MODEL_ONLY nested CFG
fixture. The fixture has eight root, four intermediate and three leaf blocks.

```sh
kgmaker flow render --root PROJECT --entry METHOD_ID --context CONTEXT_ID \
  --view process --max-depth 2 --max-nodes 15 --format json
```

At 14 nodes the process keeps its 12 local and intermediate blocks, the
nested `node limit` boundary and the local continuation. At 15 it includes
the complete leaf, with exact call and return occurrences and their original
IDs, context and evidence. Both results preserve static coverage and
uncertainty. Repeating the exact-fit read gives identical bytes. The source
and stored graph retain their bytes and measured modification times.

[PR #289](https://github.com/p-rum/kgmaker/pull/289) and
[Change304](304_distinguishOriginalIndexLimits.md) verify T043-S06's original
workspace-index byte limit. The current [flow guide](../unified-flow-views.md)
covers the process node budget. This test and documentation change leaves
the CLI arguments, production code and schemas unchanged.

In the isolated Linux product projection, this command had
140 PASS / 0 SKIP and exit 0. The suite includes separate
actual Javac, TypeScript and pinned Mermaid cases alongside the model-only
exact-fit regression.

```sh
KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src python -m pytest -q -rs \
  tests/test_unified_flow_views.py tests/test_t043_bound_view_performance.py
```

T043 remains PARTIAL. The aggregate output-byte budget, broader structural
gaps and per-call report bindings retain their existing scope. Full standard
suite, new reference-host measurements, Windows and hosted checks are
`NOT_RUN` for this candidate.
