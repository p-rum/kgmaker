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

On the initial published product, the isolated Linux projection had
140 PASS / 0 SKIP and exit 0. The suite includes separate
actual Javac, TypeScript and pinned Mermaid cases alongside the model-only
exact-fit regression.

```sh
KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src python -m pytest -q -rs \
  tests/test_unified_flow_views.py tests/test_t043_bound_view_performance.py
```

The process return-consumer detail cap shipped separately in
[PR #327](https://github.com/p-rum/kgmaker/pull/327). Its 256-row bound,
omission count and digest are recorded in [Change342](342_boundProcessReturnBindingDetails.md).
T043 remains PARTIAL for aggregate output bytes, broader structural gaps,
reference-host measurements and Windows coverage.

## Current reintegration verification

The current base is `010402e5c350bbf7e5c54c65b5221f9632ce2f5a`. The isolated
tested candidate was `a4928876dd719c37e289cd912de4e876b3ed9a6a` with tree
`573975194148e958c683986dc6957656f6cd60e5`.

- The standard Cloud suite on CPython 3.13.18 and pytest 8.3.4 passed
  3,842 tests, skipped 1,489 and recorded one expected XFAIL. Raw pytest
  exit was 0. JUnit SHA-256 `4e797fe7d940b2cbc99e85d869e6a9bd1b01cbe6bc17f00cf3eb30f85dd1d5d2`.
- The two focused modules passed 148 tests with zero skips and raw pytest
  exit 0. They exercised actual Javac and the pinned K1 worker, TypeScript
  5.7.3 on Node 24.22.3, the React fixture and Mermaid 11.4.1.
  JUnit SHA-256 `902c9bd29aefd0b17716013eeabe5cc2439d6f848865001148bd04481b24ab91`.

The exact-fit node budget uses the existing model fixture. The same focused
run also exercises the native public-format and frontend paths.

```sh
KGMAKER_REQUIRE_MARKDOWN_PARSER=1 PYTHONPATH=src \
  python -B -m pytest -q -rs -p no:cacheprovider
KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src \
  python -B -m pytest -q -rs -p no:cacheprovider \
  tests/test_unified_flow_views.py tests/test_t043_bound_view_performance.py
```
