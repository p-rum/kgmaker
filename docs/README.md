# KGMAKER documentation

[Install KGMAKER](../README.md#install) · [CLI reference](cli-reference.md) ·
[Architecture](architecture.md) · [Task registry](tasks/README.md)

## Start with a target project

Install the Python package from the KGMAKER checkout. Run the following in a
separate target project. Review integration files before using `init` in a
project with existing agent settings.

```sh
kgmaker init
kgmaker scan
kgmaker status
kgmaker query --scope production "OrderService"
```

Replace OrderService with a name in your code. Check file locations in source.
If the result is missing, try `--scope all` and inspect classification. A source
match alone cannot establish runtime execution.

## Choose a guide

| Goal | Start here | Related contracts |
|---|---|---|
| Install, update or remove | [Project integrations](project-installation.md) | [Windows](windows-install.md) |
| Understand the index | [Production scope](production-scope.md) | [Project boundaries](project-scope.md), [ranking](evidence-ranking.md) |
| Resolve calls | [Compiler inspection](compiler-inspection.md) | [Cache and invalidation](stage-content-cache.md), [runtime traces](runtime-trace.md) |
| Inspect frontend behavior | [TypeScript freshness](typescript-freshness.md) | [Callbacks](typescript-callbacks.md), [backend to frontend](backend-frontend-value-flow.md) |
| Follow data | [Field mapping](field-mapping.md) | [Queries](programmatic-queries.md), [Flyway and workspaces](flyway-workspace-proofs.md), [schema compatibility](schema-compatibility.md) |
| Evaluate a requirement | [Feature analysis](feature-analysis.md) | [Complete report](complete-analysis-report.md), [Excel migration](excel-migration.md) |
| Coordinate work | [Agent skills](agent-skills.md) | [Workflow profiles](project-workflows.md), [tests and approvals](delivery-workflow.md) |
| Explore integrations | [Architecture CLI](architecture-json-cli.md) | [Interface contracts](interface-contracts.md), [Markdown](interface-markdown.md), [HTTP consumers](http-consumers.md) |
| Match remote calls | [Remote interfaces](remote-interfaces.md) | [Contract mapping](remote-contract-mapping.md), [Kafka](kafka-interfaces.md), [retry and DLT](kafka-retry-dlt.md) |
| Explore services | [Topology](service-topology.md) | [Filters](topology-filter.md), [explanations](view-explanation.md), [view cache](view-cache.md) |
| Follow processes | [Process paths](process-paths.md) | [Model](process-model.md), [triggers](process-triggers.md), [catalog](process-catalog.md), [flow views](unified-flow-views.md) |
| Review process labels | [Label packets](process-label-packets.md) | [Annotations](process-annotations.md), [review store](process-review-store.md) |

## Interpret results

A fresh source snapshot can coexist with stale compiler evidence. Check the
selected repository, context, build and scope before reusing a result. A callback
candidate describes a possible target. An observation covers a particular run.
Neither establishes that input data is available in every deployment.

## Development and history

Follow [development rules](../AGENTS.md). Use [completion planning](completion-orchestrator.md)
only with an isolated inventory fixture. Read [delivery records](production-analysis-progress.md)
and [acceptance evidence](acceptance-inventory.md) at the cited revisions.
[Change records](changes/README.md) document individual changes. Historical
records, original specifications and generated examples include Czech source text.
