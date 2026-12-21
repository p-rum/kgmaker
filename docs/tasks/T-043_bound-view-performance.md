# T043 — Bound view performance

- Task ID: `T043`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Latest amendment: [2026-12-21](#revision-2--bounded-original-indexes) against `ab176ebd`.
- Date: 2026-10-20
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T017](T-017_filter-topology-scope.md); [T025](T-025_build-local-process-path.md); [T037](T-037_invalidate-derived-views.md).
- Branch: `feat/t043-bound-view-performance`
- PR title: `feat(t043): bound view performance`
- Primary modules: `tests/benchmarks`, `architecture.py`, `business_process.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T043-S01:** Generate 100 services, 10,000 bindings and a local cyclic CFG reproducibly. Record runtime, hardware and Python version.
2. **T043-S02:** Enforce node, hop, depth and diagnostic budgets before rendering. Prevent unbounded path expansion.
3. **T043-S03:** Measure cold and warm runs and peak memory. Publish a baseline with a 25% regression tolerance on the same runner without promising universal latency.
4. **T043-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T043-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

Partial S02 and S04 checks cover a limit of 256 return bindings in the separate
`data-flow` appendix and summaries of omitted IDs in all three formats. S02
also requires handling structural gaps and an aggregate byte budget.
[Verification](../changes/289_boundDataFlowReturnBindings.md).

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T043-AC01:** Outputs respect the documented budget except for explicitly bounded boundary summaries.
- **T043-AC02:** Doubling simple linear input cannot cause exponential step growth.
- **T043-AC03:** Publish benchmark parameters and measurements without changing the fixture to hide regressions.
- **T043-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T043-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T043-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Synthetic scale, dense cycle, oversized root CFG, bounded truncation and cold versus warm runs.**

- Suggested test file: `tests/test_t043_bound_view_performance.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T043-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t043-bound-view-performance` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T043, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T043 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.

## Revision 2 — Bounded original indexes

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Follow the [audit handoff](48_completeImplementationHandoff.md#real-project-audit-handoff).

### T043-S06 — Distinguish index limits from invalid input

- Depends on: T019, T043.
- Branch: `fix/t043-s06-index-limit`.
- T043-R01. A valid large workspace index must yield either a bounded catalog
  or a precise size diagnostic before source capture.

1. Reproduce the 38,219,721-byte Angular index against the 32,000,000-byte
   input cap. In `architecture_cli._preflight` preserve the typed failure from
   `_read` before handling decode and schema errors. Audit other preflight
   callers for the same exception ordering.
2. Keep the bounded read, size recheck and path controls. Report the repository
   identifier, observed bytes, allowed bytes and a safe next action in JSON
   and text. Do not expose absolute paths. If increasing capacity, measure
   peak memory first and keep a documented upper bound and cancellation.
3. Preserve separate missing, corrupt, changing and oversized outcomes.
   Maintain the existing exit contract and prior valid outputs on failure.

**T043-AC07.** A well-formed 38,219,721-byte index either produces the expected
catalog within the published budget or reports `INPUT_LIMIT` with both sizes.
Only an invalid document gets `ORIGINAL_INDEX_INVALID`. A missing consumer
inventory remains unresolved even when all provider files load successfully.

**Tests.** Extend `tests/test_t019_add_architecture_json_cli.py` and
`tests/test_t043_bound_view_performance.py`. Generate valid padded data on
demand. Check limit minus one, exact limit, plus one, malformed small JSON,
invalid graph shape, missing file, growth during read, cancellation and an
oversized second repo. Spy on capture to prove zero calls on preflight failure.
Compare existing output bytes, memory, diagnostic codes and exit status.
Retain AC01–06 and the separate rendering budget.

[Merged implementation and scoped evidence](../changes/304_distinguishOriginalIndexLimits.md) · [actual merge receipt](../changes/304_distinguishOriginalIndexLimits.md#actual-merge-receipt).
