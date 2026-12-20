# T010 — Catalog HTTP providers

- Task ID: `T010`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-03
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T008](T-008_project-service-inventory.md); [T009](T-009_propagate-view-evidence.md).
- Branch: `feat/t010-catalog-http-providers`
- PR title: `feat(t010): catalog http providers`
- Primary modules: `domain.py`, `framework.py`, `interfaces.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T010-S01:** Project existing Spring and Ktor endpoints and documented OpenAPI declarations into InterfaceView.
2. **T010-S02:** Identify by service realm, method, normalized route and contract variant. Preserve original route and source handler IDs.
3. **T010-S03:** Distinguish contract declarations, framework-derived registration and runtime observation. Expose unresolved placeholders.
4. **T010-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T010-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T010-AC01:** The same route in two services yields two interfaces.
- **T010-AC02:** An OpenAPI declaration alone establishes neither implementation nor deployment.
- **T010-AC03:** Class and method routes and unresolved placeholders retain sources without fabricated URLs.
- **T010-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T010-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T010-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Two POST /orders endpoints, overload and route variants, contract-only input and dynamic prefix.**

- Suggested test file: `tests/test_t010_catalog_http_providers.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T010-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t010-catalog-http-providers` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T010, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T010 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.

## Revize2 — kolize normalizovaných variant

AC03–05 zahrnují různé skutečné registrace se stejnou normalizovanou route,
contract SHA a lokátorem (OpenAPI JSON bez source line). Projektuj jeden
AMBIGUOUS objekt na původním logical/variant ID se všemi candidate attrs,
original routes/IDs a provenance; konfliktní scalar route/variant fields jsou
None. Nikdy nevybírej první operaci ani netvrď absenci endpointu. Zachovej
samostatné service/method/context varianty, nekolidující IDs i slabší evidence.
Odpovídající service edge má také AMBIGUOUS status a union proof refs.
Legacy graph/model se nemění; rule identity se aktualizuje pro nový výsledek.
Čisté JSON/YAML, přesné duplicity, pořadí vstupů a nezměněné sourozenecké objekty
mají samostatné regrese. Jiný YAML lokátor nadále zachovává své původní variant ID;
nejde o validátor celé OpenAPI specifikace ani runtime route resolver.
