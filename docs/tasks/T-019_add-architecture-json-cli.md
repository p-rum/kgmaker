# T019 — Read-only CLI pro architektonické pohledy

- Task ID: `T019`
- Parent: [T004 — High-level zobrazení projektu](4_addHighLevelProjectViews.md)
- Revision: 2
- Datum: 2026-11-05
- Stav: SPECIFICATION — cílové chování, žádná implementace se tímto dokumentem neprohlašuje za hotovou.
- Baseline návrhu: `c39f8adf2e3004d201960a18575bc7659808ae94` na `main`; před implementací ověř aktuální HEAD a související otevřené PR.
- Depends on: [T010](T-010_catalog-http-providers.md); [T011](T-011_catalog-http-consumers.md); [T012](T-012_catalog-kafka-interfaces.md); [T013](T-013_attach-interface-contracts.md); [T017](T-017_filter-topology-scope.md); [T018](T-018_explain-view-elements.md).
- Větev: `feat/t019-add-architecture-json-cli`
- PR title: `feat(t019): add architecture json cli`
- Primární moduly: `cli.py`, `nový architecture_cli.py`. Názvy nových modulů jsou návrh; při existujícím ekvivalentu jej rozšiř a odůvodni umístění v PR.

## Cíl a hranice samostatné dodávky

Read-only CLI pro architektonické pohledy. Výstupem tohoto úkolu je jediný otestovatelný kontrakt popsaný níže. Lze jej sloučit samostatně po splnění deklarovaných závislostí; není nutné dokončit celý T004. Závislosti neimplementuj skrytě v tomto PR. Při chybějícím upstream kontraktu zapiš BLOCKED a odkaz na konkrétní chybějící AC; fallback je povolen pouze jako přiznaný PARTIAL/UNKNOWN, pokud splní všechna zdejší kritéria.

## Podrobný rozsah a implementační kroky

1. **T019-S01:** Zaveď architecture interfaces/topology/explain podle společného CLI kontraktu hlavního zadání.
2. **T019-S02:** Validuj root/workspace, context-selection a formát; stdout obsahuje pouze strojový dokument, diagnostics patří do modelu/stderr.
3. **T019-S03:** Neprováděj implicitní scan/build; chybějící index vrací actionable error. Dosavadní graph view a flow render zachovej.
4. **T019-S04:** Přidej níže uvedené pozitivní i negativní testy na veřejném kontraktu. Zachovej konkrétní reprodukční vstupy; test nesmí pouze porovnávat hodnotu se stejnou implementační funkcí.
5. **T019-S05:** Aktualizuj dotčené CLI/capability příklady, stavovou a acceptance matici a český change note skutečnými výsledky. Připrav samostatný PR.

## Vstupy, výstupy a invariants

Vstupy jsou content-bound graph/provider/workspace snapshoty nebo explicitní dokumenty uvedené v krocích. Výstup musí zachovat vybraný scope a kontext, logical IDs a provenance. Platí společné schéma a stavové definice T004; nepřidávej vlastní význam pro COMPLETE, UNKNOWN ani RUNTIME_OBSERVED. Čisté projekce a renderery nevykonávají procesy ani I/O mimo čtení explicitních podkladů. Zápis je přípustný jen v úkolech s výslovným apply/review/export/cache kontraktem a s atomickým publikováním.

Non-goals: implementace dalších úkolů T004, nový graph store nebo resolver paralelní k T003, live discovery infrastruktury, automatické schvalování business významu, implicitní build/test aplikace a důkaz dostupnosti dat z pouhé statické cesty.

## Acceptance criteria

- **T019-AC01:** Každý podporovaný příkaz vrátí validní ViewDocument/ExplainDocument JSON.
- **T019-AC02:** Strict PARTIAL vrací exit 4, invalid input 2 a úspěšný úplný výsledek 0.
- **T019-AC03:** Příkazy ani chyby nezmění source/store a nespustí aplikaci či package manager.
- **T019-AC04:** Invalidní vstup a chyba v podporované cestě nezmění zdrojový checkout ani poslední validní uložený artefakt. U čisté funkce test porovná vstup před/po; u zapisující funkce také filesystem/store před/po.
- **T019-AC05:** Výsledek nezvýší druh evidence, nepřimíchá jiný scope/kontext a přizná všechny relevantní unresolved/truncated hranice. Ověř negativním testem z níže uvedené matice.
- **T019-AC06:** PR obsahuje implementaci, konkrétní testy, výsledky běhů, dokumentaci a nový český change note; nedodané části jsou explicitně uvedeny. Žádná assertion „hotovo“ pouze na základě existence souboru nebo mocku.

## Povinné testy a způsob ověření

Specifická testovací matice: **CLI subprocess harness; invalid context; missing index; strict partial; legacy CLI.**

- Navržený cílový soubor: `tests/test_t019_add_architecture_json_cli.py`; pokud je vhodnější rozšířit existující test, uveď jeho přesný název a mapování AC v PR.
- Nejprve test pro každý T019-AC01–03 a negativní případ, poté regresní testy dotčených modulů. Každé AC má v change note konkrétní test, nikoli jen „suite green“.
- Spusť `python3 -m pytest -q` a `git diff --check`. Pro compiler/framework změny navíc skutečný podporovaný worker fixture; pro Mermaid skutečný parser/render job, nikoli jen substring assertion.
- V offline cestě ověř žádné neautorizované subprocess/network/DB/model API volání. Read-only Git pro baseline je povolen podle existujícího workspace kontraktu; není povolen implicitní worker/build.
- Reálný runtime observation test je oddělený od statické fixture. Chybějící toolchain uváděj SKIP/BLOCKED s důvodem, nikdy PASS. Pokud povinný gate nelze provést, PR může být pouze draft a nesmí být označen ready.
- Dokumentační příklady musí odpovídat implementovaným argumentům. Nepřidávej test, který pouze opisuje text tohoto zadání.

## Kompatibilita, migrace a omezení

Zachovej čtení graph v1/v2/v3, původní IDs, existující `graph view` a `flow render` chování. Nové serializované pole je aditivní nebo má explicitní verzi a test migrace; nepřepisuj cizí manifesty. Stará nebo neznámá evidence se nepromění na čerstvou. Pokud úkol nový persistent formát nevytváří, migrace je „není potřeba“ s uvedením ověřeného kontraktu. Neúplný parser/framework rozsah je součástí coverage, ne důvod k domýšlení faktů.

## Větev, samostatný PR a Definition of Done

1. Přečti AGENTS, registr a T004; proveď rekognoskaci source/testů dle kgmaker-architect. Zaznamenej HEAD a skutečné upstream dependency commits. Použij projektový task/memory workflow, pokud je v checkoutu dostupný.
2. Z aktuálního `main` vytvoř izolovaný worktree a větev `feat/t019-add-architecture-json-cli`. Pokud dependency PR ještě není merged, počkej; stacked PR je přípustný jen s výslovně uvedeným base/dependency PR a pozdějším retargetem. Nemíchej jiné úkoly do stejné větve.
3. Po implementaci a kontrolách přidej `docs/changes/<N>_<lowerCamelCase>.md`; N je max+1 přes main i otevřené PR. Odkazuj T019, jeho AC, skutečné změny, kompatibilitu, příkazy/výsledky a NOT_RUN kontroly.
4. Podle projektových pravidel aktualizuj memory/semantic vrstvu pouze doloženými změnami; generované grafy obnov příkazem. Nevytvářej smyšlený semantic patch. Zaznamenej případný blocker.
5. Commitni a pushni tuto větev, otevři **jeden samostatný PR pro T019** do aktuálního main (nebo deklarované dependency base). Použij výše uvedený PR title. Body obsahuje problém, řešení, odkazy na zadání/change note, tabulku AC → test → výsledek, dependencies a zbývající omezení.
6. Ověř remote PR diff a povinné CI. DoD = všechna AC splněna v deklarovaném scope, reviewovatelný PR s doloženými výsledky, žádné cizí změny. PR **nemerguj** bez explicitního pokynu. V závěru předej URL PR; pouhý lokální commit nestačí.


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
