# Verify public explanation of captured topology edges

2026-12-28. [T041](../tasks/T-041_verify-architecture-acceptance.md), S01–S05 and AC01–06.
The current Linux Cloud native and adjacent checks used actual main `93381eaebd51f2eb6bb37cb10855b19e8c1403c9`
after [#323](https://github.com/p-rum/kgmaker/pull/323) and tested tree `70c055afab990575ef365c31a5dcd249789f1984`.
The standard suite used tree `58ede6a22869a16a2ce69ff27b207ae2ab54a0f7` on the preceding published #323 revision.
The sole subsequent difference is the upstream [Change338](338_verifyProcessNodeBudgetBoundary.md)
verification note. All source, tests, workers, fixtures and the root README match exactly.
The first parent of #323 is actual [#339](https://github.com/p-rum/kgmaker/pull/339)
`010402e5c350bbf7e5c54c65b5221f9632ce2f5a`. The test reuses the native [#325](https://github.com/p-rum/kgmaker/pull/325)
fixture and the release-only rejection merged through [#328](https://github.com/p-rum/kgmaker/pull/328)
as `0ba24435588825a1db4c8075b5af85ca6444d516`.
See the [acceptance inventory](../acceptance-inventory.md#t041--scoped-static-architecture-acceptance)
and [delivery progress](../production-analysis-progress.md).

The existing two-checkout test now exercises the public explanation for all four Kafka transport edges
and three resource edges. It compares each resource proof with its original captured record and
checks scope, context, evidence strength and the original unknown proof bucket. The JPA read reports the
canonical repository-relative Java path and SHA-256 for `OrdersRepository.java`. The Flyway
SQL migration and ledger manifest retain their own captured source proofs. Public explanation
reports `SOURCE_LOCATOR_UNAVAILABLE` for their canonical physical locators. Replaying the
stored wrong-realm capture and topology yields `UNKNOWN_ELEMENT` and no proof for the absent
consumer edge. That replay uses no supplied graph snapshot or live-source check.

## Acceptance matrix

| Criterion | Current scoped verification |
|---|---|
| T041-AC01 | The pinned Kafka test separates `orders.created` across two broker realms and excludes test-scope listener evidence from the production view. The unchanged historical HTTP fixture from [#204](https://github.com/p-rum/kgmaker/pull/204), replayed on the current tree, verifies the same `POST /orders` under distinct provider authority, explicit v1 selection, exclusion of the DTO from service nodes and separate production and test handlers. |
| T041-AC02 | `test_pinned_kafka_architecture_pipeline` checks the four Kafka edges and the database dependency, JPA read and external declaration, including their original proof references and hashes. The wrong realm retains the capture diagnostics and the missing edge has an explicit `UNKNOWN_ELEMENT` explanation. `test_native_http_topology_rejects_release_only_mismatch[java]` keeps provider, operation, context, OpenAPI path, pointer and hash fixed while changing its declared release. It verifies `REMOTE_CONTRACT_OR_RELEASE_INCOMPATIBLE` and an unresolved public boundary. |
| T041-AC03 | The real pinned Javac 21.0.6/K1 capture, public JSON/Markdown/Mermaid exports, Markdown parser and locked Mermaid 11.4.1/jsdom 26 renderer ran natively. The Kafka diagram rendered seven vertices and seven edges. The full standard suite used the exact product-identical tree described above. |
| T041-AC04 | The wrong scope and absent checkout preserve the last export, snapshots, sources and Git state. The wrong release preserves source, index, manifest and capture bytes and timestamps. Explicit replay runs with guards against subprocess, socket, SQLite and recapture. |
| T041-AC05 | Captured source strength, selected production context, unresolved boundaries and unknown availability remain explicit. The T016/T018 adjacent suite covers truncation propagation and filtered explanation of omitted alternatives. The original source-availability check distinguishes the missing consumer from available monorepo locators. |
| T041-AC06 | This note records exact evidence and omissions for the existing fixture, the original HTTP acceptance, the release-only negative and the public resource drilldown. The test changes no product arguments, APIs, schemas or fixtures. |

## Verification

| Cloud gate | Outcome | JUnit SHA-256 |
|---|---|---|
| Native Kafka, Java release-only and four related controls | 6 PASS, 0 SKIP, raw 0 | `4f08ff19d1b19dc0f2d260afceffe1d0f39d67feef434435e6740f504312dae2` |
| Original pinned #204 HTTP acceptance | 1 PASS, 0 SKIP, raw 0 | `f2a8e0fb3a0c458148b0bc1423b88c179fa40e5d56c045c60f6acbd98bae8e1f` |
| Adjacent T016 and T018 offline controls | 105 PASS, 0 SKIP, raw 0 | `d0b00b4574781707c0840f74da53afe84adc9c568dc45d81b319f719e4304814` |
| Standard CPython 3.13.18 suite | 3842 PASS, 1489 SKIP, 1 expected XFAIL, raw 0 | `023cc4a70587be41313ae7d8998bbf029370b4840d4960cc633b0a81cadf4fc8` |

Example for an explicit topology snapshot and the corresponding graph snapshot:

```sh
kgmaker architecture explain --capture-snapshot positive.json --scope production \
  --snapshot topology.json --graph-snapshot graph.json --element EDGE_ID
```

This scope uses independently captured HTTP and Kafka fixtures. Runtime application behavior, broker
and database activity, ledger communication and deployment availability remain outside the observed
static evidence. The existing CLI, read-only snapshot format, output formats and migration contract
continue unchanged. The public guides and root README already describe those paths accurately.
T044 retains its other prerequisites.

Observed provider wrapper exits were 0 for native and original HTTP, 0 for
the whole suite and 1 for adjacent. The cause of any nonzero wrapper exit is unverified.
The captured pytest statuses and JUnit results above are separate. On the adjacent tree,
the independent source roster, tracked diff and staged-tree checks each returned 0.
