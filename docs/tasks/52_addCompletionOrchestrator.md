# T052 — Completion orchestrator

- Task ID: T052
- Revision: 3
- Date: 2026-11-25
- Status: SPECIFICATION
- Baseline: `8f362471a8254ff9a0e44870c490a1dcb6b067b1`
- Depends on: T048 for the inventory, T051 and T046 for tasks and evidence, and T045 revision 2 for independent PR review and safe merging.
- Source request dated 2026-11-19.

## Scope

[T049-S08](49_separateTargetAgents.md#t049-s08--vývoj-bez-vlastního-kgmakeru) disabled this workflow on the KGMAKER development checkout on 2026-11-24. This historical specification applies to the implementation and isolated fixture tests. The completion skill is inactive for development.

Work through the recorded backlog in small verifiable steps using one task registry, inventory, graph, set of roles and trace journal. The host dispatches agents and manages worktrees. Local planning is deterministic. Exclude task store migration, a custom model client, automatic upgrades of compiler or runtime evidence, and bypasses of Git permissions or server rules.

## Steps and acceptance

| Step | Contract | Verification |
|---|---|---|
| T052-S01 | T052-R01. Derive priorities and dependencies from atomic inventory rows and specifications with `kgmaker completion plan`. Identify inputs and separate delivery from verification. | T052-AC01. Test priorities, at most N candidates, invalid inputs without writes, active cycles, failed dependencies and a copy of the real inventory. |
| T052-S02 | T052-R02. Select specialists, isolate independent work in separate worktrees and use T051 packets and artifacts for handoffs. Resume by task ID and return precise findings on retry. | T052-AC02. Demonstrate real worktrees and task IDs, a recorded test, independent review, a retry and recovery. Support sequential execution on hosts without parallel slots. |
| T052-S03 | T052-R03. Two independent reviewers assess correctness and the strongest case for the implementation on the same revision. Bind host IDs to artifacts and the T046 journal with `completion attribute`. Require both current attributed results for `awaiting_pr_review`. Under T045, check local evidence, dependencies, readiness, mergeability and current base and head. Respect branch protection and verify the target after merge. | T052-AC03. Reject self-review, duplicates, stale reviews, changed revision pairs, missing tests and unresolved findings. Verify authorized integration of a real approved change. |
| T052-S04 | T052-R04. Maintain the T048 inventory and a resumable checkpoint. Begin with compiler caching and incremental integrity. | T052-AC04. Reproduce inventory from source, PRs and results. Retain states and next steps across interruption. Complete at least one cycle or identify its concrete blocker. |

## Compatibility and completion

Preserve task IDs, workflow artifacts, stage cache format, graph store and init. Read structured matrix rows and recognized declarations in specifications. T052-R01 permits mandatory verification of direct dependencies. Require `MERGED/VERIFIED_IN_SCOPE` for those entries and list them in `verification_dependencies`. The host checks ambiguous prerequisites and evidence freshness. Local actor labels carry LOCAL_DECLARED trust. GitHub Actions provide supplementary evidence under T045 revision 2.

Require focused tests, independent review, local matrix validation on an isolated copy, recovery verification, a first-run audit and an [operations guide](../completion-orchestrator.md). Record actual source, toolchain and GitHub results in the [inventory](../production-analysis-progress.md).
