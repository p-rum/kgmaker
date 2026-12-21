# Evidence ranking — execution-2 / impact-2

T003-S07-W08 supplies read-only priorities over an existing graph. A score is
neither probability nor business importance, runtime execution, data availability,
or proof that a static path is feasible. Delivery/test evidence and limitations:
[change126](changes/126_evidenceRanking.md).

```sh
kgmaker graph rank --root . --profile execution --explain --format json
kgmaker graph rank --root . --profile impact --format markdown
# Use actual IDs from the selected index, not source names:
kgmaker graph rank --root . --context "$CONTEXT_ID" --entry "$SYMBOL_ID" --format markdown
```

JSON remains the default. `--explain` remains accepted; both formats always expose
the explanation. `--scope production` is the default; test/unknown inventory
requires an explicit scope. Compiler variants require the existing explicit
`--context` selection when ambiguous. A stale compiler index is rejected by the
existing public index validation; no inspection, build, installation or application
is launched by ranking. The existing source-only fallback remains in memory.

## Terms and witnesses

| Breakdown term | Weight / rule | Contribution records |
|---|---|---|
| `entry_relevance` | 10 for the selected executable entry only when a call/side-effect witness exists | entry ID and incident evidence |
| `execution_path` | 5 for an entity on a directed witness from the entry | deterministic shortest path, node IDs and every graph edge |
| `execution_centrality` | one per admissible incident call relation, capped at 10 | incoming and outgoing edges |
| `side_effects` | one per existing source-owned persistence/write/delete/publish/consume/HTTP side-effect relation, capped at 10 | exact graph edges; no inferred operation completion |
| `type_reference_impact` | unique type/constant reference witnesses, only in `impact` | reference edges, independently from execution |
| `incompleteness_penalty` | negative `min(raw score, 10, sum(gap penalties))` | every localized gap and its penalty |

The score is the sum of the breakdown, with zero as its floor. A witness is
identified by source, target, relation, evidence kind, context IDs and evidence
IDs. Repeated ingestion, changed confidence scores or presentation text do not
add weight. `shared_references` retains the raw stored reference count for
compatibility; it is not an execution term. Results sort by descending score,
then entity ID; paths and witness/gap lists have stable ordering.

Only resolved/candidate/framework/runtime call families with executable endpoints
contribute. An unresolved `declares_call`, method reference, invokedynamic
boundary, legacy name-match `calls`, `contains`, configuration or type reference
adds no execution weight. Calls crossing test/production scope do not add
production execution weight even in the all-scope inventory. Enum methods can
have execution evidence while the enum type itself has zero execution score.
The graph validator checks references before scope filtering; invalid input
cannot hide in an omitted scope. Legacy confidence is never a replacement for
evidence IDs.

## Incompleteness and compatibility

Rows include `coverage.status`, `coverage.gaps`, `penalty_points`,
`penalty_applied`, `path` and `contributions`. Existing top-level/row keys remain.
The algorithm version deliberately changes from `execution-1`/`impact-1` to
`execution-2`/`impact-2`; consumers must not compare old/new numeric scores as the
same metric. No persisted graph schema or compiler worker protocol changes.

Gap penalties are: missing context 3, unknown freshness 2, SOURCE_ONLY 3,
partial/unknown context coverage 2, legacy missing call-site inventory 2,
no execution witness 3, unresolved relation 3, unresolved call 5,
incomplete dispatch 2, ambiguous dispatch 3, stale context/relation/proof 5,
explicit unknown proof freshness 2,
runtime-only sample 2, and relevant provider diagnostics 1. Repeated identical
gaps count once; distinct causes remain distinct. A path inherits its call-site
gaps, not unrelated calls in another method. Provider diagnostics use their
context/path/line bounds when available. Unknown source locations remain explicit
in their original diagnostic. Stale contexts **or referenced evidence records** add no execution or impact
weight, including side effects, runtime observations and selected paths. A stale
call-site proof also prevents its attached call relations from contributing.
Explicit unknown proof freshness retains a gap and cannot establish completeness.
Legacy v2/v3 proof records without a freshness field retain their context-bound
interpretation; an explicit proof freshness always takes precedence.

A row without admissible evidence is `UNKNOWN`; an evidenced row with gaps is
`PARTIAL`. `COMPLETE_WITHIN_INDEXED_SCOPE` is limited to that row's supplied
witness/coverage inventory. The overall result remains `PARTIAL` when evidence
exists and `UNKNOWN` when none exists. `--strict` returns 4 for either status;
invalid input returns 2. A runtime edge always reports
`dispatch_complete=false` in callgraph navigation: an observation is a sample.
An independently complete current static call site retains its completeness;
it is not overwritten by the runtime record. Completeness requires the admitted
static caller → call-site → target edges and current proof/context evidence;
call-site metadata alone is insufficient. Navigation, rank traversal and this
completeness check share invocation eligibility: CALL, STATIC, VIRTUAL, INTERFACE,
SPECIAL, CONSTRUCTOR, EXTENSION, OPERATOR and ACCESSOR, plus the legacy omitted kind. Explicit
unsupported kinds, METHOD_REFERENCE and INVOKEDYNAMIC do not close a dispatch gap.
Proof-freshness and runtime-only gaps follow the selected path to descendants.
See review fixes 6–7 in [change126](changes/126_evidenceRanking.md).

Graph/store v1, v2 and v3 remain readable through the existing reader. V1 retains
unknown scope/role and does not acquire compiler proof. V2 edges can contribute
only with captured compiler authority as described below; valid IDs or a
SYMBOL_RESOLVED label alone are insufficient. They lack per-site completeness.
V3 retains unresolved/candidate boundaries. Selecting a compiler variant now also
preserves SOURCE_ONLY contexts actually referenced by retained structural edges
or evidence records, so the projected snapshot can round-trip. `graph_selection`
still selects exactly one compiler variant. A mixed compiler-context edge is
omitted whole, including incompatible proof records; its context IDs are never
rewritten to make it look isolated. Cross-variant symbols, sites, CFGs and
annotations are excluded. A site losing its proof keeps an explicit omitted target
and incomplete dispatch. `COMPILER_CONTEXT_BOUNDARY_UNKNOWN` identifies omitted
edge/site/CFG boundaries, rather than silently importing another variant.

## Captured authority admission

Execution terms (including side effects and paths) require the existing inspection
producer tuple, independently from the edge's evidence label:

| Captured field | Accepted authority |
|---|---|
| `mode` | `BUILD_IMPORT` or `BUILD_EXECUTE` |
| `analyzer_version` | nonempty compiler inspection version |
| `worker` | protocol version1, nonempty worker and compiler version |
| `origin_trust` | `LOCAL_COMPILER_INPUTS`; or `LOCAL_TRUSTED` / `SUPPLIED_EXPORT_UNVERIFIED` only with the full compiler tuple |
| `freshness` | `CURRENT`, `CONTENT_VERIFIED`, or `EXECUTION_BOUND` with the full compiler tuple |
| Input binding | nonempty `source_files` SHA-256 values matching graph.files; or explicitly captured content-addressed bytecode artifacts with an empty source inventory |

`inspection.context` normally produces BUILD_IMPORT/LOCAL_COMPILER_INPUTS.
`build_model.inspection_inputs` can supply EXECUTION_BOUND and a build-export
origin; these fields become usable only after explicit inspection adds worker,
analyzer and source/artifact binding. A bare build/export/test result, SOURCE_ONLY,
unknown/missing mode, or legacy COMPILER label does not establish compiler
execution. `EXECUTION_AUTHORITY_UNKNOWN` gives exact incompatible context/proof
IDs with zero execution contributions. Supplementary source evidence is retained
for inspection and type impact; it is not silently promoted to compiler authority.

Explicit proof mode/origin must be compatible with its authority, and declared
proof contexts must agree with the contributing context tuple. Runtime import
references the same compiler context; its evidence remains RUNTIME_OBSERVED.
Framework-derived evidence remains FRAMEWORK_DERIVED. Neither becomes compiler
or runtime completeness just because admission succeeds. Missing authority in an
old graph stays UNKNOWN without requiring a schema migration.

The pure library checks the supplied captured tuple, not a signed attestation of
worker execution. The public CLI additionally uses the existing index validation
to verify on-disk compiler inputs. Model tests are producer-shaped schema fixtures,
explicitly not native compiler results; the separate Javac test verifies real
inspection output and public CLI. Review fixes9–10 and exact results:
[change126](changes/126_evidenceRanking.md).

## Verified scope

`tests/test_evidence_ranking.py` covers schema fixtures, invalid refs, ambiguous
and stale evidence, runtime/static separation, duplicate/confidence invariance,
non-execution references, score accounting, deterministic ordering, scope and
variant isolation, read-only failures and both CLI formats.
`fixtures/evidence-ranking` exercises an actual Javac/JDK21 inspection, including
an enum method, production/test/config/type references, interface dispatch and an
intentionally missing target. The test executes inspection explicitly once and
then forbids subprocesses during both rank CLI calls. It does not run the Java
application. Framework side-effect scoring is tested with a valid graph model
fixture; it does not expand any framework extractor's supported matrix.

General callgraph completeness, Kotlin/TypeScript ranking-specific native
acceptance, cross-service business importance, unified flow views (W09), complete
analytical reporting (S09-W05), and the whole T003-S07 milestone are not claimed.
The existing feature-analysis report is unchanged; the new Markdown report is
exposed directly by `graph rank --format markdown`.


## Source navigation

T047-S16 shares `navigation-1` between `query`, the role context packet and
feature preparation. This is distinct from the execution/impact profiles above:
a source syntax candidate may be a good navigation lead even when it contributes
zero execution weight. Scope and selected compiler context are applied before
ranking. The policy uses exact production type and constructor definitions,
qualified declarations, then supported and name-match caller leads, followed
by lexical name/path/signature/summary candidates. References, duplicated prose,
configuration and enum references do not turn into caller witnesses. Qualified
compiler owners require current authority; a short source-only owner/member
pair can identify a candidate in a file with a unique type declaration, not
an exact package or compiler-resolved overload. Equal definitions retain
ambiguity across modules; ties sort by stable node ID.

The existing library return shape is unchanged:
```python
from kgmaker.store import query_nodes
diagnostic = {}
hits = query_nodes(graph, "OwnerRepository.findByLastName", 5,
                   scope="production", diagnostics=diagnostic)
# hits: list of (Node, numeric score); diagnostic: additive explanation
```
`diagnostic` contains `policy`, `scope`, `intent`, `matches` (IDs, locations,
scope, role, scores, reasons and provenance), `ambiguities` with tied IDs and
counts, `test_suggestions`, `test_suggestion_status`, and the navigation-only
limitation. Numeric scores have changed and are not probabilities, execution
scores or availability proofs. The structured data-check consumer retains
literal field inventory intent inside its selected scope; its one-hop
relationship leads do not establish availability.

Code lookup does not mix test-source suggestions with production hits. An
explicit test scope or a leading/trailing test modifier (e.g. `test SYMBOL`)
selects test intent; docs/documentation/readme modifiers select documentation
intent. A single literal identifier, including `test` or `docs`, is not an
intent modifier. Test suggestions only come from in-scope classified sources,
are grouped by path, and retain a linked caller witness or an explicit
name/path-only absence reason. Graph-only queries do not inspect source bytes
for a framework; local CLI, task and feature preparation use the revision-7
test classifier/framework evidence against content-bound source when
available, reporting missing or changed inputs instead of claiming coverage.
No project tests execute.

Task packets keep accepted implementation paths in a separate labeled anchor
section; the test-expert role may offer explicit unlinked classified
test-file inventory. A stale stored graph is historical: it cannot strengthen
the result with compiler owner or caller authority. Feature packet ranking
explains the symbol candidates before optional excerpts are grouped by path;
mandatory inventory may still consume the budget (T047-S17 is separate).
The full manifest is retained. [Measured scope and limitations](changes/299_unifyContextRanking.md).
