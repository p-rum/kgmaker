# T042 — Verify process acceptance

- Task ID: `T042`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 1
- Date: 2026-10-20
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T035](T-035_render-business-process-mermaid.md); [T036](T-036_render-business-process-report.md); [T038](T-038_publish-view-artifacts-atomically.md); [T040](T-040_add-agent-process-instructions.md).
- Branch: `feat/t042-verify-process-acceptance`
- PR title: `feat(t042): verify process acceptance`
- Primary modules: `tests/fixtures`, `tests`, `CI`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T042-S01:** Combine an HTTP trigger, if/else, persistence, HTTP call, Kafka fan-out, retry, DLT and unavailable external boundary.
2. **T042-S02:** Prepare, validate a proposal, apply, explicitly review, render and change an input.
3. **T042-S03:** Compare model paths beyond text snapshots and identify unsupported features in the target matrix.
4. **T042-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T042-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

Merged [PR #231](https://github.com/p-rum/kgmaker/pull/231) covers one native
group with retry and DLT. A [separate export test](../changes/288_verifyNativeKafkaFanoutExport.md)
uses both T028 subscriptions, their individual triggers and paths and a common
model for all three formats. [Explanation checks](../changes/290_explainSuppliedProcessView.md)
locate a technical step or transition in the same exported ProcessView.

The [combined fixture](../changes/292_verifyHttpKafkaRetryFlow.md) captures an
HTTP entry, separate CFG branches, conditional HTTP and two Kafka subscriptions
in one workspace. The first group's exceptional exit reaches a declared retry
and DLT. Check each subscription separately, static node and edge status and
identical explanation JSON for exit codes 0 and 4. Full S01 coverage remains separate.

[Static persistence evidence](../changes/336_verifyStaticPersistenceEvidence.md) extends that fixture with one
repository call before publication on the accepted branch. T015 establishes the
static read, while the process export retains an unresolved boundary. The mapped
unavailable HTTP boundary and full lifecycle still need their own evidence.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T042-AC01:** Exclusive branches remain disconnected and consumers have no global ordering.
- **T042-AC02:** Source changes invalidate stale proposals and approvals without losing history.
- **T042-AC03:** JSON, Markdown, Mermaid and explanations share a baseline and all boundaries.
- **T042-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T042-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T042-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Full lifecycle, forged proposal, source changes, asynchronous fan-out and worker-backed CFG.**

- Suggested test file: `tests/test_t042_verify_process_acceptance.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T042-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t042-verify-process-acceptance` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T042, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T042 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.
