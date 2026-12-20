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


## Revize 2 — explicitní capture a snapshot-only JSON CLI

Root schválil `/workspace/t019-architecture-brief.md` a konkrétní hranici:
DEFAULT snapshot-only pure replay; optional --capture-local je explicitní local
source/parser replay přes existing API, nikdy index/cache/store publication.
Required original public indexes se preflightují PŘED parser/capture; missing/
corrupt je fixed actionable error2, žádný scan/build/inspect fallback. Snapshot
mode nevolá žádný scanner/projector/current-source loader. Explicitní stack je
T0182992188 nad T017f22/T016806, finalcurrent dependency/full closure pending.

Příkazy mají jen --format json; Mermaid/Markdown/export/diff se nepřidávají.
Root je coordinator/input path context, bez explicit workspace se service world
nevymýšlí z folderu. Root-only snapshot replay je validní. CLI main směruje
architecture před generic workspace handler, legacy graph view/flow render a
ostatní argumenty zůstávají. Safe architecture parser errors neechojí rawtokens.

interfaces --catalog http-providers|http-consumers|kafka použije buď
--interface-capture FILE nebo --workspace FILE --capture-local. W07 input bundle
má PŘESNĚ {schema_version:1,rules_version:'architecture-interface-inputs-1',
workspace,graph,captured}. Workspace je původní DECLARATIVNÍ/public manifest
bez top-level/repository private '_' polí, graph je původní veřejný graph JSON,
captured je existing W07 capture. Je to pouze transport explicitního tuple,
ne nový store/katalog ani autentizace arbitrary replacementJSON. Pure W07 resolver
ověří bindingGraph/workspace/selection/canonical docs před výběrem přesného role
ViewDocument podle published view_id, ne arrayindex/labelguess. CLI jej nemění.
Capture-local vezme jeden explicit workspace/snapshot/coverage tuple a W07
canonical capture/T013attachments, no write; původní graph/manifestroot se nikdy
nevyexportuje do stdout. Missing index brání parser replay i v tomto opt-in módu.

Topology přijímá --capture-snapshot FILE (existingT016envelope) nebo explicit
--workspace FILE --capture-local. Reuse aggregate_service_topology a potom
filter_topology. Výstup je CELÝ existingversioned T017 envelope {schema_version,
rules_version,document,filtering}, nikoli bareViewDoc bez frontier/omittedIDs.
AC01 proto připouští tento existující envelope vedle ViewDocument/ExplainDocument.
--focus je exactserviceNODEID; --direction/--max-hops/--max-nodes/--relations a
--filter-contexts používají původní T017semantics. Žádné CLI nové agregace či
reconnect hrany; omitted sibling se nestává unikátníRESOLVED.

Topologický explain vyžaduje --snapshot FILE + --capture-snapshot FILE + --element ID.
Snapshot je původníT016ViewDoc nebo celýT017envelope. Reuse T018canonicalrederive;
optional --graph-snapshot FILE musí být původní boundPUBLICgraph. Chybějícígraph
zůstává locatorUNAVAILABLE, žádný privateLATEST/newerrepair. --source-status FILE
je explicitní existující statuscapture; --check-source je samostatný opt-in přes
T018 s --workspace a --graph-snapshot. Paths se neberou odcallerflags, referenceIDs
se odvodí z původního reportu. DefaultNOT_CHECKED, nikdyCURRENT. --check-source
neznamená novýsnapshot anileruntime/context freshnessupgrade.

Procesní větev přijímá `--process-view FILE --element ID` pro kanonický
exportovaný `ProcessView`. Ověřuje požadovaný otisk celého procesního
snapshotu a vrací zachycenou evidenci výskytu se stavem zdroje `NOT_CHECKED`.
Argumenty `--snapshot`, `--capture-snapshot`, `--graph-snapshot`,
`--source-status`, `--check-source`, `--workspace` a
`--context-selection` jsou v této větvi neplatné. `--scope` ověřuje
scope dodaného pohledu. V režimu `--strict` vrátí příkaz kód 4 při
zkrácení pohledu nebo vybraného výskytu a ve výstupu zachová oba
příznaky. [Dílčí ověření](../changes/290_explainSuppliedProcessView.md).

--scope a --context-selection FILE u topologického a interface snapshotu pouze ASSERTují zachycenývýběr,
nevybírají jinýkontext ani nerewriteují doc. Scope default capture-local production,
snapshot bezassertion zachová ownscope. Selectionfile má přesně {schema_version:1,
contexts:[{service_id,repo_id,module,context_id}]}; duplicate tuple/unknownfield/type
je error2. Převod na existingtuple-keydict je přesný. Empty contexts znamená žádné
explicitpins, není to prázdnýT017displaycontextfilter. --contextshortcut se zatím
nezavádí; více repo/module se nikdy nehádá. Context-selection musí souhlasit s
W07/T016 requestedselection, actualinventoryselection zůstává independent.

BoundedJSONread předdecode, duplicatekeys/NaN/Unicode/depth/cycle/sharedlimits před
modelcopy. Safe symlink/nonregular/URL inputfiles odmítnout; errors fixednonsecret,
žádné rawpaths/credentialargs/traceback. Data se validují a serializují před prvním
stdoutwrite, právě jeden JSON +newline, žádný progress/errorJSON na stdout.
0 validní výsledek (i PARTIAL bezstrict),2invalid/schema/missingindex,
3explicit expectedfingerprint/currentcapture conflict,4validní incomplete při
strict (dataJSON se vrátí),130cancel; BrokenPipe controlledexit bez dalšíhoJSON.
--expected-fingerprint je explicitní assert finálního view contentfingerprintu
(vexplain původního requestedview), ne aktuálního filesystemu. Stalehistorical
explanation je validnímetadata; strict může vrátit4, nepřepisuje původníbaseline.
Cancellation předemissionstdoutempty; přerušenýstdoutwrite může zanechatpartial
stream, žádný outputfile/tempfile se kvůli tomu nevytváří. --output/cache/export
jsou mimoT019. Read-only Git v explicitproviderfázi s optional locksdisabled je
povolen; app/package/network/model/worker/build se nespustí. No persistentwrites.

PublicRED a subprocessharness: interfaces/topology/explain JSON, strictpartial4/
non-strict0/invalid2/expectedconflict3, safeparsercredentialerror, missing/corrupt
index bezfallbacku, snapshotselectorsassert, explicitsourcecheck, cancellation/
BrokenPipe, input/store/sentinelimmutability a legacyCLI. RelevantníT010–T018pure,
poté independent sourceclosure a requiredfull na přesném finalcombinedSHA s ALL
parentIDs/runtime/global/test/nativeclosure. Žádný novýnativebuild kvůliCLI.
