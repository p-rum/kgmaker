# Canonical native graph order after integration

- Task: [T047-S14](../tasks/47_addReliableIncrementalContext.md#t047-s14--canonical-graph-order-across-processes), T047-R14 / T047-AC14.
- Date: 2026-12-21.
- Base: `2947beb564ef5c1fbad1a15d6fa00423c02e0226` (PR 282 merged); original S14 integration [PR 280](https://github.com/p-rum/kgmaker/pull/280), [change 295](295_canonicalGraphOrder.md).
- Delivery: corrective implementation, independent review and merge pending.

## Delayed CI finding

The compiler-workers job [156522826547](https://github.com/p-rum/kgmaker/actions/runs/50724099880/job/156522826547) for PR 280 head `c738f748d96b10511016e7859e9f9a20a506df0e` concluded FAIL (5 failed, 1,452 passed, 1 skipped in 1,944.40 s) after the original integration. The mandatory local S14 20-seed SOURCE_ONLY acceptance and prior subset evidence remain historical; they did not exercise the React mutation or multi-realm native fixture. These concrete new findings must be fixed, not dismissed as supplementary CI.

- Three `test_changed_or_unsupported_library_never_reuses_version_rule` cases (`runtime-version`, `types-version`, `declaration`) compared `graph.contexts[-1]`, which had been the appended compiler context. Canonical context ordering instead puts the unchanged SOURCE_ONLY record last. Both fetched graphs had different selected compiler contexts and no changed-library event evidence; positional selection made the test compare the wrong identity. The test now asserts the original derived event handlers, rejects the changed adapter evidence and compares the unique TypeScript production BUILD_IMPORT record matching the returned inspection context, also checking the full graph fingerprint changed.
- Both actual `test_actual_two_persistence_units_choose_their_own_physical_realm` variants (K1/K2) failed unchanged foreign-node ordered equality. The canonical persisted graph is sorted by source location and complete record, but direct `augment_framework_graph` sorted only by node ID and partial inventory rules. Return one `KnowledgeGraph.canonical_order()` result instead. This reuses the same canonical order as persistence and other graph readers; it sorts inventories, not ordered proof payloads. The native equality test stays intact and now also asserts canonical result. The offline framework coexistence test exercises conflicting ID and source order, preserves foreign proof/edge/node and checks no input mutation.

No change to fingerprint version, graph codec, compiler adapter, context identities, realm selection, authorization, migration, CLI arguments, or public meaning of evidence. Existing source/feature/workflow guides and examples remain accurate; no duplicate migration or new build operation was introduced. Production consumers of positional `contexts[0]` were searched: project coverage uses the unique selection from `inspection_cli.indexed`; build/runtime/process-path, workspace release binding, business process, framework, view explanation/diff and service producer readers select exact IDs, scoped realms or enforce uniqueness. No production `graph.contexts[-1]` consumer was found.

## Reproduction (unmodified source/tests)

Separate clean worktrees, pre-S14 `3c496f26dcf68c7adcdd225c0c16ec785c4f9ed1` versus base `2947beb564ef5c1fbad1a15d6fa00423c02e0226`. Node 24.24.0 with TypeScript worker's pinned lock and `npm ci --ignore-scripts --prefix fixtures/build-inspection/frontend` (React and types lock). Full Temurin JDK 21.0.6+7, locally prebuilt locked Kotlin K1/K2 2.1.10 workers (worker source unchanged across these revisions), and exact pinned JPA/Spring jars/POMs checked by `jpa_api_jars()` (no database, app, or build execution).

| Command | Pre-S14 | Base after S14 |
| --- | --- | --- |
| `KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src python -m pytest -q -rs tests/test_ui_events.py -k changed_or_unsupported_library` | PASS 3 / 80 deselected (20.53 s) | FAIL 3 / 80 deselected (20.88 s), context IDs same because wrong record selected |
| `KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 KGMAKER_TEST_MAVEN_REPOSITORY=<pinned repository> JAVA_HOME=<JDK21> PYTHONPATH=src python -m pytest -q -rs tests/test_persistence_realms.py -k actual_two_persistence_units` | PASS 2 / 38 deselected (80.23 s) | FAIL 2 / 38 deselected (69.19 s), foreign node order |

## Corrective evidence

The isolated initial offline coexistence regression passed. Exact immutable candidate native and full suite checks are pending; do not interpret this intermediate record as ready for review.
