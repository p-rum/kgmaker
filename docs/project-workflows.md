# Target project workflows

Profiles coordinate people and host agents. KGMAKER records evidence, prepares
role context and checks transitions. The host performs the work and runs approved
commands. For an informal request, use [task analysis](agent-skills.md#task-analysis)
first and record unanswered questions before choosing a workflow.

<a id="t060--adaptivní-preimplementační-analýza"></a>

## Select a profile

The first three commands inspect the configuration. Each subsequent example
creates a separate task. Keep the ID of the task you want to continue.

```bash
kgmaker workflow list
kgmaker workflow show greenfield
kgmaker workflow check
kgmaker task add "Add user registration" --workflow greenfield
kgmaker task add "Extend the existing export" --workflow existing-feature
kgmaker task add "Handle empty input" --workflow bugfix
```

`--workflow` takes precedence over the project default. Without either selection,
tasks retain the legacy behavior (three iterations and a 4,000-token budget).
Override these with `--max-iterations` on creation or `--token-budget` on context
requests. The catalog is validated as a whole even for a built-in selection.
Invalid configuration returns 2.

## Configuration

Save a profile in `.kgmaker/workflows.json` or adapt the
[Python example](../examples/workflows/python-project.json). Initialization leaves
this optional file alone. The task retains a profile snapshot. Validation commands
are data and require separate authorization.

```json
{
  "schema_version": 1,
  "default": "team",
  "profiles": {
    "team": {
      "extends": "existing-feature",
      "max_iterations": 3,
      "token_budget": 5000,
      "instructions": {"review": ["Check API compatibility, acceptance, tests and documentation."]},
      "validations": [{"label": "unit", "command": "python -m unittest discover -s tests"}]
    }
  }
}
```

<a id="předání-mezi-rolemi"></a>

## Role handoff

Substitute the returned ID for TASK_ID. Create each JSON artifact from the actual
work before recording it. Stop at a failed gate. The sequence below assumes the
happy path.

```bash
kgmaker task advance TASK_ID analyze
kgmaker task context TASK_ID --role architect

kgmaker task record TASK_ID --role architect --artifact .kgmaker/workflow/inputs/analysis.json
kgmaker task advance TASK_ID plan
kgmaker task context TASK_ID --role architect
kgmaker task record TASK_ID --role architect --artifact .kgmaker/workflow/inputs/plan.json
kgmaker task advance TASK_ID implement
kgmaker task context TASK_ID --role implementation

kgmaker task record TASK_ID --role implementation --artifact .kgmaker/workflow/inputs/implementation.json
kgmaker task advance TASK_ID test
kgmaker task context TASK_ID --role test_expert

kgmaker task record TASK_ID --role test_expert --artifact .kgmaker/workflow/inputs/tests.json
kgmaker task advance TASK_ID review
kgmaker task context TASK_ID --role review
kgmaker task record TASK_ID --role review --artifact .kgmaker/workflow/inputs/review.json
kgmaker task advance TASK_ID done
```

### Role context freshness

`graph_status` checks source hashes including workbook bytes. Changed or corrupted
workbooks can make a packet stale. Context preparation does not rewrite the graph
or start compiler workers. Check compiler and runtime evidence separately.

### Artifact fields

A minimal analysis has the following shape. Replace the summary and cite the
actual sources. The recorder assigns identity, role, phase and iteration.

```json
{"summary":"Findings, gaps and impact","status":"completed","cited_paths":[],"cited_node_ids":[],"packet_id":null,"disposition":null}
```

Use completed, failed or blocked for status. Keep paths relative and supply the
prepared packet ID when applicable.

| Phase | Role | Additional evidence |
|---|---|---|
| analyze | architect | Findings, gaps and impact |
| plan | architect | Nonempty `steps` with id, intent, paths and tests, plus `out_of_scope` |
| implement | implementation | `changed_paths` and `notes` |
| test | test_expert | Nonempty `validations` with label, command and status (passed, failed, skipped or unknown) |
| review | review | `overall` (approve, request_changes or block) and `findings` with severity, path, summary and disposition |

Correct failed checks or review findings and repeat affected phases. The profile
cannot disable artifact validation or active approval policy. Local completion
can work without a commit unless a policy requires Git evidence. Publishing
changes is a separate host action. See [delivery and approvals](delivery-workflow.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/project-workflows.md)


### Navigation in role context

Role packets share the [source navigation policy](evidence-ranking.md#source-navigation)
and expose score/provenance as additive `nodes[].ranking`, explicit
`ranking_ambiguities` and separate `test_suggestions`. Implementation-role
`accepted_path_context` keeps plan-selected paths without displacing the
preferred definition; test-expert may receive labeled unlinked test inventory.
A stale stored graph can supply historical lexical leads, but not strengthened
current caller or qualified compiler-owner claims. These sections are subject
to the packet's existing token budget.
