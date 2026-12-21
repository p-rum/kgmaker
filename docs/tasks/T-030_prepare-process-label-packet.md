# T030 — Prepare process label packet

- Task ID: `T030`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T024](T-024_discover-process-triggers.md); [T026](T-026_collapse-business-steps.md).
- Branch: `feat/t030-prepare-process-label-packet`
- PR title: `feat(t030): prepare process label packet`
- Primary modules: `process_semantics.py`, `analysis_model.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T030-S01:** Prepare a bounded packet with existing process and step IDs, evidence summary, baseline hash and allowed annotation schema.
2. **T030-S02:** Generate a candidate template without model API calls. Report token or character budget and omissions.
3. **T030-S03:** Cite documentation for meaning while grounding technical edges in source evidence.
4. **T030-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T030-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T030-AC01:** The same snapshot produces a stable packet hash and only existing target IDs.
- **T030-AC02:** Report exhausted budgets without dropping identities required for validation.
- **T030-AC03:** Preparation never invokes a model, build or semantic apply or exposes secrets and raw credentials.
- **T030-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T030-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T030-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Bounded packet, documentation conflict, unsupported language, token budget and secret sentinel.**

- Suggested test file: `tests/test_t030_prepare_process_label_packet.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T030-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t030-prepare-process-label-packet` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T030, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T030 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revision 2 — pure packet preparation and budgets

`prepare_process_label_packet(process, *, documents=(), conflicts=(), token_budget=8000, char_budget=32000)`
returns only packet and candidate_template. Accept a ProcessView or its JSON.
Check cycles, depth, counts and size before copying, encoding or validating the
model. Reject invalid input without echoing its contents. No I/O, native compiler,
feature preparation, application or CLI behavior belongs to T030.

Preserve process and revision, definition, technical and content fingerprints,
original baseline, scope, selection, sorted process, step and transition targets,
source and evidence references, entry, exit, outcomes, minimal typed topology,
status and coverage. Hash the canonical ProcessView excluding generation time.
Preserve ordered collapse expansions in that fingerprint without sorting or
exporting them. Never inherit approval or meaning.

Omit raw labels, descriptions, conditions, source, configuration, annotation,
proof and document text. Record omissions by safe reference, fixed reason and
original content hash. Preserve bounded Unicode IDs, spaces and punctuation.
Reject required IDs with controls, formatting characters, recognizable credentials,
URI payloads or credential keys in selection. Never rename unsafe IDs. Syntax
cannot establish producer identity or detect all secrets in opaque tokens.

Support service-to-context lists, explicit selection rows and inventory objects
containing services with scope, status and contexts. Preserve identity and order.
Hash the full selection separately. Replace coverage and diagnostics prose with
binding hashes and omissions. Reject unknown shapes.

Captured documents require ref, format (HTML, MARKDOWN, TEXT or STRUCTURED),
SHA-256 content_hash, scope, context_ids and selection_provenance. Verify optional
content against the hash. Otherwise mark SUPPLIED_NOT_REVERIFIED. Provenance
requires capture_id and source_ref with optional matching context_ids. Require
a known technical or captured document reference. No discovery or Confluence I/O.
Keep document reference, hash, scope and contexts mandatory. Optional format and
provenance summaries are deterministic and atomic. Accept only explicit conflicts
with document_ref, target_id, source_refs and status CONFLICT or UNKNOWN in the
same selection. Preserve them for review without inferring meaning. Without
claims comparison is NOT_EVALUATED.

Estimate tokens as the ceiling of canonical UTF-8 bytes divided by four. Count
Unicode characters separately. Include packet, template, schema, fixed hash,
omissions, padding and cost fields. Iterate numeric widths to a stable fixed
point. Count status_padding so overflow flags cannot oscillate. Distinguish
mandatory and actual cost. Reject booleans, nonintegers and out-of-range budgets.
Report mandatory soft overflow without losing identity or coverage. Include whole
optional summaries or BUDGET omissions. Hard limits always fail without output.

Start with empty annotations, packet hash and schema derived from
process_model.ANNOTATION_FIELDS. Allow existing targets, label, description,
source_refs, grouping_proposal and fixed PROPOSED status only. Keep compiler
references separate from allowed citation sources. No new edges, conditions,
outcomes, availability or approvals. T031 validates separately. Test collapse,
ordering, timestamps, drift, tiny and exact budgets, Unicode, cycles, shared
inputs, depth, size, sensitive sentinels, mixed scopes, unsupported and truncated
inputs, no I/O, immutability and safe errors.
