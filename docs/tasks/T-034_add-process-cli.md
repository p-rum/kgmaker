# T034 — CLI životního cyklu procesů

- Task ID: `T034`
- Parent: [T004 — High-level zobrazení projektu](4_addHighLevelProjectViews.md)
- Revision: 2
- Datum: 2026-11-26
- Stav: SPECIFICATION — cílové chování, žádná implementace se tímto dokumentem neprohlašuje za hotovou.
- Baseline návrhu: `c39f8adf2e3004d201960a18575bc7659808ae94` na `main`; před implementací ověř aktuální HEAD a související otevřené PR.
- Depends on: [T027](T-027_cross-http-process-boundary.md); [T028](T-028_cross-async-process-boundary.md); [T029](T-029_project-process-failures.md); [T030](T-030_prepare-process-label-packet.md); [T031](T-031_validate-process-annotations.md); [T032](T-032_persist-process-review.md); [T033](T-033_catalog-business-processes.md).
- Větev: `feat/t034-add-process-cli`
- PR title: `feat(t034): add process cli`
- Primární moduly: `cli.py`, `nový process_cli.py`. Názvy nových modulů jsou návrh; při existujícím ekvivalentu jej rozšiř a odůvodni umístění v PR.

## Cíl a hranice samostatné dodávky

CLI životního cyklu procesů. Výstupem tohoto úkolu je jediný otestovatelný kontrakt popsaný níže. Lze jej sloučit samostatně po splnění deklarovaných závislostí; není nutné dokončit celý T004. Závislosti neimplementuj skrytě v tomto PR. Při chybějícím upstream kontraktu zapiš BLOCKED a odkaz na konkrétní chybějící AC; fallback je povolen pouze jako přiznaný PARTIAL/UNKNOWN, pokud splní všechna zdejší kritéria.

Revize 2 umožňuje dílčí čtecí dodávku T034-S01/S02 před dokončením celého cyklu.
Opírá se o výběr workspace a pinů T019 a existující lokální modely T023–T025.
První výřez T034-AC01 používal explicitní workspace s přesným `--entry` nebo
s přesným `--process` a dodaným `--process-view`. U dodaného pohledu příkaz dál
ověřuje celý kanonický obsah proti stejnému provideru. Navazující výřez T034-S03
bere přímo i deterministické `process_id` aktuální revize 1 z katalogu pro stejný
scope a piny. Dohledání revize ve store má samostatný rozsah.
[Katalog](../process-paths.md#read-only-process-list-t034) a souborové příkazy [`prepare` a `validate`](../process-paths.md#prepare-and-validate-supplied-process-files-t034), [`apply`](../process-paths.md#apply-supplied-process-files-t034) a [`review`](../process-paths.md#review-supplied-process-files-t034) jsou dostupné v popsaném rozsahu. Širší ověření T034-AC02 a přímý výstup Markdown zůstávají otevřené.
`process render --format mermaid` vykreslí technický diagram T035 ze stejného
ověřeného pohledu jako JSON. [Doklad Mermaid CLI](../changes/285_renderCurrentProcessMermaid.md).
[Kontrakt výřezu](../process-paths.md#read-only-process-render-t034) ·
[Důkaz a omezení](../changes/193_renderLocalProcess.md) · [Navazující výřez aktuálního ID](../changes/236_renderCurrentProcessId.md).

## Podrobný rozsah a implementační kroky

1. **T034-S01:** Přidej process list/render/prepare/validate/apply/review podle hlavního CLI kontraktu.
2. **T034-S02:** Read operace a validate nesmějí zapisovat; apply/review vyžadují explicitní soubor, packet/revision a kontrolu hashů.
3. **T034-S03:** Render podporuje entry nebo process ID vzájemně výlučně; workspace a context selection sdílej s architecture CLI.
4. **T034-S04:** Přidej níže uvedené pozitivní i negativní testy na veřejném kontraktu. Zachovej konkrétní reprodukční vstupy; test nesmí pouze porovnávat hodnotu se stejnou implementační funkcí.
5. **T034-S05:** Aktualizuj dotčené CLI/capability příklady, stavovou a acceptance matici a český change note skutečnými výsledky. Připrav samostatný PR.

## Vstupy, výstupy a invariants

Vstupy jsou content-bound graph/provider/workspace snapshoty nebo explicitní dokumenty uvedené v krocích. Výstup musí zachovat vybraný scope a kontext, logical IDs a provenance. Platí společné schéma a stavové definice T004; nepřidávej vlastní význam pro COMPLETE, UNKNOWN ani RUNTIME_OBSERVED. Čisté projekce a renderery nevykonávají procesy ani I/O mimo čtení explicitních podkladů. Zápis je přípustný jen v úkolech s výslovným apply/review/export/cache kontraktem a s atomickým publikováním.

Non-goals: implementace dalších úkolů T004, nový graph store nebo resolver paralelní k T003, live discovery infrastruktury, automatické schvalování business významu, implicitní build/test aplikace a důkaz dostupnosti dat z pouhé statické cesty.

## Acceptance criteria

- **T034-AC01:** Render od entry i uloženého process ID používá stejný ProcessView kontrakt.
- **T034-AC02:** Neplatné apply/review nic nezmění a vrací exit 2/3 dle chyby.
- **T034-AC03:** Legacy flow render --view process zůstává funkční a nemění se na nové business CLI.
- **T034-AC04:** Invalidní vstup a chyba v podporované cestě nezmění zdrojový checkout ani poslední validní uložený artefakt. U čisté funkce test porovná vstup před/po; u zapisující funkce také filesystem/store před/po.
- **T034-AC05:** Výsledek nezvýší druh evidence, nepřimíchá jiný scope/kontext a přizná všechny relevantní unresolved/truncated hranice. Ověř negativním testem z níže uvedené matice.
- **T034-AC06:** PR obsahuje implementaci, konkrétní testy, výsledky běhů, dokumentaci a nový český change note; nedodané části jsou explicitně uvedeny. Žádná assertion „hotovo“ pouze na základě existence souboru nebo mocku.

## Povinné testy a způsob ověření

Specifická testovací matice: **CLI round-trip; missing selection; stale revision; invalid candidate; old flow command.**

- Navržený cílový soubor: `tests/test_t034_add_process_cli.py`; pokud je vhodnější rozšířit existující test, uveď jeho přesný název a mapování AC v PR.
- Nejprve test pro každý T034-AC01–03 a negativní případ, poté regresní testy dotčených modulů. Každé AC má v change note konkrétní test, nikoli jen „suite green“.
- Spusť `python3 -m pytest -q` a `git diff --check`. Pro compiler/framework změny navíc skutečný podporovaný worker fixture; pro Mermaid skutečný parser/render job, nikoli jen substring assertion.
- V offline cestě ověř žádné neautorizované subprocess/network/DB/model API volání. Read-only Git pro baseline je povolen podle existujícího workspace kontraktu; není povolen implicitní worker/build.
- Reálný runtime observation test je oddělený od statické fixture. Chybějící toolchain uváděj SKIP/BLOCKED s důvodem, nikdy PASS. Pokud povinný gate nelze provést, PR může být pouze draft a nesmí být označen ready.
- Dokumentační příklady musí odpovídat implementovaným argumentům. Nepřidávej test, který pouze opisuje text tohoto zadání.

## Kompatibilita, migrace a omezení

Zachovej čtení graph v1/v2/v3, původní IDs, existující `graph view` a `flow render` chování. Nové serializované pole je aditivní nebo má explicitní verzi a test migrace; nepřepisuj cizí manifesty. Stará nebo neznámá evidence se nepromění na čerstvou. Pokud úkol nový persistent formát nevytváří, migrace je „není potřeba“ s uvedením ověřeného kontraktu. Neúplný parser/framework rozsah je součástí coverage, ne důvod k domýšlení faktů.

## Větev, samostatný PR a Definition of Done

1. Přečti AGENTS, registr a T004; proveď rekognoskaci source/testů dle kgmaker-architect. Zaznamenej HEAD a skutečné upstream dependency commits. Použij projektový task/memory workflow, pokud je v checkoutu dostupný.
2. Z aktuálního `main` vytvoř izolovaný worktree a větev `feat/t034-add-process-cli`. Pokud dependency PR ještě není merged, počkej; stacked PR je přípustný jen s výslovně uvedeným base/dependency PR a pozdějším retargetem. Nemíchej jiné úkoly do stejné větve.
3. Po implementaci a kontrolách přidej `docs/changes/<N>_<lowerCamelCase>.md`; N je max+1 přes main i otevřené PR. Odkazuj T034, jeho AC, skutečné změny, kompatibilitu, příkazy/výsledky a NOT_RUN kontroly.
4. Podle projektových pravidel aktualizuj memory/semantic vrstvu pouze doloženými změnami; generované grafy obnov příkazem. Nevytvářej smyšlený semantic patch. Zaznamenej případný blocker.
5. Commitni a pushni tuto větev, otevři **jeden samostatný PR pro T034** do aktuálního main (nebo deklarované dependency base). Použij výše uvedený PR title. Body obsahuje problém, řešení, odkazy na zadání/change note, tabulku AC → test → výsledek, dependencies a zbývající omezení.
6. Ověř remote PR diff a povinné CI. DoD = všechna AC splněna v deklarovaném scope, reviewovatelný PR s doloženými výsledky, žádné cizí změny. PR **nemerguj** bez explicitního pokynu. V závěru předej URL PR; pouhý lokální commit nestačí.
