# T014 — Bind remote interfaces

- Task ID: `T014`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T013](T-013_attach-interface-contracts.md); `T003-S07-W07` (verify upstream contract and acceptance before starting).
- Branch: `feat/t014-bind-remote-interfaces`
- PR title: `feat(t014): bind remote interfaces`
- Primary modules: `workspace.py`, `interfaces.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T014-S01:** Project T003-S07-W07 service, contract and release mappings onto remote edges.
2. **T014-S02:** Distinguish HTTP request/response from asynchronous publish/subscribe. Never type a remote edge as a JVM call.
3. **T014-S03:** Retain all compatible candidates and leave the target unresolved when mapping is absent.
4. **T014-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T014-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T014-AC01:** Identical URLs across unrelated services cannot confirm a connection.
- **T014-AC02:** Mismatched releases or contracts prevent confirmed remote transitions.
- **T014-AC03:** HTTP and Kafka transitions retain their binding evidence and distinct semantics.
- **T014-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T014-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T014-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Duplicate URL, incompatible release, two candidates and a valid mapping.**

- Suggested test file: `tests/test_t014_bind_remote_interfaces.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T014-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t014-bind-remote-interfaces` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T014, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T014 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revision 2 — pure projection over W07

The approved stack used W07 `5b39ec4` on T013 `f43c9e0` and
`/workspace/t014-architecture-brief.md`. Actual and full upstream tests and
current main integration remain independent readiness checks.

`project_remote_interfaces(workspace, graph, interfaces, *, captured, scope='production', selected_contexts=None) -> ViewDocument`
calls W07 resolve_remote_mappings with those same inputs. Reject caller reports
as substitutes. No second resolver, capture, upstream projection, source I/O,
compiler, model, persistence or apply. Project static declarations into topology.

Preserve endpoint variant, service and evidence IDs. Namespace new binding and
boundary IDs by workspace, source release and rule content. Candidate edges
distinguish mapping, target variant and release, transport and context tuple.
Keep HTTP request and response distinct from async Kafka publication and
subscription. Neither represents calls, dispatch or CFG. Mapping declarations
are SOURCE_ONLY with UNKNOWN polarity. Preserve endpoint proof strength and
separate HTTP client EXPECTATION from provider BOUND_DECLARATION.

Keep the full candidate set, unresolved_mapping_ids, reasons, scope and contexts.
Never resolve AMBIGUOUS or incomplete sets as unique. Expose boundaries for
unmapped sources and unresolved selectors. Partial catalogs cannot prove absence.
Keep endpoint freshness. Derived freshness is UNKNOWN with CAPTURE_TIME_ONLY and
captured fingerprints. Overall coverage remains PARTIAL or UNKNOWN. Runtime and
delivery are NOT_OBSERVED. Payload, deployment, availability and unsupported
Kotlin HTTP remain UNKNOWN.

Bound input before copying or validation. Reject unsafe credential, control or URI
IDs, cycles, excessive depth, sharing or fan-out and malformed input with fixed
nonsecret errors. Export no raw source, configuration, schema or proof prose.
Fail before publication without truncation or arbitrary selection. Preserve inputs.

Start with failing public tests for duplicate URLs, explicit, missing and incompatible
pairs, HTTP and Kafka semantics, incomplete ambiguity, foreign, stale and altered
captures, no I/O, privacy, limits, immutability and proof polarity. Reproject W07
captures read-only with matching source, native and selection provenance. No new
native build solely for T014. Require independent source review before heavy tests.
Descendant runs need all parent test IDs and byte, AST, global, native and artifact
receipts. Record actual results in README, guides, matrices and note 93. Exclude
T027 continuation and live calls.
