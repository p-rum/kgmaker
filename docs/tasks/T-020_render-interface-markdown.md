# T020 — Render interface Markdown

- Task ID: `T020`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Baseline: approved draft stack over T019 `abad2e30c1a1e422392585e6073995568b82a564`. Readiness and merge require T019 and its prerequisites.
- Depends on: [T013](T-013_attach-interface-contracts.md); [T019](T-019_add-architecture-json-cli.md).
- Branch: `feat/t020-render-interface-markdown`
- PR title: `feat(t020): render interface markdown`
- Primary modules: `architecture_render.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T020-S01:** Render provided and consumed interfaces, contracts, owners and unresolved items from ViewDocument.
2. **T020-S02:** Include stable IDs and evidence links in each row. Keep diagnostics for empty results.
3. **T020-S03:** Escape Markdown pipes, backticks and newlines. Sort by service, direction, protocol and ID.
4. **T020-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T020-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T020-AC01:** Every JSON interface ID remains traceable in Markdown with unchanged status.
- **T020-AC02:** Unusual labels cannot corrupt tables or inject Markdown blocks.
- **T020-AC03:** Empty catalogs explain scope and coverage without asserting there are no integrations.
- **T020-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T020-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T020-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Golden catalog, adversarial labels, unresolved items and empty scope.**

- Suggested test file: `tests/test_t020_render_interface_markdown.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T020-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t020-render-interface-markdown` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T020, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T020 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revision 2 — renderer and CLI contract

Architecture approval covers the design and stack only.
`architecture_render.render_interface_markdown(document)` accepts exactly one
interfaces ViewDocument or schema 1 JSON mapping and returns a complete Markdown
string. Perform bounded shape, occurrence, depth and scalar checks before model
normalization, copying or serialization. No source or file reads, upstream
projection, scans, model calls, networking, databases, new identities or stores.

T020 adds `--format markdown` to architecture interfaces only. Keep JSON as
default. Use the same validated snapshot and fingerprint without reselection.
Preserve T019 capture, privacy, cancellation, broken-pipe and no-write behavior.
Finish rendering before stdout. File export is outside T020. Return 3 for
fingerprint conflicts, 0 for valid non-strict partial results, 4 for strict
incompleteness and 2 for malformed or unsupported inputs.

Use fixed headings and tables for scope, context, baseline, rules, coverage,
provided and consumed interfaces, generated and unclassified IDs, contract
bindings, unresolved items, evidence, origins, diagnostics and limits. Sort
by service, direction, protocol and ID. Show UNKNOWN explicitly. Never infer
owners from names or IDs. Separate logical identity, contract revision, release,
context, Kafka realm and group. Cold HTTP declarations cannot establish execution.
Keep regex topics distinct, preserve stale contracts and never infer compatibility
from DTO names. Preserve all technical evidence, polarity, resolution and status.

Every row cites the original ID and a generated internal SHA-256 evidence anchor.
Show unknown evidence explicitly. Avoid external links, raw attribute, schema and
prose dumps. Display only bounded public fields and identify omitted opaque data.
Preserve diagnostics for empty catalogs. Fail before output when limits are exceeded.

Use T019 privacy checks. Reject unsafe identities without renaming them. Encode
pipes, backticks, slashes, HTML and Unicode line separators so cells cannot insert
blocks, HTML, links, images or fences. Recover and verify IDs from the parsed AST.

Use dev-only markdown-it-py==3.0.0 and mdurl==0.1.2 with wheel hashes in
`tests/requirements-markdown.txt`. Enable table parsing. Prepare dependencies
outside rendering and frozen inputs. Test AST tables, headings and links, labeled
IDs, statuses and references. Distinguish real captures from protocol fixtures.
Begin with failing golden, adversarial label, empty coverage and unsupported
CLI format cases. Cover stale and unresolved evidence, identities, malformed,
oversized, cyclic and shared values, safe errors and byte-preserving failure.
Retain upstream regressions and default JSON. Require independent source review
before staging. Renderer approval alone does not authorize native or heavy runs.
