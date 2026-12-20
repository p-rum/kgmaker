# T031 — Validate process annotations

- Task ID: `T031`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T023](T-023_define-business-process-model.md); [T030](T-030_prepare-process-label-packet.md).
- Branch: `feat/t031-validate-process-annotations`
- PR title: `feat(t031): validate process annotations`
- Primary modules: `process_semantics.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T031-S01:** Validate labels, descriptions, grouping proposals and business outcomes against packet hash, targets and evidence.
2. **T031-S02:** Reject additional technical fields and prevent agent changes to edges, conditions or availability.
3. **T031-S03:** Keep validation read-only. Allow PENDING or CONFLICT and reject stale packets.
4. **T031-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T031-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T031-AC01:** Reject invented steps and mismatched packet hashes without writes.
- **T031-AC02:** Renaming a business step preserves all technical properties.
- **T031-AC03:** Documentation conflicts remain review items without overriding implementation.
- **T031-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T031-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T031-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Forged target, stale packet, extra technical fields, valid Czech labels and contradiction.**

- Suggested test file: `tests/test_t031_validate_process_annotations.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T031-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t031-validate-process-annotations` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T031, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T031 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revision 2 — annotation validation reports

The original baseline was T030 `070e709` on main `deb3691`. Source approval
alone did not establish full validation. Extend process_semantics.py while
preserving T030 functions, imports, constants and all 47 tests. No new worker.

`validate_process_annotations(process, packet, candidate, *, documents=(), conflicts=())`
is pure. No provider, Git, model, apply or store calls. For expected invalid
inputs return valid=false, validation_status=REJECTED, empty annotations and
fixed nonsecret codes. Include cycles, oversize, unsafe IDs, malformed process
or documents, stale or forged packets, unknown fields and invalid proposals.
Do not mask unexpected programming failures. Valid results use valid=true,
VALID, normalized PROPOSED annotations and PENDING or CONFLICT review.
Validation neither approves nor changes or publishes a view.

Check occurrence, depth, text and JSON bounds before copying. Rebuild the full
T030 packet using current inputs and validated original budgets. Match canonical
content, version, rule, hash, schema, allowed IDs, coverage and input binding.
Accept only packet schema 1 and T030 rule 1. This establishes consistency, not
physical freshness or authenticity of entirely replaced inputs.

Require exactly integer schema_version 1, packet_hash and an annotations list
with at most 256 records. IDs must be unique, nonempty, safe and disjoint from
technical and process targets. Allow only derived schema fields and PROPOSED.
Nonempty labels and descriptions are limited to 512 and 4,096 Unicode characters
respectively. Reject recognized credentials, URI and control payloads without
echo. Allow newline and tab in descriptions. Arbitrary secrets cannot always
be recognized.

Require at least one of label, description and grouping. Preserve unique allowed
source references including explicit document references. Empty citations remain
PENDING. Group only existing unique step IDs in nonempty groups. Address outcomes
through existing target IDs. Reject new outcomes, nodes, edges, conditions,
availability, context, scope or confidence.

Sort by annotation ID and normalize references and group members as sets.
Keep text unchanged. Preserve competing values for the same target field as
CONFLICT. Complementary fields imply no contradiction. Reject even identical
duplicate IDs. Grouping cannot certify a T026 region or change topology or order.

Preserve document and code CONFLICT or UNKNOWN in review_items. Comparison stays
NOT_EVALUATED. Return only verified bindings, technical hashes, status, uncertainty,
proposals and fixed diagnostics or review items. Never echo an unverified packet
hash. After candidate failure only a verified current binding may remain.
Preserve all inputs, source view and technical fingerprints. T032 decision storage
and T034 CLI behavior belong to separate tasks.
