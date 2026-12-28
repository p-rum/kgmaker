# T039 — Diff architecture and processes

- Task ID: `T039`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 3
- Date: 2026-10-20
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T032](T-032_persist-process-review.md); [T037](T-037_invalidate-derived-views.md); [T038](T-038_publish-view-artifacts-atomically.md).
- Branch: `feat/t039-diff-architecture-and-processes`
- PR title: `feat(t039): diff architecture and processes`
- Primary modules: `view_diff.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T039-S01:** Compare logical IDs across compatible view schemas and report additions, removals, changes, unresolved elements and freshness changes.
2. **T039-S02:** Separate label changes from technical contract, edge and context changes. Fingerprints alone cannot establish business changes.
3. **T039-S03:** Mark incompatible contexts or different scopes incomparable to prevent false removals.
4. **T039-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T039-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T039-AC01:** Reordering inputs yields no diff.
- **T039-AC02:** Distinguish renaming from removing an integration.
- **T039-AC03:** Different production and test scopes or incompatible releases yield no misleading service removals.
- **T039-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T039-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T039-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Reordering, rename, contract change, resolved to unresolved and incompatible scopes.**

- Suggested test file: `tests/test_t039_diff_architecture_and_processes.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T039-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t039-diff-architecture-and-processes` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T039, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T039 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.

## Partial topology comparison

The candidate based on `c83c1b533d2e29c5d9ce4f646e36b971757900af` compared two
supplied T016 snapshots with matching selection and declared releases. The cloud
environment passed 214 targeted tests and seven public CLI checks on isolated
fixtures. See [change 259](../changes/259_compareServiceTopologyCaptures.md) for
AC01–AC06, limitations and review. T039 remains PARTIAL.

## Revision 2 — compare effective process review labels

2026-12-27. Main baseline `3eee721a8e9e63f3b70e045f841a51bba70b258c`. Dependent candidate base
[#329](https://github.com/p-rum/kgmaker/pull/329) at `edbce803216c22a3a4723b7bde31d686fb7cc4ce`. This amendment
requires [T032 Revision 3](T-032_persist-process-review.md#revision-3--read-a-recorded-decision-head)
for historical journal reads. Retarget to main after that prerequisite is integrated.

2026-12-28. The T032 prerequisite merged as
`6d6ce2dcb7feb33d114b07ca3853be13955351fc`. The first main integration
targeted that revision. The scoped evidence below records subsequent
integrations.

T039-S02–S05, scoped T039-AC02–AC06. Accept two explicit `ProcessView` inputs
and both decision heads. Compare effective presentation labels by target in
a separate `effective_review` record after the ordinary scope and context
checks. Revalidate each stored decision against its supplied view. Reporting
`NEEDS_REVALIDATION` preserves the technical comparison on documentary drift.
The revision covers the paired-head flags. Per-side documents and conflicts,
cross-release pairing and aggregate T039 acceptance remain separate.

[CLI example](../architecture-json-cli.md#compare-effective-t032-process-review-labels) ·
[Candidate evidence](../changes/345_comparePairedProcessReviewHeads.md).

## Revision 3 — replay per-side review evidence

2026-12-28. Scoped T039-S02–S05 and T039-AC02–AC06. Main baseline
`e7dbaa060383f348d5344e81ac67cdd218784d14` includes the recorded T032 head
reader and the original paired comparison. Each side can supply explicit JSON
arrays of its existing T030 document and conflict records. Both recorded heads
remain required. The scope and context compatibility check precedes all
supplemental file and journal reads. Current read-only T032 revalidation remains
responsible for binding the supplied data to the selected decision. Different
valid or omitted previously bound data returns `NEEDS_REVALIDATION` with no
review changes. The technical diff remains available.

The existing T032, T037 and T038 dependencies and storage contracts are unchanged.
Cross-release pairing and aggregate T039 acceptance remain separate.
[Public CLI example](../architecture-json-cli.md#compare-effective-t032-process-review-labels) ·
[Scoped local verification](../changes/354_replayPerSideProcessReviewEvidence.md).
