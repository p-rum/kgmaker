# T046 — Templates, test proposals and change traceability

- Task ID: T046
- Revision: 7
- Latest amendment: [2026-12-21](#revision-7--jvm-test-discovery) against `ab176ebd`.
- Date: 2026-11-20
- Status: SPECIFICATION
- Baseline: `33dc239a6d2eca2f42364a7b314aeb377e4b441a`
- Requester: session user, identity unspecified. Implementation approver: UNKNOWN.
- Depends on: feature packets, revisions and receipts, workflow, graph provider, scope, context, workspace, source inventory, safe paths and atomic JSON writes. Full T003 and T004 delivery is optional for this release.

See the [status matrix](../production-analysis-progress.md) and change notes for implementation and verification.

## Scope and contracts

| Requirement | Goal | Acceptance |
|---|---|---|
| T046-R01 | Project templates for requirements, analyses, tests, naming and tasks | T046-AC01 |
| T046-R02 | Test cases, data and code proposals for existing behavior without a diff | T046-AC02, T046-AC03 |
| T046-R03 | Bidirectional links between requirements, analyses, tasks, changes and tests | T046-AC05 |
| T046-R04 | Local requesters, approvers and optional gates | T046-AC06 |
| T046-R05 | Compatibility, evidence and explicit execution only | T046-AC04, T046-AC07, T046-AC08 |

Use versioned project JSON manifests with UTF-8 content. Render without executable expressions. Retain the template ID, revision and hash. Prefer explicit selection, then project defaults, then bundled defaults. Reject invalid explicit choices. Require portable relative names and protect existing files.

Testgen prepares a bounded packet with source, graph links, tests, context, baseline and optional applied analysis. A host LLM agent proposes a candidate. Validate structure, citations, data constraints, references and freshness deterministically. Label code-derived expectations CODE_CHARACTERIZATION and JSON/CSV data SYNTHETIC. Keep execution status NOT_RUN through proposal, validation and export. Use the existing project runner and a separate workflow test artifact for actual execution.

References include kind, ID, revision, repository, hash, snapshot and optional locator. The journal supplements the workflow task catalog with explicit links and append-only events recording declared actor, timestamp, action, reason and previous event hash. Gates default to off. When enabled, require a current requirement and plan before implementation. Completion also requires a current APPROVE review and local approval. Reject changed content and revoked decisions.

Exclude global template libraries, model clients, new runners, personal authentication, digital signatures, automatic merges, database loading and universal framework support. Preserve existing source and compiler evidence limits.

## Implementation steps

See the [planner declarations](../changes/277_declareT046CompletionDependencies.md). Use a separate commit, branch and PR per step. State the base of each dependent PR.

### T046-S01 — Contracts and compatibility

- Depends on: baseline.

Add `provenance`, content references, an atomic journal and concurrency checks to workflow storage. Read v1 and v2. Preserve published runtime IDs when binding revisions. Keep unknown history UNKNOWN.

### T046-S02 — Templates

- Depends on: T046-S01.

Add `artifact_templates`, safe rendering, default installation, naming rules and generation records bound to content. Keep application `templates` separate.

### T046-S03 — Testgen

- Depends on: T046-S01 and T046-S02.

Support prepare, validate, apply, report and export through the existing provider and workspace. Require an exact target, explicit framework disambiguation, independent immutable revisions and disclosure of coverage gaps.

### T046-S04 — Synthetic data

- Depends on: T046-S03.

Validate the supported JSON Schema subset, negative cases and foreign keys. Detect collisions before JSON or CSV export.

### T046-S05 — Approvals

- Depends on: T046-S01.

Record local humans and agents, decisions on exact references and source-bound reviews. Enforce optional policies through library save and advance operations.

### T046-S06 — Lookup and handoff

- Depends on: T046-S03, T046-S04 and T046-S05.

Cover CLI, context packets, source and installed agent instructions, documentation, acceptance, regressions and an end-to-end test sensitive to behavioral changes.

## Acceptance

| ID | Expected result |
|---|---|
| T046-AC01 | Verify custom templates, precedence, hash provenance and protection of edits. Reject unsafe paths, symlinks and collisions. |
| T046-AC02 | Validate cases, data and code with real citations without a diff. The exported unittest passes initially and fails after a behavior change. |
| T046-AC03 | Require selection for ambiguous targets or frameworks. A missing framework blocks code generation only. |
| T046-AC04 | Positive data meets supported constraints. Negative data declares the exact violations found. Require evidence beyond name similarity for foreign keys. |
| T046-AC05 | Reach the same linked set from requirement and test. Report actors, revisions, missing links and stale state. |
| T046-AC06 | Disabled policy preserves v1 behavior. Enabled policy rejects missing or stale decisions, changed source and agents claiming human approval. |
| T046-AC07 | Preserve IDs across v1 to v2 and verify journal integrity. Protect data on compare-and-swap and lock conflicts. Invalid candidates leave files unchanged. |
| T046-AC08 | Offline operations may invoke existing Git metadata reads only. Never run models, builds, tests, migrations or applications implicitly. |

## Migration and completion

Read v1 unchanged. Recording implementation or review creates a v2 binding with stable identity. Upgrade older readers before using v2. Destructive downgrade is unsupported. Templates may enter version control. Keep the workflow journal and testgen state local and Git-ignored.

Record acceptance and regression results, update examples, README and matrix, add English change notes and provide reviewable PRs. Mark unavailable pytest, toolchain and CI checks NOT_RUN, SKIP or BLOCKED. Local hashes provide no signature. Framework proposals cannot prove execution. Characterization tests describe existing behavior without establishing business correctness.

## Revision 2 — Independent review fixes

- T046-AC01 requires canonical paths at validation and export. Reject `./` aliases and case-insensitive `.git`, `.github` and `.kgmaker` segments.
- T046-AC04 recursively distinguishes booleans from numbers, accepts equivalent JSON numbers 1 and 1.0 and distinguishes a missing foreign key target from explicit null.
- T046-AC06 checks the phase of every new artifact even on direct save. Preserve immutable history and bindings.
- T046-AC07 requires atomic create-or-load and compare-and-swap for all mutating trace commands, including sync-analysis, sync-testgen and capture-change.

See `test_provenance`, `test_delivery` and `test_synthetic_data` for regressions.

## Revision 3 — Main integration

Baseline `f115aa4a1c37683f3be9e4607111d51d9c1301c1` preserves main capabilities, worker and package data and T045 revision 2. GitHub CI supplies supplementary evidence. Acceptance remains unchanged. See notes 56–61 and PR review for results and limits.

## Revision 4 — CLI integration

Retain architecture registration and early dispatch alongside delivery commands. Preserve runtime IDs, acceptance and history. See note 61 and the PR for updated base and head review and results.

## Revision 5 — Cumulative handoff

Carry forward all integration addenda at each stage. Retain main governance and T046 delivery instructions in source templates and managed copies. Keep acceptance and runtime identities stable. Notes 56–61 distinguish verification from handoff status.

## Revision 6 — Schema for additional synthetic values

T046-S03, T046-S04 and T046-AC04 cover `additionalProperties` in the existing JSON Schema subset. Accept either boolean or an object with a supported `type`. Recursively validate each additional value and report the exact error path. List unsupported keywords in `unchecked_constraints`. Preserve files for invalid candidates under T046-AC07. Source baseline: `465b121992aad50c2885acef0fd038531a31293a`.

## Revision 7 — JVM test discovery

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Extend **T046-S03** on `fix/t046-s03-jvm-discovery` under its existing prerequisites.
[T047-S16](47_addReliableIncrementalContext.md#t047-s16--consistent-source-and-test-selection)
consumes the result. Keep framework selection here.

**T046-R06 / T046-AC09.** In `testgen._frameworks` and the existing scope
classifier, identify supported Kotlin and Java tests by source set, path and
framework evidence. Check imports and supported annotations, including
`org.junit.jupiter.api.Test`. Resolve within the selected module. Expose framework,
supporting path and evidence separately from selection of a production subject.
Share the classifier with context suggestions. Reject ambiguous frameworks for
code generation under AC03 while preserving supported case and data proposals.
Never infer execution from discovery.

Keep the current T046-S03 inventory row MERGED/PARTIAL until the revision-7
classifier is merged and T046-AC09, including the affected AC03 selection
regressions, is verified in scope. Cite its current revision and evidence in
both inventories before changing the current step verdict to VERIFIED_IN_SCOPE.
This gate concerns supported test discovery and selection; preserve earlier
results and unsupported or untested variants at their original scope rather
than re-certifying unrelated T046 criteria.

**Tests.** Extend `tests/test_delivery.py` and `tests/test_production_scope.py`.
On [Kotlin owners](48_completeImplementationHandoff.md#real-project-audit-handoff)
select `OwnerRepositoryTest.kt` and JUnit Jupiter with a citation. In temporary
fixtures cover Java `*Tests.java`, Kotlin `*Test.kt`, an integration source set,
a production file named `TestHelper`, a commented import, and two modules with
different frameworks. A genuine tie in one module prompts for selection. A
missing framework blocks code only. Check Python, `.test.ts` and `.spec.ts`
regressions, stale citations after edits and zero writes on an invalid selection.
Use existing packet compatibility rules. Document supported conventions and
unsupported custom source sets before review.
