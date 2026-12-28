# Verify native topology diffs across incompatible releases

2026-12-28. [T039](../tasks/T-039_diff-architecture-and-processes.md),
steps S03–S05 and scoped AC03–AC05. The verified baseline is
`6dcfe1ea6a3cb4ea65a8910f3d0720256fb6778f`, tree
`5b431175ced25c2c371575818b3c8c297933aa6a`.

The T039 topology tests already check a hand-labelled release mismatch.
The [earlier captured topology verification](259_compareServiceTopologyCaptures.md)
exercised distinct releases with the same logical edges. The existing
[native HTTP fixture](343_verifyHttpReleaseOnlyTopologyNegative.md) verifies a
release-only mismatch through public topology. Extend
`test_native_http_topology_rejects_release_only_mismatch` in
[`tests/test_cross_service_contract_mapping.py`](../../tests/test_cross_service_contract_mapping.py)
to pass those native cases to the public topology comparator as well.

The existing Java fixture keeps the workspace, production scope, selected
compiler contexts, provider, operation and OpenAPI bytes fixed. Its two explicit
T016 captures differ in the provider's declared release. The native source
capture retains a resolved HTTP binding under the original declaration and an
unresolved binding under the changed release. Comparing the positive capture
to itself returns `COMPARABLE` with empty changes. Comparing the two captures
returns `INCOMPARABLE`, reason `RELEASE_BINDINGS_MISMATCH`, and empty changes.
The report retains the actual selections, declared-release rosters and
capture identities. Sources, indexes, manifests, capture bytes and timestamps,
and the pre-existing report sentinel stay unchanged.

```sh
kgmaker architecture diff --root ./snapshots --before positive-pinned.json \
  --after release-mismatch-pinned.json --format json
```

## Verification

On exact source/test tree `1aabced18e039279a0101d07a27287dabcaf02ca`, the
offline worker built from that tree with Temurin Javac 21.0.6 and Kotlin
2.1.10 K1. The test used the checksum-verified HTTP fixture APIs.
`KGMAKER_REQUIRE_WORKERS=1` makes missing workers or pinned libraries fail the
native test.

| Cloud check | Outcome | SHA-256 |
| --- | --- | --- |
| Required native Java regression | 1 PASS, 0 SKIP, raw 0 | JUnit `becd1c5868d67a4c81f35dc07eabcec8b2d6dad75b4175a38e972a524101f25e` |
| T039 process and topology diff plus T032 store regressions | 115 PASS, 0 SKIP, raw 0 | JUnit `b2dcdb0d2c60c5d0a804b08302155707d550e1397f0a63bac23de8f2c8c60e04` |
| Direct public CLI on the two native fixture captures | Both raw 0 with empty stderr, 25 files preserved byte and timestamp exact | Receipt `06615a1735e5bb4a7f3883532951d95c708e03b2e5135998e8dcdcb8e2fd2b50` |

```sh
KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src python -B -m pytest -q -rs \
  tests/test_cross_service_contract_mapping.py::test_native_http_topology_rejects_release_only_mismatch
PYTHONPATH=src python -B -m pytest -q -rs \
  tests/test_t039_diff_architecture_and_processes.py \
  tests/test_t039_diff_service_topology.py tests/test_t032_persist_process_review.py
```

The [existing CLI contract](../architecture-json-cli.md#compare-supplied-service-topology-captures-t039),
capability guides, root README, public schemas and task dependencies are
unchanged. No migration is required. The initial preparation did not run the whole
standard suite, Kotlin fixture, Windows or hosted checks. Compatible
cross-release pairing remains outside the verified scope, and T039 remains
`PARTIAL`. Runtime execution and availability remain unobserved by the comparison.

## Verification after the #321 merge

The exact T039 rejoin after [#321](https://github.com/p-rum/kgmaker/pull/321)
used actual main `f7bb6547d72911b07de5b015e32b7879b905fc95`,
tree `3035413a052da749f91ab9ed6eea16430039db01`, and tested tree
`74a39c06433188339d9c21d18df73bb60950d828`.

- Standard Cloud CPython 3.13.18 and pytest 8.3.4 with Markdown required.
  The whole suite had 3,845 PASS, 1,490 SKIP and one expected XFAIL, raw exit 0.
  JUnit has 5,336 cases and zero errors or failures. JUnit SHA-256
  `aeadcdda7d1a114a90a17b010af1259de570017d85101e994e2c45b0db673714`.
- The real native Java regression, both T039 diff modules and completion
  tests had 84 PASS and zero skips, raw exit 0. JUnit SHA-256
  `315371cf6441188d0fa630a31a3478a61ecf0583deb977d50915ebde04dc9ed9`.
  Direct public CLI replay returned raw 0 for each pair and preserved
  the bytes and timestamps of 25 files. The incompatible declaration
  yielded `INCOMPARABLE`, `RELEASE_BINDINGS_MISMATCH` and an empty change set.

## Current documentation rejoin

Actual main `7c0cfb06633d7c9e570102f80e147270f09702a3`,
tree `9f458bc84593cdeef600d7a3f14e554bae8ef123`, includes the
[#344](https://github.com/p-rum/kgmaker/pull/344) evidence receipt.
This rejoin preserves its documentation. All non-documentation paths and
the root README match the full-tested tree exactly. T039 remains
`IN_PROGRESS / PARTIAL`.

The final isolated Java fixture and completion tests on
`b1405b8788148c2bf6f0f18dd6f23a0593c9cf67` had 17 PASS and zero skips,
raw exit 0. JUnit SHA-256 `dc8d2da513b01c09b5b5272b3f2c66866e0ac30f34f3d6eb14740c9a20b7adec`.
The jobs=4 planner retained all 154 items, 474 ordinary edges, four
conditional edges, two verification edges, and dispatch order.
