# T018 — Explain view elements

- Task ID: `T018`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T009](T-009_propagate-view-evidence.md); [T016](T-016_aggregate-service-topology.md).
- Branch: `feat/t018-explain-view-elements`
- PR title: `feat(t018): explain view elements`
- Primary modules: `architecture.py`, `graph_provider.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T018-S01:** Implement explain(view_id, element_id) through original_ids and evidence_refs down to repository, path, range and hash.
2. **T018-S02:** Include contexts, aggregation rule version and reasons for UNKNOWN or PARTIAL.
3. **T018-S03:** Keep reads local and immutable. Flag unavailable or stale sources without substituting a different snapshot.
4. **T018-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T018-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T018-AC01:** Each nonempty aggregate edge exposes underlying IDs or an explicit unavailable boundary.
- **T018-AC02:** Missing ranges produce no invented line numbers.
- **T018-AC03:** Stale explanations retain the original fingerprint and a freshness warning.
- **T018-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T018-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T018-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Multiple repositories, deleted file, unknown element and aggregate edge.**

- Suggested test file: `tests/test_t018_explain_view_elements.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T018-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t018-explain-view-elements` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T018, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T018 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Supplied process explanations

`explain_process_element(view, element_id)` finds an exact step or transition in
a supplied ProcessView. Preserve identity, revision, fingerprints, scope, contexts,
coverage and occurrence evidence. Use the same captured locator as Markdown.
Source status stays NOT_CHECKED. [Verification](../changes/290_explainSuppliedProcessView.md).

## Revision 2 — snapshot explanation and confined source checks

The approved `/workspace/t018-architecture-brief.md` includes optional explicit
source checks for stale and deleted inputs. Baseline T017 `f22a698` over T016
and T014, with T009/T016 and optional filtering. Keep current T012/T013/W07
integration and actual/full checks separate from architecture approval.

`explain_view_element(view, element_id, *, captured, graph=None, filtering=None, source_status=None)`
is pure. Rederive topology with T016. Reapply canonical T017 criteria and require
the entire filtered envelope to match. Resolve both IDs only within this snapshot.
Return UNKNOWN_ELEMENT for missing elements. Frontier metadata creates no target.

Expand immutable interface, mapping, release, input-edge, binding and evidence IDs.
Preserve SUPPORTING, CONTRADICTING and UNKNOWN partitions, evidence kind, freshness,
scope, context tuple, realm, group and rule versions. Omissions, truncation and
conflicts cannot establish unique, current or observed facts. Export safe references
and typed metadata without raw source, configuration, SQL, schema or proof text.

Match the public graph to captured.input_binding.graph_fingerprint. Without a
canonical locator return SOURCE_LOCATOR_UNAVAILABLE. Never repair missing origins
from private or newer stores. Require matching node, symbol or site, context,
scope, repository and path, with identical graph, context and captured source
hashes. Unbound legacy data remains reference-only UNKNOWN. Missing range, line
or column fields remain null.

`capture_explanation_source_status(workspace, graph, *, captured, reference_ids)`
performs separate explicit I/O. Derive references from the bound graph, context
and hashes. Verify the declared workspace, manifest, fingerprint and repository
roots before bounded safe_path reads. Reject symlinks, traversal, absolute and
foreign paths without echoing them. Return original locators, hashes and current
status bound to the capture. Never export excerpts or launch external services.

Without checks report NOT_CHECKED. CONTENT_MATCH applies only to the file read.
Preserve stale compiler state and UNKNOWN/CAPTURE_TIME_ONLY remote mappings.
SOURCE_STALE separates original and current hashes. Missing or unavailable sources
do not establish absence. Preserve all original fingerprints. Never auto-publish.

Enforce version, schema, cycle, depth, sharing, occurrence, string and fan-out
limits before copies. Reject report overflow without truncating references.
Use fixed safe errors, preserve Unicode and spaces and reject unsafe required IDs.
Test cross-repository expansion, missing ranges, unknown IDs, missing graphs,
actual file changes and deletion, input tampering, foreign paths and contexts,
proof buckets, symlinks, limits, privacy, no implicit I/O and immutability.
Run T016/T017/T014/W07/View/T009 regressions before independent review. Heavy
runs require approval and complete parent IDs, runtime, global, native and test
receipts. Reprojection alone cannot establish a fresh compiler run.
