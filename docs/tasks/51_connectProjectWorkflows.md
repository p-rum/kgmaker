# T051 — Connected project workflows

- Task ID: T051
- Revision: 2
- Latest amendment: [2026-12-21](#revision-2--changing-requirements-and-reviewing-the-actual-change) against `ab176ebd`.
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

## Revision 2 — Changing requirements and reviewing the actual change

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Use the [audit handoff](48_completeImplementationHandoff.md#real-project-audit-handoff).
The proposed operations below are targets for the current task CLI and API.
Permit read-only diff metadata for S07 within the existing project permissions.
Preserve existing behavior when unused. Keep T049 permission boundaries and
T046 approvals. Never infer permission to run tests or publish from a transition.

### T051-S04 — Amend a requirement in place

- Depends on: T046-S06, T051-S02.
- Branch: `feat/t051-s04-request-revisions`.
- T051-R06. A correction during implementation must preserve task identity,
  the original request, decision history and still-current evidence.

1. Add an explicit amend operation to `workflow.py` and task dispatch. Propose
   a versioned append-only event containing task ID, parent revision digest,
   author and source reference, reason, changed requirement IDs, replacements,
   answers and unresolved decisions. Validate references, reject cycles and
   unknown parents, and derive the effective request deterministically.
2. Keep `task_id` anchored to original inputs and the immutable profile snapshot.
   Read v1–v3 unchanged. Upgrade explicitly on first authorized amendment with
   a documented backup and downgrade path. Validate amendments on direct save
   as well as CLI. Reuse the journal lock, expected revision and atomic writes.
3. Show a preview of superseded requirements, affected artifacts and earliest
   required phase. Invalidate affected plan, implementation, tests and review.
   Retain independent evidence only with current positive bindings. If links
   are incomplete, conservatively reopen analysis. Preserve iteration limits
   and terminal history. Link a follow-up for a closed task.

**T051-AC06.** Change the quote-age rule during implementation. One task ID
shows both revisions, the decision source, superseded rule and active rule.
The previous review cannot approve the new plan. An unrelated answer survives.
An unanswered policy question blocks only the steps requiring that decision.

**Tests.** Extend `test_workflow.py` and `test_workflow_profiles.py`. Exercise
an answer-only amendment, reversal, duplicate event retry, stale expected
revision, competing writers, crash before publication, tampered direct save,
legacy reads and a completed task. Assert one winning revision, intact prior
history, no skipped mandatory phases and no partial writes on failure.

[Merged implementation and exact scoped evidence](../changes/305_amendWorkflowRequirements.md);
[verified merge receipt](../changes/306_recordRequirementAmendmentMergeReceipt.md).

### T051-S05 — Show one current task and next action

- Depends on: T051-S04, T058.
- Branch: `feat/t051-s05-next-action`.
- T051-R07. A developer resuming locally must see the effective request,
  blockers and the next legal action without reconstructing the session.

1. Use the existing [T060 snapshot](60_addAdaptiveAnalysisSkills.md) as optional
   offline input and T058 analysis as the source for decisions and options.
   Resolve explicit task, feature revision, test suite, trace and optional
   snapshot IDs. Never join by title. Report missing or conflicting identities.
   Do not copy all artifacts to a new store or require a live Atlassian API.
2. Add a read-only text/JSON projection to task status or a compatible subcommand.
   Show current revision, accepted answers with source, open questions and owner,
   affected plan items, evidence freshness, pending approvals, next action, why
   and the exact supported command when available. Derive action from legal
   transitions and gates. A terminal task has no implementation action.
3. Use [selective revise](T003-S10-05-selectiveFeatureRevise.md) when proven.
   Otherwise flag uncertain conclusions for revalidation. Carry forward
   unaffected decisions and show which evidence was reused or rejected.
   Distinguish a missing trace from an empty test run. Keep T052 project
   inventory planning separate from the target project's task status.

**T051-AC07.** Import a sanitized snapshot, link a feature and test proposal,
amend one answer, then resume in a fresh process. Show one current answer and
its source, one outstanding decision, and the same permissible next action in
JSON and text. No repeated question, implied approval or hidden refresh.

**Tests.** Extend `test_workflow_profiles.py`, `test_delivery.py` and
`test_provenance.py` with absent, outdated, malicious and contradictory snapshot
content, missing feature, unrelated task sharing a title, stale test, approved
review and done. Compare state before and after each read. Treat external text
as data. Verify no network, build, model or state write.

Current implementation evidence: [Change312](../changes/312_resumeCurrentTaskStatus.md), [AC07 verification row](../acceptance-inventory.md#real-project-audit-criteria). Delivery and scoped verification remain distinct.

### T051-S06 — Recommend a proportionate workflow

- Depends on: T051-S03, T051-S05.
- Branch: `feat/t051-s06-proportionate-routing`.
- T051-R08. Recommend the smallest workflow consistent with the task,
  known impact, requested scope and mandatory team policy.

1. Reuse target guidance in `agent_rules.py` and profile resolution in
   `workflow_profiles.py`. Before opting in, recommend direct local editing
   for a proven internal cleanup, a focused regression path for a bounded
   defect, or contract analysis for public API, DB, messaging or cross-module
   effects. Show evidence, confidence, mandatory checks and escalation reasons.
2. For unclear behavior ask the smallest unresolved question. Re-evaluate when
   the diff expands. Never downgrade a running profile or bypass its checks.
   Keep the existing v3 transition sequence unless separately migrated. Direct
   advice outside a required profile must not create artificial workflow state.
3. Align `agents.py`, `skills.py`, `installation.py` and installed examples where
   applicable. Preserve local edits. Do not introduce mandatory architecture
   review, speculative compatibility layers or automatic test execution for
   local cleanup. Preserve applied or shared migrations.

**T051-AC08.** A private helper move using an existing pattern needs no new
architect or automatic run. The owner query bug suggests the focused test.
A new REST field, Flyway change, Kafka schema or second module escalates.
Required team checks take precedence in all cases. Display the reason.

**Tests.** Add table-driven route, override, ambiguous diff, missing baseline,
mixed change and mid-task escalation tests in `test_workflow_profiles.py` and
`test_skills.py`. Exercise a required profile, custom project guidance, protected
installation and direct API bypass attempts. Assert no implicit transition,
execution, commit, migration rewrite or newly generated deprecation.

Current implementation evidence: [Change320](../changes/320_recommendProportionateWorkflow.md), [actual merge receipt Change321](../changes/321_recordProportionateWorkflowMergeReceipt.md), [AC08 verification row](../acceptance-inventory.md#real-project-audit-criteria). Delivery and scoped verification remain distinct.

### T051-S07 — Bind independent review to the current diff

- Depends on: T046-S05, T047-S11, T051-S04.
- Branch: `feat/t051-s07-review-bindings`.
- T051-R09. Where independent review is required, the result must cover the
  effective request, current plan and exact implementation under review.

1. Bind the existing review artifact to requirement revision, plan digest,
   applicable ADRs, base revision, canonical staged and unstaged changes,
   included new files, relevant configuration, test record IDs and policy.
   Include repository identities, deletions and renames. Disclose exclusions
   and block an incomplete required scope. Revalidate under the save lock.
2. Extend `workflow_profiles.enforce_handoff` and trace reporting. Retain
   reviewer identity, origin, findings, severity, disposition and evidence.
   Distinguish self-review, independently confirmed review and imported claims.
   A text label alone cannot establish independence. Require trusted, distinct
   actor evidence under strict policy. Keep local assertions labeled as such.
3. Provide a versioned optional local Review Council file adapter. Validate
   schema and bindings, preserve dissent and open blockers, allow a single
   conclusive round where policy permits. Keep native review usable without
   that adapter. Do not start agents, contact a server or merge changes.

**T051-AC09.** Current independent approval and eligible required tests permit
handoff. A changed requirement, plan, test, source, ADR or effective diff
invalidates the affected approval. Prior findings remain auditable. A current
test PASS never resolves an outstanding major review issue.

**Tests.** Extend `test_workflow_profiles.py` and `test_provenance.py` with
self-approval, forged origin, missing reviewer, cross-task replay, untracked
file, rename, stale diff, conflicting verdicts, unknown schema, changed inputs
between check and save, and native review with the adapter absent. Compare CLI,
direct save and trace results. Verify optional-policy legacy behavior and no
mutation on rejected handoff.

Current scoped implementation and actual product evidence: [Change318](../changes/318_bindIndependentReviewToActualChange.md), [AC09 verification row](../acceptance-inventory.md#real-project-audit-criteria). Delivery and scoped verification remain distinct. Actual merged receipt: [Change319](../changes/319_recordIndependentReviewMergeReceipt.md).
