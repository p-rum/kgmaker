# T008 — Project service inventory

- Task ID: `T008`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-03
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T006](T-006_select-service-contexts.md); [T007](T-007_define-service-ownership.md).
- Branch: `feat/t008-project-service-inventory`
- PR title: `feat(t008): project service inventory`
- Primary modules: `architecture.py`, `workspace.py`, `views.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T008-S01:** Build a pure ServiceView from verified ownership and provider snapshots.
2. **T008-S02:** Keep repository-qualified IDs, scope, context and provenance. Exclude test services from production.
3. **T008-S03:** Preserve explicitly declared external systems without checkouts and mark internals UNKNOWN. Use configuration as evidence only.
4. **T008-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T008-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T008-AC01:** Production excludes fixture services and arbitrary @Service beans.
- **T008-AC02:** A missing checkout preserves the external declaration without inventing internal endpoints.
- **T008-AC03:** Changing display labels preserves service IDs for the same snapshot.
- **T008-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T008-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T008-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Internal and external systems, test scope, renamed label and unavailable repository.**

- Suggested test file: `tests/test_t008_project_service_inventory.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T008-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t008-project-service-inventory` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T008, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T008 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.

## Revision 2 — separate derived declarations from service sources (T008-S06–S08)

Specification baseline `8afabe7c5056b9ec45e04f1f8fcf3470d18f4c98`. A mixed Kafka
snapshot included a cross-repository contract in a derived context's source_files.
The ownership walk rejected this path. Preserve T007's strict foreign-source rule.

- **T008-S06:** Apply shared T006/T008 classification before ownership. Require the
  actual producer contract. Prefix and SOURCE_ONLY alone are insufficient.
  Preserve original source and compiler contexts.
- **T008-S07:** Retain canonical derived declarations in the full graph and proofs
  for downstream catalogs. Exclude them from service sources and compiler candidates.
  Diagnose malformed or unknown claims without fallback. Separate role validity
  from freshness of older unselected inputs without private compiler replay.
- **T008-S08:** Preserve source coverage, legacy SOURCE_ONLY, repository-qualified
  ownership, scope, hashes and explicit pins. Failures leave the graph, workspace
  and previous valid artifact intact.
- **T008-AC07:** Public mixed and configuration-only Kafka snapshots pass inventory
  without foreign-path errors or promoting derived inputs to compiler proof.
- **T008-AC08:** Preserve PARTIAL/UNKNOWN and stable service IDs across legacy,
  production and test inputs. Reject actual foreign sources.
- **T008-AC09:** Fail closed on prefix-only or mode-only claims, unknown roles and
  versions, malformed identities, manifest bindings, repository, module, scope,
  captured hashes, paths or foreign selectors. Preserve inputs, cache and store.

Exercise T006/T008 and T010/T011/T015/T016 over the full original graph. Keep real
mixed captures separate from synthetic and configuration-only fixtures. No new
compiler build, parser or availability promotion.
