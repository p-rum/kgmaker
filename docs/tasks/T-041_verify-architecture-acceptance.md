# T041 — Verify architecture acceptance

- Task ID: `T041`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 1
- Date: 2026-10-20
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T020](T-020_render-interface-markdown.md); [T021](T-021_render-topology-mermaid.md); [T022](T-022_render-topology-markdown.md); [T038](T-038_publish-view-artifacts-atomically.md).
- Branch: `feat/t041-verify-architecture-acceptance`
- PR title: `feat(t041): verify architecture acceptance`
- Primary modules: `tests/fixtures`, `tests`, `CI rendering job`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T041-S01:** Create a representative fixture with two services in a monorepo, a separate consumer repository, an external system, two broker realms and a database.
2. **T041-S02:** Connect real supported extraction or workers to catalog, topology, explanation and export. A mock graph alone is insufficient.
3. **T041-S03:** Verify exact expected edges, negative relationships, no implicit execution and golden formats.
4. **T041-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T041-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T041-AC01:** Identical routes or topics across realms remain separate and DTOs cannot become services.
- **T041-AC02:** Each expected edge cites its source and each intentionally missing link has a diagnostic.
- **T041-AC03:** Record actual core, worker and render gate outcomes. Missing tools cannot count as passing.
- **T041-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T041-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T041-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Source-to-view integration, incorrect release, missing checkout, test isolation and regression suite.**

- Suggested test file: `tests/test_t041_verify_architecture_acceptance.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T041-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Missing checkout verification

`test_pinned_kafka_architecture_pipeline` exercises S03 and S04 after native
capture and export. Distinguish rejected recapture without the original,
unchanged snapshot reads and missing source detected by explicit availability
checks. This covers parts of AC02, AC04 and AC05. This missing-checkout run did not perform the full acceptance matrix.
[Verification](../changes/286_verifyMissingKafkaCheckout.md). See the [public edge explanation and acceptance matrix](../changes/353_verifyCapturedTopologyEdgeExplanations.md) for the later scoped work.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t041-verify-architecture-acceptance` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T041, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T041 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.
