# CLI reference

The following command paths and usage lines come from the installed parser in [cli.py](../src/kgmaker/cli.py) and its command modules. Use `kgmaker COMMAND --help` for descriptions and defaults. Square brackets mark optional arguments. Substitute actual paths and IDs for metavariables. The internal hook entry point is omitted.

[Guides](README.md) · [Installation](../README.md#install)

## excel

```text
kgmaker excel analyze [-h] --manifest MANIFEST --out OUT
```

```text
kgmaker excel packet [-h] --inventory INVENTORY [--book BOOK] [--entity ENTITY] [--include-source] [--budget BUDGET]
```

```text
kgmaker excel behavior [-h] --inventory INVENTORY [--book BOOK] [--sheet SHEET] [--include-source]
```

```text
kgmaker excel migrate prepare [-h] (--workbook WORKBOOK | --manifest MANIFEST) [--dependency DEPENDENCY] --out-dir OUT_DIR [--include-source] [--budget BUDGET]
```

```text
kgmaker excel migrate export [-h] (--workbook WORKBOOK | --manifest MANIFEST) [--dependency DEPENDENCY] --out-dir OUT_DIR [--candidate CANDIDATE] [--jira-template JIRA_TEMPLATE]
```

```text
kgmaker excel jira-template [-h]
```

```text
kgmaker excel plan validate [-h] --manifest MANIFEST --inventory INVENTORY --candidate CANDIDATE
```

```text
kgmaker excel plan export [-h] --manifest MANIFEST --inventory INVENTORY --candidate CANDIDATE [--format {json,markdown,jira-csv}] --out OUT [--jira-template JIRA_TEMPLATE]
```

## architecture

```text
kgmaker architecture interfaces [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown}] [--context-selection CONTEXT_SELECTION] [--strict] [--format {json,markdown}] [--expected-fingerprint EXPECTED_FINGERPRINT] [--cancel-file CANCEL_FILE] --catalog {http-providers,http-consumers,kafka} (--interface-capture INTERFACE_CAPTURE | --capture-local)
```

```text
kgmaker architecture topology [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown}] [--context-selection CONTEXT_SELECTION] [--strict] [--format {json,mermaid,markdown}] [--expected-fingerprint EXPECTED_FINGERPRINT] [--cancel-file CANCEL_FILE] (--capture-snapshot CAPTURE_SNAPSHOT | --capture-local) [--view-cache VIEW_CACHE] [--focus FOCUS] [--direction {incoming,outgoing,both}] [--max-hops MAX_HOPS] [--max-nodes MAX_NODES] [--relations [RELATIONS ...]] [--filter-contexts [FILTER_CONTEXTS ...]]
```

```text
kgmaker architecture explain [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown}] [--context-selection CONTEXT_SELECTION] [--strict] [--format {json}] [--expected-fingerprint EXPECTED_FINGERPRINT] [--cancel-file CANCEL_FILE] (--snapshot SNAPSHOT | --process-view PROCESS_VIEW) [--capture-snapshot CAPTURE_SNAPSHOT] --element ELEMENT [--graph-snapshot GRAPH_SNAPSHOT] [--source-status SOURCE_STATUS | --check-source]
```

```text
kgmaker architecture export [-h] [--root ROOT] --capture-snapshot CAPTURE_SNAPSHOT --output OUTPUT [--scope {production,test,test_fixture,development,unknown}] [--expected-fingerprint EXPECTED_FINGERPRINT] [--timeout TIMEOUT] [--cancel-file CANCEL_FILE] [--focus FOCUS] [--direction {incoming,outgoing,both}] [--max-hops MAX_HOPS] [--max-nodes MAX_NODES] [--relations [RELATIONS ...]] [--filter-contexts [FILTER_CONTEXTS ...]]
```

```text
kgmaker architecture diff [-h] [--root ROOT] --before BEFORE --after AFTER [--format {json}]
```

## process

```text
kgmaker process list [-h] [--root ROOT] --workspace WORKSPACE [--scope {development,production,test,test_fixture,unknown}] [--context-selection CONTEXT_SELECTION] [--format {json}]
```

```text
kgmaker process render [-h] [--root ROOT] --workspace WORKSPACE [--scope {development,production,test,test_fixture,unknown}] [--context-selection CONTEXT_SELECTION] (--entry ENTRY | --process PROCESS) [--process-view PROCESS_VIEW] [--format {json,mermaid}] [--expected-fingerprint EXPECTED_FINGERPRINT] [--strict]
```

```text
kgmaker process prepare [-h] [--root ROOT] --process-view PROCESS_VIEW --process PROCESS [--token-budget TOKEN_BUDGET]
```

```text
kgmaker process validate [-h] [--root ROOT] --process-view PROCESS_VIEW --packet PACKET --candidate CANDIDATE
```

```text
kgmaker process apply [-h] [--root ROOT] --process-view PROCESS_VIEW --packet PACKET --candidate CANDIDATE --operation-id OPERATION_ID --payload-hash PAYLOAD_HASH --expected-baseline-hash EXPECTED_BASELINE_HASH --expected-revision EXPECTED_REVISION
```

```text
kgmaker process review [-h] [--root ROOT] --process-view PROCESS_VIEW --packet PACKET --candidate CANDIDATE --operation-id OPERATION_ID --payload-hash PAYLOAD_HASH --expected-baseline-hash EXPECTED_BASELINE_HASH --decision {approve,reject} --reviewer REVIEWER (--expect-empty | --expected-head EXPECTED_HEAD)
```

```text
kgmaker process export [-h] [--root ROOT] --snapshot SNAPSHOT --output OUTPUT [--expected-fingerprint EXPECTED_FINGERPRINT] [--timeout TIMEOUT] [--cancel-file CANCEL_FILE]
```

## feature

```text
kgmaker feature prepare [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --requirement REQUIREMENT --id ID [--token-budget TOKEN_BUDGET] [--target TARGET] [--max-depth MAX_DEPTH] [--max-nodes MAX_NODES] [--max-edges MAX_EDGES]
```

```text
kgmaker feature payload [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --analysis ANALYSIS
```

Prepare/revise stdout is the authoritative bounded initial model payload.
Payload reopens that same current digest-bound envelope without writing;
it rejects stale and pre-split packets. The exact estimate includes the final
canonical UTF-8 serialization and newline; a blocked required budget reports
the minimum and missing categories. See [payload contract](feature-analysis.md#context-budget-and-known-limits).


```text
kgmaker feature validate [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --analysis ANALYSIS --candidate CANDIDATE
```

```text
kgmaker feature apply [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --analysis ANALYSIS --candidate CANDIDATE
```

```text
kgmaker feature report [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --analysis ANALYSIS [--output OUTPUT] [--format {markdown,json}]
```

```text
kgmaker feature status [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --analysis ANALYSIS
```

```text
kgmaker feature revise [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --analysis ANALYSIS --answers ANSWERS
```

`ANSWERS` accepts the legacy nonempty `{"answers":[...]}` or a packet-bound
`{"packet_id":"CURRENT_PACKET_ID","answers":[...]}` object. A bound empty
array re-evaluates changed snapshots. Old-bound patches fail stale (exit 3).
A revised payload reports retained/recomputed counts; inspect `feature status`
or the audit packet's `revision_plan` for exact IDs/reasons and decision origins.
The new candidate is pending, not automatically applied or approved.
See [selective revision](feature-analysis.md#selective-revision-from-an-applied-packet).

```text
kgmaker feature compare [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --analysis ANALYSIS --variant VARIANT
```

```text
kgmaker feature data-check [-h] [--root ROOT] [--workspace WORKSPACE] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--require-complete] --analysis ANALYSIS --inputs INPUTS [--format {markdown,json}]
```

## template

```text
kgmaker template init [-h] [--root ROOT]
```

```text
kgmaker template list [-h] [--root ROOT]
```

```text
kgmaker template render [-h] [--root ROOT] --kind {analysis,filename,implementation_task,requirement,test_case,test_code,test_data} [--template TEMPLATE] --variables VARIABLES [--output-dir OUTPUT_DIR] [--filename FILENAME] [--filename-template FILENAME_TEMPLATE] [--filename-variables FILENAME_VARIABLES]
```

## testgen

Older proposal packets can be read but require explicit re-preparation if the
graph fingerprint version changed. See [graph fingerprint compatibility](feature-analysis.md#graph-fingerprint-compatibility).

```text
kgmaker testgen prepare [-h] [--root ROOT] --id ID --target TARGET [--scope SCOPE] [--context CONTEXT] [--workspace WORKSPACE] [--framework {jest,junit,playwright,pytest,unittest,vitest}] [--analysis ANALYSIS] [--token-budget TOKEN_BUDGET] [--template-filename TEMPLATE_FILENAME] [--template-case TEMPLATE_CASE] [--template-data TEMPLATE_DATA] [--template-code TEMPLATE_CODE] [--expected-revision EXPECTED_REVISION]
```

```text
kgmaker testgen validate [-h] [--root ROOT] --id ID --candidate CANDIDATE
```

```text
kgmaker testgen apply [-h] [--root ROOT] --id ID --candidate CANDIDATE
```

```text
kgmaker testgen report [-h] [--root ROOT] --id ID [--format {json,markdown}]
```

```text
kgmaker testgen export [-h] [--root ROOT] --id ID [--data-dir DATA_DIR] [--data-format {json,csv}]
```

## trace

```text
kgmaker trace identity [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] --actor ACTOR [--kind {human,agent}]
```

```text
kgmaker trace policy [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] [--before-implement {on,off}] [--before-done {on,off}] [--verification-before-done {on,off}] [--independent-review-before-done {on,off}]
```

```text
kgmaker trace register [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] --kind {analysis,change,dataset,document,plan,requirement,review,task,test_case,test_run,test_suite} --id ID --revision REVISION --path PATH [--repo-id REPO_ID]
```

```text
kgmaker trace link [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] --source SOURCE --target TARGET --relation {analyzes,depends_on,implements,supersedes,uses_dataset,verifies}
```

```text
kgmaker trace decide [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] --subject SUBJECT --action {approved,rejected,requested,revoked,submitted} --reason REASON
```

```text
kgmaker trace sync-task [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] --id ID
```

```text
kgmaker trace sync-analysis [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] --id ID
```

```text
kgmaker trace sync-testgen [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] --id ID
```

```text
kgmaker trace capture-change [-h] [--root ROOT] [--expected-revision EXPECTED_REVISION] --task TASK --base BASE [--head HEAD]
```

```text
kgmaker trace show [-h] [--root ROOT] [--format {json,markdown}] [reference]
```

```text
kgmaker trace check [-h] [--root ROOT]
```

## project

```text
kgmaker project build-import [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json}] [--strict] --manifest MANIFEST
```

```text
kgmaker project build-plan [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json}] [--strict] [--phase {compile,test-compile,test}] [--build-system {maven,gradle,npm}] [--executable EXECUTABLE] [--profile PROFILE] [--script SCRIPT] [--test-file TEST_FILE] [--node NODE] [--node-version NODE_VERSION] [--request-approval] [--timeout TIMEOUT] [--worker-home WORKER_HOME] [--java-home JAVA_HOME] [--output OUTPUT] [--offline]
```

```text
kgmaker project build-run [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json}] [--strict] --plan PLAN [--cancel-file CANCEL_FILE] [--consent-reference CONSENT_REFERENCE] [--record-verification TASK_ID]
```

```text
kgmaker project inspect [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json}] [--strict] [--model MODEL] [--explain]
```

```text
kgmaker project classify [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json}] [--strict] [--model MODEL] [--explain]
```

## graph

```text
kgmaker graph migrate [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json}] [--strict]
```

`graph migrate` converts a stored v1 graph to v2 and leaves legacy evidence
`UNKNOWN`. On v2 or v3 it validates the current published generation and
keeps the existing graph and read proof intact. The command reports
`PARTIAL` with exit 0, or exit 4 with `--strict`. On v2 or v3, a changed
generation or a publication marker returns exit 3.
[Change 387](changes/387_preserveCurrentGraphReadProof.md).

```text
kgmaker graph rank [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json,markdown}] [--strict] [--entry ENTRY] [--scope {all,development,production,test,test_fixture,unknown}] [--profile {execution,impact}] [--explain] [--context CONTEXT]
```

```text
kgmaker graph view [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json}] [--strict] [--scope {all,development,production,test,test_fixture,unknown}] [--view {architecture,calls,configuration,integrations}] [--context CONTEXT]
```

## coverage

```text
kgmaker coverage report [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--format {json}] [--strict] [--scope {all,development,production,test,test_fixture,unknown}] [--context CONTEXT]
```

## inspect

```text
kgmaker inspect code [-h] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--strict] [--worker-home WORKER_HOME] [--timeout TIMEOUT] [--cancel-file CANCEL_FILE] [--repo-id REPO_ID] [--module MODULE] [--source-set SOURCE_SET] [--manifest MANIFEST] [--format {json}] [--build-id BUILD_ID] [--classpath CLASSPATH] [--kotlin-backend {k1,k2}] [--kotlin-version KOTLIN_VERSION]
```

```text
kgmaker inspect frontend [-h] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--strict] [--worker-home WORKER_HOME] [--timeout TIMEOUT] [--cancel-file CANCEL_FILE] [--repo-id REPO_ID] [--module MODULE] [--source-set SOURCE_SET] [--manifest MANIFEST] [--format {json}] [--tsconfig TSCONFIG] [--ui-framework {react,angular,vue}]
```

## callgraph

```text
kgmaker callgraph callers [-h] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--strict] [--format {json}] --symbol SYMBOL [--include-dispatch-candidates]
```

```text
kgmaker callgraph callees [-h] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--strict] [--format {json}] --symbol SYMBOL [--include-dispatch-candidates]
```

```text
kgmaker callgraph path [-h] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--strict] [--format {json}] --from FROM_SYMBOL --to TO_SYMBOL [--max-depth MAX_DEPTH] [--include-dispatch-candidates]
```

## safeguards

```text
kgmaker safeguards [-h] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--strict] --target TARGET [--mapping MAPPING] [--format {json}]
```

Read-only bounded static safeguard assignment for an exact selected compiler or Spring endpoint ID. See [Safeguard evidence](compiler-inspection.md#bounded-static-safeguard-evidence) for the versioned report and mapping contract. It does not assess runtime security or execute a project.

## entrypoints

```text
kgmaker entrypoints [-h] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--strict] [--format {json}]
```

## flow

```text
kgmaker flow render [-h] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--strict] --entry ENTRY [--view {control-flow,process,integrations,data-flow}] [--format {json,mermaid,markdown}] [--max-depth MAX_DEPTH] [--max-nodes MAX_NODES] [--output OUTPUT] [--timeout TIMEOUT] [--cancel-file CANCEL_FILE]
```

## runtime

```text
kgmaker runtime import [-h] [--root ROOT] --manifest MANIFEST [--format {json}]
```

```text
kgmaker runtime produce [-h] [--root ROOT] --context CONTEXT --runtime-id RUNTIME_ID --build-id BUILD_ID --config-fingerprint CONFIG_FINGERPRINT --service-id SERVICE_ID --service-version SERVICE_VERSION [--timeout TIMEOUT] [--output OUTPUT] [--cancel-file CANCEL_FILE] producer_command [producer_command ...]
```

## confluence

```text
kgmaker confluence config [-h] [--root ROOT] [--config-file CONFIG_FILE]
```

## workflow

```text
kgmaker workflow list [-h] [--root ROOT]
```

```text
kgmaker workflow show [-h] [--root ROOT] name
```

```text
kgmaker workflow check [-h] [--root ROOT]
```

```text
kgmaker workflow recommend [-h] [--root ROOT] --input INPUT [--task TASK] [--workflow WORKFLOW] [--base BASE] [--observe-diff] [--format {json,text}]
```

Read-only, source-bound route advice before or during a task, including mandatory
team profile and immutable active task context. See the [versioned input and
routing guide](project-workflows.md#recommend-only-the-necessary-work).

## completion

```text
kgmaker completion plan [-h] [--root ROOT] [--jobs JOBS]
```

```text
kgmaker completion handoff [-h] [--root ROOT] [--apply] [--token-budget TOKEN_BUDGET] task_id
```

```text
kgmaker completion attribute [-h] --actor ACTOR [--root ROOT] task_id artifact_id
```

## init

```text
kgmaker init [-h] [--root ROOT] [--force]
```

## upgrade

```text
kgmaker upgrade [-h] [--root ROOT] [--dry-run] [--force]
```

## uninstall

```text
kgmaker uninstall [-h] [--root ROOT] [--dry-run] [--force]
```

## memory

```text
kgmaker memory capture [-h] [--root ROOT] --base BASE [--validation LABEL=STATUS]
```

```text
kgmaker memory recall [-h] [--root ROOT] [--limit LIMIT] [--token-budget TOKEN_BUDGET] terms [terms ...]
```

## task

```text
kgmaker task add [-h] [--title TITLE] [--workflow WORKFLOW] [--max-iterations MAX_ITERATIONS] [--root ROOT] request
```

```text
kgmaker task list [-h] [--status {intake,analyze,plan,implement,test,review,done,failed,blocked}] [--root ROOT]
```

```text
kgmaker task show [-h] [--root ROOT] task_id
```

```text
kgmaker task status [-h] [--root ROOT] [--format {text,json}] [--feature FEATURE] [--feature-revision FEATURE_REVISION] [--test-suite TEST_SUITE] [--test-suite-revision TEST_SUITE_REVISION] [--trace TRACE] [--snapshot SNAPSHOT] task_id
```

See [one current task and next legal action](project-workflows.md#resume-one-current-task).


```text
kgmaker task amend [-h] [--amendment AMENDMENT | --follow-up FOLLOW_UP] [--apply] [--expected-revision EXPECTED_REVISION] [--expected-journal-revision EXPECTED_JOURNAL_REVISION] [--root ROOT] task_id
```

See [in-place requirement amendments](project-workflows.md#amend-a-requirement-in-place).

```text
kgmaker task advance [-h] [--root ROOT] task_id {intake,analyze,plan,implement,test,review,done,failed,blocked}
```

```text
kgmaker task stop [-h] --reason REASON [--root ROOT] task_id
```

```text
kgmaker task review-binding [-h] --reviewer REVIEWER [--council COUNCIL] [--root ROOT] task_id
```

Read-only exact local review evidence; see [independent review](project-workflows.md#independent-review-of-the-actual-change).

```text
kgmaker task record [-h] --role {architect,implementation,test_expert,review,orchestrator} --artifact ARTIFACT [--root ROOT] task_id
```

```text
kgmaker task context [-h] --role {architect,implementation,test_expert,review,orchestrator} [--token-budget TOKEN_BUDGET] [--root ROOT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--target TARGET] [--max-depth MAX_DEPTH] [--max-nodes MAX_NODES] [--max-edges MAX_EDGES] task_id
```

## scan

```text
kgmaker scan [-h] [--root ROOT] [--no-docs] [--confluence-dir CONFLUENCE_DIR] [--confluence-report CONFLUENCE_REPORT] [--workspace WORKSPACE]
```

## build

```text
kgmaker build [-h] [--root ROOT] [--no-docs] [--confluence-dir CONFLUENCE_DIR] [--confluence-report CONFLUENCE_REPORT] [--workspace WORKSPACE]
```

## update

```text
kgmaker update [-h] [--root ROOT] [--no-docs] [--confluence-dir CONFLUENCE_DIR] [--confluence-report CONFLUENCE_REPORT] [--workspace WORKSPACE]
```

Local `update` runs the full structural scanner. It retains eligible unchanged
compiler evidence, marks stale evidence for explicit reinspection, and rolls
back its own outputs on catchable publication interruption. An explicit next
`scan`/`update` may recover an interrupted graph transaction before applying
its own content-bound generation check. Use the same Confluence export/report
options when they were part of the interrupted transaction; conflicting or
unrecognized recovery state is refused rather than guessed. `query` and `check`
return exit 3 while the publication marker remains; read commands do not
recover or write. See [process recovery](stage-content-cache.md#process-interruption-and-explicit-recovery)
and [filesystem mutation equivalence](stage-content-cache.md#filesystem-mutation-equivalence).

## status

```text
kgmaker status [-h] [--root ROOT] [--workspace WORKSPACE]
```

## check

```text
kgmaker check [-h] [--root ROOT]
```

`check` exits 2 for a stable stale Markdown or Mermaid view. It exits 3 if a
publication interrupts verification or either view changes during the read.

## docs

```text
kgmaker docs [-h] [--root ROOT] [--confluence-dir CONFLUENCE_DIR] [--confluence-report CONFLUENCE_REPORT] [--workspace WORKSPACE] [{check,report}]
```

`docs check` and `docs report` validate the export against the saved code graph.
An unscanned repository uses a fresh in-memory code graph. If code changed,
refresh the graph before validating the export again.

```bash
kgmaker scan --root .
kgmaker docs check --root . --confluence-dir /path/to/offline-export
```

## semantic

```text
kgmaker semantic prepare [-h] [--root ROOT]
```

```text
kgmaker semantic extract [-h] [--root ROOT] [--base BASE] [--note NOTE] [--token-budget TOKEN_BUDGET]
```

```text
kgmaker semantic validate [-h] [--root ROOT]
```

```text
kgmaker semantic update [-h] [--root ROOT] [--base BASE] [--note NOTE] [--token-budget TOKEN_BUDGET]
```

```text
kgmaker semantic apply [-h] [--root ROOT]
```

## impact

```text
kgmaker impact [-h] [--root ROOT] [--entity ENTITY] [--evidence-only] [--include-data-flow] [--format {text,json}] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--before-workspace BEFORE_WORKSPACE] [--workspace WORKSPACE] [files ...]
```

Entity data-flow impact (`--entity --include-data-flow`) follows supported
static edges in the selected graph to a depth of 20. In JSON, `truncated`
is true when an eligible edge at the depth limit leads to an existing,
unvisited node. A cycle edge returning to a visited node does not set the
flag. External systems retain their own boundary.

With `--evidence-only --format json`, use local file paths. The optional
`last_publication` field describes the saved historical invalidation record,
separate from current path-scoped `affected` results. If a requested path was
newly admitted into a complete applied local `NOT_FOUND_IN_SCOPE` search
inventory, a `FEATURE_CONCLUSION` row can report `STALE` with
`reason: NEGATIVE_SCOPE_ADDITION`. This is a receipt-bound inventory change,
not proof that the new file supplies the missing symbol or value.
A `COMPILER_LOOKUP / RECHECK` row records an older unresolved compiler
request and content-bound changed input, not a newly resolved target.
An unknown/unattributed resolver key is retained as a PARTIAL boundary.
Only explicit compiler inspection can re-establish current compiler proof.
Workspace `impact --evidence-only` remains unsupported; the separately
coordinated workspace scan can save static mapped-contract history in graph
metadata.

```sh
kgmaker impact --root ./service --evidence-only --format json src/main/provider.py
```

See
[generation-bound local invalidation](stage-content-cache.md#generation-bound-local-invalidation).

Use `--before-workspace` with two explicit current local workspace manifests,
`--scope production`, `--format json` and one repo-qualified `@repo/path`.
This mode cannot be combined with `--entity`, `--include-data-flow`, `--context`
or `--evidence-only`.

For one OpenAPI request, each side needs the existing compiler capture and an
exact W07 mapping and release pin. See the
[OpenAPI impact guide](production-scope.md#compare-a-required-property-change-in-a-bound-openapi-request)
for the static rechecks and unresolved frontier.

```sh
kgmaker impact --workspace after/workspace.json --before-workspace before/workspace.json \
  --scope production --format json @server/openapi.json
```

For a selected `.sql` path, an explicit HTTP mapping on either side keeps
HTTP handling authoritative. The Flyway comparison can report one typed JPA
attribute to recheck after one later versioned column-type change in the same
persistence realm. See the
[Flyway example and evidence limits](flyway-workspace-proofs.md#compare-one-later-flyway-column-type-change).

## query

```text
kgmaker query [-h] [--root ROOT] [--limit LIMIT] [--scope {production,test,test_fixture,development,unknown,all}] [--context CONTEXT] [--analysis ANALYSIS] [--read-timings] [--workspace WORKSPACE] terms [terms ...]
```

Defaults to code navigation; scores explain the declaration, caller lead or
lexical match. Tied definitions remain visible. Test suggestions are a
separate section when the selected scope permits them. Use `--scope test` for
test lookup and `--scope all docs SYMBOL` for documentation lookup. Workspace
JSON retains `matches` and adds `ranking`. See
[source navigation](evidence-ranking.md#source-navigation).

The local query validates an eligible unchanged SOURCE_ONLY generation before
ranking. `--read-timings` emits versioned JSON on stderr: read path(s), number
of full producer invocations, and elapsed seconds for each observed stage.
It cannot be combined with `--analysis` or `--workspace`. A legacy, stale or
unverifiable witness uses full extraction; a second racing read returns exit
3 without printing matches or writing the store. See
[validated local query reads](stage-content-cache.md#validated-local-query-reads).

## schema

```text
kgmaker schema inspect [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--stream STREAM] [--target TARGET] [--database DATABASE] [--config CONFIG] [--format {json,text}]
```

```text
kgmaker schema diff [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--stream STREAM] [--target TARGET] [--database DATABASE] [--config CONFIG] [--format {json,text}] --from FROM_TARGET --to TO_TARGET
```

```text
kgmaker schema compatibility [-h] [--root ROOT] [--workspace WORKSPACE] [--repo REPO] [--stream STREAM] [--target TARGET] [--database DATABASE] [--context CONTEXT] [--config CONFIG] [--format {json,text}]
```

## release

```
kgmaker release preview --task TASK_ID --expected-revision SHA256 --target ALIAS --bindings PATH [--decisions PATH] [--format {json,markdown}] [--root ROOT]
kgmaker release export --task TASK_ID --expected-revision SHA256 --target ALIAS --bindings PATH [--decisions PATH] [--format {json,markdown}] --output PATH [--root ROOT]
```

Read-only local revision-bound application handoff or explicit immutable
local export. Exit 0 ready, 4 blocked, 3 conflict, 2 invalid input or usage. See [contract](delivery-workflow.md#application-release-handoff).

## incident

```text
kgmaker incident preview --input PATH [--release PATH] [--root ROOT]
kgmaker incident import --input PATH [--release PATH] --expected-revision N [--root ROOT]
kgmaker incident deployment-confirm --input PATH [--release PATH] --expected-revision N [--root ROOT]
kgmaker incident cases --run RECEIPT_REF [--root ROOT]
kgmaker incident followup-preview --input PATH [--root ROOT]
kgmaker incident link --input PATH --expected-revision N [--root ROOT]
kgmaker incident show (--incident INCIDENT_ID_OR_REF | --test REGRESSION_REF_OR_CASE_ID) [--root ROOT]
```

The versioned [incident contract](delivery-workflow.md#incident-follow-up) is
local and read-only unless explicitly importing, confirming a local reference,
or linking with an expected journal revision. Exit 0 successful projection,
4 blocked current regression evidence, 3 conflict, 2 invalid or unsupported
input. No implicit execution or deployment; historical links stay immutable.
