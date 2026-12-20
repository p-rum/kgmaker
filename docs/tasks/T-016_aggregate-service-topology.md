# T016 — Aggregate service topology

- Task ID: `T016`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T014](T-014_bind-remote-interfaces.md); [T015](T-015_project-data-resources.md).
- Branch: `feat/t016-aggregate-service-topology`
- PR title: `feat(t016): aggregate service topology`
- Primary modules: `architecture.py`, `views.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T016-S01:** Aggregate interface bindings to services, resources and channels by relation and realm.
2. **T016-S02:** Summarize multiple HTTP calls with their original interface IDs. Keep protocols and directions separate.
3. **T016-S03:** Model Kafka through channels to preserve multiple consumers and exclude DTO and enum centrality.
4. **T016-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T016-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T016-AC01:** Expand each summary edge to the exact original interface set.
- **T016-AC02:** Publish and consume operations remain distinct from synchronous service calls.
- **T016-AC03:** A widely used enum leaves topology unchanged.
- **T016-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T016-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T016-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Fan-out, parallel HTTP and Kafka, multiple endpoints and enum noise.**

- Suggested test file: `tests/test_t016_aggregate_service_topology.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T016-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t016-aggregate-service-topology` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T016, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T016 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revision 2 — single capture and pure aggregation

The approved design B in `/workspace/t016-architecture-brief.md` used T014
`09d1a93`, W07 `5b39` and main `3bef` with T015/W08. Retain upstream APIs,
independent review and actual and full test requirements.

`capture_topology_inputs(manifest, *, scope='production', selected_contexts=None)`
is the only I/O phase. Use load_workspace and snapshot_workspace with persist_cache
disabled. Share one workspace, graph, source coverage and selection across T015,
W07 and T014. Pass W07 canonical_interfaces and capture directly to T014. Repeat
load and snapshot checks for manifest, source, schema, graph and coverage. Reject
drift without replacing hashes. No inspection, build, database, model or writes.
Migration replay cannot establish runtime behavior.

Bind workspace ID, raw manifest SHA, declaration, graph, complete coverage,
requested scope and selectors, actual inventory selection, W07 capture and
selection and original T014/T015 documents and fingerprints. Match T014 to W07
selection and all three W07 interface selections to T015. Compare only equivalent
baselines. The digest checks consistency without authenticating replacement JSON.
Require input_binding.coverage_fingerprint to equal W07 remote_selection.source_coverage_fingerprint
before T014 projection and pure aggregation even when outer hashes are recomputed.

`aggregate_service_topology(captured) -> ViewDocument` uses no loader, projector,
snapshot, private proof, filesystem, network, process or model. Bound inputs before
copies, JSON and validation. Check versions, schema, safe IDs, complete fingerprints,
scope, selection and baselines. An expected ID cannot prove live freshness. Return
fixed nonsecret errors and preserve inputs.

Aggregate existing services, resources and typed remote claims only. Key HTTP
summaries by service pair, relation, direction, scope, context, contract and
release. Expand exact interface, mapping, release and input-edge IDs. Key channels
by workspace, explicit broker realm and exact topic. Separate publication, consumption,
groups and origins. Keep unknown realms and patterns distinct. Treat missing or
ambiguous ownership and mapping as boundaries. Never resolve incomplete sets by name.
For T012 plain Kafka service IDs and HTTP catalog IDs, use explicit selected
release.service_id mapping and exact interface and owner equality.

Preserve original evidence partitions, scope, contexts, UNKNOWN remote freshness and
CAPTURE_TIME_ONLY. SOURCE_ONLY cannot establish resolved symbols or execution.
Keep deployment, payload, delivery and runtime unknown or unobserved. Respect
upstream coverage. Export typed summaries and safe references only. Reject sensitive
IDs and hard-limit overflow without renaming, dropping candidates or losing Unicode
and spaces.

Test reversible HTTP expansion, Kafka groups, fan-out and realms, parallel protocols,
enum noise, incomplete and contradictory evidence, tampering, malformed versions,
privacy, bounds, no I/O and immutability. Vary manifest, source and schema during
capture. Accept different valid upstream baselines. Reproject reviewed W07 captures
without claiming native execution. Require source approval and all parent IDs plus
matching runtime, global, test, native and receipt evidence for descendant full runs.
