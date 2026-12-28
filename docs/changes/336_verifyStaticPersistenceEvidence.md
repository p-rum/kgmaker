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
boundary, full S02 lifecycle, live application, database and broker, and complete
target matrix have status `NOT_RUN`. The original candidate's full standard suite
also had status `NOT_RUN`. Aggregate T042 and T044 acceptance remains `NOT_RUN`.

## Current main rejoin

Actual main `6dcfe1ea6a3cb4ea65a8910f3d0720256fb6778f`, tree
`5b431175ced25c2c371575818b3c8c297933aa6a`. Exact tested rejoin
`9073801ff0496aa2163d7f82522185cb0fdb33e7` applies the published
two test files, this note, the task record and the four scoped documentation
changes. Its non-documentation roster including the root README has SHA-256
`4ba110e494593235318fe8dab410da0ea33cd62ead6a54d686cbf9ee67cb29fc`.
The existing T041 evidence row matches the current main bytes.

- Native scoped command above with actual Temurin 21.0.6+7, Kotlin
  2.1.10, both pinned JVM workers, Node 24.22.3, Mermaid 11.4.1 and
  jsdom 26.0.0. The parser and SVG renderer ran against the tracked lock.
  T028 60 and T042 3 PASS, 0 SKIP, raw 0 in 166.51s. JUnit
  SHA-256 `6615b3d45d9fd910642824dec8b8c96d84e8cc03b63ec0a0b893383b4ceb2877`, stdout
  `1896fb4052bcb52111eb05b19f1921c95544b4caf9ca0aec16d5b687f026c671`.
- Standard Cloud Python 3.13.18 and pytest 8.3.4 with Markdown required.
  `python -B -m pytest -q -rs -p no:cacheprovider` returned raw 0 with
  3,845 PASS, 1,490 SKIP and 1 XFAIL in 727.68s.
  JUnit has 5,336 cases and zero errors or failures.
  JUnit SHA-256 `676b497994a7c7453dfa1585ccbbc1b5a8cef4882f4a9a2e7c2cacc46c9daefb`, stdout
  `85203e6f1894d9c7b25ee06a8b4b8f8622e0f54b067db7b83d019d25d517b9ab`.
- Windows and hosted verification for this rejoin are `NOT_RUN`.
