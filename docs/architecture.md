# Architecture

Graph schema v3 extends v2 with compiler symbols, call sites and CFG. Schema v2 introduced independent classification, scope-specific content contexts
and a referenced evidence inventory. `classification.py` owns explicit overrides
and conservative source-set/path rules; `views.py` projects scope before ranking
and exposes versioned execution/impact profiles. `project_cli.py` provides offline
inventory, classification, projections, ranking, migration and coverage. Scanner
partitions symbol, persistence and dataflow indexes before candidate selection.
Store validates and publishes JSON atomically. [Production scope](production-scope.md)
defines the new contracts and limits; [progress](production-analysis-progress.md)
records unfinished compiler/build/CFG milestones. Source patterns remain candidates.

The source-only core and its extensions are organized as follows:

1. `scanner.py` walks the repository, skips generated and sensitive paths, and extracts files, declarations, local imports, and conservative call candidates. `file_impact.py` projects that scoped import evidence together with selected current compiler aliases and calls before traversing incoming file dependencies. It shares compiler-context retention and callgraph navigation, rather than introducing a second graph or resolution engine.
2. `domain.py` extracts PostgreSQL schema objects, Kotlin/JVM persistence links, Kafka topics, service/API references, OpenAPI endpoints, and TypeScript app routes.
3. `model.py` holds stable node and edge records.
4. `semantic.py` prepares stable node inventories, tracks source hashes per file, prepares Git-diff update packets with a configurable approximate token budget, validates scoped agent patches, and merges only affected changes while preserving unrelated semantics.
5. `store.py` writes the machine-readable graph, generated Markdown architecture documentation with an embedded Mermaid view, a standalone Mermaid diagram, broad comparison context, and a lean session bootstrap.
6. `memory.py` validates deterministic Git-provenanced implementation episodes, projects them into the graph, and provides bounded request-time recall. `workflow.py` stores durable task state and role artifacts separately from source-derived facts; `context.py` builds role-specific RAG packets from graph, memory, impact, tests, and prior artifacts.
7. `cli.py` exposes `init`, full-scan `build`/`update`, `scan`, local `status`, deterministic CI `check`, `impact`, `query`, `docs`, semantic prepare/update/apply/validation, implementation `memory`, durable `task`, and the Copilot hook command. Semantic updates, task packets, recall, and hook context accept approximate token budgets.
8. `confluence.py` ingests an optional local multi-file Confluence HTML export using structural parsing, resolves internal links and attachments, parses Mermaid and Draw.io/XML diagrams deterministically, caches artifact hashes, merges documentation evidence into the unified graph, and validates claims against the code graph. The source code is authoritative; contradictions are retained as evidence and rendered to a Markdown report.

High-level `ViewDocument` projections may use the explicit `view_cache.py` API.
It binds the full public workspace and graph snapshots, rule versions, scope and
context selection; any difference rebuilds the whole cached view, including
previously unresolved provider lookups. The cache does not alter graph storage
or approval history; the topology CLI uses it only when `--view-cache` is given.
Prepared cache candidates are published after downstream CLI validation and stdout
success. Original snapshot dependencies are checked again before publication;
invalid requests, input aliases and failed atomic writes preserve the previous cache.
See [T037 cache API and
limits](view-cache.md) and [change121](changes/121_invalidateDerivedViews.md).

`runtime_evidence.produce_manifest` is the explicit POSIX execution boundary.
It reuses the compiler snapshot validator and bounded worker pipe/process cleanup,
validates identities/output before launch and revalidates before atomic publication
under `.kgmaker/runtime`. Its closed v2 contract rejects arbitrary text and preserves
PARTIAL/UNKNOWN. The source JDK21 `RuntimeTrace` SDK executes instrumented synchronous
callbacks/factories/predicates and map-router registration; its capture remains PARTIAL.
Facts do not become RTA/value-flow or availability evidence. Legacy v1 import stays
readable; v2 identities and symbol context membership are mandatory. Import, scan,
hook and feature commands remain non-executing. See [runtime contract and limits](runtime-trace.md)
and [change122](changes/122_runtimeTraceProducer.md).

The local index is built from repository source. No source files are sent to a service by kgmaker. The Copilot hook reads the index generation from the local process and writes JSON context to standard output. Graph JSON stays ignored by Git; `.kgmaker/GRAPH.md`, `.kgmaker/GRAPH.mmd`, and `.kgmaker/NOTES.md` may be shared if the repository wants them committed. `kgmaker scan --no-docs` updates only the machine index; `kgmaker docs` can regenerate both views later. `kgmaker semantic update --token-budget N` limits the changed-file context packet using a conservative character-to-token estimate; it cannot control the separate token accounting of the host Copilot model. `kgmaker check` compares fresh Markdown and Mermaid renders against the committed snapshots and can run in CI without the local JSON index when the views contain only current local evidence.

Confluence exports are optional and read-only. `kgmaker docs check --confluence-dir PATH` performs deterministic ingestion first, then compares assertions with the available code graph. Verified code facts use `VERIFIED_BY_CODE`; business or external-system claims that static analysis cannot establish remain `NOT_VERIFIABLE_FROM_CODE` and are not reported as lies. The cache stores per-artifact SHA-256 values and `CodeEntity → DocumentationAssertions` reverse links so later code changes can revalidate affected documentation.

### Captured Confluence views

The following example stores the report outside the scanned root. The default
`docs/generated/confluence-inconsistencies.md` and custom project destinations
also support keeping the generated report beside the source.

```bash
kgmaker scan --root ./service --confluence-dir ../export --confluence-report ../confluence-report.md
kgmaker status --root ./service
kgmaker check --root ./service
kgmaker docs check --root ./service --confluence-dir ../export --confluence-report ../confluence-report.md
```

`--confluence-dir ../export` and `--confluence-report ../confluence-report.md`
are relative to `--root`. After a scan, `status` compares current local files
and graph facts while recognizing the captured export's pages, attachments
and assertions in `.kgmaker/graph.json`. With that saved graph, `check`
requires current local sources, valid semantic and compiler evidence, and
matching generated Markdown and Mermaid views including the captured
assertions. Both commands reuse their initially loaded graph when retaining
compiler evidence. `check` compares the views with that same graph. The
read commands can use a published capture when the export has moved.
`docs check` reads the current export and updates the report and its
validation index. Run `scan` with the export again to publish a new capture
in the graph and views. The graph JSON remains the sole commit point; the
report and validation index are derived outputs. An interrupted writer's
marker prevents current derived-view claims, and explicit graph recovery
requires the originally authorized side destinations. See the
[local publication and recovery contract](stage-content-cache.md#process-interruption-and-explicit-recovery).

The exact versioned first-line comment on a generated report keeps it outside
ordinary source discovery and its file cap. `docs check` uses the same comment
on its no-export placeholder. Existing unmarked files are ordinary source
inputs even if they have the default report name. To replace a legacy report
with a generated one, explicitly regenerate it and scan again. Keep the report
path separate from inputs configured for other roles, such as the export itself.
[Acceptance evidence](acceptance-inventory.md#offline-confluence-capture-t001-s03) ·
[Captured views](changes/270_checkCapturedConfluenceViews.md) ·
[Generated report ownership](changes/273_ignoreGeneratedConfluenceReports.md).

## Relationship confidence

- `contains` is a structural edge from a file to a declaration found in that file.
- `imports` is an internal path match from a parsed import statement. Ambiguous basename matches are omitted.
- `calls` is a name-based candidate only when there is a single matching declaration elsewhere. It is never proof that the call resolves to that declaration.
- `defines_table`, `contains_column`, and `references_table` come from SQL DDL; JPA and Spring Data edges come from annotations and repository generics.
- `consumes`, `produces`, and `configures_topic` come from Kafka annotations, client calls, or explicit configuration values.
- `declares_endpoint` and `calls_endpoint` come from Spring/Ktor annotations, common HTTP client calls, or OpenAPI paths. Matching method/path pairs share one endpoint node.
- `defines_route` comes from TypeScript/JavaScript `app/` or `pages/` file conventions.
- Agent-authored edges carry `EXTRACTED`, `INFERRED`, or `AMBIGUOUS` confidence, a score, a source file/line, an evidence note, and the hash of the cited file in the artifact's file map. Changing an unrelated file leaves the edge valid. Changing its cited file marks that evidence stale; `semantic update` asks Copilot to review only changed files, their nearby graph context, and affected semantic entries. The patch is scoped by an update ID and cannot remove unrelated entries.

The baseline scanner/domain modules are source-pattern parsers, not SQL engines or complete YAML parsers. Separate optional JVM/TypeScript workers use real compiler APIs; they do not replace the default scanner workflow. Dynamic URLs, indirect topic names, custom annotations, complex OpenAPI documents, and generated schemas may be missed. The `kgmaker` Copilot custom agent can explain behavior from source and keep semantic notes in `.kgmaker/NOTES.md`.

## Independent semantic citations

A schema-v3 `.kgmaker/semantic.json` relationship may have a `supports` array.
Each flat citation is an independent OR alternative and supplies `source_file`,
`source_line`, `evidence` and `sha256` for the exact source bytes. An explicit
`{"all_of": [citation1, citation2]}` entry is one AND alternative: all members
must be current, with at least two distinct indexed source files. A source may
participate in different alternatives; duplicate alternative source sets, nested
groups, group/evidence references and unknown citation fields are rejected.
The relationship's legacy citation fields match the first member of the first
alternative. The alternatives share the relationship kind, confidence and score.
A duplicate logical row remains invalid.

The graph projects one logical edge with `SYNTAX_CANDIDATE` evidence records.
Flat records have `support: ALTERNATIVE`; group members have `support: ALL_OF`
and belong to a content-addressed `support_groups` entry on the edge. Members
are not independently sufficient and a group disappears together when any
member is unavailable or stale. Surviving groups and evidence retain their IDs;
a leaf shared with another complete group remains active. With no complete
alternative the edge disappears. Graphs without explicit groups keep the
legacy public serialization and fingerprint contract.

For an edited target repository, prepare the packet before running the ordinary
refresh. After the reviewed agent writes `.kgmaker/semantic-patch.json`, apply it and
validate the saved semantic artifact.

```sh
kgmaker semantic update --root ./service --base HEAD
kgmaker semantic apply --root ./service
kgmaker semantic validate --root ./service
kgmaker update --root ./service
kgmaker status --root ./service
```

The local `semantic_edge_state` inside the update packet binds each logical key to
its prior row digest and ordered support count. It is included in `update_id`.
The existing raw-source capture binds the bytes of each applicable citation.
`semantic apply` checks the prior state only for affected or requested typed
relationships and can repeat an already accepted exact patch. A new alternative
may extend an otherwise unchanged edge without changing its prior citations.
A stale patch cannot overwrite a newer row or restore an explicitly removed edge.
Legacy single-citation artifacts and compatible old single-citation packets are
still readable. Regenerate an old packet before using it to change typed supports.

After writing its temporary file, `semantic apply` rechecks typed citation
inputs under the existing publication lock. An indexed source must match the
captured bytes. If a previously cited path has no indexed file, the local
`semantic_source_omissions` map binds its observed state in `update_id`. The
path can be missing, a directory in place of the old file, or a regular file
excluded by the scanner. This capture also covers paths absent from the Git diff.
The directory check reads only the entry's metadata. Apply refuses if the
captured state changes, for example if a missing
path reappears, a directory becomes a file, or an excluded file becomes indexable.
On refusal it exits 2 and preserves the semantic artifact and graph views. Older
packets can still identify unindexed edited files through their changed-file rows.
Prepare a new packet to capture a replacement directory. When no typed citations
are involved, apply keeps the existing behavior.

For a deleted file, an ordinary refresh first can discard the source baseline
needed to prepare that deletion packet. The live view can still project surviving
citations, but durable revocation in this workflow requires preparation first.
This covers local singleton alternatives and explicit direct-citation AND
groups. Groups do not upgrade semantic facts to compiler or runtime evidence.
Aggregate selective invalidation remains a separate task.
[T047-S03 specification](tasks/47_addReliableIncrementalContext.md) ·
[Change record](changes/287_supportIndependentSemanticCitations.md).

## Target-project Agent Skills (T050)

`skills.py` owns the explicit map of skill entrypoints and their reference
files. The Python package includes these templates. `cli.bundled_init_files`
adds them to the shared inventory for `init`, `upgrade`, and `uninstall`.
The installer checks managed paths before publication and uses an ownership
manifest to preserve user files. See the [installation lifecycle](project-installation.md)
for conflict handling, rollback, and concurrency limits. `scan` does not install
skills.

Installation tests compare files in temporary target projects against the
templates. The development checkout has no installed skill copies.
See the [skills guide](agent-skills.md), [T050 validation](changes/117_addTargetProjectSkills.md),
and [T049-S08](changes/169_removeRepositorySelfUse.md).

## Hook lifecycle

The generated repository hook subscribes to Copilot CLI `sessionStart`. It refreshes the graph and returns a lean `additionalContext` bootstrap. Request-specific repository locations and implementation history are retrieved with `kgmaker memory recall`; multi-role agents use bounded `kgmaker task context` packets. A failed scan returns empty context and a diagnostic on standard error, allowing the Copilot session to continue.

## Extension points

Add language-specific declaration/import extraction in `scanner.py`. Keep new edge types explicit about their evidence and confidence. Add renderers or graph storage backends only when there is a concrete user need; the current data contract is deliberately plain JSON and requires no database.

## Isolated feature-analysis foundation

`analysis_model.py` defines the versioned JSON envelope, safe paths and atomic
writes. `feature.py` builds an in-memory graph and source manifest, fingerprints
working-tree content and manages stable packets, applied revisions and answers.
`analysis_validation.py` validates references, exact citations, proposal isolation
and conservative availability/completion constraints. `analysis_report.py` renders
Czech/English reports; `feature_cli.py` adds lifecycle commands without changing
legacy semantic/impact flows. `analysis_agent.py` owns installable host templates.

The AS_IS graph and semantic artifacts are never written by feature commands.
Analysis history lives under `.kgmaker/analyses/<id>/`; report output is restricted
to `docs/generated/features/` and excluded from scanning. Source hashes use raw
bytes; graph identity removes timestamps. This first version intentionally uses
full scans and whole-packet invalidation. See [the current contract](feature-analysis.md)
for supported scoped proof contracts, remaining parser gaps and the mandatory-manifest budget exception.

`dataflow.py` contributes field nodes and conservative local Kotlin value edges to
the existing graph. Typed impact follows dependency-specific direction and stops
at external-system boundaries. Feature candidates may cite only exact computed
paths with source evidence; arbitrary agent-authored paths are rejected. This is
initial milestone B support, not complete cross-layer or availability resolution.

`data_check.py` is a read-only orchestration layer over feature packets. It shares
AS_IS graph construction, query ranking (`store.query_nodes`), directed impacts,
feature validation and report rendering. It accepts semantic specifications rather
than caller-provided hashes or availability, then returns an unapplied candidate.
Business ambiguity and parser/access/proof coverage gaps are separate outputs.

`workbooks.py` reads `.xlsx` through bounded ZIP/XML parsing, creates workbook,
sheet, cell and named-range nodes, and records static formula dependencies. It
never evaluates formulas or loads external links. Cached values are separate and
always carry unknown freshness; `.xls`, shared formulas, INDIRECT and external
references produce explicit diagnostics. Workbook citations are re-read and
hash-checked by the normal feature validator.

`templates.py` supports a bounded Thymeleaf dialect: `${variable.path}` usage,
literal MVC model keys and returned template names, static fragment declarations
and exact-arity same-scope references, and explicit PDF renderer calls. Fragment
parameters are scoped and literal model paths pass through them. Conditional
expressions remain PARTIAL, unsupported expressions UNKNOWN, and no expression is
evaluated or renderer treated as local code.

`confluence_sync.py` is separate from read-only HTML ingestion. It defines an
adapter protocol and an explicitly non-live fake adapter. A publish package owns
one managed section, preserves the rest of the page and carries an exact diff,
payload hash, base version and TO_BE state. Approval binds those values; publish
checks package integrity and optimistic concurrency and emits a content-free audit.
No live URL/auth/API convention is present without a documented connector.

`flyway.py` constructs explicit offline migration plans; `schema_replay.py`
tokenizes SQL, reconstructs active objects/lifecycle and reuses valid prefix
checkpoints. Unknown effects taint the declaration model. `workspace.py` wraps
existing graph IDs with repo-qualified identities, performs coherent per-repo
snapshots and uses versioned content-addressed coordinator caches. `test_analysis.py`
links explicit service contracts, supported consumer/test patterns and checks
test SQL against declared schema targets. `availability.py` verifies scoped
observations/approved mappings or contract/decision absence, without executing
tests, queries or migrations. All feed the same feature validator and renderer.

## Build-aware JVM inspection implementation task

See [T002](tasks/2_buildAwareInspection.md) for the required
compiler/bytecode call graph, isolated Maven build workflow, Spring Boot resolution,
and Hibernate/Spring Data inspection. The task defines milestones, acceptance tests,
and a mandatory numbered Markdown change document for every implementation PR in
`docs/changes/<N>_<shortPrName>.md`, starting at 1. The specification itself does not
implement these capabilities. Existing `build` remains a graph scan; analytical commands remain
offline. Build success, static reachability, runtime observations and data availability
retain separate evidence contracts.

Optional compiler inspection uses the existing Python graph/store through `inspection.py`
and bounded `worker_protocol.py`. JVM and TypeScript workers own symbol/call-site/AST
facts; `framework.py` adds only annotation-backed Spring/JPA projections with separate
`FRAMEWORK_DERIVED` evidence; `runtime_evidence.py` imports separately scoped
`RUNTIME_OBSERVED` edges. `control_flow.py` constructs CFG and `flow.py` renders it
without LLM ordering. Schema v3 extends v2 while old source-only indices stay readable. `build_runner.py`
executes only an explicit content-bound plan; `build_model.py` validates/imports the
same manifest path. The constrained `npm_runner.py` adapter uses the same build-plan
entry points and the versioned local `verification.py`/provenance journal for
approved Angular/Vitest test outcomes, without producing a compiler manifest.
Maven EventSpy and Gradle source-set exports belong to that
execution workflow, while `build_maven.py` provides a read-only declared Maven model
for project inspection. This is a partial supported matrix, documented in
[compiler inspection](compiler-inspection.md); complete Spring conditions, Hibernate
semantics and integration adapters remain open.

## High-level view model foundation

`architecture_model.py` defines deterministic schema-v1 JSON documents for
interface, topology and process projections. It validates node/edge identity,
endpoints, provenance references and coverage status without writing to or
changing the graph. View nodes and edges carry independent evidence kind,
resolution, freshness, and polarity-reference fields; legacy documents load
with unresolved/unknown defaults. `aggregate_view_edges` groups only claims with
the same endpoints, relation, explicit scope and exact context identity. It
retains each claim's references/status, keeps unclassified polarity UNKNOWN,
and reports found/resolved/unresolved/excluded counts for the supplied claims.
An empty set is UNKNOWN. These counts do not estimate an unobserved system.
The helper does not implement evidence ranking or infer polarity.

`views.project_service_inventory` is a read-only service-only topology
projection using explicit T007 ownership and T006 context selection. It uses
the same additive evidence fields and records unknown deployment/runtime state.
T003-S07-W08 provides versioned execution/impact ranking with localized gaps,
score contributions and a public Markdown report; see [ranking](evidence-ranking.md)
and [change126](changes/126_evidenceRanking.md). This projection remains separate
from ranking and does not infer execution priority. See
[T009](tasks/T-009_propagate-view-evidence.md) and the larger
[T004 plan](tasks/4_addHighLevelProjectViews.md).

The captured service/resource/channel topology can be rendered as Mermaid through
the T019 architecture CLI's `--format mermaid` output. This pure T021 renderer
preserves model evidence, scope, contexts, realm identity and truncation metadata.
It checks displayed claims and their directly cited provenance against the captured
scope and any explicit context selection. Runtime and delivery evidence stay at the
captured level. See the [topology rendering contract](service-topology.md#mermaid-rendering-t021)
and [CLI example](architecture-json-cli.md#architecture-topology-mermaid-t021).

T022 presents that same filtered view as Markdown with its Mermaid diagram,
service inventory, relationships, omissions and provenance. Source observations
stay `NOT_CHECKED`. See the [CLI example](architecture-json-cli.md#architecture-topology-markdown-t022).

### Service ownership and coverage

Workspace v1 optionally accepts a separate `service_ownership` schema v1.
Each declaration attaches explicit repository-relative roots and/or exact
repo-qualified module IDs to an already declared legacy service ID, with separately listed external
system IDs. The pure `workspace.resolve_service_ownership` function requires a
caller selected context and returns `RESOLVED` only for one matching declaration;
multiple matches are `AMBIGUOUS`, and no match is `UNASSIGNED`. Existing
`backend_repo` mappings and service IDs remain unchanged. A repository, Maven
module, or Spring `@Service` annotation alone does not establish ownership.
Repo-qualified compiler context IDs and workspace `@repo/path` symbols are checked
against the same repository ID before matching roots or module IDs.

`views.project_service_inventory` composes that ownership declaration with the
selected provider contexts as a service-only `ViewDocument` of kind `topology`.
Service IDs come from the manifest; display labels are not identity. Production
excludes contexts classified as test/development, and unclassified scope is not
promoted into production. Source-only matches remain `PARTIAL` with module coverage
`UNKNOWN`. A repository-wide SOURCE_ONLY context with no module or explicit
source-file list uses qualified artifacts and file nodes from its repository and
scope. Files under disjoint ownership roots contribute their own service coverage.
Multiple declarations for one file keep those services `AMBIGUOUS`. Compiler
context selection keeps its existing freshness and ambiguity checks. Production
and test roots in one checkout remain separate. Only explicitly declared
external-system IDs are
projected; their checkout, internal implementation and endpoints remain `UNKNOWN`. The projection
uses T007 ownership and T006 context selection, does not infer service boundaries
from repository names, configuration or framework beans, and does not persist a
parallel catalog. No CLI subcommand is added. [Change note](changes/220_retainDisjointSourceOwners.md).
`views.select_service_contexts(graph, requests, scope=...)` projects explicit
service/repo/module selections onto compiler contexts already present in a graph.
Requests may pin `context_id`; a module with multiple profiles requires that
choice. The result includes content fingerprints and context freshness. Pass
`source_coverage` to request `mode: SOURCE_ONLY`; its selected artifacts remain
PARTIAL. A workspace release declaration and its snapshot report can identify
CONTENT_VERIFIED producer/consumer artifact pairs. That proves the declared
output bytes match the consumer classpath; deployment and environment
compatibility remain UNKNOWN. This is a Python library API; no CLI command has
been added. Workspace source inventory is repository-wide, so SOURCE_ONLY also
leaves module-level coverage UNKNOWN.

## Compiler lifecycle provider

`graph_provider.py` shares offline snapshot validation with compiler navigation.
Single-root feature, scan and hook refresh syntax and semantic/Flyway projections
while retaining fresh compiler nodes, edges, evidence, symbols, call sites and CFG
in the existing store. A stale compiler layer is projected out without publishing
its facts; its context records the reason and explicit inspection command. Other
valid module/profile contexts remain available. No process execution is needed.

Inspection starts from a fresh syntactic baseline, then atomically merges the new
module/profile selection with other validated compiler contexts. Workers include
the context ID in symbol identity, preventing cross-variant collapse. Workspace
schema v3 qualifies and preserves compiler symbols, call sites, CFG internals,
evidence and annotations per repository. Unified higher-level context selection and
the complete T003-AC02 sequence remain required.

Task identities and historical milestone aliases are defined only by
[the registry](tasks/README.md). [Current status](production-analysis-progress.md)
distinguishes existing capabilities from the normative [completion plan](tasks/3_finishProductionAnalysis.md).

## Realm-bound data resources

`data_resources.project_data_resources` is a pure topology projection over T008
service ownership/context selection, T009 evidence partitions, and existing
workspace schema/persistence facts. Resource identity uses workspace, repository,
explicit database and migration stream; table and ORM IDs are drill-down references.
Only current, source-hash-checked selected-context query edges add access claims.
Migration derivation remains an attribute of SOURCE_ONLY evidence, never a new
runtime evidence kind. Missing/foreign/conflicting realms, unsupported scope and
upstream truncation stay visible. The projection never connects to a database,
reconstructs a parallel schema catalog, executes a worker, or writes an artifact.

## Explicit process document model (T023)

`process_model.py` composes revision-bound `ProcessDefinition` and `ProcessView`
with the existing `ViewDocument(kind="process")`; it does not infer a process
from a call graph. Steps/transitions retain origin IDs and shared evidence,
polarity, freshness, scope and context. Branch/exception/retry/async structure
is explicit and loops are valid. A strict semantic overlay cannot change
technical facts. See [process-model.md](process-model.md); source freshness,
trigger discovery, projection, review, rendering and storage keep their existing
or separately planned ownership.

## HTTP provider projection

`interfaces.project_http_providers(workspace, graph, scope="production",
selected_contexts=None, source_coverage=None)` composes the T008 inventory with
T007 explicit ownership and the shared T005/T009 view model. Its `interfaces`
ViewDocument preserves source/context hashes, upstream IDs, service identity,
case-preserving routes, contract fingerprints and separate registration variants.
`http-providers-2-ambiguous-variants` coalesces distinct registrations sharing the
exact same generated identity into one `AMBIGUOUS` boundary. It retains sorted
`original_routes`, complete `registration_candidates`, original IDs and evidence,
and clears conflicting scalar fields. The service edge preserves every proof
and remains ambiguous. Existing noncolliding IDs stay unchanged; different
source locators keep their variants. This is no OpenAPI validity or runtime proof.
Canonical compiler variants use the existing declaration owner/name/JVM descriptor
and mapping values, so same-line overloads remain distinct. Unrelated source edits,
comment/line movement and relocation within the same explicitly owned module do
not rename those variants or unresolved logical operations; path/line/hash and
snapshot handler IDs remain fresh provenance. Missing/malformed signatures stay
UNKNOWN. Weak source expressions without canonical declaration identity retain
a source locator and make no equivalent stability guarantee.
Existing globally merged `api_endpoint` IDs remain unchanged. Additive version1
`http_registrations` metadata captures each safe source declaration; absent legacy
metadata produces `LEGACY_HTTP_REGISTRATION_UNKNOWN`, rather than reconstructing
case from the lowercased legacy identity. Invalid metadata, hashes or declaration
bindings fail without changing caller data or saved artifacts. Scanner capture
reads one bounded raw snapshot and threads its byte SHA into the HTTP metadata,
while preserving legacy normalized graph hashes and IDs. The existing workspace
cache key includes the HTTP capture version; newline-only snapshot races are
rejected before publishing a graph. No hash is repaired during projection.

Source Spring/Ktor registrations remain `SYNTAX_CANDIDATE`; OpenAPI declarations
remain contract-only. The supported compiler path composes literal Spring class
and method annotation mirrors only within the same owner, source file and selected
compiler context. Upstream T008 context selection filters sibling captures before
current-source binding validation; stale/unselected proof refs remain diagnostic,
while an explicitly requested source mismatch still fails closed. Canonical symbols must match the public declaration Node and
captured source/context tuple (including raw SHA, scope and declaration line);
endpoint edges and their referenced framework proofs must bind those exact IDs.
An empty class prefix without a local mapping requires a consistent complete
compiler hierarchy proving the root superclass. Known endpoint metadata cannot
contradict the typed method/path variants. Unknown/custom/inherited mappings, placeholders and bounded
variant truncation remain visible diagnostics. A typed handler declaration is
`FRAMEWORK_DERIVED`, not proof of an active deployment. Framework/source variants
are retained separately; route coincidence never upgrades source evidence or
connects a contract to an implementation.

The pure projection does not execute workers, applications, builds, installers or
network requests, and does not reread source to resolve routes. Its explicit
workspace validation reuses the existing read-only manifest/snapshot contract.
HTTP consumers are excluded. Imported runtime-to-interface lifecycle/variant binding
is not supported: `HTTP_RUNTIME_BINDING_UNKNOWN` preserves upstream source/target,
context and evidence IDs without copying event payloads or claiming observations
for a matching route. Runtime/deployment/data availability stay UNKNOWN; real
application runtime acceptance is NOT_RUN. Coverage remains PARTIAL/UNKNOWN, and
T003-S07-W08 ranking, architecture CLI/rendering and the rest of T004 are separate.

Fresh SOURCE_ONLY scans redact URI credentials/query/fragment values in persisted
signatures, documentation summaries and heading identities. This privacy transform
supplies no semantic HTTP values: compiler-bound request origins and terminal
intent are projected separately by `http_execution`, with runtime availability
UNKNOWN. See the scoped [HTTP matrix](compiler-inspection.md#http-client-intent).

## Workspace-derived context roles

T006/T008 revision2 separates source/compiler ownership from producer-owned
workspace-derived declarations before service selection. The shared pure
`context_roles.classify_context_role` validates the existing Kafka producer's
exact context identity through `kafka_bindings._workspace_context`: explicit
manifest binding, supported version, repo/module/source_set/scope, captured input
paths and hashes, and original selected compiler realm. A prefix, SOURCE_ONLY,
or an analyzer marker alone never exempts ownership checks or establishes current
compiler selection.

Role identity is separate from current-source freshness: historical unselected
captured hashes remain identity inputs, and classification never replays a
private compiler index. T006 still applies its ordinary source/variant/freshness
checks for actual source/compiler selection. Unknown or malformed derived claims
produce localized diagnostics and never fall back to source ownership. A derived
context cannot be selected as source/compiler; genuine foreign repository paths
remain invalid. Legacy ordinary SOURCE_ONLY contexts need no new marker.

The supplied workspace, full graph (including derived nodes/proofs) and coverage
remain unchanged for T010/T011/T015 and other projections. T008 rules_version2 is
additive; previous ViewDocument outputs remain readable. The public API remains:

```python
workspace = load_workspace(manifest)
_, coverage, _, graph, _ = snapshot_workspace(manifest)
view = project_service_inventory(workspace, graph, source_coverage=coverage)
```

No CLI, worker/protocol/store schema, source parser, app execution or data
availability proof is introduced. [Change84](changes/84_classifyWorkspaceContextRoles.md)
separates pure fixtures from replay of actual captured compiler/workspace facts.

## Configurable project workflows (T051)

`workflow_profiles.py` resolves data-only profiles from `.kgmaker/workflows.json`.
`workflow.py` pins the profile in task schema v3 and validates forward handoffs
inside shared persistence. Test/review artifacts bind to the existing source
inventory and HEAD. `context.py` supplies role instructions and required checks
within the packet budget. Legacy task v1/v2 and the graph/store schema are unchanged.
There is no command runner or new task store. See [workflow contracts](project-workflows.md)
and [change118](changes/118_connectProjectWorkflows.md).
