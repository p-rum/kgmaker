# T035 — Render business process Mermaid

- Task ID: `T035`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-26
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T026](T-026_collapse-business-steps.md); [T027](T-027_cross-http-process-boundary.md); [T028](T-028_cross-async-process-boundary.md); [T029](T-029_project-process-failures.md); [T034](T-034_add-process-cli.md).
- Branch: `feat/t035-render-business-process-mermaid`
- PR title: `feat(t035): render business process mermaid`
- Primary modules: `process_render.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

Revision 2 defines a pure Python projection of a supplied typed ProcessView.
T035-S01 through S03 cover technical labels, directed node and edge occurrences,
explicit owners, coverage and original evidence. Tests cover AC01 and AC03–AC05
within this scope. The T034 CLI uses the same technical renderer and verifies
occurrences and mapping. Approved labels and broader explanation are separate.
[Python API](../process-paths.md#mermaid-for-a-supplied-processview-t035) ·
[Mermaid CLI](../changes/285_renderCurrentProcessMermaid.md).

## Implementation steps

1. **T035-S01:** Render steps and decisions as a flowchart with service swimlanes and explicit asynchronous and external boundaries.
2. **T035-S02:** Show conditions, failures and loops without imposing global order on sibling branches.
3. **T035-S03:** Reuse safe escaping and stable IDs from the architecture renderer. Preserve the legend for omissions and partial coverage.
4. **T035-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T035-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T035-AC01:** Alternatives, fan-out and retries remain consistent with ProcessView.
- **T035-AC02:** Approved labels leave the technical edges unchanged.
- **T035-AC03:** Mermaid accepts the diagram and all rendered IDs link to origins and explanations.
- **T035-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T035-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T035-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Parser and golden output, branching, retry and DLT, two lanes, unsafe label and truncation.**

- Suggested test file: `tests/test_t035_render_business_process_mermaid.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T035-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t035-render-business-process-mermaid` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T035, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T035 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.
