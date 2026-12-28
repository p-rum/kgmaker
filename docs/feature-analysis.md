# Feature analysis: implemented foundation and remaining milestones

## Current implementation

This page describes the source-only feature pipeline at the PR #5 baseline
`6b5aea1`. The normative target is [T001](tasks/1_featureAnalysis.md); the integrated
completion plan is [T003](tasks/3_finishProductionAnalysis.md).
Flyway replay, explicit multi-repository workspaces and scoped availability proofs
are implemented in the supported subset described in
[flyway-workspace-proofs](flyway-workspace-proofs.md).

| Area | Implemented | Remaining |
|---|---|---|
| Lifecycle | prepare, validate, apply, report, status, revise, compare, data-check; bounded selective revision using exact prior receipt and support links | General semantic recomputation/unsupported dependency inference |
| Provenance | Byte hashes, exact line quotes, JSON pointer/value, workbook sheet/cell/value, requirement/decision evidence, repo-qualified references | HTML-section localization |
| Graph | Reader accepts graph v1/v2/v3; feature envelope is separately version 1; fresh compiler contexts/call sites/CFG are retained | Unified explicit context selection in every feature/report view |
| Availability | OBSERVED_VALUE_PATH with approved mappings, CLOSED_CONTRACT_ABSENCE and APPROVED_MISSING; scoped negative search | Wider automatic value-path construction and selective proof reuse |
| Isolation | TO_BE namespace, dangling-reference checks, read-only validate, atomic apply | No automatic promotion of proposals, by design |
| Workspace/schema | Explicit supplied repos, content caches, selected Flyway stream/target | Full compiler cross-repo and ORM coverage |
| Budget | Full local metadata manifest and separately bounded, digest-bound model payload | Full safeguard traversal and selective resume |
| Freshness | Content baseline, no timestamp identity | Whole-packet invalidation remains for unrelated source changes |
| Agents/reports | Analyst/data-auditor routing, Czech/English reports, immutable revisions; literal Thymeleaf model/template bindings and static exact-arity fragments; unsupported `th:each`/`th:with` local scopes stay UNKNOWN | Multi-context feature impact paths (a separately supplied BEFE artifact may be cited), loop/alias scope modeling, other template dialects and richer artifact coverage |
| Confluence/XLSX | Content-bound offline Confluence approvals; bounded XLSX sheets/cells/named ranges/formula dependencies; fake sync adapter with hash/version approval; offline connection configuration | Live adapter and integration execution are deferred |

No model client, MCP server or implicit build/network call is introduced by feature
commands. Positive verdicts require the supported deterministic proof contracts;
source declarations, name similarity, a successful build or static reachability
alone do not prove availability. Supplied observations and declared approvals are
not authenticated access to production. Unsupported claims remain UNKNOWN/pending.
AS_IS reuse candidates remain evidence-backed INFERRED/AMBIGUOUS claims; validation
checks citations and supported contracts, not arbitrary prose entailment or finance.

## CLI workflow

Packets record `analysis_context_fingerprint`, context provenance and graph evidence
IDs. `query` and directed `impact` accept `--context`; multiple active compiler
contexts require explicit selection. For example:

```bash
kgmaker query --root . --context CONTEXT_ID payment
kgmaker impact --root . --entity ENTITY_ID --include-data-flow --context CONTEXT_ID --format json
```

Offline Confluence exports may include `kgmaker-approved-requirements.json` with
schema version 1 and a `requirements` array. Each entry supplies `id`,
`document_file`, `document_sha256`, `section`, `subject`, `relation`, `target`,
`statement`, `decision_id`, positive `decision_revision`, and `approval_status`
(`APPROVED` or `UNAPPROVED`). The exact statement must match an extracted assertion
and the page hash. This preserves supplied decision provenance; it does not
authenticate the approver. A conflicting approved assertion is reported as
`IMPLEMENTATION_VS_APPROVED_REQUIREMENT`. Feature coverage uses saved Confluence assertions only while
the validated code graph and the page, attachment and approval-sidecar hashes
still match. Scan and documentation checks bind assertions to the code graph
without the captured export overlay. An older index without this binding, or an
index bound to a different graph, yields a coverage limitation. If code changed,
run `kgmaker scan` before rebuilding the index with `kgmaker docs check`.
A prepared packet becomes stale if previously verified documentation coverage
becomes unavailable, including for an external export. Feature readers bracket
the index with the saved graph generation and omit Confluence conflicts during
interrupted publication or when that observation changes. They leave the index in
place and report that recovery requires the explicit publisher. Duplicate
decisions for the same assertion are rejected before cache publication. The
graph/store schema and worker protocol are unchanged.

```bash
kgmaker feature prepare --root . --requirement requirements/new-hedge.md --id additional-hedge --token-budget 8000 --scope production --context <context-id>
# Use prepare stdout as the initial payload; populate the local candidate-template mechanically.
# To reopen a current packet instead of preparing: kgmaker feature payload --analysis additional-hedge
kgmaker feature validate --root . --analysis additional-hedge --candidate .kgmaker/analyses/additional-hedge/candidate.json
kgmaker feature apply --root . --analysis additional-hedge --candidate .kgmaker/analyses/additional-hedge/candidate.json
kgmaker feature report --root . --analysis additional-hedge
kgmaker feature status --root . --analysis additional-hedge
kgmaker feature revise --root . --analysis additional-hedge --answers requirements/additional-hedge-answers.json
kgmaker feature compare --root . --analysis additional-hedge --variant no-new-api
kgmaker query --root . --analysis additional-hedge liquidity
```

For a new packet, `--context` may be omitted when the selected scope has zero or
one fresh compiler context. Multiple module/profile variants fail preparation
with the list of available IDs. The packet records `graph_selection`, and later
commands reuse it. Supplying a different `--scope` or `--context` to validate/apply/report/status
is rejected; prepare a new revision to change the selection. A selected context
that later becomes stale remains visible in packet diagnostics while its compiler
facts are excluded.

`prepare` builds an up-to-date graph **in memory**, preserving existing graph and
semantic files. It reconstructs the syntactic/semantic/Flyway graph and retains
content-validated compiler layers published by explicit `inspect`. Stale layers lose
their compiler facts and remain as diagnostic contexts with an explicit refresh command.
It works without Git, a diff, or a semantic change packet.
Git HEAD is supplemental provenance; working-tree content determines freshness.
A commit-only change with identical sources preserves the packet identity.

Repeated prepare with the same inputs returns the same packet and makes no writes.
Changing sources, requirement, answers, parser version or token budget increments
the revision and archives the previous packet. It never overwrites candidate.json.
The agent must regenerate stale conclusions rather than replacing packet IDs.

`validate` is read-only. Invalid/stale `apply` never writes. Successful apply
publishes its receipt/history and `analysis.json` last under the existing local
publication lock. An applied revision cannot be edited in place. `revise`
validates explicit question IDs, decision revisions and the exact prior apply
receipt. It preserves the old applied analysis and prepares the next packet,
including the bounded selection described below. A newly created answers file
is included in the refreshed baseline. Retrying identical answers on the same
unchanged packet is idempotent. Ordinary `prepare` on changed inputs returns
a fresh inventory. A source-only refresh with the exact same requirement and
answer binding preserves explicit existing answers; their scoped source proofs
are still revalidated. Changed requirement identity clears prior answers, and
previously retained decisions whose original source would be lost need `revise`
to preserve their exact lineage. This does not grant automatic approval.

`compare` returns the chosen stored alternative alongside proposed changes and
questions; it never synthesizes an absent variant. Plain query remains AS_IS only.
`query --analysis ID` includes a specific validated proposal and labels every hit
AS_IS/TO_BE. A stale mixed query returns diagnostics instead of current-looking hits.

`report --format json` emits the stored analysis, completion, stale diagnostics and
additive `report_projection` schema v1. Markdown uses the same independent facets,
business/tool blockers and requirement-linked delivery/acceptance/test projection.
See [complete report semantics and actual scope](complete-analysis-report.md) and
[change131](changes/131_completeAnalysisReport.md). The original analysis envelope
and receipts remain unchanged; optional question `blocker_kind` is a declaration,
with legacy absence projecting as UNCLASSIFIED.
Markdown is the default. All report output must be under
`docs/generated/features/`; custom filenames are allowed there. Absolute paths,
traversal and symlink components are rejected. Generated feature reports, including
nested fixture reports, are excluded from graph and packet source inventories.
This prevents report output from becoming independent implementation evidence.
Report targets reject symlinks and hardlink aliases. Late abort preserves the
last output and removes only empty directories created by that publication;
preexisting or concurrently populated directories remain. The report uses pinned
JSON bytes and rechecks source/context content before replacement (change131).

Exit codes: **0** valid processing (including incomplete), **1** operational error,
**2** invalid input/candidate, **3** stale baseline/packet, **4** valid incomplete
result with `--require-complete`. The latter option is available on feature commands;
for apply it does not suppress storage of a valid incomplete candidate. Completion
is always present in successful machine output. A stale report is written with a
prominent warning and exits 3. Existing impact/query commands remain compatible.

### Preparation after a context disappears

A compiler inspection can replace a capture ID, including when compiler
inputs or configuration change. `feature status` and `feature validate` mark
the saved packet stale and give the original scope and a command template.
Choose the intended ID from the current contexts listed in that scope. If the
list is empty, publish a compiler context for that scope first. For example,
after choosing the intended capture and using its ID in place of
`CONTEXT_ID`, run the preparation from the analysis root.

```bash
kgmaker feature status --root . --analysis additional-hedge
kgmaker feature prepare --root . --requirement=requirements/new-hedge.md --id additional-hedge --scope production --context CONTEXT_ID
```

Markdown displays the whole command as a single code span, or as a code block
for a multiline path. Use the command from the decoded JSON `next_step` value
when the path contains a carriage return, which Markdown normalizes.

Preparation archives the old packet and writes a new candidate template.
The previously applied revision and receipt stay available for historical
reporting. Regenerate and validate the candidate against the new packet.
[Change record](changes/275_guideFeatureContextRecovery.md).

### Graph fingerprint compatibility

New analysis and test-proposal baselines record `graph_fingerprint_version: 2`.
The fingerprint covers the complete selected graph inventory with deterministic
ordering of records and unordered support references, but excludes the capture
clock and internal extraction cache. Exact proof payloads, scope, source lines,
ordered classpaths and ordered parameter lists remain significant. A second
interpreter can validate the same packet without refreshing the graph. Changes to
source bytes, evidence, contexts or removed support still invalidate the baseline.

Legacy graph schemas remain readable. The absence of the version field on an old
packet means its prior fingerprint is not comparable; feature status or testgen
validation reports a stale baseline instead of silently adopting new bytes.
Use the original scope/selection and an explicit `feature prepare` or
`testgen prepare` to obtain a new packet. Regenerate the candidate and obtain any
required approval for the new revision. History is kept; validation never modifies
its packet or journal. See [change 295](changes/295_canonicalGraphOrder.md).

## Candidate contract, schema version 1

Start from candidate-template.json and the checked-in
[prepared fixture](../fixtures/feature-analysis/expected/candidate-valid.json).
The fixture has explicit placeholders and is **not** directly applicable to a live
project. Packet envelope fields must be copied from the actual packet.

Required envelope: `schema_version`, `analysis_id`, `revision`, `packet_id`,
`requirement_hash`, `baseline`, `coverage`, `language` (`cs` or `en`). All collections
below are mandatory arrays, even when empty. IDs are unique and use
`analysis:<analysis-id>:<kind>:<name>`; proposals use `proposal:<analysis-id>:...`.
Unknown contract fields are rejected to avoid silently accepting unsupported claims.

| Collection | Item contract |
|---|---|
| requirements | id, text, kind (Goal/InputRequirement/OutputRequirement/BusinessRule/Constraint), source_quote, status (ADDRESSED/OPEN_QUESTION/UNRESOLVED) |
| input_requirements | id, name, requirement_ids, source_ids (real graph IDs), evidence_ids, dependency_ids (input IDs), question_ids; availability, acquisition, usability; verification_scope, next_step, owner_role, transformation; explicit metadata listed below |
| capability_matches | id, entity_ids, requirement_ids, evidence_ids, rationale, limitations, state=AS_IS, method, validity |
| changes | id, requirement_ids, entity_ids, dependency_ids, layer, reason, inputs, outputs, test_impact, state=TO_BE |
| impact_paths | id, entity_ids, edges, weakest_confidence, unresolved_boundary, evidence_ids; exact path returned by directed impact with evidence for every edge source |
| questions | id, text, owner_role, requirement_ids, status (OPEN/ANSWERED), blocking (boolean) |
| assumptions | id, text, requirement_ids, state=UNKNOWN |
| alternatives | id, name, constraints, limitations, proposal_ids, question_ids, requirement_ids |
| acceptance_criteria | id, text, requirement_ids |
| test_plan | id, text, requirement_ids, state (AS_IS/TO_BE), entity_ids, evidence_ids; existing tests require citations |
| evidence | id, source_id, kind, supports, method (EXTRACTED/INFERRED/AMBIGUOUS), confidence (0–1), validity (VALID/STALE/UNRESOLVED), source-specific fields below |

Input metadata: `definition`, `data_type`, `unit`, `currency`, `granularity`, `keys`,
`as_of`, `validity_interval`, `horizon`, `freshness`, `nullable`, `quality`, `fallbacks`.
Use explicit `null` when unknown; keys/quality/fallbacks are arrays of strings when
known and nullable is boolean when known. Other metadata is textual.
Negative lookup requires `search_fingerprint` equal to the packet working-tree
fingerprint and explicit searched scope. Omitted or unsupported sources require
UNKNOWN. DERIVED additionally requires a transformation and nonempty dependency
list; cyclic derivations are rejected.

`proposal` contains only `nodes` and `edges`. Nodes require id, name, kind,
description and state=TO_BE. Edges require source, target, kind and state=TO_BE.
Supported relations: requires_input, satisfies_requirement, reuses_entity,
proposes_change_to, blocked_by, depends_on_decision. Every endpoint must resolve.

`completion` contains processing_status (SEMANTIC_PENDING/PARTIAL/COMPLETE),
decision_readiness (READY/BLOCKED), and pending (array of concrete work items).
COMPLETE rejects pending work, omitted source context and unresolved requirements.
OPEN_QUESTION requirements can be fully processed while business readiness remains
BLOCKED. READY requires complete processing, no assumptions and approval of every
blocking decision. Approval is a declared user answer, not authenticated identity.

### Evidence

For file sources provide `path`, byte `sha256`, and either:

```json
{"location":{"type":"lines","start":3,"end":3},"quote":"exact source substring"}
```

or:

```json
{"location":{"type":"json_pointer","pointer":"/properties/currency/type"},"value":"string"}
```

Workbook evidence uses a hash-bound cell locator and keeps formula text separate
from its cached value:

```json
{"location":{"type":"workbook_cell","sheet":"Scenario","cell":"A1"},"value":{"formula":null,"cached_value":"10","cached_value_freshness":"UNKNOWN"}}
```

Unsupported workbook files use **coverage diagnostics**, not cell evidence. Declared
`.xls` files and OLE compound/BIFF signatures in `.xlsx` candidates are rejected
before the ZIP/XML parser. The bounded header check does not validate Excel data;
malformed `.xls` stays unsupported with `detected_format: UNKNOWN`. Arbitrary file
extensions are not searched for binary spreadsheet signatures.

For example, after `kgmaker feature prepare --root . --requirement requirement.md
--id legacy`, the packet's `coverage.artifact_diagnostics` contains:

```json
{"path":"legacy.xls","code":"BINARY_XLS_UNSUPPORTED","status":"UNSUPPORTED","detected_format":"BIFF","sha256":"<file byte SHA-256>","locator":{"type":"file","path":"legacy.xls"},"extractor":"xls-unsupported-1","scope":"unknown"}
```

The file locator identifies an unparsed artifact; it is not a supported evidence
citation location and cannot prove a cell value, formula or availability. Audit
`coverage_gaps` retain the same records under `ARTIFACT_DIAGNOSTICS`. Workspace
records also carry `repo_id`; production packets filter diagnostics by scope.
Renamed binary `.xlsx` stays in `unsupported_sources`; malformed XLSX parsing also
returns an UNSUPPORTED hash/file-locator diagnostic. `feature-inventory-5`
invalidates older inventory/cache fingerprints; regenerate old packets explicitly.
Oversized spreadsheet files keep unsupported hash-only manifest entries while
remaining excluded from parsing. Their checksums use bounded streaming buffers;
retained diagnostic hashes are rechecked during packet freshness, including in
workspaces. The direct XLSX extractor checks its archive size limit before any
content hashing. Graph/store schemas and the sheet/cell/value citation shape
remain unchanged across these workbook adapter revisions.

`xlsx-offline-3` corrects the bounded formula-reference classifier: `1E10` is a
numeric literal and `LOG10(A1)` references A1 without inventing a LOG10 cell edge.
Double-quoted strings, including escaped quotes, contribute neither cell tokens
nor dynamic/external diagnostics. Literal A1 references, `$` anchors, explicit
sheet qualifiers and bounded A1 ranges (including whitespace around the colon)
are supported; this is not a full Excel
grammar. Shared formulas (including followers), INDIRECT, OFFSET and external
references remain unresolved. 3D sheet, whole-row and whole-column references
produce `XLSX_REFERENCE_FORM_UNSUPPORTED` with the affected sheet/cell in the
graph diagnostic. Unsupported formulas contribute no guessed dependency edges.
Named-range expressions use the same token/boundary rules.
Unicode word and numeric sheet identifiers, and single-quoted sheet names, are
literal qualifiers. A name such as `'INDIRECT(A1)'!B1` is not a dynamic call.
Unrecognized qualifiers produce a boundary for the expression, including an
unmatched sheet separator followed by whitespace; their trailing cell can never
be reinterpreted as local. Whole-row/column forms with spaced colons stay unsupported.

For example, `kgmaker feature prepare --root . --requirement requirement.md
--id scenario` records `coverage.parser_capabilities.workbooks: xlsx-offline-3`.
Formula text and cached values remain separate citation fields with UNKNOWN
freshness; a cached value is not proof of a formula result or runtime availability.
The adapter version participates in workspace cache identity, so earlier v1/v2
dependency results are reparsed; regenerate existing packets explicitly.

Evidence kind must match the packet source manifest. Source and cited location must
exist and the quote/value must match; hash or location errors reject apply.
File SHA-256 uses raw bytes, including CRLF; graph fingerprints separately retain
the legacy scanner's normalized-text hashes. HTML section locators remain unsupported.

REQUIREMENT evidence needs exact `quote` and `sha256` from the original requirement.
HUMAN_DECISION evidence needs `decision_id`, `answer`, `revision`, `approval_status`
matching a supplied packet answer. File kinds are CODE/CONTRACT/SCHEMA/CONFIG/
DOCUMENTATION/WORKBOOK.

Answer file:

```json
{"answers":[{"question_id":"analysis:additional-hedge:question:liquidity","decision_id":"liquidity-definition","answer":"Balance less reserved funds","revision":1,"approval_status":"UNAPPROVED"}]}
```

Approval values are APPROVED/UNAPPROVED/UNKNOWN. A changed decision requires a
higher decision revision. Its status is never inferred from an affirmative sentence.

### Selective revision from an applied packet

Prefer a packet-bound patch: copy the exact current `packet_id` from the saved
packet or bounded model payload into the answer object. The legacy nonempty
`{"answers": [...]}` object still works. A bound empty patch explicitly
re-evaluates changed requirement/source snapshots without supplying a new decision.
For example, after updating the source requirement but keeping its affected
criterion IDs and exact quotes available, save:

```json
{"packet_id":"CURRENT_PACKET_ID","answers":[]}
```

Run `kgmaker feature revise --root . --analysis additional-hedge --answers requirements/additional-hedge-answers.json`.
A mismatching bound packet is rejected with exit 3 even when the answer text
matches; a changed answer still requires a higher explicit decision revision.
A missing/mismatched prior apply receipt or an unapplied current packet blocks
revision publication. No model or worker is called implicitly.

The local packet's optional `revision_plan` binds the previous exact packet ID,
revision and candidate hash. It lists retained IDs and reopened IDs/reasons with
counts, prior decision origin receipt/packet/revision, and proposal reevaluation
count. The bounded model payload delivers only `revision_selection` counts;
inspect the local audit packet or `feature status` for the plan. The new
candidate-template contains only the mechanically selected subset and reopened
questions/requirements whose exact quotes remain present. It always stays
SEMANTIC_PENDING / BLOCKED. The prior candidate and receipt are unchanged and
inspectable; applying the previous packet's candidate is rejected.

Exact unique requirement quotes, explicit evidence, questions and dependency
IDs are required; all dependencies of derived claims must survive. Changed,
missing/ambiguous or unapproved support reopens the affected closure. Explicit
TO_BE `requires_input`, `depends_on_decision` or `blocked_by` relations between
candidate rows conservatively propagate invalidation from the target to the
source; unsupported proposal relations with candidate sources are reopened.
These relations cannot prove execution or availability, and all proposal
nodes/edges are recomputed. An unprovable dependency broadens invalidation. Source evidence must validate its exact
hash and locator; graph-supported rows require unchanged graph binding. Old
requirement-file evidence is never silently rehashed when wording changes.
An unchanged approved decision can survive only with the exact original
receipt-bound HUMAN_DECISION evidence, semantic question text/identity and
attached requirement IDs, text and unique exact source quotes. Replacing the
evidence with source code or changing the semantic question under the same ID
is rejected. Processing status may change but the prior decision meaning may
not. Changed or missing lineage never grants approval. The existing candidate
validator checks retained claims again before apply; there is no automatic model call, semantic
approval, test execution or guarantee that arbitrary prose is true.

The current `feature payload` read and unchanged-input `prepare`/`revise`
retry recheck the selected prior receipt and every advertised original decision
binding in the generated candidate-template and any current applied candidate.
A withdrawn/mismatching receipt, semantic substitution or unavailable template
fails closed with exit 3 and no write. Historical packet inspection remains
possible and is not an authoritative current model context. If the current
applied receipt remains valid, an explicit revision can reopen missing older
origins; an unavailable required prior receipt must be restored or analyzed
under a new ID, not silently replaced.

Packet, requirement copy, template and history publication use the existing
store's guarded batch with the packet authoritative last. Apply publishes
history and receipt before the authoritative candidate. Concurrent stale
writers are rejected; the final authoritative guard rechecks retained original
receipts (including older origins through multiple revisions) and semantic
bindings. Withdrawal during publication rejects the transaction and restores
its owned outputs without undoing the independently withdrawn receipt.
An interrupted in-process transaction likewise preserves independently changed files. This is not power-loss or
process-crash durability, and does not guarantee atomic reads of separate files.

## Bounded impact paths

For a project containing `main.py`, use the exact graph ID from the selected
snapshot. Substitute an existing task ID and requirement path.

```bash
kgmaker task context TASK_ID --role architect --target file:main.py:main.py --max-depth 2 --max-nodes 24 --max-edges 48
kgmaker feature prepare --requirement requirements/change.md --id change --target file:main.py:main.py --token-budget 4000
```

Repeat `--target` for several IDs. The default depth, node and edge limits are
6, 32 and 64. Each limit is positive and capped at 32, 256 and 1024 respectively.
The limits bound traversal after indexing the graph. Use `--context` for one
current compiler profile and `--scope` to restrict the projection. A feature
with ambiguous profiles requires explicit selection. Subsequent preparation
of the same analysis retains explicit targets and bounds unless replaced.
An unavailable target or invalid limit returns exit 2 without publishing.

Read `context_traversal` for targets, visited counts and a frontier sample.
`impact_paths` gives one shortest static witness per discovered node, including
edge direction and evidence. Membership only supports navigation. A declared
HTTP mapping is a candidate. A compiler declaration cannot establish execution.
`coverage_gaps` includes unsupported steps and deferred safeguard targets.
Up to eight visited endpoints or explicit method targets receive safeguard
checks. Treat missing evidence as unknown.

The feature payload exposes selected safeguards in `risks.safeguards`.
Retrieve each `omitted_required_context.ids` entry from local
`packet.json` under `coverage.safeguards` before using the analysis. Review
`omitted_impact_paths` against `coverage.impact_paths`. Even a zero omission
count leaves static coverage partial. A historical hint cannot close a gap.

## Context budget and known limits

The model payload uses `payload_version: 1` and the named
`utf8-json-ceil4-v1` estimator: ceil(actual canonical UTF-8 JSON bytes, including
the final newline, / 4). This is an estimate, not the host tokenizer or billing.
`feature prepare` and changed-answer `feature revise` deliver one bounded JSON
envelope on stdout. Use that output once; do not also dump `packet.json` or
`candidate-template.json` into a model. To reopen a current packet, use
`kgmaker feature payload --analysis ID` instead (read-only freshness/identity
checks); legacy packets remain inspectable but require explicit prepare for a
new bounded payload. Extra targeted evidence retrieval and the host's own
system prompt are outside the initial KGMAKER payload estimate.

The local packet retains the full source manifest, graph IDs, evidence
inventory, context selection, coverage, ranking diagnostic and detailed pending
work. The payload carries exact requirement/answers, snapshot/revision binding,
instructions, distinct actionable risks with source references, safeguarding
status (UNKNOWN if unsupported), role citations and omission counts. The local
budget records inventory UTF-8 size, exact rendered payload estimate, minimum,
selected/eligible/dropped role counts and reasons. `inventory_digest` hashes the
canonical audit projection (all packet fields except packet ID, context, budget
and split version/digests). `payload_digest` hashes the rendered canonical model
body excluding the transport packet ID, digest itself and CLI exit code.
Both digests include the final LF; the existing packet ID covers the entire
local packet excluding itself. They are integrity checks, not signatures.
Candidate schema and historical receipt identities are unchanged.

The body reserves the required request, instructions, unresolved risks,
safeguard IDs and available cited definition/caller/test roles first. It then fits
addressable safeguard details and typed paths ahead of optional file excerpts.
Distinct actionable limitations on exact/linked/selected paths are cited;
disconnected repetitive dataflow and artifact diagnostics use reason/code counts
with retrieval references to the full local entries. Repeated per-file omissions
remain in local coverage; selected partial source excerpts do not count as complete file coverage. Optional supporting content can
fill uncovered ranges only if it fits. Redacted configuration lines are named by
line number, not claimed as verbatim quotations. When required context does not
fit, the command returns BLOCKED (exit 2), a minimum estimate and missing
categories, without changing the prior packet, candidate, history or workspace
cache. A larger budget may prepare a new immutable revision; the candidate
remains stale until explicitly regenerated. No hidden build/test/network calls.

Single-root and explicit multi-repository workspace modes are supported. Hidden/
sensitive paths, symlinks, generated outputs and over-limit files are excluded by
the source inventory; unsupported artifacts remain visible in coverage. General
SQL/interprocedural completeness, non-literal template binding, formula evaluation, selective feature
invalidation and Confluence synchronization are not implemented. `scan`/`update`
remain full syntactic scans; workspace and Flyway caches do not change that fact.
Workspace graph schema v3 preserves compiler symbols, call sites, CFG, evidence and
annotations with repo-qualified identities.

## Host invocation and tests

Run `kgmaker init` to install `kgmaker-analyst` and
`.junie/commands/kgmaker-analyze-feature.md`. Existing files are preserved unless
`--force` is used. Select the custom agent using the host's actual supported UI or
command, or explicitly ask it to follow the installed file. `/kgmaker analyze-feature`
is an intent routing convention, not a guaranteed Copilot-native slash command.
Existing `/kgmaker`, semantic extract and semantic patch flows remain independent.

```bash
python -m pip install -e . pytest==8.3.4
python -m pytest -q
kgmaker scan
kgmaker check
```

Tests cover packet idempotence, source/requirement drift, zero mutation on rejected
apply, proposal isolation, malformed input, fake quotes/hashes/JSON fields/approval,
small-budget behavior, business readiness vs processing, revision history, agent
file preservation and the prepared fixture CLI lifecycle. T001-FA-14/15/24 selective
incremental equivalence, full T001-FA-16 selective conclusions, full cross-layer field proofs T001-FA-01/03/08/09,
approved-methodology T001-FA-20/21 remains outstanding. T001-FA-28–30 are covered
by the explicitly offline fake adapter; no live Confluence host/version or API
credentials were provided, so a real adapter cannot be claimed.

## Implemented field and impact patterns (T001-S02 subset)

`dataflow.py` adds stable path/qualified-owner IDs for Kotlin primary-constructor
fields, simple Java fields/records, TypeScript interfaces/object types and JSON
Schema/OpenAPI JSON properties (with exact JSON pointers). Kotlin functions with
explicit parameter/return types support local numeric/property expressions and
unambiguous direct constructor mappings. Overloaded cross-file calls, control flow,
parameter reassignment, complex expressions and ambiguous type names do not become
proven value edges. Coverage includes parser capabilities and concrete diagnostics.

```bash
kgmaker impact --root . --entity 'data_field:backend/ScenarioCalculator.kt:ScenarioInput.pessimisticDecline' --include-data-flow --format json
```

Changes propagate backwards over derived_from/reads_value and forwards over
maps_to/serialized_as/displayed_in/rendered_in/sent_to/tested_by/documented_by/
writes_value. Only some of these edges are currently extracted automatically;
others may be supplied by a correctly evidenced semantic layer. Traversal returns
shortest paths, the weakest confidence, terminal/external boundaries and depth
truncation. External-system internals are not traversed. Unmapped values are not
proof of no impact. No universal undirected traversal is used.

The fixture explicitly contains `midDecline = input.pessimisticDecline / 2` and a
constructor mapping to ScenarioReport. Prepared expected edges are hand-written,
not generated from the tested extractor. FA-35 directionality is covered; the
complete UI/PDF/SQL/Kafka propagation scenario is still outstanding.

Successful apply writes a per-revision validation receipt containing the candidate
hash before atomically replacing analysis.json. Historical reports verify that
receipt before rendering stale source paths. This detects modified stored output;
it is a local integrity check, not a digital signature or authenticated approval.

## Deterministic data-check

`feature data-check` accepts structured semantic input without a model call. It
uses the same in-memory AS_IS graph, query ranking, directed impact traversal,
packet freshness, feature validator and report renderer as other commands. It
returns a complete **validated but unapplied** candidate and report on stdout;
it does not save files, mutate source/AS_IS, run a shell or execute tests/migrations.

```bash
kgmaker feature data-check --root . --analysis additional-hedge --inputs requirements/additional-hedge-inputs.json --format json
kgmaker feature data-check --root . --analysis additional-hedge --inputs requirements/additional-hedge-inputs.json --format markdown
```

DataRequirementSet version 1 requires `schema_version`, `analysis_id`,
`requirement_hash` (copy from current packet), `requirements`, and `inputs`.
Optional `evidence_references` supplies cited proof sources; in a workspace,
references include `repo_id`. Unsupported fields are rejected.
Requirements contain `id`, `text`, `kind`, `source_quote` present in the exact
requirement; status is assigned by the checker. Optional `source_reference`
contains `path`, `location` and `quote` or `value`, with the existing line/JSON
pointer contract. The checker supplies source hashes and delegates reference
validation to the normal feature validator.

### Runtime presence in data-check

For a local transfer between static Java `String` fields, import the v4 runtime
observation, then prepare a packet with the exact compiler `--context` and its `--scope`.
Use an explicit target field ID in `candidate_entity_ids` and an effective
approved mapping for that input, field and exact metadata. The `freshness`
field needs a positive duration using hours, minutes or seconds, for example
`PT15M`. The observed run start sets the time window.

```json
{
  "kind": "RUNTIME_PRESENT_VALUE_PATH",
  "runtime_evidence_id": "evidence:ID_FROM_RUNTIME_IMPORT",
  "mapping_decision_id": "approved-status"
}
```

Put this object in the input's `availability_proof`. The checker resolves
the record from the current selected graph and packet and revalidates the
compiler assignment, both static field declarations, hook and order of both
argument bindings. The assignment may be on the hook line or the immediately
preceding line. The checker uses the stored compiler hook reference to recover
the exact hook line. It also checks the ordered physical field transfer and
hook operands against the selected build artifacts. A fresh `PRESENT` can yield
`PARTIAL` availability and `UNASSESSED` usability. A call-only record, `ABSENT`,
a proof already expired at input, missing bytecode proof or a mismatched mapping
leaves availability `UNKNOWN`.

Immediately before returning a live result, `feature data-check` rechecks the
stored run start and the approved freshness duration for runtime presence proofs
that passed validation. A proof that has expired by then yields stale exit 3
without a candidate or report. `feature apply` rejects candidates carrying a
runtime-presence proof before writing any analysis files.
[Runtime capture and import](runtime-trace.md#value-presence).

For a v4 capture that also contains ordinary `call` facts, use the one
value evidence ID that `runtime import` returns in `value_evidence_ids`.
The calls stay in the capture. The live check applies the same mapping,
freshness and physical proof requirements to the value ID.
[Verification](changes/207_allowRuntimeValueCallCompanions.md).

The live check revalidates the prepared packet before emitting its result.
A source change still present at that point returns stale exit 3 and
omits both the candidate and the report. [Late source check](changes/351_verifyLateRuntimeValueRead.md).

Each input contains `id`, `name`, non-empty `requirement_ids`, and every metadata
field from InputRequirement: `definition`, `data_type`, `unit`, `currency`,
`granularity`, `keys`, `as_of`, `validity_interval`, `horizon`, `freshness`,
`nullable`, `quality`, `fallbacks`. Unknown values are null. Optional fields are
`candidate_entity_ids` (real baseline graph IDs), `owner_role`, `dependency_ids`,
`transformation` and `availability_proof`. Supported proof payloads are documented
in [flyway-workspace-proofs](flyway-workspace-proofs.md). Derivations require dependencies and a transformation;
cycles are rejected by the existing validator. All IDs remain analysis-scoped.

Write the specification before the final prepare, or refresh prepare after writing
it into the source tree. Its requirement_hash is stable under specification-only
changes; answer revisions change it and require semantic rechecking. Refreshing
an unchanged specification does not require repeating LLM decomposition.

The output includes `candidate_sources` with evidence and static impacts,
`ambiguity_queue` for unknown business metadata/equivalence, `business_decisions`,
`data_delivery_gaps`, `coverage_gaps`, `candidate`, `report` and normal validation
status/exit codes. Candidate limits, context omissions, unsupported parsers and
missing availability proofs are coverage gaps, **not confirmed missing data**.
The two report tables distinguish required definitions/decisions from what the
tool cannot verify. Candidate output can be saved under the isolated analysis
folder using JSON processing, then passed to normal validate/apply/report.

Without valid supplied proof, inputs start UNKNOWN/UNASSESSED. Supported proofs
are evaluated by `availability.py` and the shared validator; they can justify
AVAILABLE/PARTIAL or scoped CONFIRMED_MISSING within their exact contract. Name
matches never prove populated or equivalent values. `--require-complete` exits 4
for valid incomplete output. Workspace mode uses the same explicit manifest as
prepare/validate/report; no undeclared checkout is substituted. Flyway/workspace/
scoped proofs are implemented; selective reuse and targeted feature invalidation
remain unfinished. See T003-S02/S07/S10 for the remaining integration.

## Deferred Confluence connection configuration

Live execution is deferred by the user. Configure the connection separately from
an existing offline export in `kgmaker.json` or `.kgmaker/config.json`:

```json
{
  "documentation": {
    "confluence": {
      "directory": "offline-export",
      "connection": {
        "enabled": false,
        "host": "https://confluence.invalid/wiki",
        "api": "cloud-v1",
        "sandbox_space": "KGTEST",
        "auth": {"kind": "bearer", "token_env": "CONFLUENCE_TOKEN"}
      }
    }
  }
}
```

`api` explicitly selects `cloud-v1`, `cloud-v2` or `server-v1`; this is a setting,
not an assertion that the server supports it. Basic auth uses `kind: "basic"`
and adds `username_env`. Configuration stores environment variable names only.
The default is disabled. Even `enabled: true` does not connect: the current
configuration command never executes an adapter.

```bash
kgmaker confluence config --root .
kgmaker confluence config --root . --config-file settings.json
```

The command validates bounded JSON and reports `configured`, `enabled`,
`auth_ready` and `live_status: "NOT_RUN"` without network, child processes or
store writes. `auth_ready` means only that the named environment entries are
non-empty; it does not establish valid credentials or remote authorization.
An explicit missing/invalid file fails without fallback. The first connection
subsection wins (`.kgmaker/config.json`, then `kgmaker.json`); unrelated settings
are skipped and an explicit disabled connection remains authoritative. YAML
export configuration continues to work for the existing offline export path;
this new connection configuration supports JSON only. A live adapter and sandbox
contract run remain deferred work, separate from existing fake boundary tests.

## Regression tests and traceability

`kgmaker testgen prepare --id regression --target FILE_OR_ID` prepares a packet
without an implementation diff. Add `--analysis ID` for a current applied
analysis with a valid receipt. The host proposes cases, synthetic data and code.
Validation, application and export work offline. `kgmaker trace sync-analysis --id ID`
records the revision and hash. Add explicit links with `kgmaker trace link`.
These links provide lineage and do not establish runtime availability.
See [delivery workflow](delivery-workflow.md).


### Source relevance before excerpt selection

Feature preparation uses the scope-selected graph and the shared
[navigation policy](evidence-ranking.md#source-navigation). The additive
`ranking` diagnostic describes top symbol candidates before the excerpt
budget is applied. Optional excerpts follow this symbol ranking grouped by
source path, with unmatched eligible paths in deterministic order. Explicit
test/documentation intent and scope govern selection; test suggestions do not
count as production hits. The complete manifest/evidence inventory stays local. A selected definition
and graph-backed caller lead have priority over optional sources. If no graph
caller exists, a narrowly supported Java direct-super construction in a ranked
candidate (unique exact owner and pinned source) is a source-only navigation
lead, not a resolved call edge. Test suggestions remain separate; an actual
linked test caller or supported annotated JVM test-body syntax can yield a
cited test lead. Neither indicates execution or coverage. No candidate-local
substring, documentation mention or bare file name is proof. Unsupported
syntax/ambiguous owners report an explicit absence of a cited lead, not absence
of real callers/tests. Production scope intentionally omits separate test
suggestions; select all scope for production and test evidence together.
