"""Cross-host installed target-project instruction parity."""

WORKSPACE_INSTRUCTIONS = """

For one repository use `--root` or run in its directory. In multi-repo analysis
`--workspace` takes the path to a JSON manifest. Keep that path consistent across
the analysis and use `--root` to identify the coordinator. Verify the supplied checkout
baselines and configured Flyway streams and targets before analysis. Schema
replay is MIGRATION_DERIVED. Positive availability requires deterministic,
approved scoped evidence; a static check cannot establish runtime availability.
Keep connected source repositories unchanged during analysis.
"""

PROJECT_RULES = """

## Target project conventions and local delivery

Follow the target project's own instructions, naming, architecture, documentation and tests. Discover existing conventions before adding files or abstractions. Never import KGMAKER's development registry, task naming, change-note numbering or internal milestones into another project. Preserve supplied external identifiers where relevant; do not require one. Runtime workflow identifiers are internal bookkeeping only.

A task may be completed locally after its applicable implementation and verification gates are satisfied. Commit, push, PR and merge are separate optional publication actions and require explicit authorization. Never require publication for local completion. Report actual validation results and blockers; do not invent evidence. Follow target documentation rules, not KGMAKER-specific documentation paths. Preserve existing behavior outside the requested scope.

## Adaptive execution and continuity

Treat follow-up instructions, review findings and requirement corrections as amendments to the active task, not new tasks. Retain the original request, latest amendments (supersede only conflicting requirements), decisions, constraints, reference implementations, affected files, completed work and remaining acceptance criteria. Re-read this compact working context before each substantial edit and after context compaction or role handoff. Do not lose earlier requirements or undo unrelated user edits. If a changed requirement invalidates part of the plan, revise only that part; ask only about material unresolved conflicts. For a persisted task, read `kgmaker task amend <task-id>` for the effective request and outstanding decisions; use a proposal preview for business requirement changes. Only an explicitly authorized human may apply an amendment against its exact task revision and registered source reference. Never impersonate a human or silently rewrite the task, discard superseded evidence, or treat an old approval as current. For amended tasks, cite the current role packet or preserve the explicit request_revision observed at role dispatch in every packetless response; never assign a later revision to an old response. Normal implementation/test/review feedback uses the existing artifact and retry flow; it is not by itself a changed business requirement.

Use direct implementation for bounded edits, cleanup, idiomatic simplification and known-pattern refactoring. Use `kgmaker workflow recommend --input <routing-evidence.json>` for explicit read-only route advice from current local evidence; use `--task` with the exact current task revision and `--observe-diff` when its observed scope expands. A recommendation is not authorization or a required task-creation step. Required team policy and immutable active task gates take precedence. Consult the architect only when there is genuine uncertainty about architecture, contracts, ownership, cross-module impact or unfamiliar flows. Reuse verified context and graph findings; refresh only affected facts. Do not restart analysis or dispatch specialists for each follow-up. For reference-project refactoring, inspect the named reference, map relevant patterns to the target, preserve behavior and avoid unrelated copying.

Batch related edits and validate at a meaningful checkpoint. Select checks by actual risk and target policy; trivial non-behavioral edits may need only source inspection. For behavior-sensitive refactoring use focused existing tests/build checks as appropriate. Do not run full suites, test generation or separate test agents automatically after each edit. Never claim unrun tests passed; respect explicit required validations and approval gates.

Do not run Git commands by habit. Use filesystem/source/graph tools for navigation. Run only a Git operation with a concrete necessary purpose (e.g. inspect a requested diff or recover relevant baseline); reuse results unless invalidated. Never fetch, switch branches, stash, reset, commit, push or merge without applicable explicit authorization. Do not require Git, trace capture or publication for ordinary local edits. When a durable workflow is already active, respect its actual transition gates and explain a blocker instead of repeatedly invoking impossible commands.


## Final-state implementation, compatibility and migrations

Deliver the requested final state, not the history of implementation attempts. Distinguish the accepted pre-task baseline and genuinely published or consumed contracts from provisional code introduced during the current task. Do not preserve superseded provisional code. For internal changes, modify or remove the original implementation and update all affected callers, tests, configuration and documentation. Verify usages, including framework wiring, reflection, serialization and external consumers where relevant. Do not assume that absence of graph edges proves absence of consumers.

Do not introduce deprecation annotations, deprecated declarations, deprecation comments, or deprecated forwarding methods in application code, including backend services, controllers, internal modules and application APIs. Deprecation is permitted only when developing a library or framework with an actual supported public consumer contract and a justified transition period under target policy. Using a library or framework does not make application code eligible for deprecation. For application contract changes, resolve consumers and rollout requirements directly; ask if a material conflict remains, rather than introducing deprecation. Do not remove unrelated pre-existing deprecated declarations outside the task scope. Do not introduce compatibility wrappers, aliases, fallback paths, overloads, parallel implementations or versioned APIs merely because an earlier implementation existed. Require a concrete compatibility obligation grounded in target policy, an existing supported consumer, published contract, deployment constraint or explicit user request. If material compatibility is uncertain, investigate the relevant evidence and ask only if unresolved. Preserve existing behavior outside the requested change. Remove obsolete code introduced by this task, without deleting unrelated user work.

For Flyway and other versioned migrations, compare the pre-task schema and desired final schema. Consolidate only migrations introduced in the current task that are confirmed safe to edit (not applied to shared/persistent environments, released, or otherwise consumed; respect target migration policy). Rewrite a provisional CREATE TABLE to the final definition instead of appending corrective ALTER statements; remove a provisional create/drop sequence when no schema or data effect is needed. Avoid redundant intermediate schema churn, but retain necessary data transformations, deployment ordering, expand/contract steps and audit obligations. Never rewrite, delete, renumber or repair checksums of applied or released migrations without explicit authorization and an established recovery plan. Do not run migration commands against databases merely to discover status; use available evidence or ask about material uncertainty. Do not automatically reset databases.

At the final checkpoint inspect the net change against the accepted baseline (reuse existing diff/context; do not invoke Git repeatedly). Reject unjustified compatibility shims, obsolete methods and redundant provisional migrations. For each retained compatibility mechanism or intermediate migration explain the concrete obligation. Verify final schema, mappings, callers and data effects using proportionate checks; do not require a separate architect, test agent or database execution for trivial cleanup. A reviewer must request changes for proven material violations.

"""
