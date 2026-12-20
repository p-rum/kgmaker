# T018 — Explain view elements

- Task ID: `T018`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T009](T-009_propagate-view-evidence.md); [T016](T-016_aggregate-service-topology.md).
- Branch: `feat/t018-explain-view-elements`
- PR title: `feat(t018): explain view elements`
- Primary modules: `architecture.py`, `graph_provider.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T018-S01:** Implement explain(view_id, element_id) through original_ids and evidence_refs down to repository, path, range and hash.
2. **T018-S02:** Include contexts, aggregation rule version and reasons for UNKNOWN or PARTIAL.
3. **T018-S03:** Keep reads local and immutable. Flag unavailable or stale sources without substituting a different snapshot.
4. **T018-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T018-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T018-AC01:** Each nonempty aggregate edge exposes underlying IDs or an explicit unavailable boundary.
- **T018-AC02:** Missing ranges produce no invented line numbers.
- **T018-AC03:** Stale explanations retain the original fingerprint and a freshness warning.
- **T018-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T018-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T018-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Multiple repositories, deleted file, unknown element and aggregate edge.**

- Suggested test file: `tests/test_t018_explain_view_elements.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T018-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t018-explain-view-elements` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T018, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T018 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Dílčí vysvětlení dodaného procesního pohledu

`explain_process_element(view, element_id)` dohledá přesný krok nebo přechod
v dodaném typovaném `ProcessView`. Zachová jeho identitu, revizi, otisky,
scope, kontexty, pokrytí a zachycené doklady výskytu. Lokátor pochází ze
stejných zachycených dat jako Markdown. Aktuální zdrojový stav je
`NOT_CHECKED`. Topologická větev revize 2 má vlastní kontrakt původní
derivace a volitelného zdrojového ověření. [Dílčí ověření](../changes/290_explainSuppliedProcessView.md).

## Revize 2 — explicitní snapshot explanation a confined source status

Root schválil `/workspace/t018-architecture-brief.md` a zvolil implementaci
optional explicit source-status capture pro skutečné deleted/stale AC.
Výslovný stack T017f22a698 (T016806/T01409), T009/T016 a optional T017filtering;
final current T012/T013/W07 integration/actual/full zůstává dependencygate.
Žádná readiness ani nový compiler/runtime proof z této revize neplyne.

`explain_view_element(view, element_id, *, captured, graph=None,
filtering=None, source_status=None) -> report` je pure. Reuse pure T016 aggregate
pro přesnou rederivaci origin topology; optional T017 celý filtering envelope
se přes jeho canonical criteria rederivuje původní filter API a musí přesně
odpovídat view+filtering. View ID i element ID patří tomuto snapshotu, nikdy
fallback novějšího graphu/LATEST. Unknown element má UNKNOWN_ELEMENT bez
hledání stejného jména jinde. Frontier není rendered element a nemá implicitní
nový technický target.

Přes origin interface/mapping/release/input-edge/binding inventories a evidence_refs
expanduj přesné immutable IDs. Původní SUPPORTING/CONTRADICTING/UNKNOWN partitions,
evidence kind/freshness, scope/context tuple, realm/group a aggregation/filter
versions zůstávají. Omitted candidates, incomplete/truncated boundaries ani
conflicts se nesmějí stát unikátním/current/observed proof. Raw source/config/
SQL/schema/proof text se neexportuje, jen safe refs/typedmetadata/hash omission.

Optional PUBLIC KnowledgeGraph musí přesně odpovídat captured.input_binding.graph_fingerprint.
Sanitizované topology payload hashes nemají zpětně path/range: bez původního grafu
nebo podpory exact canonical locator contract je explicit SOURCE_LOCATOR_UNAVAILABLE.
Nečti private stores ani současný graph pro opravu chybějících originů. Přímý
compiler locator musí mít exact canonical node+symbol/site, selected context,
scope, repo/path a graph.files==context.source_files==captured SHA. Graph1/2/legacy
bez této vazby zůstávají ref-onlyUNKNOWN. Source-only declaration není novýcompilerproof.
Chybějící range/start/end/column zůstává null, nevymýšlej line1/end z jiné informace.

`capture_explanation_source_status(workspace, graph, *, captured, reference_ids)`
je oddělená explicitní I/O fáze. Každé requested reference ID se nejdříve odvodí
z bound public graphu/selected context/source hash; caller neposílá volné path/range.
Loaded declared workspace/rawmanifest a fingerprint musí odpovídat capture,
repo musí patřit deklarovaným roots. Teprve potom bounded confined reads přes
shared safe_path; symlink/traversal/absolute/foreign refs odmítnout bez echo.
Žádné externí URL/model/build/worker/sourceexcerpt. Capture vrací jen původní
locator inventory/hash a current hash/status, bound na original graph/capture.

Pure explanation bez source-status má NOT_CHECKED, nikdy CURRENT. Status capture
CONTENT_MATCH platí jen pro přesně přečtený soubor, nepovýší stale compilercontext
ani remote mapping UNKNOWN/CAPTURE_TIME_ONLY. SOURCE_STALE obsahuje captured a
currenthash odděleně; SOURCE_MISSING/UNAVAILABLE neznamená codeabsence/žádnýservice.
Původní view/graph/baseline/content fingerprints zůstávají původní. Invalidní
inputs/failure nic nemění a source-status se nepublikuje automaticky.

Strict version/schema, cycle/depth/shared/per-occurrence/string/fanout limits
před copies/JSON a hard reportinventory limit; žádná tichá truncation reference
chain. Fixednonsecret diagnostics, unsafe credential/control/userinfo requiredIDs
odmítnout, nikoli přejmenovat. ValidUnicode/pathspaces se zachovají. Optional
source adapter načte jen bezpečné deklarované soubory, nikdy application/network/DB.

Public RED před API: multi-repo aggregateedge expansion, missingrange, unknown
ID, unsupported/missinggraph, actualfile match/change/delete a originalfingerprint.
Negatives poisonedgraph/filter/view/source-status, foreignpath/repo/context/
realm, stalecompiler/proofbuckets, symlinks/traversal, bounds/secret/noI/O pure
část + deepinput/sentinel equality. Source-backed captures jsou read-onlyreprojection,
ne nový compiler run. Relevantní T016/T017/T014/W07/View/T009 pure potom independent
source closure; heavy/full až Rootapproval, případný descendantfull jen s ALLparent
collected IDs a exactruntime/global/test/native/receipt proof.
