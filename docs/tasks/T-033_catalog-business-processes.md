# T033 — Catalog business processes

- Task ID: `T033`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T024](T-024_discover-process-triggers.md); [T032](T-032_persist-process-review.md).
- Branch: `feat/t033-catalog-business-processes`
- PR title: `feat(t033): catalog business processes`
- Primary modules: `business_process.py`, `process_store.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Revize 2 — explicitní read-only katalog

Baseline je výslovně schválený stack T032 `4fea8eea83395599da4fc994079676856ac87b0c`
(source3652 APPROVE, full/dependency/current-main dosud PENDING). Architektura
`/workspace/t033-architecture-brief.md` přijata koordinátorem2026-11-05.

Nový `process_catalog.py` rozšiřuje existující model/T024/T032 projekcí; již existující
`business_process.py` je T026 collapse a zůstane byte-exact. Veřejné API:
`catalog_business_processes(root, trigger_inventory, *, current_processes=(),
historical_processes=(), review_inputs=(), aliases=())`. Jde o explicitní read-only
adapter: žádný build/discovery/network/model/graph scan ani zápis. Čte pouze T032
store pro explicitně dodané snapshots přes `read_process_reviews`, ne callerem
podvržený APPROVED bundle. Root je již existující schválený adresář. Pevné chyby
`ProcessCatalogError` neobsahují raw input/path/exception chain.

Vstupy: aktuální validovaný T024 ViewDocument (exact kind/rule, selected scope),
explicitní validované aktuální a historické ProcessViews. Chybějící historický
ProcessView nelze rekonstruovat z T032 semantic metadata. Žádný nový archive/index.
Právě jeden explicitní current snapshot pro process_id+scope; canonical byte-exact
(normalizované modelové) duplikáty se deduplikují, kolize obsahu/revision odmítají.
Historical snapshots mají explicitní revision/content/technical hashes; stejná
identity+revision s rozdílným obsahem je chyba i napříč current/history. Kontext/scope
se nesmí přimíchat. Jiné revision stejné identity jsou samostatné immutable záznamy.

`review_inputs` je bounded list záznamů exact `process_id`, `documents`, `conflicts`;
nejvýše jeden pro dodanou identitu. Bez záznamu prázdné explicitní captures. Žádné
skryté načtení dokumentů; changed captures znamenají T032 NEEDS_REVALIDATION.
Výstup zachová per-member T032 effective status, current/historical designation,
originální proces/trigger/outcome/owner IDs, revisions/fingerprints, static technical
coverage/status/limits a evidence refs. U historického snapshotu se žádné aktivní
labels ani available path nepublikují; původní rozhodnutí/hashes zůstanou čitelné.
Candidate není APPROVED; reviewed může být technicky PARTIAL/UNKNOWN.

Trigger se připojuje pouze exact ID v supplied T024 inventory a same scope/context.
Absence se jmenuje NOT_IN_CURRENT_INVENTORY a kvalifikuje se inventory coverage;
není univerzální důkaz odstranění, protože discovery je PARTIAL. Chybějící trigger
má inactive-in-current-selection historical záznam, nikoli dostupnou cestu. Některé
chybějící refs zachovají per-trigger status a partial agregaci. Current presence
není proof registration/execution/runtime/data availability; ty zůstávají UNKNOWN.
Nevzniká implicitní T025 expansion nebo name/symbol fallback.

Stable `selection_id` váže exact canonical process_id+scope a nezávisí na label,
owner/revision/order. Canonical original IDs jsou vždy také ve výstupu. Dva různé
triggery/procesy se stejným label/helper zůstávají samostatné. Explicit `aliases`
obsahuje pouze one-hop `{alias_process_id, canonical_process_id}` pro existující
supplied identity ve stejném scope a exact context selection+context IDs. Canonical
target je supplied; unknown/self/chains/cycles/multiple winners odmítají. Alias group
ponechá VŠECHNY původní členy/revisions/triggers a review states; nikdy nepřenese
approved label nebo availability z jednoho člena na jiného, nemá group-level active
labels/availability ani libovolného payload winnera. Bez aliasu žádný fuzzy merge.

Formát1 limity před copy: T030 bounded plain-input guard; nejvýše256 supplied
snapshots (current+history před dedup),256 alias/review-input rows, T024 nejvýše4096
trigger nodes; maximálně2MiB finálního canonical JSON, hard fail bez tichého truncation.
Raw technické label/doc/proof/config prose se neexportují. Zobrazené semantic texty
jen přes validované T032 current APPROVE; IDs se zachovají Unicode/path-space,
známé credentials/control se odmítají genericky se stejnými privacy limity jako T030.
Technická fakta/source IDs nejsou prohlášena runtime observation nebo auth.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T033-S01:** List triggers, owners, semantic review, technical coverage, outcomes and revision per process.
2. **T033-S02:** Deduplicate by explicit identity or alias only. Similar labels and shared helpers cannot merge operations.
3. **T033-S03:** Distinguish candidates, reviewed processes and historical or stale records. Provide stable render selection IDs.
4. **T033-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T033-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T033-AC01:** Processes with identical names and different triggers remain distinct.
- **T033-AC02:** A candidate cannot appear as an approved business process.
- **T033-AC03:** A deleted trigger retains a historical record without an active path.
- **T033-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T033-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T033-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Duplicate label, multiple triggers, alias, removed endpoint and stale revision.**

- Suggested test file: `tests/test_t033_catalog_business_processes.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T033-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t033-catalog-business-processes` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T033, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T033 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.
