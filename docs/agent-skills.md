# Target project skills

Run `kgmaker init` in a new target or `kgmaker upgrade --dry-run` followed by
`kgmaker upgrade` after updating the package. Review [ownership and conflict rules](project-installation.md).
The [skill templates](../src/kgmaker/skills.py) install the following 19 entries
under `.agents/skills/`. Host discovery varies. Ask the host to use
`$kgmaker-context` or open the corresponding `SKILL.md` and its references directly.

| Installed skill | Purpose |
|---|---|
| `kgmaker-context` | Navigate a project's existing kgmaker graph and verify architecture or change impact in source. Use for code questions and reconnaissance before implementation in a project using kgmaker. |
| `kgmaker-semantic` | Create or update source-backed semantic relationships in a project's kgmaker graph. Use for semantic extraction or graph maintenance after code changes; feature-analysis candidates use the separate feature workflow. |
| `kgmaker-feature-analysis` | Analyze feasibility and change impact using bounded feature stdout and a separate local audit inventory. Use when assessing a proposed feature without implementing it; data prerequisite audits have their own skill. |
| `kgmaker-data-audit` | Audit data prerequisites and business ambiguities with kgmaker feature data-check. Use to assess whether required inputs are evidenced in supplied local sources, without changing application code or accessing a live database. |
| `kgmaker-excel-migration` | Turn supplied XLSM, legacy XLS or XLSX workbooks into a validated Kotlin/JVM migration plan and Jira Cloud import CSV using the offline kgmaker Excel analyzer. |
| `kgmaker-testgen` | Prepare source-cited test cases, synthetic datasets and optional test code for existing functionality with kgmaker testgen. Use for test proposals and controlled export; execution uses the project's own test runner. |
| `kgmaker-kotlin-concurrency` | Design, implement and review thread-safe synchronous, asynchronous and concurrent Kotlin/JVM and Spring Boot operations, including coroutines, Reactor, executors, transactions, Kafka and multi-pod coordination. Use for race conditions, shared state, cancellation, ordering, backpressure and concurrency testing. |
| `kgmaker-fx-architecture` | Analyze, design and plan implementation of bank FX rate sheets, real-time LSEG RTDS integrations, daily fixings, configurable pricing and multi-pod distribution. Use for requirements discovery, architecture, integration design and implementation planning. |
| `kgmaker-task-analysis` | Turn an informal task, feature, bug or greenfield request into a source-grounded analysis, explicit solution trade-offs, recorded discovery answers, blocking investigation tasks and optional independently deliverable implementation packages. Use before implementation or for analysis-only requests. |
| `kgmaker-preimplementation-analysis` | Coordinate adaptive evidence-based analysis before costly, ambiguous or cross-system implementation. |
| `kgmaker-requirements-discovery` | Extract requirements and stakeholder claims with provenance, ownership and confirmation. |
| `kgmaker-requirements-challenge` | Challenge expensive requirements and identify simpler alternatives without silently reducing scope. |
| `kgmaker-enterprise-knowledge-discovery` | Find existing or planned organizational capabilities, overlap, interfaces and owners. |
| `kgmaker-evidence-validation` | Validate source provenance, freshness, contradictions and authority of analytical statements. |
| `kgmaker-licensing-compliance` | Identify licensing, security, regulatory and operational prerequisites for proposed solutions. |
| `kgmaker-decision-management` | Record decisions, explicit human approvals and revision history. |
| `kgmaker-implementation-readiness` | Identify package-specific blockers and determine readiness without granting execution authority. |
| `kgmaker-analysis-review` | Critically review analysis for unsupported conclusions, needless scope and overlooked alternatives. |
| `kgmaker-rovo-handoff` | Export or consume a portable structured analysis snapshot for Rovo and KGMAKER. |

<a id="id-entity-pro-impact"></a>

## Entity IDs for impact

For a local graph, match the query result against `nodes` in `.kgmaker/graph.json`
by path, source location, signature and compiler context. Set ENTITY_ID to the
exact ID. Report ambiguity rather than guessing.

```bash
kgmaker query --scope production "calculator"
kgmaker impact --scope production --entity "$ENTITY_ID" --include-data-flow --format json
```

For a workspace use the AS_IS match ID from `query --workspace` and keep the same
manifest, scope and context for impact. [Entity selection](changes/281_guideContextSkillEntityLookup.md)

## Task analysis

Record the original request, sources, questions, answers, alternatives, tradeoffs,
conditional recommendation and blocking discovery tasks. Split independent work
when useful. Analysis alone gives no authority to implement, commit or publish.
The Kotlin concurrency and FX skills guide design and review. They do not provide
a runtime scheduler or RTDS client. See [workflows](project-workflows.md),
[test proposals](delivery-workflow.md) and [Excel migration](excel-migration.md).

<a id="adaptivní-analýza-a-rovo-t060"></a>

## Adaptive analysis and Rovo

Use the [standalone files](../examples/rovo/skills/) where supported. Export one
[version 1 snapshot](../examples/rovo/skills/kgmaker-rovo-handoff/SKILL.md) as UTF-8.
Validate the full snapshot or project an existing item and its dependencies.

```sh
python -m kgmaker.rovo_handoff analysis.json
python -m kgmaker.rovo_handoff analysis.json --item P1
```

Even a focused request validates the full input. Limits are 8 MiB input, 50,000
explicit references, 100,000 blocker ID transfers and 16 MiB output. Excessive
projections fail with exit 2 without partial JSON. Select a smaller item when
appropriate. The result retains evidence references, reports blockers and a digest,
and leaves external evidence unverified. It does not update the graph or task store.
Keep source snapshots and revisions. See [local checks](changes/256_addAdaptiveAnalysisSkills.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/agent-skills.md)
