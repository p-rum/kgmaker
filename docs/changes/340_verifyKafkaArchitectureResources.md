# Verify static data resources in the Kafka architecture fixture

2026-12-27. Partial [T041-S01 through S05](../tasks/T-041_verify-architecture-acceptance.md#implementation-steps)
and T041-AC02, T041-AC04 and T041-AC05. The
[existing two-checkout fixture](../../fixtures/architecture-acceptance-kafka/matrix.json)
adds a Java JPA repository and Flyway migration for the production `orders`
service and a declared external ledger. The existing CLI and format versions
apply to the fixture and its captured views.
[Expected relationships](../../fixtures/architecture-acceptance-kafka/expected.json).

## Acceptance evidence

- **T041-AC02.** The topology contains exactly the expected resource edges.
  The database dependency cites the Flyway source and its content hash. The
  read cites the JPA query and its content hash. Both resource views retain
  those edges, with an explicit diagnostic for the mismatched Kafka realm.
- **T041-AC04.** The invalid scope returns exit 2 with
  `CAPTURED_SCOPE_MISMATCH`. Source bytes and the previous valid export are
  preserved. The export validates the JSON, Markdown and Mermaid artifacts.
- **T041-AC05.** The read and its original proof use the selected production
  context. The read is framework-derived and the ledger declaration is
  source-only. Data and runtime availability are unknown.

[Native fixture assertions](../../tests/test_t041_kafka_architecture_pipeline.py).

## Verification

Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`. The scoped source replay
used JDK 21, the rebuilt pinned K1 worker, prepared Maven dependencies and the
repository-pinned Mermaid renderer. The native selector passed one case with
zero skips and exit 0. Mermaid parsing and rendering checked seven vertices
and seven edges.

```sh
KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_MARKDOWN_PARSER=1 python -m pytest -q \
  tests/test_t041_kafka_architecture_pipeline.py::test_pinned_kafka_architecture_pipeline
```

Ten focused offline cases passed with zero skips and exit 0. They checked
resource provenance and foreign scope in public topology and preservation of
an earlier generation after a rejected or interrupted export.

```sh
python -m pytest -q \
  tests/test_t016_aggregate_service_topology.py::test_resource_contradicting_refs_and_original_status_survive_separately_from_remote_proof \
  tests/test_t016_aggregate_service_topology.py::test_foreign_scope_claim_cannot_be_rewritten_into_selected_scope \
  tests/test_t038_publish_architecture_export.py::test_rejected_or_interrupted_export_preserves_previous_generation
```

The mixed HTTP/Kafka extension, separate wrong-release cases, live database,
broker and external system checks, full suite and aggregate T041 acceptance
remain `NOT_RUN` for this change.
