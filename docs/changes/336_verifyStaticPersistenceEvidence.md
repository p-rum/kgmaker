# Verify static persistence evidence in the retry fixture

2026-12-27. Partial [T042-S01](../tasks/T-042_verify-process-acceptance.md#implementation-steps)
fixture evidence.

The [T042 combined fixture](292_verifyHttpKafkaRetryFlow.md) from
[PR #277](https://github.com/p-rum/kgmaker/pull/277) exercises HTTP and Kafka
branches. Extend its existing producer with a Java repository call and a declared
Flyway migration. The tests use isolated source fixtures and the existing JVM,
T015, process export and explanation APIs.

## Acceptance evidence

- **T042-AC01.** The accepted branch reaches the repository call before Kafka
  publication. Removing the call's outgoing transitions breaks reachability
  to publication. The declined branch reaches HTTP and cannot reach the call.
  Both trigger paths and the separate consumer groups remain covered.
- **T042-AC03.** The published JSON restores the same process, and the repository
  call explanation returns its captured Java locator under the same view
  fingerprint. The existing Markdown, Mermaid and retry explanation checks
  still use that export.
- **T042-AC05.** The T015 projection reports a framework-derived read with exact
  production context and repository and Flyway locators. Data availability is
  `UNKNOWN`. The process call remains `UNRESOLVED` and the exported provenance
  excludes the query and schema links. The offline checks guard database access
  and compare the fixture source and coordinator paths before and after reads.

[Test case and assertions](../../tests/test_t042_verify_process_acceptance.py) ·
[Native fixture setup](../../tests/test_t028_cross_async_process_boundary.py).

## Verification

Run the two native selections with the pinned JVM workers and Mermaid renderer.

```sh
KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 KGMAKER_REQUIRE_MARKDOWN_PARSER=1 \
  python3 -m pytest -q tests/test_t028_cross_async_process_boundary.py \
  tests/test_t042_verify_process_acceptance.py
git diff --cached --check
```

The merged PR #277 fixture was reconstructed from official blobs at
`84e4afd7d1da2bf8dcdd37f0e6c17719629c146e`. Both the original and extended
fixture runs had the same 63 passing cases, zero skips and raw exit 0.

The same selections passed on the scoped product source and fixtures reconstructed
from GitHub main `3eee721a8e9e63f3b70e045f841a51bba70b258c`. Both JVM
workers were rebuilt from those sources with pinned dependencies on JDK 21.
The Mermaid parser and SVG renderer ran with the pinned rendering dependencies.
This replay had 63 passes, zero skips and raw exit 0. Unrelated documentation
and repository metadata were outside the reconstructed scope.

The change affects test fixtures and documentation. No production schema or
persistent format changes require migration. The mapped unavailable HTTP
boundary, full S02 lifecycle, live application, database and broker, complete
target matrix, and full test suite have status `NOT_RUN` for this change.
Aggregate T042 and T044 acceptance remains `NOT_RUN`.
