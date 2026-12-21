# T017 — Filter topology scope

- Task ID: `T017`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T016](T-016_aggregate-service-topology.md).
- Branch: `feat/t017-filter-topology-scope`
- PR title: `feat(t017): filter topology scope`
- Primary modules: `views.py`, `architecture.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Revision 2 uses T016 `f05b13b87b2b3255c4a67fde7e5279223cef4144`. Source review
does not satisfy the dependency or full-suite gates. Keep a separate branch
and PR, integrate approved dependencies and current main before readiness, and
reuse ViewDocument and T016 in `src/kgmaker/topology_filter.py` without adding
a store, resolver or catalog.

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T017-S01:** Filter the existing topology by focus service, direction (incoming, outgoing or both), max-hops and max-nodes.
2. **T017-S02:** Select neighbors deterministically. Record omitted IDs and counts in boundary objects.
3. **T017-S03:** Distinguish empty filters, missing services and exhausted node budgets. Never bridge omitted nodes with fabricated edges.
4. **T017-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T017-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T017-AC01:** Identical focus and budget give the same selection regardless of input order.
- **T017-AC02:** Truncation remains visible in data and coverage and cannot claim completeness.
- **T017-AC03:** Removing an intermediate node never creates a direct edge between neighbors.
- **T017-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T017-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T017-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Star topology, cycle, zero or invalid budget and unknown focus.**

- Suggested test file: `tests/test_t017_filter_topology_scope.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T017-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t017-filter-topology-scope` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T017, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T017 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.

## Revision 2 filtering contract

`filter_topology(topology, *, focus_service=None, direction='both', max_hops=None, max_nodes=200, relations=None, scope=None, context_ids=None)`
accepts a T016 ViewDocument or JSON. Return schema_version, rules_version,
document and filtering. No source, filesystem, capture, projector, process,
model, network or store access. Treat the snapshot as trusted local input.
Its hash establishes neither authenticity nor live checkout freshness.

Use exact service node IDs. None removes focus restrictions, an empty string
is invalid and an unknown valid ID yields an empty UNKNOWN_FOCUS result.
Allow incoming, outgoing or both. Count actual edges, including two hops through
a Kafka channel. Zero hops is valid. Require a positive integer node budget,
excluding booleans. Distinguish empty relation sets from missing focus or truncation.

None preserves all relations. An empty list selects none. Scope may only confirm
the capture. Restrict whole context tuples without shortening them or inferring
a fresh T006 selection. Empty unproven tuples cannot match everything. Preserve
context_selection and baseline separately from the filter.

Use deterministic BFS by distance then ID, or canonical ID order without focus.
Keep original eligible edges between retained endpoints only. Filtering cannot
improve resolution, freshness or evidence polarity. Count all returned nodes,
including existing boundaries. Record new cutoffs in filtering.frontier only.
Preserve omitted node and edge IDs, reasons, original interface, mapping and
release IDs, unique counts and full summary expansions. Keep detached exclusions
separate. Preserve upstream uncertainty and truncation. Omissions preclude COMPLETE.

Check cycles, depth and per-occurrence counts and sizes before normalization.
Count repeated shared values each time. Reject excessive metadata instead of
hiding IDs. Use fixed errors, preserve valid Unicode and spaces and reject
credential or userinfo IDs. Leave input, checkout and artifacts unchanged.

Start with public failing tests. Cover stars, cycles, channels, shuffled inputs,
all directions, budgets 1, 0 and bool, zero hops, unknown focus, empty relations,
foreign scope and tuples, shortcuts, remaining ambiguity, omissions, provenance,
polarity, upstream truncation, privacy, bounds and absence of I/O. Descendant
full runs require all parent test IDs and matching source, native and test inputs.
Collection or pure tests alone cannot establish full success. Follow AGENTS.md
for supplemental CI evidence.
