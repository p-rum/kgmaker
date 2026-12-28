# Verify HTTP release-only rejection in public topology

Date 2026-12-27. [T041](../tasks/T-041_verify-architecture-acceptance.md)
scoped S03–S05, AC02, AC04 and AC05. Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`.

The existing native T014 test changes both provider and contract when it
makes a second release incompatible. The earlier external T041 scenario
covers the broad HTTP v2 case. The new tracked test keeps the same provider,
operation and OpenAPI content hash, and changes only its declared release
from `declared-v1` to `declared-v2`.

The unchanged declaration produces the expected checkout-to-orders HTTP edge.
The captured mapping records `REMOTE_CONTRACT_OR_RELEASE_INCOMPATIBLE`.
The public topology shows an unresolved boundary with the captured origin
and a generic upstream rollup. No HTTP edge is affirmed. The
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

## Current-base verification, 2026-12-28

Main `6d6ce2dcb7feb33d114b07ca3853be13955351fc` includes the graph,
launcher and historical-review merges. The only conflict was the changelog
index. Record 343 follows 344 and precedes 337. The original fixture test
retains its published bytes. The clarification above identifies which
observation belongs to the capture and which appears in the public view.

The first invocation had two passes and three setup errors because the
fixture explicitly uses the checkout's worker directory. After placing
the pinned K1 worker there, the five documented selectors passed with
zero skips and raw exit 0 on exact source/test tree
`467cd786846781dab8ffef65763b7d6fee5742a1`. The indexed diff check passed.
The whole standard suite, broader T041 acceptance and hosted verification
for this integration remain unrun.

## Verification after the runtime read regression merge, 2026-12-28

The integration on main `e7dbaa060383f348d5344e81ac67cdd218784d14`
preserves the published HTTP fixture test and the merged Kafka and runtime
value evidence. The captured binding contains
`REMOTE_CONTRACT_OR_RELEASE_INCOMPATIBLE`. Public topology shows the
unresolved boundary and its original binding provenance.

The full Cloud standard suite passed 3,841 tests with 1,473 skips, one
expected XFAIL and raw exit 0 on tree
`ddffac04ac5c67fb37f1c373804656a0c4cf0435`. The five documented
selectors passed in Cloud with zero skips and raw exit 0 on the preceding
current-base integration tree `8d7502abed6b9a8b981d653315e9b67bc4a7664a`,
using the pinned JVM worker and Javac. The #338 join preserves the HTTP
test and every product, worker and fixture file for that run. The indexed
diff check passed. Aggregate T041 acceptance remains open.
