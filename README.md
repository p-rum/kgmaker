# kgmaker

KGMAKER builds a local knowledge graph for code repositories. Start with a
source scan, then query declarations and dependencies. Optional workers add
compiler evidence for JVM and TypeScript projects. A static match is a lead.
Confirm it in the source or inspect an explicit runtime observation.

[Install](#install) · [Command reference](docs/cli-reference.md) ·
[Guides](docs/README.md) · [Development](#development)

Automatic repository hooks target GitHub Copilot CLI. Standalone Agent Skills also provide workflows for compatible hosts, with manual file-based invocation when discovery is unavailable. Repository hooks handle automatic refresh and context. A repository custom agent can enrich architectural explanations using Copilot itself. There is no model API key, provider configuration, MCP server, or external graph service.

## Documentation and implementation tasks

Start with the [current per-task delivery inventory](docs/production-analysis-progress.md),
[task registry](docs/tasks/README.md) and [completion specification T003](docs/tasks/3_finishProductionAnalysis.md).
Agents must follow [AGENTS.md](AGENTS.md), including stable task IDs and mandatory
`docs/tasks/<N>_<lowerCamelCase>.md` / `docs/changes/<N>_<lowerCamelCase>.md` names.
These two number sequences are independent of each other and GitHub PR numbers.
For the agent handoff and dependency-aware completion order, see
[T048 completion plan](docs/tasks/48_completeImplementationHandoff.md). Each
implementation step includes a traceable change-note entry and updates to all
affected current documentation; see the documentation gate in AGENTS.md.

The [real-project audit handoff](docs/tasks/48_completeImplementationHandoff.md#real-project-audit-handoff)
maps planned work to the owning steps, pinned examples and acceptance tests.

## Architecture and process views

Use [architecture commands](docs/architecture-json-cli.md) for interface catalogs,
service topology and explanations. The [process guide](docs/process-paths.md)
covers technical paths, supplied process documents, review and export. Check the
selected scope and evidence before treating a connection as an observed call.
[T004](docs/tasks/4_addHighLevelProjectViews.md) defines the wider acceptance goals.

## Requirements

- Python 3.11 or newer
- GitHub Copilot CLI for automatic Copilot integration

## Install

The 2026-11-21 Windows restricted-user smoke passed with paths containing
spaces (44 passed, 1 skipped, 1 deselected). The smoke covers core, Java, K1
Kotlin and TypeScript. The K2 wheel test runs in the required Linux compiler
job. Windows K2 still awaits verification, and Windows `BUILD_EXECUTE` reports
an unsupported-platform error. [Windows prerequisites and verification evidence](docs/windows-install.md)

Install from the package checkout, then initialize the project you want to analyze:

```bash
python -m pip install -e /path/to/kgmaker
cd /path/to/target-project
kgmaker init
kgmaker scan
```

The KGMAKER development repository itself does not use these hooks or workflows.
Use the [development procedure](#development) to work on KGMAKER.

`kgmaker init` installs Agent Skills, Copilot hooks and agents, target-project
instructions, and a local-index ignore rule. The instructions use the target
project's naming and task conventions. For bounded edits, inspect the affected
source and tests directly. Consult `kgmaker-architect` when material questions
remain about architecture, contracts or cross-module impact. The architect
checks graph leads against source and tests.

Existing files are preserved. Use `kgmaker upgrade` to refresh managed
instructions and skills. Pass `--force` only when you intend to replace
local edits to managed files.

The original nine skills cover code navigation (`kgmaker-context`), semantic graph maintenance
(`kgmaker-semantic`), requirement analysis (`kgmaker-feature-analysis`), data audits
(`kgmaker-data-audit`), test proposals (`kgmaker-testgen`) Excel migration
(`kgmaker-excel-migration`), RTDS-first FX architecture
(`kgmaker-fx-architecture`), task analysis (`kgmaker-task-analysis`) and Kotlin
concurrency (`kgmaker-kotlin-concurrency`). For example, ask your
agent to use `$kgmaker-context` to find affected callers, or `$kgmaker-data-audit`
to assess a requirement's inputs. Discovery and `$` invocation depend on the host;
you can always explicitly open the installed `SKILL.md` and follow it. See the
[target-project skills guide](docs/agent-skills.md) for installation, examples,
preservation rules and limits ([T050 change117](docs/changes/117_addTargetProjectSkills.md)).

For a process-label proposal from a supplied ProcessView JSON file, ask your
agent to use `$kgmaker-context`. The skill guides process and evidence
checks and keeps proposal storage separate from the human review decision.
[Supplied process workflow](docs/changes/238_addAgentProcessInstructions.md).

For an informal requirement, ask your agent to use `$kgmaker-task-analysis` to produce a standalone analysis with recorded answers, alternatives and explicit blocking discovery tasks, optionally decomposed into independent implementation packages. Analysis does not authorize implementation.

Ten additional analysis skills support requirements discovery, evidence, decisions,
readiness, review and Rovo handoff. Install them in a target project with `kgmaker init`
or `kgmaker upgrade`, or use the [standalone skill files](examples/rovo/skills/) in Rovo.
Validate an exported UTF-8 snapshot with `python -m kgmaker.rovo_handoff analysis.json --item P1`.
Use a real item ID for a focused projection or omit `--item` to view the full snapshot.
The command reports blockers and leaves local project files unchanged. See the
[skill guide](docs/agent-skills.md#adaptive-analysis-and-rovo) for snapshot and projection limits.

Restart Copilot CLI after installing the hook. Each new session refreshes the graph and injects a compact map as `additionalContext`.

## Excel migration

`kgmaker excel` analyzes explicitly listed XLSM, BIFF8 XLS and XLSX workbooks with a separate Java 17+ worker. It reads VML controls with paired line breaks directly from the original workbook. Use the output with Copilot to draft and validate a Kotlin/JVM migration plan, then export Markdown, JSON or Jira Cloud CSV with a project-specific `jira-task` template. See [Excel migration and Jira import](docs/excel-migration.md).

Ask Copilot `Use $kgmaker-excel-migration to prepare the Kotlin plan and Jira CSV for Fakturace.xlsm with Sazby.xlsx as a dependency.` The skill prepares the inputs, writes and validates the plan, and produces both exports. It uses static analysis only and forbids macro execution.

`kgmaker excel migrate prepare` also writes `behavior.md` with data sources, calculations, entry points and available paths to displayed results. Use `kgmaker excel behavior --inventory <dir>/inventory.json --book <id> --sheet <name>` for a focused view of a sheet, its linked upstream sources and the VBA conditions that govern its cited writes. An `excel packet --entity` request uses the same verified local VBA relationships and retains linked workbook data. Exact statements and source identities require `--include-source`. [Workbook behavior report](docs/excel-migration.md)

## Commands

Offline production classification, graph schema v2 and scoped evidence views are
documented in [production scope](docs/production-scope.md). Use `kgmaker project
classify --root . --explain --format json`, `kgmaker graph rank --profile execution
--explain` and `kgmaker coverage report --format json`. Default query, generated
architecture views and hook context use production scope. Exact code navigation
prefers production declarations and evidenced caller leads; `query --scope all`
may include other scopes and separately labeled test suggestions. Use
`query --scope test` for test inventory or `query --scope all docs SYMBOL` for
explicit documentation intent. [Navigation ranking and diagnostic API](docs/evidence-ranking.md#source-navigation). Without a valid compiler index these are partial source-only analyses. Explicit `inspect` adds compiler-backed calls/CFG for the supported matrix. See [implementation progress](docs/production-analysis-progress.md).

Repeated local `query` after a supported source-only scan validates the stored
generation against current byte hashes, selected files and configuration before
ranking; it does not rebuild unchanged extraction stages. Changed or uncertain
inputs use the conservative full reader, and racing reads retry once or report
staleness. `kgmaker query KafkaTemplate --limit 6 --read-timings` reports the
read path and stage timings on stderr without changing normal output. This
does not enable inspection cache replay or selective writes. See
[validated query reads](docs/stage-content-cache.md#validated-local-query-reads).

The library API `kgmaker.architecture_model.ViewDocument` provides a versioned,
deterministic JSON envelope for high-level interface, topology and process
projections. Nodes and edges retain evidence kind, resolution status, freshness,
and separate supporting, contradicting and unknown references. Their coverage
counts describe the supplied selected inventory, not the unobserved system.
`kgmaker.views.select_service_contexts` builds an explicit, read-only
service/repository/module context selection from an existing graph; it requires a
context ID when variants are ambiguous and reports SOURCE_ONLY and deployment
limits. `project_service_inventory` provides a read-only service-only topology
projection using that selection and explicit ownership. The CLI exposes `architecture interfaces`, `architecture topology` and
`architecture explain` over explicit captured inputs. Interfaces also support
`--format markdown`, and topology supports `--format mermaid`. Explain uses
JSON. Local capture requires valid original indexes in every repository; a
well-formed index above the unchanged 32,000,000-byte per-input cap returns
`INPUT_LIMIT` with the repository ID and sizes, not an invalid-index error.
`architecture explain --process-view process.json --element ELEMENT_ID`
shows the captured provenance of a technical occurrence in a supplied
ProcessView. [Process explanation evidence](docs/changes/290_explainSuppliedProcessView.md).
See [the CLI contract](docs/architecture-json-cli.md),
[interface Markdown](docs/interface-markdown.md) and
[topology Mermaid](docs/service-topology.md#mermaid-rendering-t021). Evidence ranking now exposes `execution-2`/`impact-2` with witness paths, localized
penalties and `graph rank --format markdown`; see [ranking scope](docs/evidence-ranking.md)
and [change126](docs/changes/126_evidenceRanking.md). Scores are priorities, not runtime availability. Stale proof records contribute
no weight; execution requires a captured compiler inspection context, and a reference
or unsupported invocation cannot establish static dispatch completeness. Explicit context
selection omits mixed compiler-variant claims while retaining source provenance. See [architecture](docs/architecture.md), the
[T006 selection contract](docs/tasks/T-006_select-service-contexts.md), and the
[T004 plan](docs/tasks/4_addHighLevelProjectViews.md).

```python
from kgmaker.views import select_service_contexts

selection = select_service_contexts(
    graph,
    [
        {"service_id": "billing-api", "repo_id": "billing", "module": "app",
         "context_id": "repo:billing:billing-production"},
        {"service_id": "ledger-api", "repo_id": "ledger", "module": "service",
         "context_id": "repo:ledger:ledger-production"},
    ],
    scope="production",
)
```

The function is imported from `kgmaker.views`; the snippet shows the library
contract and does not add a `kgmaker` CLI command.

`views.project_service_inventory` builds a service-only `topology` document from
explicit workspace ownership and the matching provider snapshot. Stable node IDs
come from declared service IDs; `service_labels` changes display text only.
Only services with provider contexts in the selected scope enter the inventory.
Declared external systems remain visible without a local checkout, while their
implementation and endpoints remain `UNKNOWN`. Source-only evidence stays
`PARTIAL` with unknown module coverage and deployment. In a monorepo,
source-only coverage can include files independently owned by different services.
Multiple declarations for the same file remain `AMBIGUOUS`.
[Service ownership and coverage](docs/architecture.md#service-ownership-and-coverage). [Change note](docs/changes/220_retainDisjointSourceOwners.md).

```python
from pathlib import Path
from kgmaker.workspace import load_workspace, snapshot_workspace
from kgmaker.views import project_service_inventory

manifest = Path("workspace.json")
workspace = load_workspace(manifest)
_, coverage, _, provider_graph, _ = snapshot_workspace(manifest)
inventory = project_service_inventory(
    workspace, provider_graph, scope="production", source_coverage=coverage,
    service_labels={"orders": "Orders API"},
)
```

`interfaces.project_http_providers` returns an `interfaces` ViewDocument from
that same explicit workspace snapshot. Logical HTTP identity includes the declared
service, method and case-preserving route; registrations and contract revisions
remain separate variants. Compiler Spring annotation mirrors can establish a
class/method handler declaration. Source-pattern Spring/Ktor candidates and
OpenAPI contracts retain their weaker evidence. Deployment, runtime and data
availability remain `UNKNOWN`; unsupported imported-runtime binding is diagnostic.

```python
from kgmaker.interfaces import project_http_providers

interfaces = project_http_providers(
    workspace, provider_graph, scope="production", source_coverage=coverage,
)
```

This library projection adds no CLI command. See [HTTP provider boundaries](docs/architecture.md#http-provider-projection)
and [T010 evidence](docs/changes/67_catalogHttpProviders.md). Colliding normalized
contract variants remain one explicit `AMBIGUOUS` boundary with every original
route and candidate proof; see [change88](docs/changes/88_preserveAmbiguousHttpProviders.md).

Workspace v1 can optionally carry `service_ownership` v1 with explicit service
roots, repo-qualified module IDs and external system IDs. `kgmaker.workspace.resolve_service_ownership`
returns `RESOLVED`, `AMBIGUOUS` or `UNASSIGNED` for the caller supplied context;
legacy `services` entries remain readable and do not claim ownership by themselves.
Repo-qualified compiler contexts and `@repo/path` symbol paths must match the
symbol repository. This contract does not discover deployment boundaries or infer
runtime identity.

After installing a newer Python package, run `kgmaker upgrade --root PATH` to
refresh the project's agents, skills, hooks, commands and templates. Local edits
are reported as conflicts; `--dry-run` previews changes and explicit `--force`
replaces modified managed files. `kgmaker uninstall --root PATH` removes the
integration and **all `.kgmaker/` data**, including notes and analysis history,
while preserving unrelated project files. See [project installation lifecycle](docs/project-installation.md)
and [change170](docs/changes/170_manageProjectInstallation.md).

See the [CLI reference](docs/cli-reference.md) for all public command paths and options.

- `scan` writes `.kgmaker/graph.json`, generated architecture documentation in `.kgmaker/GRAPH.md`, and a standalone Mermaid diagram in `.kgmaker/GRAPH.mmd`. The Markdown embeds the diagram for GitHub rendering; verified human or Copilot notes are kept separately in `.kgmaker/NOTES.md`. Use `--no-docs` to update only the machine index and skip both generated views; `kgmaker docs` can create them later.
- `build` and `update` currently perform a full scan, like `scan`.
  Local publication preserves the previous graph and view contents when the final source check detects a source edit or a newly selected source.
  A catchable interruption restores outputs still owned by that publication;
  it does not overwrite an independently changed output. For an abrupt local
  publisher process exit, the next explicit graph publication can recover the
  previous or already-committed generation from its owned staging journal.
  An independent change to a prepared destination keeps recovery pending even
  before the first replacement. Queries and derived-document checks refuse an
  active or interrupted publication. Keep the marker and stable guard in place
  during reconciliation. Recovery that
  included Confluence outputs requires the originally authorized output paths.
  [Local process recovery contract](docs/stage-content-cache.md#process-interruption-and-explicit-recovery).
  Eligible, unchanged
  compiler contexts retain their existing evidence, while stale contexts need
  explicit inspection rather than an implicit build or worker run.
  [Mutation equivalence and publication](docs/stage-content-cache.md#filesystem-mutation-equivalence).
  [Local publication check](docs/changes/284_guardLateOrdinarySourceSelection.md).
- `--confluence-dir` adds a local, read-only multi-file Confluence HTML export. The path may be absolute or relative to the repository root; configuration under `documentation.confluence.directory` is used when the flag is absent. No Confluence API, credentials, crawling, or write-back is performed. Code-derived implementation facts take precedence over documentation.
- `docs check` (or `docs report`) validates the export without requiring a full graph rebuild. It parses HTML structurally, resolves local links, detects Mermaid/Draw.io/XML and image attachments, writes `docs/generated/confluence-inconsistencies.md` by default, and keeps `.kgmaker/confluence-index.json` hashes plus a reverse documentation index for focused revalidation. HTML and diagrams remain unchanged.
  Feature analysis uses the resulting assertions while the validated code graph
  and the export hashes still match. If code changed, run `kgmaker scan` before
  refreshing the assertions with `kgmaker docs check`.
  [Confluence evidence in feature analysis](docs/feature-analysis.md).
- `scan`, `update`, and `docs check` write a versioned Markdown comment on the
  first line of the Confluence reports they generate. `docs check` also marks
  its no-export placeholder. Reports with that first line stay outside the
  ordinary source inventory, including at custom in-project destinations.
  A report from an older version remains an ordinary file until you regenerate
  it explicitly.
  [Generated report ownership](docs/changes/273_ignoreGeneratedConfluenceReports.md).
- `status` checks current local source and semantic evidence after a Confluence
  scan. `check` also compares both generated views with the captured Confluence
  evidence in the saved graph. Use `docs check` to revalidate the current export.
  [Captured Confluence views](docs/architecture.md#captured-confluence-views) ·
  [Change record](docs/changes/270_checkCapturedConfluenceViews.md).
- `confluence_sync.py` defines the optional write boundary. Its offline fake adapter
  supports explicit page pull, managed-section proposals, exact diffs, approvals
  bound to payload hash/base version, optimistic concurrency and bounded audits.
  It is labelled `FAKE_TEST_ONLY`; no live host/API/authentication contract is
  claimed. Publishing is possible only through an explicitly supplied adapter and
  an exact approved package, never from scan, hook, feature or data-check.
- `confluence config --root .` validates optional JSON connection settings under
  `documentation.confluence.connection` and reports environment-reference readiness
  without connecting. Host, API variant and sandbox are configurable; live adapter
  execution is deferred and always reported `NOT_RUN` by this command.
- `status` compares the indexed source graph with the repository and validates saved
  compiler contexts separately. A current source graph with a stale compiler context
  exits 2 and prints the exact explicit inspection command. `check` applies the same
  compiler gate while verifying committed Markdown and Mermaid output. Neither command
  runs a compiler, build, test, package manager, or application. Workspace status
  exposes `source_graph_current`, `compiler_contexts_current`, and bounded
  `stale_compiler_contexts` independently for repo-qualified realms.
  Graph inventories use a total canonical order, including distinct citations on
  equal endpoint/relation keys. Unchanged source graphs do not become stale merely
  because a fresh Python process uses a different hash seed. Old rendered views
  may need one explicit `kgmaker scan` after upgrading; reads do not rewrite them.
  [Change record](docs/changes/295_canonicalGraphOrder.md).
  Local `scan` and `update` retain confirmed changed or deleted JVM source
  paths in the stale diagnostic for the previous compiler context.
  [Stored diagnostic and scope](docs/stage-content-cache.md#historical-jvm-changes) ·
  [Change record](docs/changes/276_preserveHistoricalJvmSourceDrift.md).
  Local `scan`, `update` and `build` can also record proven historical JVM
  callers that need rechecking in the previous compiler context.
  [Caller audit](docs/stage-content-cache.md#historical-jvm-changes) ·
  [Change record](docs/changes/279_preserveHistoricalJvmCallerRechecks.md).

- Local `scan`, `update` and `build` can record a historical `RECHECK` for
  a separately declared Flyway constraint after a byte change in the
  versioned migration that still creates its table. The same
  unchanged declaration must still create that constraint in the
  complete local replay.
  [Stored diagnostic and scope](docs/stage-content-cache.md#flyway-ownership) ·
  [Change record](docs/changes/282_preserveHistoricalFlywayOwnerRechecks.md).
- `docs` regenerates `.kgmaker/GRAPH.md` and `.kgmaker/GRAPH.mmd` from the local machine index. The diagram groups code declarations by file and shows imports plus detected database, Kafka, API, frontend, and semantic relationships. Heuristic call edges are left out to keep the architecture view readable.
- `impact FILE --scope production --format json` lists direct and transitive
  file dependents, with import, compiler alias and call evidence kept separate.
  The default scope remains `all`; text remains available. Relative imports are
  normalized against their importing directory. Bare TS/JS module names require
  compiler configuration; a matching basename does not establish an import.
  [File impact and limits](docs/production-scope.md#scoped-file-impact) ·
  [Change record](docs/changes/297_resolveScopedFileImpact.md).
- `impact --before-workspace` compares top-level OpenAPI request required
  properties for one explicit workspace mapping. It can also report one typed
  JPA attribute to recheck after a captured Flyway column-type change.
  [OpenAPI example](docs/production-scope.md#compare-a-required-property-change-in-a-bound-openapi-request) ·
  [Flyway example and limits](docs/flyway-workspace-proofs.md#compare-one-later-flyway-column-type-change).
- `semantic prepare` writes a local inventory of stable graph IDs and per-file hashes, without copying source contents. The `kgmaker-extract` Copilot agent uses it for the first `.kgmaker/semantic.json` extraction.
- `semantic extract` starts semantic extraction independently from an implementation request. With no `.kgmaker/semantic.json`, it prepares the initial manifest; with an existing artifact, it prepares the incremental packet. It writes `.kgmaker/semantic-extract.md` with the exact agent input/output and never calls a model API itself.
- `semantic update --base REF` creates a bounded change packet and a review note from Git diff, changed declarations, their immediate graph neighborhood, and only affected semantic entries. Use `--note path/to/change-note.md` to add intent that is not apparent from the diff. Use `--token-budget N` to cap the changed-file context (approximately four characters per token; the default is about 4,000 tokens). This controls the packet generated by kgmaker, not the host Copilot model's billing or output limit. The custom agent writes `.kgmaker/semantic-patch.json`; `semantic apply` checks the scoped patch, and `semantic validate` verifies the result. Unrelated current relationships survive unchanged. Generated update files stay local and are ignored by Git.
- A semantic v3 artifact can store independent source citations and explicit `all_of` groups in `supports` on one relationship.
  Each citation requires a file, line, evidence and SHA-256 of exact source bytes.
  The relationship survives as long as one complete alternative remains; a group loses support when any member is stale.
  Single-citation artifacts remain readable.
  After editing a citation source, run `semantic update --base REF` before the ordinary `update`, then apply and validate the reviewed patch. The ordinary refresh projects only current citations. The semantic patch saves their removal and refuses a stale change to the same relationship.
  Before replacement, `semantic apply` rechecks the citation bytes and the observed state of any formerly cited path that now has no indexed file. If that state changed during apply, it exits 2 and leaves the saved artifact intact.
  [CLI workflow and scope](docs/architecture.md#independent-semantic-citations) · [Change record](docs/changes/287_supportIndependentSemanticCitations.md).
- `query` ranks relevant files and declarations, then includes one-hop graph neighbors.
  Use an exact ID from the current saved local graph for `impact --entity`.
  [Find an entity ID](docs/agent-skills.md#entity-ids-for-impact) · [Change record](docs/changes/281_guideContextSkillEntityLookup.md).
- The Copilot hook calls `hook-context`, refreshes the index, and emits a small bootstrap in Copilot's hook format. Use `memory recall` with the actual request for detailed context. You can run `kgmaker hook-context --token-budget N` to cap startup context (approximately four characters per token). Hook errors fail open so they do not interrupt a Copilot session. Unstable local Flyway inputs or an unavailable configuration for a prior replay preserve the last valid graph. The hook writes `{}`, reports the reason on stderr, and exits 0. [Flyway hook details](docs/changes/245_guardFlywayHookPublication.md).
- JetBrains integration includes `.junie/commands/kgmaker.md`. Host-neutral Agent Skills cover context, semantic maintenance, feature/data analysis and testgen; see [the installed skills guide](docs/agent-skills.md). Implementation handoffs use the [project workflows](docs/project-workflows.md).

## What gets indexed

Python, Java, Kotlin, JavaScript, TypeScript, Go, Rust, Markdown, reStructuredText, SQL, YAML, properties, and JSON files are scanned. Generated output, dependency folders, virtual environments, common credential files, and files over 1 MB are skipped.

The scanner extracts Kotlin/Java declarations, TypeScript declarations and file-based app routes, SQL tables and columns, Spring Data entity/repository mappings, Kafka listener/producer/config topic references, Spring/Ktor HTTP routes, common HTTP client calls, and OpenAPI paths from YAML or JSON. It links matching HTTP method/path pairs across backend declarations, OpenAPI contracts, and frontend calls. It also recognizes PostgreSQL connection markers and common Kafka imports/configuration.

Explicit workspaces can join an actual backend compiler field through a
hash/release-bound declared contract to TypeScript JSON/destructuring, a pinned
React `useState` setter and a concrete JSX or test argument consumer. This reads
existing explicit inspection indexes; scan/hook/feature never run workers.
Object mutation or escape through a local alias invalidates its response origin;
`Readonly<T>` alone does not make an escaped reference safe. Stale cache entries
reload the original captured index and revalidate its inputs without inspection.
SOURCE_ONLY inventories remain PARTIAL and no longer turn matching field names
into UI/assertion value paths. Runtime availability and payload equivalence stay
UNKNOWN. See [the supported workflow and limits](docs/backend-frontend-value-flow.md)
and [change125](docs/changes/125_backendFrontendValueFlow.md).

`imports` are parsed from source. `calls` are heuristic and can be wrong when names collide. The default scanner uses pattern-based SQL, YAML, Kotlin and TypeScript extraction. Separate opt-in JVM/TypeScript workers use compiler APIs; they are not invoked by scan/hook/feature. Explicit JVM inspection can project imported Spring/JPA annotations into `FRAMEWORK_DERIVED` nodes and edges, including bean candidates, HTTP/listener entrypoints, proxy boundaries, entity/table/column bindings, and simple Spring Data repository/query declarations. Dynamic URLs, custom frameworks, indirect Kafka topic names, jOOQ-generated schemas, and complex OpenAPI YAML may not resolve. The graph is a navigation aid; inspect source before relying on it. The read-only `kgmaker safeguards` command projects bounded static authorization and input-validation assignments from one current compiler context, with explicit conditional/unknown limits and user-declared mappings. It does not certify runtime security; see [safeguard evidence](docs/compiler-inspection.md#bounded-static-safeguard-evidence). Raw file contents are not copied into the graph. `.kgmaker/graph.json` is intended to stay local; the human-readable map can be committed if the repository wants a shared snapshot.

Explicit `kgmaker inspect frontend --root /path/to/repo --tsconfig tsconfig.json`
also analyzes solution-style TypeScript project references within that root.
The captured project graph identifies each repo/config, follows the compiler's
source redirects without emitting outputs, and invalidates stored compiler facts
when a transitive project input changes. Missing, cyclic, outside-root or
overlapping reference graphs fail before publication. This does not add callback
resolution or cross-repository TypeScript source analysis.
Declaration identities use the owning project's checker even when consumer
options differ. Referencing configs that disable source redirects are rejected
before publication rather than trusting emitted declarations.
Preflight and analysis must read the same compiler input closure; membership
changes fail before publication. Reinspection replaces the same TypeScript
selection slot across legacy and K2-era snapshot metadata.
New TypeScript snapshots also bind effective-config inputs, negative filesystem
lookups, compiler directory discovery and package-manager lockfiles. Unrelated
config or excluded-unused content edits preserve the selected context; relevant
new dependencies/members invalidate it offline without running Node. Legacy
snapshots keep conservative validation. See [TypeScript freshness and limits](docs/typescript-freshness.md).

TypeScript worker4 preserves concrete generic/overload signatures through barrel
exports and records named/inline callback bindings. Callback parameters and union
values expose incomplete dispatch candidates; mutable/any callbacks remain unresolved.
Callee navigation includes candidates when explicitly requested. See
[callback evidence and limits](docs/typescript-callbacks.md).

## Copilot workflow

The [development profiles](.codex/agents/README.md) and project PR reviewer
belong to KGMAKER's own contributors. Target initialization installs a different
set of [skills and instructions](docs/agent-skills.md).

The generated `.github/agents/kgmaker.agent.md` provides a specialist for graph questions. The architect, implementation, test-expert, review, and orchestrator agents use the durable `task` workflow and role-specific context packets. `.github/agents/kgmaker-extract.agent.md` runs the initial and incremental semantic extraction workflows. After a code change, run `kgmaker semantic update --base <merge-base>` and give the extraction agent `.kgmaker/semantic-update.md` plus `.kgmaker/semantic-update.json`; it produces a scoped patch rather than rereading the repository. These are ordinary Copilot CLI custom agents and can be edited or used alongside a repository's own agents. Verified semantic notes live in `.kgmaker/NOTES.md`. Host-neutral Agent Skills are installed alongside them under `.agents/skills/`; automatic discovery depends on the host. kgmaker makes no model API calls itself.

## Repository completion workflow

Development of KGMAKER uses source files, Git, tests and PR review directly.
Its own completion skill, graph hooks and runtime task workflow are disabled
by the 2026-11-24 repository policy. The completion command implementation and
isolated regression tests remain available. See the [completion guide](docs/completion-orchestrator.md)
and [change169](docs/changes/169_removeRepositorySelfUse.md).

On an isolated project or fixture with a tracked task inventory,
`kgmaker completion plan --root /path/to/target-project --jobs 3` reads the
current task inventory and emits dependency, verification and dispatch candidates as JSON.
A specification can require `MERGED/VERIFIED_IN_SCOPE` for selected prerequisites,
for example before dispatching work that depends on selective invalidation writes.
The [skill prerequisites for T057–T059](docs/production-analysis-progress.md)
identify the atomic delivery steps required before verification.
[Change record](docs/changes/280_declareTargetSkillCompletionDependencies.md).
Use `completion handoff` with the persisted task ID to preview or apply one step
in the existing workflow.
If HEAD or source content changes while the task is in implementation, the
handoff requests a current implementation packet in the same iteration. In
test, a missing or stale implementation requires a new implementation iteration.
The handoff returns a hold without a packet when the retry limit is reached.
When work resumes, the handoff reports the implementation evidence from the
previous iteration that needs attention for the current source. It keeps
the exact earlier failure if the completed implementation and failing test
shared the same revision.
See the [revision drift regression](docs/changes/240_guardStaleTestImplementation.md).
If the profile budget cannot fit the required context (including the canonical
handoff wrapper), retry with
`kgmaker completion handoff TASK_ID --apply --token-budget 12000`. Pass only its
bounded role packet to the specialist; keep digest-named local inventory and
Markdown audit outside model context.
Use `kgmaker completion attribute TASK_ID ARTIFACT_ID --actor HOST_AGENT_ID`
to record the implementer and each independent reviewer's local attribution.
See [the local completion workflow and its limits](docs/completion-orchestrator.md).

## Incremental integrity fixtures

The [T047-S01 mutation workspace](fixtures/incremental-integrity/README.md) replays
source-only edits against a handwritten oracle and checks the exact file changes
and graph facts. A source-only test also keeps identical declarations separate
across repositories and verifies the graph after moving the workspace. Separate
cold Kotlin K1/K2 and TypeScript tests cover resolution
of a newly introduced Kotlin declaration, stable bindings after a Kotlin
body-only edit, a signature change that leaves an
incompatible call unresolved, deletion of a moved declaration with its caller
unchanged, a declared Kafka match across modules,
and a backend-to-frontend value path tied to a generated client's contract
checksum and release. An explicit offline Gradle build and JVM verifier check
that workspace release mapping requires matching JAR bytes and a current consumer
context. The fixture records the remaining integrity gaps.

K1 and K2 also expose a `logical_key` for supported top-level Kotlin declarations
when the compiler receives the complete captured Kotlin namespace for an explicitly
declared source set. A compiler-reported source declaration conflict or an unknown
signature for a competing declaration can withhold the key. A scanner omission
within the selected Kotlin source set can also withhold keys during inspection
and offline projection. An attested key can join occurrences across snapshots
after line movement.
A call site still resolves through its compiler context and
occurrence ID. [Supported types and source-set requirements](docs/compiler-inspection.md#kotlin-declaration-keys).

## Implementation memory and workflow

Configurable profiles connect analysis, planning, implementation, testing and review:

```bash
kgmaker workflow list
kgmaker task add "Create a minimal working application" --workflow greenfield
kgmaker task add "Extend the existing export" --workflow existing-feature
kgmaker task add "Fix the empty-input regression" --workflow bugfix
```

For a small, source-backed cleanup or a bounded defect, use proportionate checks
without automatically dispatching specialists. Read-only
`kgmaker workflow recommend --input routing-evidence.json` explains a recommended
route and its evidence; it does not create tasks or execute commands. See the
[versioned routing input guide](docs/project-workflows.md#recommend-only-the-necessary-work).

Version `.kgmaker/workflows.json` to configure role instructions, required test
commands, iteration limits and packet budgets. Each profiled task pins its exact
configuration; an optional `required_profile` mandates that profile for new
tasks, separately from the overridable default. Profiled tasks require completed
role artifacts, passed required checks and
current test/review evidence before completion. Commands in a profile are data;
kgmaker does not execute them. Legacy tasks keep their existing behavior.
Use a persisted profile when requested or required by your project. After local
checks and applicable approvals, `kgmaker task advance <task-id> done` completes
a target-project task without publishing changes. The role packet includes the
original request and current plan reference so work can resume under the same ID.
Correct a persisted requirement in place with read-only `kgmaker task amend <task-id>`,
then preview and explicitly apply a human-authorized revision using its exact
task digest and registered decision source. This preserves the original request
and task identity, keeps independent current evidence and invalidates affected
plan/test/review approvals. See [in-place amendments and migration](docs/project-workflows.md#amend-a-requirement-in-place).

Resume one current task with `kgmaker task status TASK_ID --format json` (or
the default text view). Select exact linked feature revisions, test proposals,
trace keys and sanitized offline T060 snapshot references when needed. The
read-only view distinguishes local decisions and approvals from reported
external evidence, proposals marked NOT_RUN, and evidence requiring
revalidation. It previews the legal transition without running anything.
See [task status and next action](docs/project-workflows.md#resume-one-current-task).

An optional [independent review gate](docs/project-workflows.md#independent-review-of-the-actual-change) binds the exact local Git diff, effective request, plan, actual captured required tests and distinct explicit local reviewer confirmation. It is off by default; local declarations are not signatures or authorization to publish.

See the [project workflow guide](docs/project-workflows.md),
[configuration example](examples/workflows/python-project.json) and
[T051 change record](docs/changes/118_connectProjectWorkflows.md).

`memory capture` records one deterministic episode from a Git baseline, the stored pre-task graph, a fresh graph, changed file hashes, affected node IDs, and bounded validation statuses. It stores no source text, raw diff, prompt transcript, test output, or sensitive path content. Repeating capture for the same Git/worktree fingerprint is idempotent. Semantic schema v1 and v2 remain readable; the first capture writes schema v3 while preserving valid concepts and relationships.

Use a pre-task `kgmaker scan` without an external Confluence overlay for the
graph baseline. Capture compares it with the same local graph projection, so
unchanged workbook and template nodes stay out of the delta. See the
[completion workflow](docs/completion-orchestrator.md#plan-and-hand-off-work).
The first capture and a repeat project the same v3 evidence after validating
any legacy artifact. Capture and `semantic apply` share a checkout publication
lock. If publication is busy, the command exits with status 3 and can be
retried after the active command finishes.

`memory recall` ranks current graph locations and prior episodes against the implementation request. It labels changed or removed episode evidence as historical, applies result and token bounds, and reports the estimated reduction from the broad legacy graph context.

The `task` commands persist workflow state under ignored `.kgmaker/workflow/`. A task follows `intake → analyze → plan → implement → test → review → done`; bounded retries may return test or review to implementation. Architect, implementation, test-expert, review, and orchestrator artifacts have strict role-specific JSON contracts. `task context` assembles a bounded packet from current graph nodes, semantic hits, implementation memory, impact candidates, tests, and prior task artifacts without modifying the graph or semantic layer.
Use [bounded impact paths](docs/feature-analysis.md#bounded-impact-paths) in
`task context` and `feature prepare` to follow an explicit graph ID. Inspect
`coverage_gaps` and retrieve omitted safeguard IDs before implementation.

Packet `graph_status` compares the source hashes used by `scan`, including the `.xlsx` and legacy `.xls` files that it records. See [task context freshness](docs/project-workflows.md#role-context-freshness).
The generated `.github/agents/kgmaker.agent.md` provides a specialist for graph questions. `.github/agents/kgmaker-architect.agent.md` is the read-only reconnaissance specialist that Copilot should consult before implementation. `.github/agents/kgmaker-extract.agent.md` runs the initial and incremental semantic extraction workflows. After a code change, run `kgmaker semantic update --base <merge-base>` and give the extraction agent `.kgmaker/semantic-update.md` plus `.kgmaker/semantic-update.json`; it produces a scoped patch rather than rereading the repository. These are ordinary Copilot CLI custom agents and can be edited or used alongside a repository's own agents. Verified semantic notes live in `.kgmaker/NOTES.md`. JetBrains command files are also supplied; `init` installs the analyst/data-auditor commands and the Agent Skills listed in its output. kgmaker makes no model API calls itself.

The repository hook uses the `sessionStart` event from GitHub Copilot CLI. To remove automatic integration, delete `.github/hooks/kgmaker.json`; the generated graph and CLI can still be used manually.

## Development

This repository is developed without running KGMAKER on itself. Read source,
tests and specifications directly with ordinary search and Git tools. Record
validation in change notes and PRs; do not initialize this checkout, maintain
its graph, or require its own task/semantic/memory/completion commands.
Product behavior, including installed hooks and skills, is tested in isolated
fixture projects. CI runs those tests without a self-index `kgmaker check` gate.
Local historical `.kgmaker/` data is ignored and is not development evidence.
[T049-S08 and validation](docs/changes/169_removeRepositorySelfUse.md).

The repository's [automated PR review](.github/workflows/pr-review.yml) reports
pytest coverage and the test step's outcome. Requirements analysis compares the
base and head commits recorded in the pull request event and reads files from the
head commit. Coverage is shown as unavailable when the test step has no measurement.
The [T045 reviewer](docs/tasks/45_addCodeReviewAgent.md) checks the current base
and head before deciding approval.

```bash
python -m venv .venv
source .venv/bin/activate  # POSIX; on Windows activate the venv from Scripts
python -m pip install -e . pytest==8.3.4 jsonschema==4.23.0 setuptools==84.2.1 wheel==0.48.0
python -m pip install --require-hashes -r tests/requirements-markdown.txt
python -m pytest -q
```

The Python core is intentionally dependency-free at runtime. The development suite requires pytest and the explicit setuptools/wheel tools above for offline installation tests; compiler integration requires the optional toolchains. Missing workers skip optional local integration tests, while CI requires them in its worker job. The Markdown graph is deterministic; the ignored JSON index also records its generation time. Use a clean venv rather than copying system setuptools into another Python distribution. Actual compiler/build fixtures require the documented pinned toolchains (JDK21, Kotlin2.1.10, Maven3.9.9, Gradle8.12.1/8.13); system Gradle4.4 is outside that matrix. The HTTP capture stays in pytest temporary storage. [Integration repair and current validation](docs/changes/116_parseExtendedJpqlHql.md).

The required `compiler-workers` job prepares and exercises JVM/Kotlin K1, K2,
TypeScript and the mixed Maven fixture. Its negative prerequisite matrix runs
with `python -m pytest -q tests/test_mandatory_worker_ci.py`: an absent worker,
JDK or mixed fixture fails a required gate and skips an optional local gate,
without starting a process. The separate exporter job requires actual Maven and
Gradle exports. Exploratory tests needing a second JDK remain optional.
Explicit K2 setup fetches the pinned Analysis API 2.1.10 JARs from JetBrains
Packages. See the separate download and build commands in the [worker setup example](docs/compiler-inspection.md#kotlin-k2).

Wheels include trusted worker scripts and pinned build inputs in the
`kgmaker_workers` resource package. A source-only installation works without
JDK/Node. Optional JVM JARs/libraries and the pinned TypeScript installation are
included only when explicitly prepared before building the wheel; installation
never downloads or builds them. See [worker distribution](docs/compiler-inspection.md#prepare-workers-and-inspect)
for the supported layout and build steps. Inspection resolves `--worker-home`
first, then `KGMAKER_WORKERS_HOME`, then installed resources (or the source
checkout when running directly with `PYTHONPATH=src`). An unavailable explicit
selection fails with `TOOLCHAIN_UNAVAILABLE` and leaves the last graph intact.
Build release wheels from a fresh source copy, such as a full Git archive,
so setuptools packages the current Python sources from `src/kgmaker`.
[Wheel build verification](docs/changes/283_buildWheelFromCurrentSources.md).

Build exporter resources additionally carry a versioned `build/exporters.json`
descriptor and Apache license. Explicit `project build-plan` / `build-run`
verify the adapter bytes, descriptor and output protocol before publishing a
manifest. Release builders must run `workers/build/build.py` explicitly before
packaging the optional Maven exporter. See [exporter distribution](docs/compiler-inspection.md#explicit-build-workflow).

Explicit Angular/Vitest npm test capture additionally supports a constrained
already-prepared local Angular CI script, selected spec paths, an exact
content-bound plan and a separate local human consent decision. The adapter
records runner-captured, redacted case evidence and current input freshness;
it does not install dependencies or turn external test reports into captured
results. See [npm capture](docs/delivery-workflow.md#explicit-angularvitest-npm-capture)
for its supported scope, approval commands and limitations.

```bash
python -m pip install --no-deps /path/to/kgmaker-0.1.0-py3-none-any.whl
kgmaker scan --root /path/to/project
kgmaker inspect frontend --root /path/to/project --worker-home /path/to/trusted/workers
```

## Feature feasibility analysis (foundation)

A new isolated `kgmaker feature` workflow prepares evidence packets, validates
agent-authored candidates, stores immutable revisions and renders Czech/English
reports. It works without a diff, LLM API or semantic change packet. The new feature
payload is separately bounded from the full local audit packet: the
`utf8-json-ceil4-v1` estimate counts final UTF-8 JSON including its newline.
Required information and cited roles take priority. A blocked budget preserves
existing artifacts; no whole local manifest/template should be sent to the host
model. See [the model payload contract](docs/feature-analysis.md#context-budget-and-known-limits).

```bash
kgmaker feature prepare --root . --requirement requirements/new-feature.md --id new-feature --scope production --context <context-id>
# Use bounded stdout once; mechanically populate the local candidate-template.json.
# Reopen a current payload instead: kgmaker feature payload --analysis new-feature
kgmaker feature validate --root . --analysis new-feature --candidate .kgmaker/analyses/new-feature/candidate.json
kgmaker feature apply --root . --analysis new-feature --candidate .kgmaker/analyses/new-feature/candidate.json
kgmaker feature report --root . --analysis new-feature
kgmaker feature report --root . --analysis new-feature --format json
```

For a new packet, `--context` is optional when the selected scope has at most one
fresh compiler context. With multiple module/profile variants, `prepare` requires
the explicit context ID and stores it with `--scope` in the packet. Validate,
apply, status and report reuse that selection. To prepare a new revision after
the saved ID disappears, use the scope and explicit context choice shown by
`feature status`.
Feature and test-proposal packets prepared with the previous graph fingerprint
remain readable for history; prepare a new revision and regenerate its candidate
when validation reports a fingerprint-version change.
[Recovery steps](docs/feature-analysis.md#preparation-after-a-context-disappears) ·
[Change record](docs/changes/275_guideFeatureContextRecovery.md).
Use `feature revise` with the exact prior applied packet and explicit decision
answers (optionally bind the patch with `packet_id`) for bounded selective
re-evaluation. Independent receipt-bound decisions can retain their original
source; unsupported or changed dependencies reopen. The candidate stays pending
and must be validated and explicitly applied; no automatic approval/model call.
[Selective revision contract](docs/feature-analysis.md#selective-revision-from-an-applied-packet).

Run `kgmaker init` to install the `kgmaker-analyst` custom agent and JetBrains
analysis command instructions. Reports expose independent Required/Existing/Missing/Derived/External/Unresolved facets,
explicit business/tool blockers and a requirement-linked delivery/test plan. Static
presence does not imply data availability; execution remains NOT_RUN. Failed report
publication preserves the previous output and cleans only its own empty new
directories. See the
[complete report scope](docs/complete-analysis-report.md) and
[change131](docs/changes/131_completeAnalysisReport.md). See [workflow, schema and exact limitations](docs/feature-analysis.md)
and the [fixture report](docs/generated/features/additional-hedge-example.md).
This implements a subset of T001, including scoped positive availability proofs,
Flyway, explicit workspaces, bounded offline XLSX extraction and the fake Confluence
synchronization boundary. Full cross-layer paths and selective feature invalidation
remain outstanding. Positive verdicts require the
supported proof validators; existence of a field or call path alone is insufficient.

Initial field-level impact is also available for supported static dependencies:

```bash
kgmaker impact --root . --entity '<existing-field-id>' --include-data-flow --format json
```

This includes simple Kotlin expressions/constructor mappings and field inventory
for Java, TypeScript and JSON contracts. Explicit JVM inspection additionally captures
[bounded Javac field transfers and manual/generated mapper helpers](docs/field-mapping.md)
with source provenance; `field_mapping_bindings` retains UNKNOWN business equivalence
and availability ([change124](docs/changes/124_fieldAndMappingFlow.md)).
Parser limitations are explicit in feature
coverage; a static path does not prove runtime availability or financial validity.
`.xlsx` workbooks contribute sheets, cells, named ranges, formula dependencies and
hash-bound cell evidence. Formulas are not evaluated and cached values retain
`UNKNOWN` freshness. Shared/dynamic/external constructs and binary `.xls` are
explicit diagnostics. Legacy `.xls` and OLE/BIFF content renamed to `.xlsx`
produce `BINARY_XLS_UNSUPPORTED` with `status: UNSUPPORTED`, byte SHA-256 and
a file locator; no workbook values are extracted. Feature packets and data audits
retain these gaps in `coverage.artifact_diagnostics` (repo-qualified in workspaces).
A binary signature identifies a container/header, not a validated Excel workbook.
`xlsx-offline-3` extracts bounded A1/range tokens without treating exponents or
function names such as `LOG10` as cells. OFFSET, shared formulas, INDIRECT,
external references and unsupported 3D/whole-row/whole-column forms remain explicit
graph diagnostics; formulas are never evaluated and audits keep UNKNOWN availability.
Literal Unicode/quoted sheet qualifiers bind to their sheet; unrecognized qualifiers
stay unresolved and cannot fall back to local cells. Spaced A1 ranges retain all cells.
Supported Thymeleaf templates contribute `${variable.path}` nodes. Literal
`addAttribute`/`setVariable` keys and literal controller template returns create
evidenced backend bindings. Static fragment declarations and references are linked
only for a unique same-scope target with exact parameter arity; literal model-path
arguments pass through fragment-scoped parameter nodes. Conditional expressions
are PARTIAL and unsupported expressions are UNKNOWN; neither is evaluated. Dynamic
or ambiguous fragment references have diagnostics and no resolved fragment edge.
Unsupported `th:each`/`th:with` local scopes and their `data-th-*` aliases do not
bind local names as global backend model variables; those expressions stay UNKNOWN.
An explicit `pdfService`/`pdfRenderer` call remains an external PDF boundary.

### Data prerequisite audit

Run `kgmaker init` to install `kgmaker-data-auditor` and the JetBrains
`kgmaker-check-data.md` command. Select the agent in the host, or ask it to follow
`.github/agents/kgmaker-data-auditor.agent.md` with your feature requirement.
The intent `/kgmaker check-data` is a routing convention.

The auditor reuses feature prepare/validate/apply/report/revise, query and
directed impact. Model work is limited to required input definitions and
business ambiguity. Unsupported claims remain UNKNOWN. Supported observed-value,
approved-mapping and scoped absence proofs are checked deterministically; the auditor
must not invent evidence or approvals. It generates an isolated report without changing
application code or running tests. The implemented command and its contract are in
[feature analysis](docs/feature-analysis.md#deterministic-data-check).

Structured data prerequisites can now be audited without a model call:

```bash
kgmaker feature data-check --root . --analysis <id> --inputs requirements/<id>-inputs.json --format json
```

The command returns a validated, unapplied candidate, static source candidates,
business ambiguities and separate tool coverage gaps. Without valid supported proof,
availability remains UNKNOWN. See [the input contract](docs/feature-analysis.md#deterministic-data-check).
Flyway schema replay, explicit multi-repository workspaces and scoped positive
availability proofs are implemented. See [commands, contracts and boundaries](docs/flyway-workspace-proofs.md).
Workspace schema v1 also accepts a versioned `release_mapping`: it emits a
cross-repository classpath edge only when one currently valid regular-file
BuildManifest output and one regular-file entry in a fresh compiler context
contain the declared SHA-256. Directory outputs/classpaths remain `PARTIAL`;
matching GAVs, filenames or class names never establish that edge.

For deeper analysis, select the guide that matches your evidence.

| Question | Guide |
|---|---|
| Which compiler and build inputs resolved this call? | [Compiler inspection](docs/compiler-inspection.md) |
| Which declarations transfer values? | [Field mappings](docs/field-mapping.md) and [frontend consumers](docs/backend-frontend-value-flow.md) |
| How are HTTP and Kafka boundaries represented? | [HTTP clients](docs/http-consumers.md), [remote mappings](docs/remote-contract-mapping.md) and [Kafka bindings](docs/kafka-interfaces.md) |
| Which persistence operations are static candidates? | [Programmatic queries](docs/programmatic-queries.md) and [schema compatibility](docs/schema-compatibility.md) |
| Which paths were observed? | [Runtime capture and import](docs/runtime-trace.md), including [explicit Java executor handoffs](docs/runtime-trace.md#java-executor-handoff-t003-s13-w04) |
| How do I compare evidence across views? | [Unified flow reports](docs/unified-flow-views.md) and [ranking](docs/evidence-ranking.md) |

## Compiler lifecycle

`scan`, `hook-context` and single-root `feature prepare` retain the saved compiler
symbols, call sites, CFG and evidence after validating source/configuration,
classpath artifacts and worker distribution hashes. They never execute a compiler
or build. When compiler inputs change, only the affected compiler layer is removed
from the current projection. Its context remains marked `STALE` with the reason and
an exact `inspect code` or `inspect frontend` command; other valid contexts remain usable.

```bash
kgmaker inspect code --root project --classpath project/target/classes
kgmaker scan --root project
kgmaker hook-context --root project
```

Module/profile contexts accumulate under distinct selection keys and compiler
symbol IDs include their context identity; refreshing one selection replaces only
that selection. Workspace snapshots preserve compiler symbols, call sites, CFG,
evidence and annotations under repo-qualified identities. Feature packets preserve
the same explicit scope/context used by query and impact. The real JVM fixture
verifies the full lifecycle, profile selection and classpath invalidation within
the published matrix in
[T003-S02](docs/tasks/3_finishProductionAnalysis.md).

Use `query --context CONTEXT_ID` or `impact --entity ENTITY_ID --include-data-flow
--context CONTEXT_ID` when several compiler contexts are available. Feature packets
retain context fingerprints and evidence IDs. Offline approved methodology
provenance is supplied through the hash-bound sidecar described in
[feature analysis](docs/feature-analysis.md); conflicts remain review items.

Gradle source-set exporter v2 uses model identities, with exact built-in scopes for
`main`, `test`, and `testFixtures`. For a custom set, declare its analysis scope in
the build model: `ext.kgmakerSourceSetScopes = [integration: 'test']`. Unmapped
sets (including names containing `test`) remain `unknown` with a diagnostic;
SOURCE_ONLY never executes Gradle. See [compiler inspection](docs/compiler-inspection.md).

Compiler freshness for an imported source set uses its module/source-set membership
and shared root/module configuration, including Gradle scripts and catalogs.
An edit to a sibling source set with the same scope does not invalidate the selected
variant. Changing selected resources or shared configuration still requires inspection.
Fresh JVM contexts bind the exact compiler input list and source bytes and retain
the corresponding normalized scanner hashes for proof checks. A line-ending-only
edit requires a new explicit inspection of the selected JVM context. The verified
Javac scope includes CRLF source CFG, T025 local operation proofs, JPA schema
compatibility, the Kafka interface catalogue and static retry declarations.
Selected Kotlin source files require matching byte and PSI coordinates.
[Source snapshot details](docs/compiler-inspection.md#jvm-source-byte-fingerprints).
`scope_origin=GRADLE_CONVENTION` accepts only main→production, test→test and
testFixtures→test_fixture; older manifests without provenance retain legacy compatibility.

Explicit Gradle composite builds inside the captured project tree now export each
included build with a build-root-qualified repository identity. Duplicate module
names remain separate; resolved dependency artifacts retain their owning realm
only when a unique execution-bound producer output matches the artifact, and retain
exact Gradle classpath order. `kgmaker project build-plan --build-system gradle
--offline --output /tmp/composite-plan.json` and explicit `project build-run`
perform the export; scan/feature/hook never launch Gradle.

Offline methodology approval is bound to the exported page and approval sidecar hashes. `kgmaker feature prepare --requirement requirement.md --id routing` omits stale documentation conflicts with an explicit limitation; run `kgmaker docs check --confluence-dir export` before preparing a fresh packet. Already prepared packets become stale when that external documentation evidence changes. Duplicate decisions for one assertion are rejected without replacing the validation cache.

Dependency dispatch separates declared targets from conservative candidates
on the selected classpath. Unsupported receivers and incomplete hierarchies limit
resolution. A candidate cannot prove execution. See [ordered dispatch](docs/compiler-inspection.md#ordered-dependency-dispatch).

`inspect code` with an explicit execution-bound bytecode build now emits
`maps_to_source` declaration evidence for exact Java/Kotlin declarations with
compatible compiler-proven static/instance ABI,
Kotlin 2.1.10 `DefaultImpls` with verified interface/receiver structure, and
simple same-owner compiler bridges. Generated method IDs remain distinct.
Unproved mappings emit `BYTECODE_ONLY_SOURCE_MAPPING`; debug lines alone do not
prove a source call expression. See [compiler scope](docs/compiler-inspection.md#default-body-source-mapping).

Explicit compiler inspection now records version1 `argument_to_parameter` bindings
for supported Javac, K1 and TypeScript call expressions. Each proof retains its
original call site, formal index, context and direct/vararg transformation.
Named/default Kotlin arguments follow compiler binding, with omitted defaults
marked as not evaluated. These are bindings to the declared contract; dispatch
candidates remain candidates and availability stays UNKNOWN. K2 Kotlin and
unsupported/erroneous bindings expose specific UNKNOWN boundaries.
`kgmaker flow render --entry METHOD_ID --view process --format json` includes
binding status; `kgmaker impact --entity ARGUMENT_ID --include-data-flow --format json`
retains supplemental binding provenance. See [binding scope](docs/compiler-inspection.md#argument-to-parameter-bindings).

React UI inspection (`kgmaker inspect frontend --root /repo --ui-framework react`)
uses opt-in `react-jsx-events-4`: React18.3.1/@types/react18.3.18 with the pinned
compiler declaration hash. Intrinsic event props and one verified source forwarding
wrapper retain package/declaration provenance. Unknown versions, fake modules,
mutable callbacks and unproved wrappers remain UNKNOWN. No React/app code executes;
static handler binding is not a click or data-availability proof. See change69.

The React subset covers pinned standard onClick/onChange/onSubmit props, including
input/select/textarea and form. Classic official factory aliases and default
automatic runtimes are supported; explicit legacy namespace/fragment/import-source
controls and per-file JSX overrides remain UNKNOWN.

Coroutine source inspection preserves compiler-proven suspend and recognized
coroutines API boundaries, with bounded named continuation declaration mapping.
Generated instructions keep bytecode-only locations; scheduling and K2 source CFG
remain unknown. See [the coroutine contract](docs/compiler-inspection.md#coroutine-source-boundaries-t003-s04-w03).

The [hand-labelled JVM corpus](tests/fixtures/jvm-golden/README.md) compares exact
compiler source-call identities, counts and unsupported boundaries for the pinned
K1/K2 support matrices. Run `python -m pytest -q tests/test_jvm_golden_corpus.py`
after preparing compiler prerequisites. Passing this corpus is bounded static
evidence, not runtime dispatch or production-project precision.
T015 adds a pure database-resource view through
`kgmaker.data_resources.project_data_resources(workspace, graph, source_coverage=coverage)`.
Pass the loaded workspace and matching `snapshot_workspace` graph/coverage. Explicit
repository/database/stream identities remain separate from table drill-down IDs.
Only existing selected-context query facts contribute read/write/delete claims;
entity mappings and migrations contribute dependencies. Flyway is
`MIGRATION_DERIVED`, with deployment and populated-data availability `UNKNOWN`.
Missing datasource mappings remain unresolved; no database connection or new CLI
command is introduced. See [data-resource boundaries](docs/compiler-inspection.md#data-resource-projection-t015).

Compiler inspection also records static return → assignment/argument/receiver
bindings with branch guards and declared nullability. Java, K1 and TypeScript
support the bounded [return-consumer matrix](docs/compiler-inspection.md#return--consumer-bindings);
K2 Kotlin source CFG, opaque/recursive/async bodies and unsupported projections
remain UNKNOWN. Process and impact reports carry the proof without runtime values.

## Explicit business-process documents

`kgmaker.process_model.ProcessDefinition` and `ProcessView` validate version1
explicit process documents using the shared view/evidence model. Stable IDs,
branches, loops, exceptions and async boundaries survive round-trip; strict
semantic labels remain separate from technical evidence and status. See
[the Python API and example](docs/process-model.md) and
[the explicit fixture](fixtures/process-model/checkout.json).
Use the [process CLI](docs/process-paths.md) for path analysis and
[review store](docs/process-review-store.md) for explicit decisions.

Spring condition rules preserve typed compiler annotation members. Supported

profiles include OR arrays and bounded `!`, `&`, `|`, parentheses; properties
support aliases, prefix, all names, `havingValue` and boolean `matchIfMissing`.
Class conditions compare all exact identities against an explicit context
inventory. Missing/malformed/unresolved inputs remain UNKNOWN; custom conditions
are never executed. Profile results also govern injection, so `!dev` is not
incorrectly filtered as a literal profile name. See
[the condition matrix](docs/compiler-inspection.md#t003-s05-w03--typed-condition-matrix)
for the bounded contract and explicit Python API example.

### Declared Kafka workspace bindings (T003-S07-W04)

An optional versioned `kafka_bindings` block in the existing workspace manifest
projects Cloud Stream `.properties` bindings into `kafka_binding` nodes. Services
use `transport: "kafka"` and existing explicit service ownership. Matches require
the same declared logical cluster ID, case-sensitive topic, exact JSON contract
SHA, release label and scope. Base configuration precedes explicit profile
overrides; a uniquely selected fresh JVM context can supply captured property
overrides. No compiler context is fabricated for source-only configuration.

```bash
kgmaker query --root . --workspace fixtures/kafka-bindings/workspace.json orders-blue
```

See [the fixture](fixtures/kafka-bindings/README.md) and
[the bounded contract](docs/compiler-inspection.md#t003-s07-w04--declared-kafka-binding-identity).
Dynamic, missing, ambiguous or unsupported inputs remain UNKNOWN. Cluster, release
and payload labels are declared; delivery, deployed schema and data availability
remain unproven. Revision2 optionally verifies explicit schema2 code refs against
current canonical listener/send facts and exact topic/group agreement. Config-only
bindings retain code_binding UNPROVEN. Java listener/send support uses either
worker backend; Kotlin listeners require K1 captured annotations. Regex selectors
remain candidates; Kotlin producers and K2 Kotlin listeners remain UNKNOWN. Legacy name-only Kafka hints remain separate syntax
evidence. Scan/query/feature/data checks never start a broker, application or build.

Kafka privacy rules (retained in `kafka-binding-3`) reject credential and broker-connection
property keys before alias lookup, including nested references in captured
properties. These bindings stay UNKNOWN. Public workspace contexts redact
sensitive captured Spring property values and retain an explicit projection
marker, original context identity and property-map hash. The private captured
context remains the authority for validation and selection.
### Proven trigger inventory (T024)

`kgmaker.process_triggers.discover_process_triggers(workspace, graph,
source_coverage=coverage)` returns a shared process-kind trigger inventory from
existing proved HTTP/Kafka/scheduler facts. Missing CFG retains a candidate with
an explicit body gap; unsupported K2 annotation capture remains UNKNOWN. No
process paths, business identities, worker execution or runtime availability are
inferred. See [API and boundaries](docs/process-triggers.md).

### Explicit persistence realm selection (T003-S06-W04, bounded subset)

For physical schema links, provide database_id and schema_stream_id explicitly
in the JVM build context and database_id/stream_id in each workspace repo.flyway
configuration. Distinct databases may reuse a stream name. Optional
persistence_schema and flyway_target selectors constrain the supported offline
replay target; ambiguous or missing realm evidence remains UNKNOWN. Python
inspect_jvm(..., build_context={...}) and existing imported build-manifest
inspection carry these fields; the CLI remains kgmaker inspect code --root app
--build-id BUILD_ID. Offline snapshot_workspace then joins existing fresh compiler
facts to its explicit replay schemas; it never runs a worker, app or database.
Legacy source-only @Table/@Column fields do not create new strong persisted_in
links without a proven realm. Supported physical replay binding currently covers
non-renamed table/column identities; creation-stable IDs after a rename remain
UNKNOWN pending S06-W08 lifecycle proof. See docs/changes/74_isolatePersistenceRealms.md for
actual validation and incomplete scope.

After explicit JVM inspection, query stored nodes without running the application or database.

```bash
kgmaker inspect code --root app --build-id BUILD_ID
kgmaker query --root app --scope production JPQL PurchaseOrder
```

Query results describe static intent. They do not prove execution, commit or data availability.

HTTP client intent (T003-S07-W06): with an explicit JVM inspection, `flow render --view
integrations --format json` includes `http.requests`; process JSON/Markdown shows
request definitions separately from terminal intent. Real Spring 6.2.2 / Reactor
3.7.2 Java calls are compiler-attributed in both workers. An unused WebClient
publisher is `UNSUBSCRIBED_WITHIN_SCOPE`; a same-origin `block`/`subscribe` is a
static trigger, never observed network execution or available response data.
See [the supported HTTP matrix](docs/compiler-inspection.md#http-client-intent).

HTTP proof rule2 treats loop/try control as UNKNOWN, preserves Feign client/method
path components without guessing a composed route, and rejects URI-callback route
guesses. Prior HTTP rule1 indexes require explicit reinspection; reading never
starts a worker. See the HTTP matrix for property-file and privacy boundaries.

### Local technical process paths (T025)

`kgmaker.process_paths.build_local_process(graph, trigger_inventory, trigger_id,
process_id="process:caller-selected", max_nodes=200)` adapts existing source CFG
topology into a typed T023 ProcessView. Branches, call-sites and exception paths
are preserved; root budgets, recursion, uncertain dispatch and missing/async
bodies stay explicit boundaries. No business identity or runtime execution is
inferred. Incomplete or malformed optional local-operation metadata cannot supply
proof during scope projection. The process definition and technical view carry
the selected trigger's current compiler context, including when the workspace
inventory has several services. See [API, selected-snapshot proof and limits](docs/process-paths.md).

List current local process candidates from an explicit workspace.

```bash
kgmaker process list --workspace workspace.json --format json
```

The catalog includes the trigger ID and its local process ID. Use either ID to
render the current process with the same scope and context pins. Empty or
partial coverage describes the selected capture. The command reads the
workspace and preserves original indexes. [Process list options and limits](docs/process-paths.md#read-only-process-list-t034).

Render the same current revision 1 as JSON from an exact trigger or from its
deterministic process ID in the catalog. Add `--process-view` to revalidate a
caller-supplied view using its exact ID and revision.

```bash
kgmaker process render --workspace workspace.json --entry "$ENTRY_ID" --format json > process.json
kgmaker process render --workspace workspace.json --process "$PROCESS_ID"
kgmaker process render --workspace workspace.json --process "$PROCESS_ID" --process-view process.json
kgmaker process render --workspace workspace.json --process "$PROCESS_ID" --format mermaid
```

Use the same `--scope` and `--context-selection` for these commands when supplying
them. IDs, evidence and incomplete boundaries are preserved. See
[read-only process render options and limits](docs/process-paths.md#read-only-process-render-t034) · [Current process ID change note](docs/changes/236_renderCurrentProcessId.md).

Prepare a labeling packet for an explicit ProcessView and validate a candidate
against the same view and packet. The commands read their supplied files and
emit JSON for the caller. A valid proposal still requires review.
[Prepare and validate supplied process files](docs/process-paths.md#prepare-and-validate-supplied-process-files-t034). [Change note](docs/changes/221_prepareValidateProcessFiles.md).

Store an unapproved proposal with `kgmaker process apply` using the same files
and their content tokens. Start the proposal sequence with `--expected-revision 0`
and use a stable `--operation-id` to retry the exact request. The technical view
and active review retain their own revisions.
[Apply command, token derivation and recovery](docs/process-paths.md#apply-supplied-process-files-t034).

Record an explicit local approval or rejection with `kgmaker process review`.
It uses the same three files and adds one semantic decision to the T032 store.
[Review command and recovery](docs/process-paths.md#review-supplied-process-files-t034).

Use `kgmaker.process_render.render_process_mermaid(view)` for a Mermaid diagram
from a supplied `ProcessView`. It keeps the oriented transition occurrences,
explicit service lanes and technical evidence from that view. It uses the
Mermaid 11.4.1 default limits of 500 edges and 50,000 UTF-16 code units for the
flowchart. `process render --format mermaid` emits that technical diagram from
the same validated view as the default JSON output.
[Python diagram example and limits](docs/process-paths.md#mermaid-for-a-supplied-processview-t035) · [Mermaid CLI change note](docs/changes/285_renderCurrentProcessMermaid.md).
Use `kgmaker.process_render.render_reviewed_process_mermaid(root, view, documents=..., conflicts=...)`
to add labels from effective local T032 approval for the same supplied view and
captures. Technical occurrences and evidence records stay the same.

Use `kgmaker.process_render.render_process_markdown(view)` for a technical
Markdown report from the supplied snapshot. It includes exact steps and
transitions, captured coverage and evidence, and the same Mermaid diagram.
[Python report example and limits](docs/process-paths.md#markdown-report-for-a-supplied-processview-t036).

Publish JSON, Markdown and Mermaid for one explicit technical ProcessView.

```bash
kgmaker process export --snapshot process.json --output reports/process
```

Read `reports/process/manifest.json` once and use the three paths in that
manifest to read one generation. [Process export options and manifest](docs/process-paths.md#atomic-process-export-t038).

Compare two supplied `ProcessView` JSON snapshots with `architecture diff`.

```bash
kgmaker architecture diff --before before.json --after after.json --format json
```

The command uses the same comparison as
`kgmaker.view_diff.diff_process_views(before, after)`. It reports captured
technical changes, presentation changes and evidence within a matching
process and context. [Comparison rules and Python example](docs/process-paths.md#compare-supplied-process-views-t039) ·
[Implementation evidence](docs/changes/247_compareExplicitProcessViewsCli.md).
Supply two recorded review heads and any original per-side document or conflict captures
to compare [effective T032 labels](docs/architecture-json-cli.md#compare-effective-t032-process-review-labels).

Compare two saved schema-1 HTTP provider catalogues emitted by
`architecture interfaces --catalog http-providers --format json` using the
same `architecture diff` command. The catalogues must use the same supported
scope and captured context selection.

```bash
kgmaker architecture diff --before before-http-providers.json --after after-http-providers.json --format json
```

A comparable pair can show a label change or a change to the declared contract
SHA-256 for the same logical provider. Payload compatibility remains `UNKNOWN`.
[Catalogue input and report rules](docs/architecture-json-cli.md#compare-supplied-http-provider-catalogues-t039) ·
[Implementation evidence](docs/changes/253_compareHttpProviderCatalogues.md).

Compare two supplied T016 service topology captures with the same command.
The comparison replays the default bounded T017 view for each capture and
requires matching workspace, scope, selected contexts and declared releases.
An edge seen only in the earlier incomplete capture is `not_observed_after`.
[Capture and comparison rules](docs/architecture-json-cli.md#compare-supplied-service-topology-captures-t039) ·
[Implementation evidence](docs/changes/259_compareServiceTopologyCaptures.md).

### HTTP consumer catalogue (T011)

`kgmaker.interfaces.project_http_consumers(workspace, graph, scope="production",
source_coverage=coverage)` projects selected typed W06 requests into the shared
interfaces view. It also accepts a bounded, compiler-selected TypeScript DOM
POST as a declared request. Lazy definitions remain distinct from static
terminal intent. Feign caller occurrences and same-path calls keep their
original IDs. Runtime remains unobserved, and W07 mapping requires explicit
release declarations. See [HTTP consumers](docs/http-consumers.md) for the
snapshot example and evidence boundaries.

T025 revision2 adds optional `java-local-operations-1` compiler evidence for a
bounded Java literal/local-variable subset. It keeps source CFG ordering as
SYNTAX_CANDIDATE and resolves only independently certified operation nodes;
transitions, execution, business meaning and data availability are not promoted.
Legacy/Kotlin/unsupported operations remain unresolved. The bounded implementation
merged in PR65 (`32a3bca`); current full acceptance has not been rerun. See
[local process scope](docs/process-paths.md#compiler-bound-local-operations).
### Kafka interface catalogue

The pure [Kafka catalogue](docs/kafka-interfaces.md) projects explicit upstream
listener/send declarations and declared bindings into the shared interfaces view.
Broker realms and consumer groups remain distinct; configuration-only and regex
subscriptions retain their unresolved boundaries. Explicit workspace/private
compiler indexes are required; the projection performs no inspection or transport.
For raw JVM captures with an explicit build model, the catalogue checks the
captured and current scanner versions of the same source file. It preserves
the selected scope and exact source evidence. [Kafka catalogue contract](docs/kafka-interfaces.md).

### Explicit interface contracts (T013; merged PR74)

[Contract attachments](docs/interface-contracts.md) preserve interface identities
while adding explicit content-bound provider/client declaration references.
Generated-client origin survives stale contract hashes. A current OpenAPI 3.0
JSON provider binding can fingerprint its declared required request properties.
Payload compatibility and runtime/data availability remain unknown. No generator
or schema fetch runs.

The pure [T026 business-step API](docs/process-paths.md#reversible-business-step-projection-t026-candidate)
reversibly groups only adjacent certified local operations in an explicit process
view. It preserves unresolved CFG adjacency and all origins; it does not approve
business semantics or observe execution. T026 merged in PR66 (`9442114`) after the PR65 prerequisite.

The [T027 HTTP process-boundary API](docs/process-paths.md#explicit-http-process-boundary-t027)
joins an exact local HTTP callsite to a T014 validated remote binding and, when
provided, the matching target service/context process snapshot. Missing or
ambiguous targets remain external boundaries while local continuation is kept;
transport failures do not become business outcomes. Each request starts at its exact caller node. Only normal target exits rejoin
proved normal caller continuations; server exceptions remain transport boundaries.
Unsupported T014 versions, stale binding/endpoints and foreign target selections
cannot authorize expansion. Imported diagnostics, limits and truncation remain visible.
It is a Python API over
explicit snapshots and adds no CLI command or persistent data format
([change123](docs/changes/123_crossHttpProcessBoundary.md)).

The [T028 asynchronous process API](docs/process-paths.md#potential-asynchronous-process-paths-t028)
projects explicit Kafka publish/channel/subscription memberships into potential
consumer paths. Fan-out branches have no order between consumers or return to the
publisher. Missing consumers, correlation, loops and truncation remain visible;
static bindings do not prove instance correlation, delivery or completed processing.
Endpoint and binding proofs gate expansion independently of summary flags; rejected
proofs and conflicting release selectors remain visible without duplicate consumer paths.
See [change127](docs/changes/127_crossAsyncProcessBoundary.md).

Service inventories distinguish compiler/source ownership from canonical
workspace-derived declarations. Kafka binding inputs may reference another
repository's schema without becoming service-owned code or compiler candidates.
`t008-service-inventory-2` retains the original full graph for downstream views;
unknown derived contracts get diagnostics, and legacy SOURCE_ONLY coverage keeps
its PARTIAL/UNKNOWN boundary. See [context-role boundaries](docs/architecture.md#workspace-derived-context-roles).
### Kafka retry/DLT declarations — T003-S07-W05 (merged PR71)

The bounded `kafka-retry-1` adapter records pinned Spring Kafka3.3.2 policy
declarations as separate async boundaries, without executing listeners or brokers.
Unsupported/custom policy stays UNKNOWN; execution/delivery remain NOT_OBSERVED.
A policy with a non-null, non-string context is excluded from the selected
graph projection. The process report retains an unresolved boundary for the caller.
See [scope and historical validation](docs/kafka-retry-dlt.md). The bounded
implementation merged as `3e5ef0f`; broader production acceptance remains PARTIAL.

### Schema compatibility (T003-S06-W08 bounded scope)

`kgmaker schema compatibility --root /path/to/repo --config flyway.json --database money --stream main --target 1 --context CONTEXT_ID`
uses existing offline replay and an explicitly inspected compiler context. It
reports COMPATIBLE/CONFLICT/UNKNOWN per type/nullability/decimal/key dimension;
legacy or unsupported mapping stays UNKNOWN. See [supported scope and evidence](docs/schema-compatibility.md).
W04 dependency PR62 and compatibility PR64 (`3bef611`) are merged. Historical
validation is recorded in note78; compatibility never proves deployment or
populated-data availability. No implicit worker/build/migration/DB operation.

### Pure process label packets (T030)

`kgmaker.process_semantics.prepare_process_label_packet(process_view,
token_budget=8000, char_budget=32000)` returns a content-bound packet and empty
PROPOSED candidate template for existing targets. It preserves selected identity,
provenance and uncertainty, reports complete serialized cost/mandatory overflow,
and hash-omits raw labels, documentation and proof/configuration prose. It performs
no model/compiler/file I/O or apply. See [contract and privacy limits](docs/process-label-packets.md).
T031 adds explicit validation and T032 adds local review below. Use
[`process prepare`](docs/process-paths.md#prepare-and-validate-supplied-process-files-t034) to prepare a packet from a supplied ProcessView file.

## Project templates, test proposals and delivery traceability

`kgmaker template` manages project-local, versioned artifact templates for requirements,
analyses, implementation tasks, test cases/data/code and filenames. `kgmaker init`
installs editable defaults while preserving user files. `kgmaker testgen` prepares
bounded evidence for **existing functionality without a diff**; the host Copilot
agent proposes cases, synthetic data and code, then kgmaker validates citations,
constraints and freshness before an explicit export. It never calls a model API
or runs the proposed tests. Code-derived expectations are characterizations,
not independent business correctness proofs.
Framework discovery uses the selected module's configuration and classified test
sources, including conventional Java/Kotlin source sets and JUnit imports.
The `framework_evidence` rows identify the supporting file and hash; JVM import
and annotation rows also identify the JUnit variant, source line and quote.
This is static discovery, not execution or a proof that a test covers the subject.
See [test proposal discovery and its limits](docs/delivery-workflow.md#regression-tests).
In synthetic object schemas, `additionalProperties` accepts a boolean or a
supported nested schema. For example, `{"type":"integer","minimum":1}` checks
each undeclared property and reports violations at its value path.

```bash
kgmaker template list
kgmaker testgen prepare --id regression --target src/calculator.py --scope all
kgmaker testgen validate --id regression --candidate candidate.json
kgmaker testgen apply --id regression --candidate candidate.json
kgmaker testgen export --id regression
kgmaker trace sync-task --id <runtime-task-id>
kgmaker trace sync-analysis --id <analysis-id>
kgmaker trace sync-testgen --id regression
kgmaker trace show <reference> --format markdown
```

`trace` records explicit, revision-bound links from requirements through analyses,
tasks and changes to tests. Local requested/approved/rejected/revoked decisions
show who recorded them and when, with `LOCAL_DECLARED` identity trust. Optional
approval gates are disabled by default. They can require approval of the current
request/plan before implementation and a source-bound review before completion.
Generated tests remain `NOT_RUN` until separately executed by the project runner.
See [workflow, schemas, examples and limitations](docs/delivery-workflow.md) and
[specification T046](docs/tasks/46_addTemplatesTestsAndTraceability.md).

Test/code/data exports require canonical repository-relative paths; aliases such
as `./.github/...` and reserved metadata segments are rejected. Workflow writes
preserve artifact history and require the current task revision for updates;
concurrent task creation returns the existing state. All mutating trace commands
support `--expected-revision`; a stale value fails without changing the journal.
Dataset enum and foreign-key comparison uses JSON types, distinguishing booleans
from numbers and absent target keys from explicit null values.

See [delivery workflow](docs/delivery-workflow.md) for examples and the [T046 record](docs/changes/113_reconcileT046DeliverySummary.md) for historical results.

## T003-S07-W07 — explicit remote mapping (merged PR76)

See [remote mapping contract](docs/remote-contract-mapping.md)
and [note91](docs/changes/91_planRemoteContractMapping.md).
Explicit capture and pure resolution preserve service/context/contract/release
authority; HTTP and Kafka remain distinct declared boundaries, no JVM calls or
runtime/payload availability promotion. Source-specific cohort334 unique PASS;
combined descendant2df full2587PASS/10optionalSKIP includes all1973 W07-parent
cases (1963PASS/10SKIP). This historical full did not run standalone on W07. The implementation merged
as `5ffe099`; it does not certify the entire current production matrix.

### Read-only process annotation validation (T031)

`kgmaker.process_semantics.validate_process_annotations(process_view, packet,
candidate, documents=(), conflicts=())` rederives the complete current T030 packet
before checking proposed labels, descriptions, references and grouping. Invalid
input returns fixed-code diagnostics; valid proposals remain PROPOSED and
PENDING/CONFLICT for review. No apply, model/API, file I/O or technical changes.
See [the Python contract](docs/process-annotations.md).
[`process validate`](docs/process-paths.md#prepare-and-validate-supplied-process-files-t034) checks an explicit ProcessView, packet and candidate.

### Explicit local process review (T032; merged PR78)

`kgmaker.process_store` adds prepare/persist/read APIs for bounded immutable semantic
review history and explicit APPROVE/REJECT, with cooperating POSIX process/thread
CAS. The technical ProcessView stays unchanged; documentary citations stay separate.
Stored context selections retain the exact coverage and diagnostic hashes from the
packet. An invalid initial predecessor fails before creating coordination state.
See [API, limits and recovery](docs/process-review-store.md) and the
[verified merge of the normalized-context repair](docs/changes/152_recordNormalizedProcessReviewMerge.md).
The [explicit-file review command](docs/process-paths.md#review-supplied-process-files-t034) reuses the T032 store.
Reviewer identity is locally declared. [Explicit-file apply](docs/process-paths.md#apply-supplied-process-files-t034) stores unapproved proposals.
The Python API can [read a recorded decision head](docs/process-review-store.md#read-a-recorded-decision-head).

### Explicit process catalog (T033; merged PR79)

`kgmaker.process_catalog.catalog_business_processes` combines explicit current and
historical ProcessViews with a supplied T024 inventory and validated T032 reads.
It preserves process identities/revisions and separate per-member review states;
labels/shared helpers never deduplicate operations. Optional one-hop aliases retain
all original members without approval/availability borrowing. Missing triggers
remain inactive historical within the partial current selection. See
[Python contract and limitations](docs/process-catalog.md). The bounded catalog
merged as `5095343`; current full acceptance has not been rerun. No discovery, archive reconstruction, store write or CLI.

### T014 static remote topology

`kgmaker.remote_interfaces.project_remote_interfaces(workspace, graph, interfaces,
captured=captured, scope="production")` projects the explicit W07 capture handoff
into a ViewDocument. Candidate ambiguity and unresolved boundaries remain visible;
HTTP/Kafka declaration edges are not JVM calls or observed execution. See
[contract and limits](docs/remote-interfaces.md). Merged in PR80 (`ec6a127`); historical source-qualified validation remains in
the capability document. No current full or remote execution is claimed.

### T016 common-capture topology

`kgmaker.service_topology.capture_topology_inputs(manifest, scope="production")`
uses one explicit closure for T015/W07/T014, then rereads it.
`aggregate_service_topology(captured)` is a pure ViewDocument projection with
reversible HTTP summaries and Kafka realm/topic channels plus separate groups.
No JVM/process/runtime or payload claim is added. See
[handoff and limits](docs/service-topology.md). Merged in PR81 (`130720f`); historical source-qualified results remain in
the capability document. Current full acceptance has not been rerun.

### T017 bounded topology filtering

`kgmaker.topology_filter.filter_topology(topology, focus_service="service:checkout",
direction="outgoing", max_hops=2, max_nodes=25)` filters a captured T016 view
without I/O. Its `{document, filtering}` result preserves original edges and
uncertainty and reports complete known omission IDs plus separate frontier metadata.
Kafka channels count as real hops; omitted nodes never create shortcut edges.
See [API and limits](docs/topology-filter.md). Merged in PR82 (`4e4fcd6`). T019 exposes filtering through architecture
JSON CLI; standalone filtering remains a pure Python API.

### T018 snapshot explanation

`kgmaker.view_explanation.explain_view_element(view, element_id, captured=captured,
graph=original_public_graph)` expands exact origins and evidence from the bound
T016/T017 snapshot. Optional `capture_explanation_source_status` separately reads
only validated, confined graph locators; pure mode is NOT_CHECKED, never CURRENT.
See [API and limits](docs/view-explanation.md). Missing ranges remain unavailable.
Merged in PR83 (`1005b9f`). Historical source-qualified validation is retained
in the capability document; current full acceptance has not been rerun.

### T037 derived-view cache

`kgmaker.view_cache.get_or_build_view(...)` accepts explicit workspace/graph
snapshots, rule versions, scope and context selection. It reuses a serialized
`ViewDocument` only when the complete dependency fingerprint matches; new provider
declarations therefore revalidate old unresolved lookups. Cache writes happen
only through this explicit API after builder output validates. The topology CLI
also accepts an explicit `--view-cache PATH`; its default remains cache-free.
CLI publication follows filter/fingerprint/output validation and successful stdout
write/flush, only on exit 0. Rejected requests preserve input files and the previous
cache. Cache targets cannot alias inputs, symlinks or hardlinks; with local capture,
a target inside a source repository must be under `.kgmaker/views/`.
See [cache API and limits](docs/view-cache.md) and
[T037 change note](docs/changes/121_invalidateDerivedViews.md).

### T019 architecture JSON CLI

`kgmaker architecture topology --capture-snapshot topology-inputs.json` replays
explicit snapshots and preserves the full filtering envelope. Interfaces and explain
commands share fixed safe JSON diagnostics; local capture/source checks require
explicit flags. See [commands and boundaries](docs/architecture-json-cli.md).
Merged in PR84 (`a60f02d`). T020 interface Markdown and T021 topology Mermaid
are also available as explicit formats over these same captured inputs.

The W07 resolver and T014 projection also preserve the no-I/O contract on their
first call after normal API import. The cold-process regression is protocol-only;
see [the correction and remaining validation](docs/changes/108_fixColdRemoteProjection.md).

### T020 interface Markdown (merged PR87)

`kgmaker architecture interfaces --catalog http-providers --interface-capture interfaces.json --format markdown`
renders the same T019 snapshot as a bounded escaped catalog with original IDs,
contract revisions and internal evidence links. Generated/unclassified rows,
unknowns and diagnostics stay visible; no current source or runtime proof is added.
JSON stays default. See [contract and parser checks](docs/interface-markdown.md);
Merged in PR87 (`250e7c1`) with the first-call purity correction.
Historical checks and current verification limits are in the delivery inventory.

### T021 topology Mermaid

The renderer validates scope and context for diagram elements and cited
evidence. Unknowns and omitted edge evidence stay in the metadata.
[Evidence validation](docs/changes/138_rejectForeignTopologyEvidence.md) ·
[Integration results](docs/changes/146_recordTopologyMerge.md)

`kgmaker architecture topology --capture-snapshot topology-inputs.json --format mermaid`
renders the existing T017 filtered topology without recapturing sources. Node renderer IDs are SHA-256 hashes of captured logical IDs plus realm/scope/context identity; model edge IDs remain in JSON metadata;
labels retain relation, evidence, resolution and freshness text. The title reports
scope, evidence, coverage and truncation, while the complete input envelope remains
in safe JSON Mermaid comments. Async Kafka relations explicitly say `ASYNC; delivery
UNKNOWN`; runtime/data availability and ordering are not inferred. The renderer
creates no legend or truncation vertices and publishes no files itself. See the
[topology CLI contract](docs/architecture-json-cli.md#architecture-topology-mermaid-t021)
and [topology model](docs/service-topology.md#mermaid-rendering-t021).

### T022 topology Markdown

`kgmaker architecture topology --capture-snapshot topology-inputs.json --format markdown`
reports the same filtered topology as JSON and Mermaid. It includes the Mermaid
diagram, service and relation IDs, selected contexts, omitted boundaries and
captured provenance. Source observation stays `NOT_CHECKED`. `--strict` returns
exit 4 with a valid partial report. [Topology Markdown CLI](docs/architecture-json-cli.md#architecture-topology-markdown-t022)
and [implementation evidence](docs/changes/195_renderTopologyMarkdown.md).

On Linux, `kgmaker architecture export --capture-snapshot topology-inputs.json --output reports/topology`
publishes the filtered topology as JSON, Markdown and Mermaid in one generation.
Read the files named by the single `manifest.json`. An unchanged export reuses
the active generation. Scope, captured evidence and omissions are preserved.
[Export options and errors](docs/architecture-json-cli.md#atomic-topology-export-t038) ·
[Verification](docs/changes/216_publishArchitectureTopology.md).

The [T029 failure projection API](docs/process-paths.md#static-failure-projection-t029)
retains catch/finally paths through business-step collapse and adds bounded static
retry/DLT policy boundaries from explicit snapshots. A canonical Kafka entry or
T028 consumer import bound to its exact T014 mapping declaration is required for each occurrence; an ordinary local
call of an annotated listener remains UNKNOWN. Endpoint/reference-only evidence
cannot replace membership authority; legacy imports missing the retained T014 tuple
keep UNKNOWN retry boundaries. Local transaction declarations
do not imply rollback of HTTP/Kafka effects; compensation remains a separately
cited PROPOSED annotation. Java/K1 Spring Kafka 3.3.2 is the supported policy subset;
K2 policy capture and runtime delivery remain UNKNOWN. See
[change130](docs/changes/130_projectProcessFailures.md) for actual evidence and limits.

### Unified flow reports

`kgmaker flow render --entry METHOD_ID --view process --format markdown` uses the
same CFG model as JSON and Mermaid, with original IDs, explicit coverage gaps and
truncation. Expansion requires the current source-body proof of the exact caller
and callee; reference-only bindings do not establish an execution path. The
control-flow view counts each omitted endpoint once when finding the longest
canonical prefix that fits `--max-nodes`. Control-flow and process reports retain
up to 256 source diagnostic rows per list and disclose omitted counts as
`FLOW_DIAGNOSTIC_LIMIT`. Integrations and data-flow retain up to 256 HTTP request
rows and report the omitted count and an ID digest in `FLOW_HTTP_ANNEX_LIMIT`.
The `data-flow` return-consumer annex retains up to 256 bindings and records the
omitted count and ID digest in `FLOW_RETURN_ANNEX_LIMIT`.
[Return-consumer report evidence](docs/changes/289_boundDataFlowReturnBindings.md).
`--output .kgmaker/flows/process.md` publishes atomically after rechecking
the loaded index and source snapshot; rendering
never launches workers. See [flow formats, limits and compatibility](docs/unified-flow-views.md)
and [change128](docs/changes/128_unifiedFlowViews.md).
The opt-in benchmark compares a 100-service topology and a cyclic CFG against
a supplied source revision on the same runner. [Benchmark commands and scope](docs/unified-flow-views.md#t043-scale-benchmark)

<a id="selektivní-dopad-změněných-souborů-t003-s10-w02"></a>

<a id="obsahová-cache-explicitní-inspekce-t003-s10-w01"></a>

### Inspection cache and impact

Explicit inspection still runs the worker. Check each stage's BYPASS reason
before assuming reuse. A historical RECHECK identifies evidence to revisit.
Use repository-relative paths for evidence-only impact.

```sh
kgmaker impact --root ./service --evidence-only --format json src/main/java/Api.java
```

A successful local source publication records the latest captured historical
invalidation in the graph generation. The JSON evidence-only report can expose
it as `last_publication`; this is not a current dependency or completeness
claim. Independently validated compiler contexts keep their proof; a changed
capture loses its old authority. A complete, applied local
`NOT_FOUND_IN_SCOPE` input is also rechecked when a newly admitted source was
absent from its exact searched inventory, even if its caller is unchanged.
The `NEGATIVE_SCOPE_ADDITION` reason is a conservative stale receipt witness,
not a new symbol resolution or availability proof. For example, after adding
a provider, run `kgmaker impact --root ./service --evidence-only --format json src/main/provider.py`.
Receipt bytes and global feature validity rules are unchanged.

A `COMPILER_LOOKUP / RECHECK` identifies historical unresolved compiler
requests whose captured JVM/TypeScript inputs changed. It binds the old caller,
resolver realm and conditions; an attributable Javac member or TypeScript
relative named-import request may supply an additional exact request key.
Neither an input change nor the key proves that the new file supplies the
target. Offline publication withdraws the affected proof, and only explicit
inspection may resolve it again. A workspace scan can also retain historical
`CONTRACT_LOOKUP / RECHECK` for an unchanged static HTTP request mapped by an
unchanged explicit service declaration to changed OpenAPI 3 JSON contract
bytes. This is a declared contract candidate, not runtime availability.
Workspace history is graph metadata, not local evidence-only impact.

On Linux, `kgmaker inspect frontend` exits 3 if it detects launcher input
drift between TypeScript project preflight and analysis. The last published
graph and views stay available. See [inspection cache and publication](docs/stage-content-cache.md),
[workspace and Flyway proofs](docs/flyway-workspace-proofs.md) and
[verification records](docs/delivery-workflow.md#verification-and-optional-policy).

<a id="doklad-skutečného-testovacího-běhu-t047-s10"></a>

### Test run evidence

See [recording a test run](docs/delivery-workflow.md#record-a-test-run) for evidence and freshness requirements.

## Pragmatic and consistency review

The project PR reviewer and installed `kgmaker-review` task agent require whole-flow reasoning, purpose and removal checks, existing-functionality discovery, semantic duplication and structural consistency. Missing material evidence blocks approval; no change to artifact schema or merge permissions. Existing projects receive the managed task reviewer through `kgmaker upgrade` (local edits remain protected).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/README.md)

### Application release handoff

`kgmaker release preview` / `release export` describe a current reviewed target
application change, captured tests, evidence gaps, compatibility and rollout
decisions using a revision-bound JSON/Markdown draft. An actionable readiness
verdict does not authorize or certify deployment. See
[the explicit local input and export contract](docs/delivery-workflow.md#application-release-handoff).

### Incident follow-up

`kgmaker incident preview/import/link/show` connects sanitized local observations
to immutable release digests and exact captured failing/passing regression
cases. Related task context exposes the lesson with explicit current/stale
evidence; incident resolution and actual deployment remain separate.
See [incident follow-up](docs/delivery-workflow.md#incident-follow-up).
