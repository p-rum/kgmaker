# T033 — Catalog business processes

- Task ID: `T033`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T024](T-024_discover-process-triggers.md); [T032](T-032_persist-process-review.md).
- Branch: `feat/t033-catalog-business-processes`
- PR title: `feat(t033): catalog business processes`
- Primary modules: `business_process.py`, `process_store.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Revision 2 — explicit read-only catalog

The approved baseline was T032 `4fea8eea83395599da4fc994079676856ac87b0c`
with source approval 3652 and separate full, dependency and main checks.
The coordinator accepted `/workspace/t033-architecture-brief.md` on 2026-11-05.

Add process_catalog.py using T024 and T032. Preserve business_process.py
for T026 collapse. `catalog_business_processes(root, trigger_inventory, *, current_processes=(), historical_processes=(), review_inputs=(), aliases=())`
reads only explicit snapshots and their T032 decisions through read_process_reviews
under an approved existing directory. Never trust a caller's APPROVED bundle.
No build, discovery, network, model, scan or writes. ProcessCatalogError hides
inputs, paths and exception chains.

Require a current T024 ViewDocument with exact kind, rule and selected scope.
Validate supplied current and historical ProcessViews. Never reconstruct missing
history from semantic metadata or create a new archive. Require one current
snapshot per process ID and scope. Deduplicate identical normalized bytes only.
Reject conflicting revisions or content for one current identity and different
content for the same revision even across history. Separate immutable revisions,
scopes and contexts.

Each review input contains exactly process_id, documents and conflicts. Allow
one per supplied identity. Missing records mean empty captures. No hidden reads.
Changed captures trigger NEEDS_REVALIDATION. Preserve each member's effective
review status, current or historical designation, process, trigger, outcome and
owner IDs, revisions, fingerprints, technical coverage, status, limits and evidence.
Historical snapshots expose decisions and hashes without active labels or paths.
Candidates are unapproved and reviewed processes can remain PARTIAL or UNKNOWN.

Join triggers by exact T024 ID, scope and context. NOT_IN_CURRENT_INVENTORY
depends on inventory coverage and cannot prove removal. Keep missing triggers
as inactive history. Partial matches retain per-trigger status and partial
aggregation. Registration, execution and availability remain UNKNOWN. Avoid
implicit T025 expansion and name or symbol fallback.

Bind selection_id to canonical process ID and scope independently of label,
owner, revision and order. Preserve original IDs. Use one-hop aliases with
alias_process_id and canonical_process_id only for supplied identities sharing
scope, exact selection and context IDs. Reject unknown, self, chained, cyclic or
multiple targets. Keep all members, revisions, triggers and review states.
Never transfer approvals or availability or choose a group payload by default.
Shared labels and helpers cannot justify merging.

Apply T030 guards before copying. Bound version 1 to 256 total snapshots before
deduplication, 256 alias or review-input rows, 4,096 trigger nodes and 2 MiB
canonical JSON. Reject overflow without truncation. Emit no raw technical labels,
documents, proofs or configuration prose. Only current T032 approvals may supply
semantic text. Preserve Unicode and spaces. Reject recognized credentials and
controls generically. Technical facts and IDs provide no authentication or
runtime observation.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T033-S01:** List triggers, owners, semantic review, technical coverage, outcomes and revision per process.
2. **T033-S02:** Deduplicate by explicit identity or alias only. Similar labels and shared helpers cannot merge operations.
3. **T033-S03:** Distinguish candidates, reviewed processes and historical or stale records. Provide stable render selection IDs.
4. **T033-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T033-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T033-AC01:** Processes with identical names and different triggers remain distinct.
- **T033-AC02:** A candidate cannot appear as an approved business process.
- **T033-AC03:** A deleted trigger retains a historical record without an active path.
- **T033-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T033-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T033-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Duplicate label, multiple triggers, alias, removed endpoint and stale revision.**

- Suggested test file: `tests/test_t033_catalog_business_processes.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T033-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t033-catalog-business-processes` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T033, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T033 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.
