# Compiler inspection and explicit builds

Start with a source scan in the target project. Use explicit inspection when you
need resolved symbols. Import a matching build manifest when classpaths, generated
sources or bytecode matter. Compiler resolution, observed execution and data
availability are separate claims.

## Worker requirements

| Component | Reference configuration | Scope |
|---|---|---|
| Java | Full JDK 21, Temurin 21.0.6+7 | Javac trees, overloads and mixed sources |
| Kotlin | 2.1.10, default K1 compatibility mode | Language 1.9 subset, JVM descriptors and call bindings |
| Kotlin K2 | Standalone Analysis API 2.1.10 | Explicit selection, partial property, lambda and source CFG support |
| Bytecode | ASM from Kotlin distribution | Invocations, descriptors and bounded open-world hierarchy analysis |
| Maven | 3.9.9 | Effective session, dependencies, profiles, toolchain and ordered classpath |
| Gradle | 8.12.1 and 8.13 | Selected source sets, variants and build outputs |
| TypeScript | 5.7.3 with Node 24.19.0 | Program, checker, overloads and selected JSX events |

These are fixture configurations. Check [Windows limitations](windows-install.md)
separately. A core installation alone cannot supply an external toolchain.

<a id="instalace-mimo-checkout"></a>

## Prepare workers and inspect

In the package checkout, prepare the required worker resources. Package installation
and fixture commands below are explicit setup steps. Replace example paths.

```bash
python workers/jvm/build.py --kotlin-home /path/to/kotlinc \
  --maven-repository /path/to/maven-repository --java-home /path/to/jdk21
python workers/build/build.py --maven-home /path/to/apache-maven-3.9.9 \
  --java-home /path/to/jdk21
npm ci --ignore-scripts --prefix workers/typescript
npm ci --ignore-scripts --prefix fixtures/build-inspection/frontend
```

For a wheel, prepare workers before packaging and use a separate target environment.

```bash

python -m pip wheel --no-deps --no-build-isolation --wheel-dir /tmp/kgmaker-dist .

python -m pip install --no-index --no-deps /tmp/kgmaker-dist/kgmaker-0.1.0-py3-none-any.whl
kgmaker scan --root /path/to/project
kgmaker inspect frontend --root /path/to/project

KGMAKER_WORKERS_HOME=/opt/trusted/workers kgmaker inspect code --root /path/to/project
kgmaker inspect frontend --root /path/to/project --worker-home /opt/trusted/workers
```

<a id="explicitní-lokální-build"></a>

### Explicit build workflow

Review the plan, selected project, tools, network settings and side effects before
execution. A build can run project code. Use an isolated, trusted fixture.

```bash
kgmaker project build-plan --root fixtures/build-inspection/maven \
  --phase test --offline --java-home /path/to/jdk21 \
  --output /tmp/kgmaker-plan.json
kgmaker project build-run --plan /tmp/kgmaker-plan.json
kgmaker project build-import --root fixtures/build-inspection/maven \
  --manifest /absolute/path/from/build-run/manifest.json
kgmaker inspect code --root fixtures/build-inspection/maven \
  --build-id BUILD_ID --context root:main
kgmaker inspect frontend --root fixtures/build-inspection/frontend --ui-framework react
kgmaker coverage report --root fixtures/build-inspection/frontend --format json
kgmaker callgraph callees --root fixtures/build-inspection/frontend --symbol SYMBOL_ID
kgmaker flow render --root fixtures/build-inspection/frontend \
  --entry SYMBOL_ID --view control-flow --format mermaid
kgmaker project inspect --root fixtures/build-inspection/maven --format json
kgmaker entrypoints --root fixtures/build-inspection/maven --format json
kgmaker runtime import --root fixtures/build-inspection/maven --manifest runtime-manifest.json
```

Offline readers check stored hashes and report stale contexts. A normal scan
does not run Maven, Gradle, Node or the application. Use explicit inspection to
refresh compiler evidence. Check [TypeScript freshness](typescript-freshness.md),
[callback evidence](typescript-callbacks.md) and [inspection cache](stage-content-cache.md).
Historical unresolved Javac member and relative named-import TypeScript
requests may produce a bounded `COMPILER_LOOKUP / RECHECK` after input
changes. A request/key and changed input do not prove a target; all prior
compiler authority is still subject to the selected capture's freshness.
See [historical unresolved requests](stage-content-cache.md#historical-unresolved-compiler-requests).

## Bounded static safeguard evidence

After explicit JVM inspection with the **actual** selected Spring compiler
classpath, component-scan packages and profile/condition context, use an exact
endpoint ID from `kgmaker entrypoints` and the selected compiler context:

```bash
kgmaker safeguards --root app --context CONTEXT_ID --target ENDPOINT_ID
```

The read-only schema-version-1 report contains a selected snapshot fingerprint,
context/target IDs, content-fingerprinted safeguard records and exact evidence
IDs/source byte hashes and lines. `PROVEN_STATIC` means assignment in this
bounded static model, not proof of actual enforcement, completeness or runtime
security. `CONDITIONAL` describes a declaration with missing/unsupported
applicability; `UNKNOWN` means no supported assignment, not a vulnerability.
Coverage stays `PARTIAL` and execution `NOT_OBSERVED`. Stale or ambiguous
compiler contexts are rejected; inspect explicitly, never refresh as a side
effect of reading safeguards. Compiler declaration proofs must match the
selected capture's producer, origin and freshness. Existing Spring-derived
proofs use their exact context and rule-set references; an incompatible
producer/rule/freshness record cannot be promoted merely by a content checksum.

Supported first subset: direct managed Spring MVC controller endpoint with
resolved `@PreAuthorize` simple literal role/authority or authenticated check
(or bounded `@Secured` role list), unique directly active
`@EnableMethodSecurity` with compiler-resolved `prePostEnabled=true` or
`securedEnabled=true` for the matching annotation family and explicit class-proxy
strategy; a plain public directly declared interceptable class/method without
superclass/interface ambiguity. An omitted enablement member for which the
compiler does not supply the actual value stays conditional. Profile-disabled,
ambiguous, unsupported proxy, hierarchy, class-level authorization combinations,
self-invocation or dynamic authorization remain conditional.
Exact resolved MVC `@RequestBody @Valid` parameter with a local non-generic DTO
and a directly declared matching default-group field constraint is a static
validation assignment, not proof of provider invocation. Javac and K1 Kotlin
value-parameter/field annotations are supported; unmodeled compiler metadata,
including K2 Kotlin method-annotation/parameter coverage, remains unknown.
Custom meta-annotations, filter chain/matcher ordering, inherited/grouped/nested
validation, tenant/data-access predicates and other application semantics are
not determined by this subset. A property named `tenantId` is not tenant proof.

Optional `--mapping mapping.json` accepts only explicit versioned user
assertions with exact selected target ID, kind, enforcement, nonempty conditions
and exact captured source path/line/SHA-256 citations. For example, with actual
IDs and source SHA-256 substituted:

```json
{
  "schema_version": 1,
  "mappings": [{
    "target_id": "EXACT_TARGET_ID",
    "kind": "DATA_ACCESS",
    "enforcement": "SERVER",
    "conditions": ["Owner-declared data-access condition"],
    "sources": [{"path": "src/main/java/example/NoteController.java", "line": 11, "sha256": "EXACT_SOURCE_SHA256"}]
  }]
}
```

Mappings are always `USER_DECLARED` / `CONDITIONAL`, never automatic compiler
proof. TypeScript mappings are `CLIENT` only and never establish server
validation. Invalid or stale citations fail rather than guess. The local
[fixture](../fixtures/safeguards/README.md) includes separately permitted,
in-process negative and positive runtime tests, not run by safeguard reads.
No stored graph schema migration or new independent evidence store is required.

## Persistence and named queries

Inspect the target before querying. Use captured annotations, XML and exact query
identities. Distinguish source intent from executed SQL. Ambiguity, dynamic query
construction and incomplete realm selection limit the result.

```bash
kgmaker inspect code --root app
kgmaker query --root app --scope production Order.byStatus
```

### Named query containers (T003-S06-W06)

JPA named queries share a catalog within the selected compiler context and
persistence unit. Single, repeatable and container annotations use the same
normalization for Jakarta and javax persistence identities. XML declarations
can appear at the root or within an entity or mapped superclass. Respect
metadata-complete and exclude-unlisted-classes. Conflicting definitions stay
ambiguous. A Spring Data named query requires a unique supported target.

<a id="klasifikace-vstupů-orm-xml"></a>

### ORM XML inputs

Inspect `context.jpa_xml_inputs.inputs`. An absent in-project file or a link
to a missing in-project target is missing. A loop, resolution failure or
out-of-project target is invalid. Classification drift makes the affected
compiler context STALE. See [XML checks](changes/153_classifyLoopedJpaXmlInputs.md).

### Record a test build

For an explicit test-phase plan in a single Git checkout use
`project build-run --record-verification TASK_ID` with the plan. Inspect the
[verification record](delivery-workflow.md#record-a-test-run) before relying on it. The optional POSIX Angular/Vitest
[npm capture](delivery-workflow.md#explicit-angularvitest-npm-capture)
requires a distinct approved npm plan and records test evidence only; it does not
provide a compiler/exporter manifest.

## T003-S03-W02: explicit custom source sets

Gradle exporter `gradle-source-sets-2` reads `SourceSetContainer` rather than
inferring variants from build-script text. Exact built-ins `main`, `test`,
`testFixtures` map to production/test/test_fixture. Projects may explicitly supply
`ext.kgmakerSourceSetScopes = [integration: 'test', tooling: 'development']`
in Groovy (`extra["kgmakerSourceSetScopes"] = mapOf("integration" to "test")`
in Kotlin DSL). Allowed values are production/test/test_fixture/development/unknown.
Custom names without a declaration remain unknown with UNMAPPED_GRADLE_SOURCE_SET;
invalid declarations yield unknown with INVALID_GRADLE_SOURCE_SET_SCOPE. No
substring heuristic grants test or production scope. Per-context `scope_origin`
records GRADLE_CONVENTION / EXPLICIT_MAPPING / UNKNOWN; source-set IDs retain
project identity. Existing manifests without this additive field remain accepted;
graph/store v1/v2/v3 and worker transport do not change. Generated sources retain
existing execution/hash binding. This does not add Android/KMP variant APIs.

Explicit workflow (after reviewing the content-bound build plan):

```bash
kgmaker project build-plan --root . --build-system gradle --executable /path/to/gradle --offline --output /tmp/gradle-plan.json
kgmaker project build-run --plan /tmp/gradle-plan.json
kgmaker project build-import --root . --manifest /path/from/build-run/manifest.json
kgmaker inspect code --root . --build-id BUILD_ID --context :integration --scope test
```

Real Gradle 8.13 fixture in `tests/test_gradle_variants.py` covers main/test,
generated Java, custom mapped integration and unknown contest under src/main;
negative tests cover conflicting memberships and invalid provenance without mutation.

### Review fixes: source-set freshness and convention provenance

The `selected-source-set-1` JVM snapshot introduced source-set membership for a
supplied project model. Capture, pre-publication checks and offline replay share
the same helper for selected module/set membership (including
`:generated`), configuration directly in root/module ancestor directories, Gradle
configuration under those directories, and explicit build/settings scripts. Selected
resources remain inputs; sibling source sets/resources are excluded even with an
identical scope. Configuration additions/removals and selected source additions are
compared by content inventory. Legacy contexts without the marker retain their
original scope-wide freshness gate until reinspection; no silent narrowing occurs.

A supplied GRADLE_CONVENTION now requires exactly main→production, test→test or
testFixtures→test_fixture. Custom sets must use EXPLICIT_MAPPING or UNKNOWN.
Manifests lacking scope_origin remain accepted as legacy, without inventing a
conventional origin. Negative imports validate before changing the store.
`tests/test_gradle_variants.py` covers offline scan/hook/current_graph without
subprocesses, shared/selected config invalidation, forged convention rejection,
byte-for-byte preservation and valid/legacy provenance.

## T003-S03-W03: Gradle composite identity

`gradle-composite-1` coordinates explicit `kgmakerExport` tasks in included builds
inside the captured snapshot. Each build writes a separate fragment; the root
merges completed fragments. Included repository IDs derive deterministically from
the build-root-relative path, not project names. Context IDs include that identity;
modules with the same name in separate builds remain distinct. `build_root` is an
optional manifest field; imports reject ambiguous repo/build-root ownership.
Existing manifests without it and graph/store v1/v2/v3 remain readable.

The existing ordered `classpath` and `realm` carry dependency evidence. Gradle's
resolved project substitution selects current included outputs over stale external
artifacts with the same coordinates. The runner preserves Gradle order, records
content hashes and retains the included repo identity. Jar ownership comes from
actual Gradle archive tasks; conflicting output ownership yields
AMBIGUOUS_BUILD_OUTPUT_REALM without choosing either repo.

A classpath realm requires one matching, execution-bound producer output
with the same hash. A Jar task declaration cannot prove the artifact exists.
Conflicting or missing producer realms block manifest publication.

```bash
kgmaker project build-plan --root . --build-system gradle --offline --output /tmp/composite-plan.json
kgmaker project build-run --plan /tmp/composite-plan.json
kgmaker project build-import --root . --manifest /path/from/build-run/manifest.json
kgmaker inspect code --root . --build-id BUILD_ID --context INCLUDED_CONTEXT_ID --scope production
```

`tests/test_gradle_included.py` uses actual Gradle8.13 with duplicate lib modules,
a stale local Maven jar and an independent external file dependency. It verifies
substitution, exact classpath order, separate repo IDs and included inspection
inputs; negative tests verify ambiguous realm ownership and no-mutation import
failure. Included roots outside the captured tree emit UNBOUND_INCLUDED_BUILD;
missing fragments emit INCLUDED_BUILD_EXPORT_UNAVAILABLE. Such scope is PARTIAL,
never evidence of complete source coverage. Non-Java model aggregators retain
UNSUPPORTED_GRADLE_VARIANT diagnostics. No implicit process is added to offline
analysis commands.

<a id="t003-s04-w01--explicitní-k2-analysis-api"></a>

## Kotlin K2

Prepare the separate backend before selecting it. Missing resources fail explicitly
without a silent switch to K1.

```bash
python workers/jvm/fetch_k2.py --output /tmp/kgmaker-k2-api
python workers/jvm/build.py --backend k2 --analysis-api-home /tmp/kgmaker-k2-api \
  --kotlin-home /opt/kotlinc-2.1.10 --maven-repository /opt/trusted-m2 \
  --java-home /opt/jdk-21
kgmaker inspect code --root project --kotlin-backend k2 --kotlin-version 2.1.10 \
  --worker-home /opt/kgmaker/workers \
  --classpath /opt/kgmaker/workers/jvm/target-k2/lib/kotlin-stdlib.jar
```

## Ordered dependency dispatch

Javac, Kotlin and ASM distinguish declared targets from candidates on the selected
ordered classpath. Private, static and final calls do not expand virtually.
Missing, truncated, corrupt or shadowed hierarchies limit dispatch completeness.
Receiver and declared contract must both match. Type-variable and intersection
receivers can retain only the declared target. Check the selected artifact realm
and source overlay before drawing conclusions.

```bash
kgmaker inspect code --root project --manifest /approved/build-manifest.json \
  --context BUILD_CONTEXT_ID --kotlin-backend k2 --worker-home /approved/workers
kgmaker query --root project --context ANALYSIS_CONTEXT_ID app.DirectSelector
```

## Spring import selectors and registrars

Resolve only supported statically identifiable imports. Dynamic selectors,
registrars and FactoryBean declarations can leave unknown targets. Registration
intent does not prove a live bean. Do not execute user configuration during
analysis.

```bash
kgmaker inspect code --root project --build-id BUILD_ID --context CONTEXT_ID

```

## Required CI prerequisites (T003-S11-W04)

`compiler-workers` explicitly prepares pinned JDK21, Kotlin2.1.10, K1/K2
workers, TypeScript5.7.3, the mixed Maven fixture and Spring6.2.2 API inputs.
`KGMAKER_REQUIRE_WORKERS=1`, `KGMAKER_REQUIRE_K2=1` and
`KGMAKER_REQUIRE_SPRING_IMPORTS=1` turn missing prerequisites into failures.
The exporter job separately sets `KGMAKER_REQUIRE_EXPORTERS=1` and runs actual
Maven/Gradle exports from an installed wheel. These flags belong to the test
matrix; they do not authorize implicit builds in product commands.

Run `python -m pytest -q tests/test_mandatory_worker_ci.py` to exercise the
existing setup gates against absent K1, TS, K2, JDK and mixed-build inputs,
with each flag unset, zero and one. The 15 negative cases assert the actual
FAIL/SKIP exception contract, no subprocess, no worker-home creation and
preservation of the last valid graph bytes. They acknowledge earlier
prerequisites only to reach the selected missing input; positive execution
remains the separate actual compiler/installed-exporter fixture suite.
Spring API absence/corruption and exporter absence retain their existing
negative tests. Local source-only suites may SKIP actual integrations; a
second-JDK exploration is explicitly outside the required one-JDK matrix.
Graph/store/protocol formats and runtime worker discovery are unchanged.

## Default body source mapping

T003-S04-W02 adds declaration mappings on the existing explicit bytecode path:

```bash
kgmaker inspect code --root project --build-id BUILD_ID --context CONTEXT_ID
# Import a validated execution-bound build manifest before selecting bytecode roots.
# No compilation is triggered by scan, graph queries or source-only inspection.
```

Bytecode method IDs and generated call-site identities remain separate from source
methods. Generated methods use their actual artifact realm scope and keep direct
`path`/`range` empty; even an otherwise identical test-scope artifact cannot claim
a production source declaration. `source_mapping_ids`, `source_mapping_reason`, `source_mapping_path` and
`source_mapping_range` describe the enclosing **declaration**, never an exact source
call expression. `maps_to_source` facts retain source hash/range, selected context and
bytecode artifact hashes. Every generated call site has a localized `BYTECODE_ONLY_CALL_SITE` diagnostic:
its declaration mapping does not prove a call-expression position.
Generated instruction `path`/`range` remain absent;
`source_line`/`SourceFile` are raw debug attributes, not inferred locators.

The verified matrix uses JDK 21.0.6, Kotlin 2.1.10 and both explicit K1/K2 workers:
Java interface default bodies and Kotlin `-Xjvm-default=all` use an exact declared
owner/name/descriptor. Kotlin `-Xjvm-default=disable` DefaultImpls requires Kotlin
Metadata (synthetic class + interface), a unique InnerClasses outer interface, an
exact static receiver type, the same repository/module/source-set/scope realm and an actually declared interface signature matching
the source symbol. The suffix alone proves nothing. Generic Java bridges require
both ACC_BRIDGE/ACC_SYNTHETIC, a straight-line load/cast/single same-owner delegate/
return body, no handlers and an actual nonsynthetic target declaration. Value and
void returns are covered. Duplicate class owners never yield source mappings.
Other generated shapes, absent or mismatched source
signatures stay bytecode-only with localized `BYTECODE_ONLY_SOURCE_MAPPING`.
No-debug fixtures remove only debug attributes from actual compiler output;
source declaration locations remain available through compiler attribution.

This is an additive worker-v1 payload extension; graph v1/v2/v3 readers and existing
IDs/store format remain unchanged. It does not map statement-level lines, default
argument masks, coroutine state machines, arbitrary bridges/dependency bodies or
prove runtime dispatch/availability. Source-only mode has no new process path.

Direct source mappings additionally require a compiler-proven `jvm_static` flag
matching the physical method. Javac, K1 descriptor/codegen API and K2 light methods
provide this flag; absence means UNKNOWN, not an inferred method-name convention.
Bridge delegates must remain instance-compatible. DefaultImpls retains its explicit
static-helper/interface-instance signature transform. Stale source static/instance
changes never yield a source mapping even inside an identical repository realm.

## Argument to parameter bindings

T003-S07-W01 uses the existing canonical method and parameter IDs plus call-site
argument value occurrences. Worker protocol v1 and graph/store v1/v2/v3 are
unchanged; `argument_mapping_version=1` is additive. Formal IDs use the existing
`METHOD_ID:parameter:INDEX` convention, independently from parameter names.

| Compiler | Supported static binding proof | Explicit boundary |
|---|---|---|
| Javac/JDK21 | Attributed overloads, ordinary method/constructor arguments, vararg element/array binding; generic methods use instantiated executable formal types | Erroneous/unresolved calls; generic constructor vararg packing without instantiated formal; unavailable expression locator |
| K1/Kotlin2.1.10 | Successful resolved call argument map, named order, omitted defaults, vararg elements and spread aggregates | Implicit operator/accessor bindings outside ordinary call expressions and unsupported argument locators |
| K2/Kotlin2.1.10 | Java part uses Javac binding | Kotlin call bindings remain UNKNOWN with `K2_ARGUMENT_BINDINGS_UNAVAILABLE`; no K1 fallback or guessed positions |
| TypeScript5.7.3 | Resolved signature/overload, positional arguments, rest elements/spread aggregate, omitted explicit initializer | Compiler-error recovery signatures; spread before fixed formals without tuple proof; unresolved callbacks/any |
| ASM | Declared target/candidates preserved | Operand-stack argument values are not inferred: `NO_SOURCE_ARGUMENT_BINDING_PROOF` |

`DIRECT` binds a source expression **result** to a declared formal; it does not
claim that the expression is an identity transformation or that implicit language
conversions never occur. `VARARG_ELEMENT`, `VARARG_ARRAY` and `VARARG_SPREAD`
retain packing semantics without inventing array contents or evaluation order.
Omitted defaults have `DEFAULT_VALUE_NOT_EVALUATED` and no invented value edge.
Callable references are `NOT_EXECUTION` and do not receive invocation arguments.

The `argument_to_parameter` proof carries original call-site ID, argument/formal
indices, context, declared-contract binding kind and transformation. It never
binds a dispatch candidate implementation as an observed callee. The process JSON
preserves original binding proofs even when dispatch prevents body expansion;
`argument_binding_status` distinguishes PROVEN, UNKNOWN and legacy unavailable
proof. Availability remains UNKNOWN and execution NOT_OBSERVED.

Explicit examples after content-bound inspection:

```bash
kgmaker inspect code --root project --kotlin-backend k1 --kotlin-version 2.1.10
kgmaker flow render --root project --entry METHOD_ID --view process --format json
kgmaker impact --root project --entity ARGUMENT_ID --include-data-flow --format json
```

Use the existing explicit `--context`/`--scope` selection when variants exist.
Directional impact traverses only versioned proven argument edges; legacy and
candidate edges do not gain new strong paths. Its existing v1 path shape remains
unchanged and supplemental `argument_parameter_bindings` retains typed provenance.
Workspace federation qualifies argument/formal/call-site/context references;
malformed or ambiguous bindings fail before replacing the last valid generation.
No scan/hook/projection starts workers, builds or application code implicitly.

### T003-S08-W04: bounded versioned React event evidence

`--ui-framework react` uses `react-jsx-events-4`, pinned React18.3.1 and
@types/react18.3.18 (official index.d.ts SHA256 recorded in change69). The compiler
must select that external declaration's DOMAttributes or pinned input/select/textarea event member. Evidence keeps
package versions/hashes, declaration/forwarder ranges and `execution=NOT_OBSERVED`.
The existing protocol1 `handles_event` fact and graph/store model are reused.

Supported: onClick/onChange/onSubmit on intrinsic tags; a checkout function with
one props parameter and sole intrinsic JSX return forwarding the same official
prop. Arbitrary wrappers, spreads, mutable/ambiguous callbacks, redirected fake
React modules, unknown versions and missing packages are explicit unresolved
boundaries. Existing S08-W03 callback candidates remain open-world. No JSX/React JS
or application executes. This rule does not prove a click, scheduling or availability.

Adapter package/declaration inputs use the existing TypeScript discovery closure,
are compared between preflight/analyze and revalidated offline. UI context and
selector bind the adapter snapshot; old UI rules require reinspection. Non-UI and
legacy context construction keep their existing identity. The helper is included
in worker distribution hashes and wheel; incomplete marked distributions fail
before starting a worker. No package installation or network is implicit.

The JSX renderer is part of that proof: classic React factory lookup must resolve
the lexical value to the official React namespace/createElement, including actual
import aliases; a locally shadowed object annotated as typeof React is insufficient.
Automatic default react-jsx/react-jsxdev modes require the pinned external runtime
declaration. Custom importSource/per-file JSX directives remain UNKNOWN. Uppercase
component names and checkout-added custom IntrinsicElements cannot bypass wrapper
proof just because their props reuse React's event types.

The supported renderer-control whitelist is explicit: classic default or an actual
official createElement import alias via jsxFactory; automatic default react-jsx/
react-jsxdev with pinned runtime declaration. Explicit reactNamespace,
jsxFragmentFactory, jsxImportSource and per-file JSX pragmas are UNKNOWN, including
empty controls rather than truthy fallback. The official event declaration families
are DOMAttributes plus Input/Select/TextareaHTMLAttributes for onChange; onSubmit
on form is covered too. Same-named checkout declarations do not qualify. Full
historical frozen v3 validation:727 PASS/10 SKIP, all66 UI cases; focused binding,
factory and event-control matrix36 PASS. Change69 preserves the earlier v2 and
pre-fix results, interrupted runs and current remote status.

UI binding proof excludes ordinary member callable references and their aliases.
Lexical function/const bindings use a compiler-symbol syntactic write catalog
(assignments, compound/unary targets and destructuring/loop targets), with direct
or ambiguous eval and duplicate binding diagnostics as UNKNOWN boundaries.
Classic renderer namespace/createElement declarations must pass the same write
check. This bounded catalog does not infer heap identity or runtime execution.
Direct imported handlers/wrappers require explicit ESM compiler modes in caller and owner,
and the exact exported value declaration; CommonJS, interop and re-export aliases stay UNKNOWN.
Whole React namespace values escaping through aliases/casts/containers cannot prove an immutable
renderer. Handler/wrapper materialization also requires canonical selected classified scope.
Previous v1/v2/v3 UI captures require reinspection; offline freshness validation
preserves the saved cache/store.

## Coroutine source boundaries (T003-S04-W03)

The explicit JVM inspection preserves compiler-proven suspend call sites and
recognized `kotlinx.coroutines.launch`/`async` boundaries. K1 source CFG retains
calls with resume/failure boundaries; scheduling remains UNKNOWN. K2 preserves
source boundaries even when dependency JVM signatures remain unresolved, and
continues to report unavailable source CFG explicitly.

```bash
kgmaker inspect code --root project --build-id BUILD_ID --context CONTEXT_ID
# Source/compiler inspection does not execute coroutine code or a scheduler.
```

Named ContinuationImpl `invokeSuspend` declarations can map through bounded
Kotlin/DebugMetadata, enclosing-method signature, delegate and exact realm proof.
Metadata suspension lines never become source call-expression locations.
Generated state-machine instructions retain BYTECODE_ONLY locators and generated
identities; missing/malformed metadata, foreign realm or absent source remains
unmapped. Suspend lambdas, arbitrary state machines and runtime async ordering
remain outside this mapping contract. Store/protocol formats remain readable;
metadata is additive and worker content identities invalidate older cached facts.

## Hand-labelled JVM acceptance corpus

T003-S04-W05 adds a versioned test inventory for T002-CG-01–05. It reuses the
existing mixed five-call golden and actual ordered dependency fixture, with
explicit Java owner/overload/reference/lambda/recursion/reflection and Kotlin
extension/default/inline/suspend/Java-call supplements. Original inline source
fixtures are shared files with byte-identical contents.

```bash
PYTHONPATH=src KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 \
  python -m pytest -q tests/test_jvm_golden_corpus.py
```

Source-call RESOLVED/UNRESOLVED counts and exact caller/target/range identities
are compared separately from unsupported model/CFG diagnostic identities. K2
SOURCE CFG remains unavailable; K1 default-argument CFG and collapsed Java
expression order retain explicit boundaries. Source-level inline callable
attribution does not prove a physical public facade invocation. Reflection APIs
may resolve while their runtime targets stay unknown; method references remain
non-executing, and opposite branches never become a sequence.

The corpus and its mutation checks reject missing/extra/retargeted/stronger
observations. Store/protocol formats remain unchanged; source/class/store bytes
and offline retention use the existing model/provider pipeline. The prerequisite
stack is explicitly documented in change62; this is bounded static acceptance,
not a complete JVM program, runtime scheduling or availability proof.

## Data resource projection (T015)

The public pure Python API consumes an already captured workspace:

```python
from pathlib import Path
from kgmaker.workspace import load_workspace, snapshot_workspace
from kgmaker.data_resources import project_data_resources

manifest = Path("workspace.json")
workspace = load_workspace(manifest)
_, coverage, _, graph, _ = snapshot_workspace(manifest)
view = project_data_resources(workspace, graph, source_coverage=coverage,
                              scope="production")
print(view.to_json())
```

Capture is separate from projection; the latter reads only explicit local source
snapshots and never starts a process or connects to a database. It reuses T008
service ownership and selected contexts, including `selected_contexts` pins.

- Two explicit database/stream realms with an `orders` table stay two resources.
  Table IDs are references, not database identities; JDBC URLs and class names do
  not identify a resource.
- Existing `query_reads`, `query_writes`, and `query_deletes` project as scoped
  `reads`, `writes`, and `deletes` only with matching explicit context/target realms,
  exact evidence references, selected service ownership and current source hashes. Both endpoint files must have the selected scope and matching hashes in that same context snapshot; a shared migration resource cannot mask a foreign ORM target.
  Missing optional per-fact SHA uses only the validated selected-context source
  hash, recorded as `VALIDATED_CONTEXT_SOURCE`; supplied stale hashes are rejected.
  Entity targets may compose exactly one existing `maps_to_table` edge with its
  own matching context/scope/realm/evidence. Both original composite edge identities
  survive; ambiguous mappings produce no access. Mapping and migration declarations
  alone establish only dependencies.
- `coverage.schemas` inventories/configuration must match the workspace declaration,
  graph table inventory, realm IDs and actual local hashes. Stale or malformed
  snapshots fail without mutation. Unmapped default Flyway database IDs remain
  unresolved; a default is accepted only when explicitly declared as a datasource.
- Flyway resources carry `derivation=["MIGRATION_DERIVED"]`, while evidence keeps
  its original T009 kind. Deployment and data availability remain `UNKNOWN`.
  An ORM node tag alone supplies no new FRAMEWORK_DERIVED proof. Unknown polarity
  is not promoted; explicit conflicts retain both buckets and AMBIGUOUS status.
- Known foreign test scopes are excluded. Unknown file scope is not converted to
  production because its repository belongs to a production service.

`tests/test_t015_project_data_resources.py` exercises actual offline SQL replay and
workspace capture plus independently supplied bounded upstream edge contracts.
An additional K1/K2 fixture captures real Javac-backed Spring Data native read/write
and JPQL entity facts with hash-locked published APIs before pure projection.
It does not claim a new compiler/ORM adapter or complete S06/W08 support. Coverage
is PARTIAL (or UNKNOWN with no resource inventory); multi-datasource adapters,
physical naming/schema compatibility, live databases and data population remain
outside this projection. Graph/store v1/v2/v3 and CLI behavior are unchanged.

## Return → consumer bindings

T003-S07-W02 adds optional compiler-owned return IR without changing protocol v1
or graph/store v1/v2/v3. Explicit inspection records typed call-result, assignment,
return-expression and receiver occurrences with `return_mapping_version=1` evidence.
Branch guards remain alternatives; nullability is declared compiler information,
never an observed value. Process JSON/Markdown and directional impact retain the
bindings. Workspace export qualifies their original identities and context.

| Backend | Supported static proof | Explicit boundary |
|---|---|---|
| Javac/JDK21 | Declared returns, local assignment versions, branch alternatives, nested receivers | Open dispatch, recursion, callable/void/opaque bodies, unsupported control flow |
| K1/Kotlin2.1.10 | Declared/nullable returns, safe receivers, generated data-class destructuring | Custom component bodies, suspend/callable bodies, unsupported control flow |
| TypeScript5.7.3 | Typed results, local assignments, nullable receivers, exact unassigned FunctionDeclaration references / real #private member bodies and direct-body tuple/object destructuring | any, async/generator, mutable static/soft-private/namespace/script-global members, import/alias/property-based references, reassigned lexical functions (including loop/destructuring writes), direct/ambiguous eval, uncaptured source bodies, open dispatch, computed/rest/default projections |
| K2 Kotlin / ASM | Existing declared targets remain readable | Missing source return/CFG proof stays UNKNOWN |

`returns_to` value facts require versioned SYMBOL_RESOLVED evidence; a CFG control
edge of the same name cannot establish value flow. Callee body joins require a
supported direct source target, and recursion is bounded. No application executes,
network request, store mutation during failed validation, runtime value observation,
or implicit compiler refresh is introduced. Legacy indexes remain readable; an
explicit obsolete return-rule version is STALE offline.

Both JVM and TypeScript captures include the optional `return_flow_rule_version`
field. For unchanged capture inputs this updates the full context ID while the
logical selection key and other legacy fields remain unchanged. Historical
contexts remain readable without newly certified return-body evidence.

Example after explicit compiler inspection: `kgmaker flow render --help` describes
the existing process rendering commands; their JSON call blocks include
`return_consumer_bindings`, and data-flow JSON includes the same supplemental proof.
Actual coverage is in `tests/test_return_consumer_flow.py`; broader production
interprocedural flow and complete S07 remain pending.

## T003-S05-W03 — typed condition matrix

The JVM v6 evaluator preserves compiler member types alongside legacy annotation
display strings. `@Profile` accepts a nonempty string array (OR); expressions
support `!`, `&`, `|`, parentheses, at most256 tokens/64 nesting levels. Mixed
`&`/`|` require parentheses, as in Spring. Explicit empty active profiles use
Spring's ordinary `default` profile; custom default-profile configuration is
outside this subset. Missing or malformed active-profile snapshots are UNKNOWN.

`ConditionalOnProperty` accepts agreeing `value`/`name` aliases, an optional
trimmed dot-delimited prefix, all property names (AND), a string `havingValue`
and a genuine boolean `matchIfMissing`. Context property values must be literal
strings: default matching accepts any string except case-insensitive false,
including empty/other text. Case comparison supports ASCII and exact literal
equality; unsupported non-ASCII case equivalence remains UNKNOWN rather than
using Python's expanding casefold. Unresolved placeholders, collections and
malformed members remain UNKNOWN.

`ConditionalOnClass` requires all explicit `value` class literals and `name`
strings to occur in `spring_available_classes`; `ConditionalOnMissingClass`
requires all to be absent. An explicit empty inventory means absent; omitted
inventory means UNKNOWN. Matching uses complete identities without simple-name
inference. Unresolved compiler class literals stay UNKNOWN in both directions.
This inventory is a declared selected-context snapshot, not a runtime probe.
Custom/unsupported Boot conditions stay UNKNOWN and are never executed.

Class, method, imported-configuration and component-scan reachability remain in
the existing framework projection. INACTIVE dominates UNKNOWN across conditions;
UNKNOWN dominates ACTIVE. A second raw-profile injection filter is removed, so
proven negated/OR profiles retain their computed state. Evidence stays
FRAMEWORK_DERIVED and retains source/compiler/context provenance; no bean runs.

An explicit Python API example (the existing inspection CLI is unchanged):

```python
from pathlib import Path
from kgmaker.inspection import inspect_jvm
result = inspect_jvm(Path("app"), classpath=["/prepared/api.jar"], publish=False,
    build_context={"spring_profiles": ["qa"],
        "spring_properties": {"feature.enabled": "true"},
        "spring_available_classes": ["java.lang.String"],
        "spring_component_packages": ["example"]})
```

Context IDs bind the input snapshot; offline validation detects tampering and
requires reinspection for older Spring rule versions. Graph v1/v2/v3 remains
readable; old framework facts are not silently promoted to current rules.
Explicit variant-specific `project.input_files` and captured classpath hashes
are checked per context, without narrowing shared build/source inputs. A change
to one variant's external config/JAR leaves another untouched context fresh and
the stored graph unchanged. No configuration loader, installation or build is
implicit in the evaluator or offline freshness path.

Actual API inputs: `fixtures/spring-conditions`, Spring6.2.2/Boot3.4.2, pinned
hashes/licenses; preparation is an explicit Maven command. Required CI uses
`KGMAKER_REQUIRE_SPRING_CONDITIONS=1` and runs the real K1/K2 fixture. Local
missing tools/APIs are SKIP unless required. See
[change note50](changes/50_expandSpringConditions.md) for final test results and
remaining unsupported cases; this does not complete all of T003-S05.

## Spring proxies and asynchronous boundaries

Keep proxy, weaving and async declarations distinct from executed advice.
A source call alone supplies no proof of interception, transaction propagation,
executor selection or thread identity. Check the selected context and diagnostics.

## Explicit persistence realms (T003-S06-W04, verified bounded subset)

Current physical schema binding requires an explicit database_id/schema_stream_id
pair in the compiler selection and replay configuration. Optional
persistence_schema/flyway_target context selectors are shape validated and hashed;
a declared table schema or one supported replay schema may supply an unambiguous
schema, while multiple choices remain UNKNOWN. W03 still owns persistence-unit
selection and XML input replay. A globally unique table name cannot fill a
missing realm. Legacy contexts remain readable but require reinspection under
JPA rule annotation-source-v6-persistence-realms.

An explicit workspace repo.flyway replay joins already captured fresh compiler
facts locally before workspace qualification, without running a worker or build.
Source-only @Table/@Column fields no longer create strong persisted_in or schema
mismatch claims without compiler-owned realm proof. Migration-derived schema,
framework interpretation and runtime/deployed data availability remain separate.
Physical binding supports non-renamed replay table/column identities. A valid
Replay rename retains its creation ID, so the current strict current-name/ID guard
returns UNKNOWN after rename; it never guesses from previous/display names.
S06-W08 owns the creation-identity metadata/parser-cache follow-up, not this PR.
See change note74 for actual validation and remaining acceptance; no complete
production/provider/schema-lifecycle support is claimed.

## T003-S07-W04 — declared Kafka binding identity

Optional workspace `kafka_bindings` schema1 reuses repositories, services
(`transport: kafka`), service_ownership and graph/store v1/v2/v3. The executable
example is `fixtures/kafka-bindings/workspace.json`; no broker API is called.
`clusters` declares unique logical IDs only. Each bounded binding declares its
repo/service/module/source_set/scope, optional selected context ID, direction,
active profiles, ordered config_files (path/profile expression), binder-alias to
cluster map, and contract repo/path/release plus payload label. Unknown fields,
duplicate identities, invalid ownership, out-of-root/symlink/hidden/sensitive or
>1MB artifacts fail before source processing/publication. There is no new approval
flow: labels are explicit declarations, never runtime observations.

Supported configuration is literal UTF-8 `.properties` (at most10000 lines),
Cloud Stream `spring.cloud.stream.bindings.<binding>.destination` and `.binder`,
and bounded whole-property `${key}` references (depth16, cycles unresolved). An
explicit empty active-profile list uses Spring `default`; an absent list is UNKNOWN. Base
files precede profile files; explicit profile expressions reuse S05-W03 grammar.
Captured properties of exactly one fresh matching JVM context take precedence.
Multiple contexts require an explicit compatible context ID. Source-only scope
requires conventional root/main or root/test resource paths; nonstandard layouts
need matching compiler source-set membership. Unsupported/duplicate properties,
missing files/profiles, partial placeholders/SpEL, YAML, multi-destination topics,
missing release/payload, stale context or invalid JSON contract stay UNKNOWN.
Configuration and contract files are content-hashed and checked again before
cache publication; selected compiler snapshots are validated without execution.

`kafka_binding` metadata records declared service realm, logical cluster, topic,
contract SHA, release/payload, input hashes and exact selected context. Resolved
static configuration produces FRAMEWORK_DERIVED `produces`/`consumes` and
`kafka_binding_match` only for identical workspace cluster/topic/contract SHA/
release/scope. JSON contract bytes identify an artifact; no schema compatibility
or payload class mapping is inferred. `code_binding=UNPROVEN` and
`delivery=NOT_OBSERVED` remain explicit. Raw properties, broker endpoints and
credentials are never copied into new nodes/evidence. There is no implicit
Kafka/AdminClient, network, build, package installation, registry or application
execution. Existing Git baseline reads are unchanged.

Legacy pattern topic nodes stay separate SYNTAX_CANDIDATE hints. Literal prefixes
of concatenated/placeholder expressions no longer create guessed topics;
`kafka_binding_boundary` records UNKNOWN. No source hint is promoted by matching a
declared configuration label. Retry/DLT, binder auto-discovery, environment/default
placeholder expansion, arbitrary YAML, Avro/protobuf/remote schema registries,
serialization compatibility and runtime delivery are outside this bounded scope.

Evidence: `tests/test_kafka_bindings.py` uses actual local repository/properties/
JSON fixtures, two clusters with the same topic, profile/context precedence,
dynamic/invalid/ambiguous cases, exact hash invalidation, source/store/cache
atomicity, secret exclusion and no-process offline checks. Actual K1/K2 contexts
verify property provenance and stale-source refusal; no Kafka toolchain is needed.
See change note54 for exact commands/results.

### Kafka property privacy (`kafka-binding-2`)

Every destination/binder lookup checks its property key before fetching the
value, including all whole-property alias hops within the existing16-step/cycle
budget. Key matching ignores separators/case and covers password/passwd, secret,
credential, authorization, API key, token, username, JAAS and bootstrap-server
families, consistent with existing configuration/inspection redaction. Sensitive
references yield generic TOPIC_UNRESOLVED/CLUSTER_UNRESOLVED, UNKNOWN and no match;
diagnostics never contain the referenced value. Benign topic/binder aliases retain
their supported literal behavior.

With `kafka_bindings` enabled, context selection/freshness checks consume the
original captured context. Only the subsequent public workspace projection
deep-copies and redacts captured `spring_properties` values using `<redacted>`
and existing inspection sanitization. This also protects a captured Spring
property map attached to another language without changing its selection key or
framework metadata. Other workspaces preserve their prior serialization.

`spring_properties_projection` explicitly records `redacted: true`, SHA256 of
the original property map and `original_context_id`. Existing selection key,
condition-input hash, source hashes and original identity remain content-bound
to the private input. The redacted property map is a display projection and
cannot validate/replay those original inputs. The persisted compiler index and
in-memory input cache remain unchanged; validation still uses the original
context, and no worker is launched to repair or sanitize it. Derived identity and
workspace cache version change to `kafka-binding-2`; graph/store schemas remain
v1/v2/v3-readable.

Public fixture regressions cover direct/transitive application and captured
properties, binder-alias privacy, benign references, complete graph/coverage
absence of the synthetic secret, source/index/cache immutability, original
context validation and unchanged non-JVM selection identity. See note54 for the
independently reproduced prior defect and current validation evidence.

Redacted public contexts remain selectable by T006 with an explicit repository
checkout. `workspace.validate_projected_context` reads the existing private
graph store, requires exactly one matching original context, and compares the
entire rederived qualified/redacted projection (including repository alias) to
the supplied context. It recomputes the raw selector and uses the existing
validator on the original input for condition/source/classpath/worker freshness.
The marker/hash alone establishes no authority. Missing store/root, duplicate or
forged identity/marker/body/hash, and changed original bytes fail closed. Only
the unchanged public redacted context continues through selection; private
properties are never returned or substituted into the public graph/cache.
Unprojected context validation retains its previous path.

## Thymeleaf fragments

Static fragment references support navigation. Dynamic template selection,
runtime model values and rendered browser behavior require separate evidence.

## HTTP client intent

T003-S07-W06 reuses graph/store schema3 and existing compiler IR. The JVM protocol
adds optional `typed-java-literals-bindings-v1` facts; old workers/indexes and
schema1/2 graphs remain readable with HTTP coverage UNKNOWN. Fresh captures bind
HTTP rule/config fingerprints; replay validates them without running a worker.
Rule `http-client-execution-2` invalidates prior version1 HTTP proof as STALE;
explicit reinspection is required, with no implicit process/store mutation.
No source label, callee spelling alone, confidence score or runtime availability
is used to resolve a request. No client is instantiated and no request is sent.

| Supported proof | Result | Actual fixture/test |
| --- | --- | --- |
| Java WebClient cold `retrieve`/`bodyToMono`/`bodyToFlux`/`exchangeToMono` | Definition; closed unused local publisher UNSUBSCRIBED_WITHIN_SCOPE | Spring6.2.2/Reactor3.7.2; `test_cold_request_and_same_origin_block_are_separate` K1/K2 |
| Exact same publisher Mono block/blockOptional/subscribe/toFuture; Flux blockFirst/blockLast/subscribe | STATIC_TRIGGER or CONDITIONAL_STATIC_TRIGGER, runtime NOT_OBSERVED | `test_same_request_spec_does_not_mix_distinct_publishers`, branch boundary |
| RestClient retrieve versus body/toEntity/toBodilessEntity/exchange | retrieve DEFINITION_ONLY; imperative terminal STATIC_TRIGGER | `test_imperative_retrieve_is_not_a_terminal` |
| Source Feign interface abstract annotated method and attributed call | DECLARATION_ONLY / FEIGN_INVOCATION_INTENT; proxy registration UNKNOWN | OpenFeign4.2.0; `test_feign_declaration_only_and_abstract_invocation_intent` |
| Literal URI; simple `@Value`/PropertyResolver/Feign placeholder + explicit matching properties/profile/source SHA | Separate method/base/path and config provenance | `test_bound_property_source_provenance_and_plain_literal_placeholder` |
| Escaped, stored, returned, captured, unknown helper/operator/merged origin | UNKNOWN, no invented terminal | escape/capture/reference/branch tests |
| Kotlin K1/K2 missing required typed binding IR | HTTP_TYPED_IR_UNAVAILABLE / UNKNOWN | `test_kotlin_unavailable_bindings_are_explicit_unknown` |
| Throw/ternary operands; loop updates and try resources | Escapes UNKNOWN; loop/try control boundaries UNKNOWN with no invented terminal order | `test_abrupt_conditional_loop_and_resource_operands_do_not_claim_unused` K1/K2 |
| URI callback/extra-argument overload | URI/base/path UNKNOWN even if same-origin terminal intent exists | `test_uri_callback_cannot_keep_original_literal_route` K1/K2 |
| Feign nonempty client path prefix | Separate client_path/method_path; composed route UNKNOWN, no guessed concatenation | `test_feign_client_prefix_is_not_an_exact_unprefixed_route` |
| Unsupported/escaped/whitespace properties syntax | Selected file cannot establish exact config value provenance | `test_unsupported_properties_override_cannot_prove_first_literal` |

Custom clients/operators, cross-method publisher flow, dynamic URI construction,
multiple/unknown routes, YAML/SpEL/default/nested placeholders and proxy registration
are outside this matrix. Explicit Java method references/lambda capture never
activate an HTTP request. Unrelated Mono terminals do not activate another origin.
All runtime execution/availability remain NOT_OBSERVED/UNKNOWN. Fresh scans/captures redact URI userinfo,
query values and fragments before graph/context persistence, including SOURCE_ONLY
signatures, documentation summaries and heading identities. Privacy also covers
unsupported URI schemes and scheme-relative authorities; HTTP recognition stays
limited to HTTP/HTTPS, so redaction never makes an unsupported URI executable. Opaque
input hashes preserve freshness without retaining credentials. Configuration
mapping requires a selected `application.properties` or explicit active profile
file containing only the supported literal property syntax, matching property and SHA.
Unsupported meaningful lines, escaped/continuation syntax or unreadable/oversized
selected files invalidate that file's property provenance rather than hiding an
overriding definition. Loop/try boundaries visit resources/updates/operands but
remain UNKNOWN, including a break that makes the loop update unreachable. Explicit values without source provenance
remain unknown. Workspace identities/source locators are repo-qualified, URI path
strings stay paths, and no cross-service endpoint match is invented.

Explicit API preparation (never triggered by scan/inspection):

```sh
mvn -B -ntp -f fixtures/http-client-execution/pom.xml compile
kgmaker inspect code --help
kgmaker flow render --view integrations --entry '<canonical-method-id>' --format json
```

Use the existing inspection classpath options for the pinned API JARs listed in
`fixtures/http-client-execution/dependencies.lock.json` (JAR/POM SHA and license).
The actual API tests require the Maven cache and own worker home; mandatory CI
prepares these APIs and runs `tests/test_http_client_execution.py`.

### W08 bounded schema compatibility

An already explicitly inspected compiler context can be compared with the same
realm/target's offline replay using
`kgmaker schema compatibility --root /path/to/repo --config flyway.json --database money --stream main --target 1 --context CONTEXT_ID`.
See [schema compatibility scope](schema-compatibility.md). W04 dependency PR62 is merged and current main is integrated; it does not run an inspection/build or DB implicitly. Missing,
stale, legacy or unsupported proof is UNKNOWN, not compatible by omission.
Schema COMPATIBLE is separate from populated data and deployment evidence.
### Explicit Kafka code declarations (`kafka-code-1`, revision 2)

Explicit JVM inspection can attach canonical listener declarations from captured
method annotations: Java in either worker backend and Kotlin K1. An explicit
nonempty groupId is required. Topics are exact case-sensitive literals or captured
whole-property references; topicPattern remains a regex candidate without topic
expansion. Kotlin K2 omits method annotations in its current source model and
remains UNKNOWN. Listener activation and execution are not observed.

Java producer declarations require the dependency-owned KafkaTemplate or
KafkaOperations `send(String,Object)` callsite, compiler-proven argument mapping,
and a direct ASCII string literal topic. Both backends share this Javac support.
Named constants, escaped literals, Kotlin bodies, wrappers, NewTopic,
ProducerRecord and other overloads do not provide positive producer proof.

Workspace schema2 optionally adds the following exact `code_ref` shape to a
binding (schema1 remains supported):

```json
{"kind":"listener","id":"<original compiler method ID>","context_id":"<captured context ID>","source_file":"src/main/java/demo/Listener.java","sha256":"<64 lowercase hex characters>"}
```

Producer references use `kind: "send"` and the original compiler callsite ID.
Selectors are checked against private current compiler capture, canonical source,
realm, scope, ownership, original source SHA and exact topic agreement. Consumers
also require exact agreement with the explicit `.group` configuration property.
Only this bounded join can yield `code_binding: VERIFIED_STATIC` and a
`kafka_subscription`; configuration alone remains UNPROVEN. Logical identities and
capture revisions are separate, and original IDs survive workspace qualification.
Public context privacy and freshness checks remain mandatory. This is static
provenance, without delivery, broker, activation or data availability evidence.

### T003-S07-W05 — bounded retry/DLT policy

An explicit context projection excludes a policy node with a non-null,
non-string owner identity. The original proof is still available to report an UNKNOWN boundary
for the caller. [Regression evidence](changes/141_handleInvalidKafkaPolicyContext.md).

`kafka-retry-1` reuses captured Kafka listener and compiler annotation proof.
Java/K1 explicit literal policy and exact3.3.2 API provenance are the bounded
positive path; unsupported3.2.0, custom handler, expressions, source shadows and
ambiguous DLT associations remain UNKNOWN. Flow policy boundaries are separate
from executable CFG transitions. See [contract](kafka-retry-dlt.md) and
[truthful run history](changes/87_captureKafkaRetryDlt.md). The current-parent coalesced run passed470cases without SKIP; the required full
is NOT_RUN pending the final frozen integration gate. Independent source+focus closure is
recorded, but final ready review is pending; Kotlin K2 annotation gaps remain.

## Remote service/contract declarations (W07)

See [remote mapping contract](remote-contract-mapping.md)
and [note91](changes/91_planRemoteContractMapping.md).
Explicit capture and pure resolution preserve service/context/contract/release
authority; HTTP and Kafka remain distinct declared boundaries, no JVM calls or
runtime/payload availability promotion. Source-specific334PASS; combined2df parent1963PASS/10optionalSKIP. Dependency merges are complete; final exact-pair review remains pending.

## Backend response values in frontend consumers

Explicit frontend inspection now captures optional `value_flow_version=1`
occurrences/facts for the bounded await/JSON/destructuring path. The opt-in
pinned React adapter additionally binds state writes to concrete JSX consumers.
The complete prerequisites, workspace generation metadata, CLI example and
SOURCE_ONLY behavior are in [backend→frontend value flow](backend-frontend-value-flow.md)
and [change125](changes/125_backendFrontendValueFlow.md). Existing worker-response
v1 and graph/store v1/v2/v3 remain readable. Legacy facts disconnected from frontend
value occurrences remain compatible. A fact touching a frontend occurrence must
carry the supported v1 marker and validated endpoints; removing a marker, role or
version cannot bypass validation or replace the last-valid graph. Alias-group
mutation/escape invalidation is conservative across the source, including
`Readonly<T>` references; independent primitive copies remain separate. The packaged `frontend_values.cjs` helper is content-bound in the worker
distribution and required when its package marker is present.

## Field read/write and explicit mapper bindings

T003-S07-W03 adds `field-mapping-1` on existing validated Javac return IR, with
no protocol/store schema change. Direct fields, straight-line static/private/final
helpers and actual captured MapStruct Java source produce source-backed
`reads_value`/`writes_value` occurrences and `maps_to` declaration dependencies.
Business transforms, open dispatch, recursion and ambiguous local definitions
remain UNKNOWN. Runtime/data availability is never promoted.
The [supported matrix and CLI example](field-mapping.md),
[actual manual/generated fixture](../fixtures/field-mapping/README.md) and
[change124](changes/124_fieldAndMappingFlow.md) describe the bounded verification.

### Programmatic query intent

See [programmatic queries](programmatic-queries.md) for the supported Java
criteria subset and unresolved cases.

## Unified flow presentation (T003-S07-W09)

All four `flow render` views support JSON/Markdown/Mermaid through the same report.
CFG presentation order preserves branches and async/loop boundaries; relation
views do not establish execution order. Missing CFG is UNKNOWN, with strict exit4.
See [public contract](unified-flow-views.md) and [change128](changes/128_unifiedFlowViews.md)
for context/proof guards, atomic output and exact bounded native verification.

<a id="obsahová-cache-inspekčních-stupňů-t003-s10-w01"></a>

<a id="flyway-důkaz-při-lokální-jvm-publikaci"></a>

<a id="flyway-důkaz-při-lokální-frontend-publikaci"></a>

## Inspection stages

See [stage keys, publication and impact](stage-content-cache.md). Select a
different target Java release in the inspection API or build manifest. JVM
and frontend publication recheck local Flyway inputs. Classify mapping XML in
the selected source set and preserve its content identity.

```bash
kgmaker inspect code --root ./service --scope production --format json
kgmaker status --root ./service
```

## JVM source byte fingerprints

Fresh JVM inspection uses `source_snapshot_version=selected-source-set-raw-1`.
The scanner captures raw and normalized hashes from the same bounded UTF-8 read.
`source_files` holds selected raw SHA-256 fingerprints. A checkout's `graph.files`
represents normalized scanner text. `normalized_source_files` carries the
structural hash for scanned paths where the two digests differ. The workspace
graph uses raw file inventory hashes. It qualifies both source maps and the
compiler inputs with the owning repository. The `jvm-raw-1:` capture ID binds
the snapshot version, canonical compiler input list, raw hashes and their sparse
normalized projection to the pre-augmentation inspection digest. Offline replay
checks that identity, the current inputs and the selected persistence XML inventory.
Legacy JVM snapshots and the separate TypeScript input-discovery protocol remain
readable.

An LF/CRLF-only edit makes the affected JVM context stale. To refresh it, run
`kgmaker inspect code --root ./service --module app --source-set main`. The
verified Javac fixtures cover return and void bodies, abstract declarations,
T025 local operation replay, a Criteria filter, source CFG call expansion,
W08 JPA schema compatibility, the T012 Kafka catalogue and static retry/DLT
declarations on CRLF input.
Kotlin workers currently report PSI coordinates over normalized text. Explicit
JVM inspection rejects a selected Kotlin file whose line endings change those
coordinates. Offline replay applies the same guard to the captured compiler
input list. Kotlin files excluded from that list can remain in the source-set
inventory for freshness checks.
[Exact verification and scope](changes/160_bindJvmSourceBytes.md).

<a id="obnova-izolovaného-jvm-kontextu"></a>

### Isolated JVM contexts

Supply the same project model used for the original capture. If changed inputs
overlap another context, recheck freshness before relying on its results.

```python
from pathlib import Path
from kgmaker.inspection import inspect_jvm

project_model = {"source_sets": [
    {"module": "orders", "id": "main", "scope": "production",
     "files": ["orders/src/main/java/Orders.java"]},
    {"module": "shipping", "id": "main", "scope": "production",
     "files": ["shipping/src/main/java/Shipping.java"]},
    {"module": "qa", "id": "test", "scope": "test",
     "files": ["qa/src/test/java/Control.java"]},
]}
inspect_jvm(Path("./service"), module="shipping", project_model=project_model)
```

<a id="pozorované-hrany-a-statické-cesty"></a>

## Observed edges and static paths

A path query does not prove execution. Compare [runtime observations](runtime-trace.md)
against the same compiler context.

```bash
kgmaker callgraph callers --root PROJECT --context CONTEXT_ID --symbol TARGET_ID
kgmaker callgraph path --root PROJECT --context CONTEXT_ID --from CALLER_ID --to TARGET_ID
```

<a id="logické-klíče-deklarací-kotlinu"></a>

## Kotlin declaration keys

Use repository, module, source set and declaration signature to disambiguate
matching names. A call site additionally requires its compiler context and
occurrence ID. Recheck ambiguous and stale matches before reuse.

```bash
kgmaker inspect code --root ./service --build-id BUILD_ID --context CONTEXT_ID \
  --scope production --format json
```

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/compiler-inspection.md)
