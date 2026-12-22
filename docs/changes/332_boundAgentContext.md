# Bound task and feature navigation and report omitted safeguards

[T047-S08, R08 and AC08](../tasks/47_addReliableIncrementalContext.md#t047-s08--řízený-průchod-a-bezpečnostní-kontext-pod-rozpočtem)
· 2026-12-21 · [PR #317](https://github.com/p-rum/kgmaker/pull/317) · PR_OPEN / VERIFIED_IN_SCOPE.
Base `8be29944eb7a4333d616b6eb070103c221807e85` includes the S04 and S07
receipts and W05 selective feature revision. The prior [scoped product review](https://github.com/p-rum/kgmaker/pull/317#pullrequestreview-6439693474)
applies to `a0ce27ed`. The [interrupted run](https://github.com/p-rum/kgmaker/pull/317#pullrequestreview-6439738908)
had no final verdict. The corrected product is `72c5d41623a91565b1d2b94ed17b0d41c8520461`.

## Implementation and compatibility

1. [Typed traversal](../../src/kgmaker/context_paths.py) reuses S04 mapping
   witnesses and S07 [safeguards](../../src/kgmaker/safeguards.py). It visits
   each node once, keeps direction, validates producer metadata and distinguishes
   navigation from static declarations. [Profile isolation](../../src/kgmaker/views.py)
   prevents unrelated or stale compiler evidence from supporting paths.
2. [Task](../../src/kgmaker/context.py) and [feature](../../src/kgmaker/feature.py)
   packets protect targets, gaps and omitted safeguard IDs under the existing
   UTF-8 byte estimate. Additive fields preserve legacy reads. No worker launch,
   graph migration or change to W05 decision lineage. The agent instructions
   describe retrieval. See the [CLI](../cli-reference.md), [task workflow](../project-workflows.md#role-context-freshness)
   and [example](../feature-analysis.md#bounded-impact-paths) linked from the README.
3. Invalid depth originally escaped the feature CLI as ValueError. The shared
   limit validator now raises AnalysisError so the CLI returns JSON and exit 2
   without replacing a previous packet. The new CLI regression failed on the
   old head and passes for all three bounds, unknown targets and idempotent replay.

Traversal bounds apply after graph indexing. Static paths do not prove execution,
absence or full coverage. At most eight guard targets are checked. Token estimates
can differ from the host tokenizer. No new standalone API schema is required.

## Verification

Linux CPython 3.12.14, pytest 8.3.4, isolated targets. All pytest commands use
`PYTHONPATH=src python -m pytest -q -rs` unless specified.

- [Path suite](../../tests/test_context_paths.py) with `tests/test_evidence_ranking.py`
  PASS 137, zero skips. Temurin 21.0.13.1, K1 worker built from Kotlin 2.1.10
  and pinned Jackson, Maven 3.9.9 classpaths from fixtures/safeguards and
  fixtures/data-resources. Set KGMAKER_WORKERS_HOME, KGMAKER_TEST_SAFEGUARD_CLASSPATH
  and KGMAKER_TEST_CONTEXT_JPA_CLASSPATH. Covers FE to table, cycles, depths
  1/2/4/6, profile and stale cases, 2k/4k/8k estimates and no-write rejection.
- `python -m pip wheel --no-build-isolation --no-deps --no-index .`, separate
  target install and source byte comparison PASS. Installed
  `python -m pytest -q -rs -o pythonpath= tests/test_context_paths.py` PASS 8
  with the same native tools.
- `tests/test_completion.py tests/test_completion_handoff.py` PASS 63.
- Full default `PYTHONPATH=src python -m pytest -q -rs` PASS 3,745,
  SKIP 1,467, expected XFAIL 1 in 527.94 seconds. The default run omits
  optional native environments. The targeted native runs above are separate.
- `git diff --check main` PASS. Hosted CI and independent review of the
  corrected final head remain unverified. No merge.
