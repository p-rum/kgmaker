# T051 — Connected project workflows

- Task ID: T051
- Revision: 1
- Date: 2026-11-15
- Status: SPECIFICATION
- Baseline: `6790b0e0a930089924c61c3f8a6b3aef1d44121c`
- Depends on: existing task, context and store components, T046 delivery and T050 skills. T049 covers host profiles and permission enforcement separately.
- Numbering at allocation used the local registry, main and open PRs #4 and #97. The prior maxima were T050 and change117. PR #97 reserved change116. This task received T051 and change118.

## Scope

Connect analysis, design, implementation, testing and review through a runtime task. Configure data profiles in version-controlled `.kgmaker/workflows.json`. Store an immutable profile snapshot on each profiled task and include its hash in task identity.

The built-in `greenfield`, `existing-feature` and `bugfix` profiles follow intake → analyze → plan → implement → test → review → done. Use feature or data-check for standalone read-only analysis and testgen for existing code. These audits require no implementation stage.

Exclude arbitrary DAGs, automatic runners or models, builds, dependency installation, database access, runtime availability, automatic approval, Git operations and a new catalog. Configuration grants no permissions. Artifacts represent locally declared evidence.

## Contracts

| Requirement and step | Deliverable | Acceptance |
|---|---|---|
| T051-R01 / T051-S01 | `workflow_profiles.py` supports strict v1 JSON, built-ins, explicit `extends` for custom profiles, defaults, role instructions, label and command validation, limits and read-only list/show/check commands. | T051-AC01. Reject incorrect versions, fields, duplicates, types and paths without mutation. Execute nothing from configuration. |
| T051-R02 / T051-S02 | Implement `task add --workflow`, v3 snapshots, role packets, content bindings and artifact gates in `workflow.py`, `context.py` and `cli.py`. | T051-AC02. Preserve v1/v2 identities and behavior. Isolate v3 identities and retain snapshots when configuration changes. |
| T051-R03 / T051-S02 | Require the completed role artifact before advancing. Require passing mandatory test labels and commands. Require current tests and review with no open major or blocker findings for done. | T051-AC03. Prevent bypass through `save_task`. Stale, skipped or unknown evidence cannot pass. Support retry and stop. |
| T051-R04 / T051-S03 | Supply instructions, templates, managed copies, examples and walkthroughs for new and existing projects. | T051-AC04. Verify init parity, protection of edits and CLI examples in local fixtures. |
| T051-R05 / T051-S03 | Maintain a status matrix, acceptance evidence and a change note per step. | T051-AC05. Record regressions and limits. Separate delivery from verification. |

### T051-S01 — Configurable profiles

- Depends on: baseline.

Use existing project components for the profile contract and read-only CLI.

### T051-S02 — Snapshots, context and role handoff

- Depends on: T051-S01, T046-S01 and T046-S05.

Select and store the S01 profile in runtime v3. Use the [trace journal and content bindings](../changes/56_addDeliveryReferences.md) and [approval gates](../changes/60_enforceOptionalLocalApprovals.md) when saving and handing off tasks.

### T051-S03 — Instructions, guide and distribution

- Depends on: T051-S02, T046-S06 and T050-S01.

Describe S02 in target instructions. Extend the [shared block](../changes/61_integrateDeliveryWorkflow.md) and [installed catalog](../changes/117_addTargetProjectSkills.md). See the [T051 step record](../changes/278_recordCanonicalT051Steps.md).

## Verification and migration

Run profile, workflow, delivery, init, skill and provenance tests with pytest. Compare files before and after errors. If the packet budget cannot accommodate workflow instructions, fail before writing. Keep configuration outside the ignored `.kgmaker/workflow/` runtime directory.

Preserve v1/v2 tasks and the legacy API without configuration or `--workflow`. Older releases cannot read profiled v3 tasks. Downgrade is unsupported.

Align contracts, guides, tests and step records. Verify host behavior, production compiler and toolchain coverage, automatic orchestration and T049 separately. Recheck numbering before publication.
