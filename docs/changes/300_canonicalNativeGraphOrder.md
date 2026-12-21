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

The tested local product `33f901014833fb10d24564b01808c605ae6e22da` and the published corrective PR [#285](https://github.com/p-rum/kgmaker/pull/285) product head `8b77060fdea09cebdd751b1a876abe0bd6a27c7f` have identical tree `c9ac31ffa005d865c896c67b0d5d76c4444012d1`. All completed checks below apply to that exact product tree. Python 3.12.16 / pytest 8.3.4 on Linux; real native toolchains and pinned dependencies as above. This evidence update modifies documentation only.

| Check | Result | Command and scope |
|---|---|---|
| Corrective React adapter and freshness tests | PASS, 5 passed / 78 deselected, exit 0 (24.41 s) | `KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src python -m pytest -q -rs tests/test_ui_events.py -k 'changed_or_unsupported_library or intrinsic_and_verified_wrapper or published_context_detects_package_change'`; all three original concrete failures, positive exact adapter and offline published-context invalidation. |
| Persistence realm module, actual K1 and K2 | PASS, 40 passed / 0 skipped, exit 0 (81.23 s) | `KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 KGMAKER_TEST_MAVEN_REPOSITORY=<pinned repository> JAVA_HOME=<JDK21> PYTHONPATH=src python -m pytest -q -rs tests/test_persistence_realms.py`; both original failures, realm ambiguity, exact source/hash proof, untouched other contexts and offline canonical coexistence. |
| Full dependency-free suite | PASS, 3364 passed / 1444 skipped / 1 expected xfail, exit 0 (232.22 s) | Clean detached identical source/product tree without optional prepared workers/dependencies: `PYTHONPATH=src python -m pytest -xq -rs`. Explicit skip reasons include external build dependencies, native compiler/React, Mermaid and OS-specific tests. |
| Installed wheel, pinned AC14 oracle | PASS, 3 passed / 19 deselected, exit 0 (75.90 s) | Build exact product with `python -m pip wheel --no-deps --no-build-isolation --wheel-dir <dir> .`, install into clean wheel environment; `KGMAKER_TEST_PETCLINIC_KOTLIN_ROOT=<pinned c8a715b8 checkout> PYTHONPATH=<test runner site-packages> <wheel venv>/bin/python -m pytest -q -rs -o pythonpath= tests/test_incremental_equivalence.py -k s14`. All 122 installed Python modules compared byte-for-byte to the product source. Wheel SHA-256 `374ab59a4a3da986acd40fed2eb80fa12862cc0cc59b7c860aa02481de925e6c`. No project execution; 20 independent hash seeds, byte parity, changed owner/support, immutable reader tests. |

Additional optional native expansion (not a mandatory correction gate): `KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 KGMAKER_TEST_MAVEN_REPOSITORY=<pinned repository> JAVA_HOME=<JDK21> PYTHONPATH=src python -m pytest -q -rs tests/test_jpql_hql_grammar.py tests/test_named_query_containers.py tests/test_criteria_queries.py tests/test_schema_compatibility.py tests/test_spring_proxy_async.py` completed **exit 1, 117 passed / 19 failed / 27 errors (186.67 s)**. All 46 failures/errors are exclusively the same absent-prerequisite exception at `tests/test_criteria_queries.py:37`; the collected Criteria module has exactly 46 items, and all 117 non-Criteria cases in the four other modules passed. No code assertion failed. QueryDSL fixture tests were blocked before worker execution. The isolated setup reproduction (`KGMAKER_REQUIRE_WORKERS=1 KGMAKER_TEST_MAVEN_REPOSITORY=<pinned repository> PYTHONPATH=src python -m pytest -q --tb=short tests/test_criteria_queries.py::test_actual_criteria_specification_querydsl_and_fragment`) exited 1 with one setup error at `tests/test_criteria_queries.py:37`: absent Jakarta Annotation 2.1.1; QueryDSL core, JPA Jakarta, APT, codegen and codegen-utils 5.1.0; mysema commons-lang 0.2.4; javax.inject 1; ECJ 3.26.0. These optional Criteria fixtures are not in the original compiler-workers job command; this is a **BLOCKED optional prerequisite**, not a passing check. No optional QueryDSL dependencies downloaded to mask setup failures.

Documentation evidence: completion parser `PYTHONPATH=src python -m pytest -q tests/test_completion.py` passed (16 passed, exit 0), and `git diff --check` on this evidence-only update passed. The original merged delivery remains PARTIAL pending corrective integration; the published corrective product is VERIFIED_IN_SCOPE by the mandatory checks above. The new PR's remote full native CI remains unverified. Independent current-head review and merge remain pending. No claim of a complete platform/native framework matrix or completed delivery.


## Verified corrective merge receipt (2026-12-21)

The earlier PR_OPEN/PARTIAL status records the state before the corrective
integration. [PR #285](https://github.com/p-rum/kgmaker/pull/285) was independently
[approved](https://github.com/p-rum/kgmaker/pull/285#pullrequestreview-6434939473)
on exact head `4fe254fbfb65522bbbb616d214fdd303311d0afc` against
`2947beb564ef5c1fbad1a15d6fa00423c02e0226`. The actual main merge
`bcb39b5e5e58ee4a91ff95efadb90e4a1d619c39` has the approved head tree
`d32a77b004001edca47f2a8d45b29c3323cece64`. Product
`8b77060fdea09cebdd751b1a876abe0bd6a27c7f` / tree
`c9ac31ffa005d865c896c67b0d5d76c4444012d1` passed the scoped checks
recorded above, including all five previously failed cases. Delivery now
MERGED, verification VERIFIED_IN_SCOPE. Previously blocked optional QueryDSL
coverage and the broader remote native matrix remain unverified; they are
not reclassified as PASS. The #284 integration is rechecked separately.
