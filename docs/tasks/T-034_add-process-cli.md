# T034 — Add process CLI

- Task ID: `T034`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-26
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T027](T-027_cross-http-process-boundary.md); [T028](T-028_cross-async-process-boundary.md); [T029](T-029_project-process-failures.md); [T030](T-030_prepare-process-label-packet.md); [T031](T-031_validate-process-annotations.md); [T032](T-032_persist-process-review.md); [T033](T-033_catalog-business-processes.md).
- Branch: `feat/t034-add-process-cli`
- PR title: `feat(t034): add process cli`
- Primary modules: `cli.py`, `process_cli.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

Revision 2 allows incremental read-only T034-S01/S02 delivery using T019 workspace
pins and T023–T025 local models. The initial T034-AC01 subset used an explicit
workspace and exact `--entry` or `--process` with `--process-view`. Supplied views
are checked in full against the same provider. T034-S03 also accepts a deterministic
current revision 1 catalog process_id for the same scope and pins. Stored revision
lookup is separate.

See [list](../process-paths.md#read-only-process-list-t034),
[prepare and validate](../process-paths.md#prepare-and-validate-supplied-process-files-t034),
[apply](../process-paths.md#apply-supplied-process-files-t034) and
[review](../process-paths.md#review-supplied-process-files-t034).
Broader T034-AC02 verification and direct Markdown output remain open.
`process render --format mermaid` uses the same validated view as JSON.
[Mermaid CLI](../changes/285_renderCurrentProcessMermaid.md) ·
[Render contract](../process-paths.md#read-only-process-render-t034) ·
[Scope](../changes/193_renderLocalProcess.md) · [Current ID](../changes/236_renderCurrentProcessId.md).

## Implementation steps

1. **T034-S01:** Provide process list, render, prepare, validate, apply and review under the shared CLI contract.
2. **T034-S02:** Keep reads and validation free of writes. Require explicit files, packet or revision and hash checks for apply and review.
3. **T034-S03:** Accept either entry or process ID for rendering. Share workspace and context selection with architecture commands.
4. **T034-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T034-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T034-AC01:** Both entry and stored ID rendering use ProcessView.
- **T034-AC02:** Invalid apply or review preserves state and returns 2 or 3 according to the error.
- **T034-AC03:** Preserve legacy flow render --view process behavior independently of the new CLI.
- **T034-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T034-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T034-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **CLI round trip, missing selection, stale revision, invalid candidate and legacy flow command.**

- Suggested test file: `tests/test_t034_add_process_cli.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T034-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t034-add-process-cli` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T034, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T034 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.
