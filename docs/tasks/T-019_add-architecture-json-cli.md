# T019 — Add architecture JSON CLI

- Task ID: `T019`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T010](T-010_catalog-http-providers.md); [T011](T-011_catalog-http-consumers.md); [T012](T-012_catalog-kafka-interfaces.md); [T013](T-013_attach-interface-contracts.md); [T017](T-017_filter-topology-scope.md); [T018](T-018_explain-view-elements.md).
- Branch: `feat/t019-add-architecture-json-cli`
- PR title: `feat(t019): add architecture json cli`
- Primary modules: `cli.py`, `architecture_cli.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T019-S01:** Provide architecture interfaces, topology and explain under the shared CLI contract.
2. **T019-S02:** Validate root, workspace, context selection and format. Keep stdout machine-readable with diagnostics in the model or stderr.
3. **T019-S03:** Avoid implicit scans and builds. Give actionable errors for missing indexes. Preserve graph view and flow render.
4. **T019-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T019-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T019-AC01:** Each supported command returns valid ViewDocument or ExplainDocument JSON.
- **T019-AC02:** Return 4 for strict PARTIAL, 2 for invalid input and 0 for complete success.
- **T019-AC03:** Commands and errors preserve source and store without starting the application or package manager.
- **T019-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T019-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T019-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **CLI subprocess harness, invalid context, missing index, strict partial and legacy CLI.**

- Suggested test file: `tests/test_t019_add_architecture_json_cli.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T019-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t019-add-architecture-json-cli` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T019, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T019 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revision 2 — snapshot JSON CLI

The approved `/workspace/t019-architecture-brief.md` used T018 `2992188` over
T017 `f22` and T016 `806`. Retain final dependency and full verification gates.
This specification covers JSON. See [current commands](../architecture-json-cli.md)
for later format, comparison and export additions.

Default to snapshot replay without scanner or current source access. For explicit
`--capture-local` use existing local parser APIs, preflight required public indexes
before capture and fail with actionable exit 2 on missing or corrupt indexes.
Never fall back to scan, build or inspection. Root is a coordinator or input path.
Do not infer a workspace from a directory. Route architecture before the generic
workspace handler. Preserve legacy graph and flow commands. Hide raw parser tokens.

### Interfaces

Select http-providers, http-consumers or kafka with `--catalog`. Supply either
`--interface-capture FILE` or `--workspace FILE --capture-local`. The exact W07
bundle contains schema_version 1, rules_version architecture-interface-inputs-1,
public declarative workspace without private root or repository fields, public
graph and W07 captured object. It transports the tuple without authenticating it.
Validate graph, workspace, selection and canonical documents with W07. Choose
the unchanged role ViewDocument by published view_id. Local capture shares one
workspace, snapshot and coverage tuple with W07 and T013. Never export the
underlying graph or manifest root to stdout.

### Topology

Accept a T016 envelope via `--capture-snapshot FILE` or explicit local workspace
capture. Run aggregate_service_topology then filter_topology. AC01 permits
the complete versioned T017 envelope including document, filtering, omitted IDs
and frontier. Use an exact service node ID for focus. Preserve T017 semantics
for direction, hop and node limits, relations and context filtering. Never reconnect
omitted nodes or resolve a candidate by hiding siblings.

### Explanation

Require `--snapshot FILE --capture-snapshot FILE --element ID` for topology.
Rederive T016 or the full T017 envelope through T018. Optional `--graph-snapshot`
must match the original public graph. Missing graphs cannot supply locators.
Accept an existing `--source-status` capture or explicitly use `--check-source`
with workspace and graph snapshot. Derive reference IDs from the original report.
Default to NOT_CHECKED. Source checks cannot refresh execution or compiler evidence.

For canonical exported processes use `--process-view FILE --element ID`. Validate
the requested whole-view fingerprint and return occurrence evidence with source
NOT_CHECKED. Reject topology snapshot, graph, source-status, check-source, workspace
and context-selection options. Scope asserts the supplied scope. Strict mode returns
4 on view or occurrence truncation and preserves both flags.
[Process checks](../changes/290_explainSuppliedProcessView.md).

### Selection, errors and verification

Snapshot scope and selection assert captured values. Local scope defaults to
production. Selection JSON contains only schema_version 1 and contexts with
service_id, repo_id, module and context_id. Reject duplicate tuples and unknown
or mistyped fields. Empty contexts mean no explicit pins. Preserve the difference
between requested and actual selections. Never guess a module or repository.

Bound input before decoding and reject duplicate keys, NaN, invalid Unicode,
excessive depth, cycles, sharing, links, nonregular files and URLs. Validate and
serialize before emitting one JSON document and newline. Keep progress, errors,
credentials, raw paths and tracebacks off stdout. Return 0 for valid non-strict
results, 2 for invalid inputs or missing indexes, 3 for fingerprint or capture
conflict, 4 with data for strict incompleteness and 130 on cancellation.
Check expected fingerprint against final content or the original explained view.
Preserve historical baselines. Cancellation before emission leaves stdout empty.
Handle broken pipes without a second document. Mid-write interruption may leave
a partial stream. No files or caches in this original contract. Only explicit
provider reads may use read-only Git with optional locks disabled.

Test public subprocesses across commands, statuses, privacy, missing indexes,
snapshot assertions, source checks, cancellation, broken pipes, immutability and
legacy CLI compatibility. Follow T010–T018 regressions with independent review
and full checks on the combined SHA covering all parent IDs, runtime, global,
test and native inputs. No separate native build solely for T019.
