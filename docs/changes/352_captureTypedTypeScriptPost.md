# Capture a bounded TypeScript DOM POST

## Purpose

T047-S09 needs a typed TypeScript request before a required-property mutation
can be tied to a cross-repository consumer. The existing pinned TypeScript
5.7.3 worker now records one narrow DOM `fetch` form, such as a function calling
`fetch('/orders', {method: 'POST', body: '{}'})`. It validates the resolved DOM
declaration, canonical call site, exact source hash, literal route range and
selected compiler context. The request body is omitted. The collector retains
at most 1,000 canonical witnesses and reports a coverage limit.

## Scope and compatibility

The existing HTTP request definition, T011 catalogue and W07 release mapping
carry the witness. The projected caller has `DEFINITION_ONLY` status. Exact
explicit workspace operation, scope, context, contract hash and release
requirements still apply. Stale source, incompatible release, ambiguous
providers, shadowed `fetch`, dynamic methods and spread options do not yield a
unique authorized W07 connection. The TypeChecker audit also rules out a
request if an explicit assignment in the analyzed project can replace the
selected DOM `fetch` declaration. This includes direct or indexed assignments
in files without callable bodies. Unrelated assignments and files outside the
analyzed program retain the request witness. Runtime execution
stays `NOT_OBSERVED`.
Runtime availability and payload compatibility stay `UNKNOWN`.

Changed paths cover the TypeScript worker, compiler witness validation and
HTTP materialization, catalogue projection, native W07 fixture and
[HTTP consumer documentation](../http-consumers.md). Existing source-only
and previously captured compiler contexts without this evidence remain
readable. T047-AC09 stays partial. Mutation impact propagation, dependency paths
and stored-view invalidation are pending.

## Verification

The native fixture ran on isolated checkouts with Node 24.22.3, TypeScript
5.7.3 and Javac 21 through the pinned JVM worker, with
`KGMAKER_REQUIRE_WORKERS=1`. The W07 selector for
`native_typescript_post_requires_exact_w07_evidence` on baseline
`79ff1b1300cc03d0c4a35704a104c5ffbfdd6e7e` with the fixture alone exited 1.
Exact and ambiguous cases were unresolved, while stale-source and
wrong-release controls passed (2 failed, 2 passed, 89 deselected).
The initial candidate ran those four cases and the existing JVM request
mapping variants successfully (6 passed, 87 deselected, 0 skipped, exit 0).
These results describe the initial candidate. On the exact combined source
and test tree `1441e70c101d1954fb7fbd98172825efeb1a3e47` based on
main `0ba24435588825a1db4c8075b5af85ca6444d516`, all eight selected
native tests passed with zero skips and raw exit 0. The selection includes
the four TypeScript POST cases, the existing JVM mapping controls, the
release-only topology test and the pinned TypeScript GET/React proof.
The subsequent indexed-write regression uses separate native TypeScript
programs for clean, direct write, literal index, constant index, possibly
matching index, unrelated global index and unrelated local index. On the
initial worker, the three relevant indexed writes incorrectly produced
a witness. A separate native fixture verifies the same boundary when the
assignment is the only executable content of another included module.
Direct and indexed writes each suppressed the POST witness, and clean,
unrelated and excluded-file controls retained it. The existing GET value
occurrence remained available in all five isolated worker probes.

On the exact source and test tree `ad3e0f8c333ed15fc28e27da562e961e025bc950`, the
standard Cloud suite passed 3,841 tests with 1,489 skips and one expected
XFAIL, raw pytest exit 0. The suite ran from `2026-12-28T04:51:28Z` to
`2026-12-28T05:00:34Z` on CPython 3.13.18 and pytest 8.3.4 with the Markdown
parser required. The native selection passed 20 tests with zero skips,
raw pytest exit 0. It used Temurin 21.0.6+7, Node 24.22.3, TypeScript 5.7.3,
React 18.3.1 and @types/react 18.3.18 from their checked lockfiles. The fresh
pinned K1 worker was built offline and has SHA-256 `bf00273fa3f9ab617fae6885f43eef87a90e3fce2d59b45647f3e3128ac93a23`.
The completion and handoff regression passed 63 tests with zero skips,
raw pytest exit 0.

```sh
KGMAKER_WORKERS_HOME="$PWD/workers" KGMAKER_REQUIRE_MARKDOWN_PARSER=1 PYTHONPATH=src \
  env -u KGMAKER_REQUIRE_WORKERS -u KGMAKER_REQUIRE_K2 -u KGMAKER_T041_RENDERING_DIR \
  -u KGMAKER_TEST_MAVEN_REPOSITORY python -B -m pytest -q -rs -p no:cacheprovider
PATH="$JAVA_HOME/bin:$NODE_BIN:$PATH" KGMAKER_WORKERS_HOME="$PWD/workers" PYTHONPATH=src \
  KGMAKER_REQUIRE_WORKERS=1 KGMAKER_TEST_MAVEN_REPOSITORY=/workspace/kgmaker-tools/maven-repository \
  python -B -m pytest -q -rs -p no:cacheprovider \
  tests/test_cross_service_contract_mapping.py tests/test_backend_frontend_value_flow.py \
  -k 'native_typescript_post_requires_exact_w07_evidence or test_native_typescript_post_respects_indexed_fetch_writes or native_typescript_post_audits_assignment_only_project_files or actual_explicit_http_request_mapping_preserves_unsubscribed_boundary or test_ac01_actual_backend_field_has_exact_ui_and_test_paths or native_http_topology_rejects_release_only_mismatch'
KGMAKER_REQUIRE_MARKDOWN_PARSER=1 PYTHONPATH=src python -B -m pytest -q -rs -p no:cacheprovider \
  tests/test_completion.py tests/test_completion_handoff.py
```

`JAVA_HOME` and `NODE_BIN` point to the pinned JDK and Node installation above.
