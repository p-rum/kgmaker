# T006 — Select service contexts

- Task ID: `T006`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-03
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T005](T-005_add-view-model.md); `T003-S02` (verify upstream contract and acceptance before starting).
- Branch: `feat/t006-select-service-contexts`
- PR title: `feat(t006): select service contexts`
- Primary modules: `graph_provider.py`, `views.py`, `workspace.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T006-S01:** Map service, repository and module to an explicit context ID and fingerprint in context_selection.
2. **T006-S02:** Check scope, freshness and declared release/environment compatibility. Require an explicit selection for multiple variants.
3. **T006-S03:** Label SOURCE_ONLY coverage and avoid inferring deployment compatibility from profile names.
4. **T006-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T006-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T006-AC01:** Two services can use distinct fresh contexts without mixing module variants.
- **T006-AC02:** Ambiguous or stale contexts return a specific diagnostic and available choices or next command.
- **T006-AC03:** Neither success nor failure runs compilers or builds or mutates the stored graph.
- **T006-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T006-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T006-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Two services and profiles, missing selection, stale classpath and SOURCE_ONLY.**

- Suggested test file: `tests/test_t006_select_service_contexts.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T006-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t006-select-service-contexts` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T006, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T006 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.

## Revize 2 — role kontextu před výběrem (T006-S06–S08)

Výslovný stack baseline `8afabe7c5056b9ec45e04f1f8fcf3470d18f4c98`, navazující na
Kafka rev2; tato revize je SPECIFICATION, nikoli tvrzení hotové opravy. Sdílený
klasifikátor rozlišuje skutečný source/compiler kontext od kanonického
producer-owned workspace-derived kontextu před ownership a compiler selection.
Samotný prefix ID, SOURCE_ONLY ani přítomnost analyzer_version není authority.

- **T006-S06:** Reuse přesného producer kontraktu (známá verze, explicitní
  manifest binding, repo/module/source_set/scope, captured input identity, digest
  kontextu a původní selected compiler realm). Role validity není current source
  freshness; historický nevybraný derived kontext nesmí vyžadovat private compiler
  replay ani build jen pro určení role.
- **T006-S07:** Derived/unknown role není kandidát compiler výběru. Explicitní
  selector na derived nebo malformed/unknown claim vrací řízenou diagnostiku
  nebo strukturovanou selection chybu; nikdy source ownership fallback.
  Obyčejný legacy SOURCE_ONLY bez nového markeru zachovává dosavadní coverage.
- **T006-S08:** Zachovat celý původní graph/context/node/edge/proof snapshot,
  T006 freshness/variant a T007 foreign-path/hash/scope kontroly; čistá projekce
  nezapisuje ani nespouští worker/build.
- **T006-AC07:** Ve veřejném mixed Kafka snapshotu zůstane vybrán skutečný
  source/compiler kontext; derived declaration nemůže být compiler pin.
- **T006-AC08:** Unknown/malformed derived verze/realm/hash/identity má konkrétní
  diagnostiku bez mutace vstupů/store; genuine foreign source zůstává odmítnut.

Ověřit společně T006/T008, config-only/mixed/legacy SOURCE_ONLY, explicitní i cizí
selectory a relevantní katalogy T010/T011/T015/T016. Žádný nový catalog/store,
resolver, parser, worker contract nebo runtime availability proof.
