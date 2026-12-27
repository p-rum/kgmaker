# Verify HTTP release-only rejection in public topology

Date 2026-12-27. [T041](../tasks/T-041_verify-architecture-acceptance.md)
scoped S03–S05, AC02, AC04 and AC05. Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`.

The existing native T014 test changes both provider and contract when it
makes a second release incompatible. The earlier external T041 scenario
covers the broad HTTP v2 case. The new tracked test keeps the same provider,
operation and OpenAPI content hash, and changes only its declared release
from `declared-v1` to `declared-v2`.

The unchanged declaration produces the expected checkout-to-orders HTTP edge.
The changed declaration reports `REMOTE_CONTRACT_OR_RELEASE_INCOMPATIBLE`
and an unresolved public topology boundary with no affirmed HTTP edge. The
test preserves the production context selection and checks that sources,
indexes, manifests and explicit capture files keep their bytes and
modification times. Runtime execution
remains unobserved, with availability unknown. The [existing CLI contract](../architecture-json-cli.md)
applies. Production code and schemas are unchanged.

## Verification

Isolated current-main Linux product projection, actual Java capture on
Temurin 21, rebuilt pinned K1 and the pinned fixture APIs. Five cases passed
with zero skips and exit 0. The selector includes the new public negative,
two adjacent native HTTP checks and two pure topology checks.

```sh
KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src python -m pytest -q -rs \
  tests/test_cross_service_contract_mapping.py::test_native_http_topology_rejects_release_only_mismatch \
  'tests/test_cross_service_contract_mapping.py::test_actual_explicit_http_request_mapping_preserves_unsubscribed_boundary[java]' \
  'tests/test_cross_service_contract_mapping.py::test_actual_same_url_versions_require_explicit_pair_and_keep_candidate_set[java]' \
  tests/test_t016_aggregate_service_topology.py::test_public_http_summary_retains_exact_origin_expansion_and_independent_baselines \
  tests/test_t016_aggregate_service_topology.py::test_missing_service_owner_stays_boundary_and_never_name_matches
```

Aggregate T041, mixed HTTP/Kafka, full suite, Windows and hosted checks are
`NOT_RUN` for this change.
