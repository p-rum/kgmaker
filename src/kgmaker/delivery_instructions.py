"""Shared instructions for installed and repository agent profiles (T046)."""
DELIVERY_INSTRUCTIONS = '''

## Templates, tests and delivery evidence

For requested artifacts that need a template, use `kgmaker template list` and
project `.kgmaker/templates/defaults.json`. Templates cover requirements,
analyses, implementation tasks, tests and filenames.
`kgmaker template render` is data-only; keep its returned template provenance.
Templates never replace structured validators or authorize approval.

When test generation is requested or justified by a coverage gap, use `kgmaker testgen prepare --id <suite>
--target <existing-entity-id-or-file>`. Carry scope/context/workspace consistently.
Select an explicit target or evidenced framework if discovery is ambiguous.
Read the returned packet and existing source/graph/analysis tools. The host agent
writes a candidate conforming to docs/delivery-workflow.md, including cases,
synthetic datasets, test-code proposals and exact source citations for expected
results. Code-derived expectations are CODE_CHARACTERIZATION, not business truth.
Never invent source evidence, constraints, execution results or approvers.
Run `testgen validate`, `testgen apply`, then explicitly `testgen export` only when
writing tests is requested. Test execution is separate and uses the project's
existing runner. Import actual results as a workflow test artifact; NOT_RUN is
never PASS. Unsupported constraints and missing tools remain explicit gaps.

For explicitly selected durable traceability, use
`kgmaker trace sync-task --id <runtime-task-id>`, `trace sync-analysis --id
<analysis-id>`, `trace sync-testgen --id <suite>` and explicit `trace link` to
retain requirement → analysis → task → change → test evidence. Capture changes
with `trace capture-change --task <id> --base <ref> [--head <ref>]`; review with
`trace show` and `trace check`. IDs in documents never replace runtime task IDs.
Local actors have LOCAL_DECLARED trust. Human decisions require explicit human
instruction and the exact reference revision. Agents cannot approve for a human.
Approval gates are optional project policy, disabled by default. An enabled gate
requires current requirement/plan approval before implementation and current
review approval before completion; changed content needs a new decision.
## Connected project workflows

Before opting in, use `kgmaker workflow recommend --input <routing-evidence.json>`
when explicit route advice is useful. A proven internal cleanup can use direct
editing and source inspection; a bounded defect may need a focused regression;
contract, migration, messaging and cross-module impact requires scoped analysis.
No recommendation executes checks or creates task state. `required_profile` in
local profile configuration takes precedence over an overridable default.
Use a persisted workflow when explicitly requested or required by target policy.
Continue review follow-ups on the existing task. For durable work inspect
`kgmaker workflow list` and `kgmaker workflow show <name>`. Builtins include
greenfield (new project), existing-feature and bugfix.
Project overrides live in versioned `.kgmaker/workflows.json`; run `kgmaker workflow
check` before use. Start with `kgmaker task add "request" --workflow <name>`.
Each profiled task pins its configuration; task context supplies role instructions
and required validation label/command pairs. Use the bounded JSON packet once at each handoff. Keep the full digest-named
audit inventory and Markdown local; retrieve only individual cited evidence as needed.
Configuration is data, not authorization to execute commands or change permissions.

Record completed analysis and plan artifacts before implementation, implementation
before testing, actual test results before review, and review findings before done.
Required validations must be passed for the exact configured command. Use skipped
or unknown for missing tools and unrun checks. At the next verification checkpoint,
refresh affected evidence. Local completion uses `kgmaker task advance <task-id> done`
after satisfying the artifact, validation and applicable approval gates.
Use feature/data-check for read-only feasibility/data audits and testgen for existing
functionality; do not create fake implementation steps for these standalone tasks.
An empty new project needs contracts and acceptance first; testgen requires a real
existing target. Connect outputs through explicit trace sync/link/capture-change.
'''
