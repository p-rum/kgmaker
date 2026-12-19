# T003-S10-W01 — Content-addressed cache po stupních

- Work package ID: `T003-S10-W01`
- Milník: `T003-S10`
- Revision: 1
- Datum: 2026-10-16
- Stav: SPECIFICATION; tento soubor popisuje cílové chování, nikoli hotovou implementaci.
- Baseline: pracovní větev nad `8ac80ca30f6f680539deb7fb3590519d3a5c1460`; před zahájením ověř aktuální cílovou větev a otevřené PR.
- Závislosti: T003-S03-W04, T003-S04-W01, T003-S05-W03, T003-S06-W04, T003-S07-W07, T003-S08-W02 a T003-S09-W05; průřezové požadavky `T003-R01–R10`.
- Nadřazená acceptance: `T003-AC10`.

## Cíl

Zavést cache per module/source-set/variant/extraction stage se všemi freshness vstupy.

## Rozsah a konkrétní kontrakty

- Primární místa změny: `src/kgmaker/graph_provider.py, src/kgmaker/store.py, src/kgmaker/inspection.py`.
- Reuse existující model/store/provider/workspace/evidence vrstvy; nevytvářej paralelní katalog ani odlišnou identitu entity.
- Zachovej SOURCE_ONLY, nulové implicitní spouštění buildů, instalací, migrací a aplikace a atomickou publikaci poslední validní generace.
- Výsledek s neúplnou evidencí musí být PARTIAL/UNKNOWN s konkrétním důvodem; confidence nesmí nahrazovat chybějící důkaz.
- Veřejnou změnu současně promítni do README, capability dokumentace, CLI příkladů a stavové/acceptance matice.

## Implementační kroky

1. Před kódem ověř současný kontrakt ve zdroji, testech a knowledge graphu; zapiš přesnou podporovanou matici a failing acceptance.
2. Rozšiř stávající datový model a versioned protocol pouze o pole nutná pro tento work package; popiš migraci a kompatibilitu v1/v2/v3.
3. Implementuj pozitivní cestu, lokalizovanou diagnostiku a nulovou mutaci při invalidním vstupu, timeoutu nebo zrušení.
4. Přidej produkčně věrnou fixture a negativní/ambiguous variantu: cold/warm běh a změna worker/rule/config/classpath.
5. Aktualizuj acceptance inventář, `docs/production-analysis-progress.md` a nový český `docs/changes/<N>_<shortName>.md` skutečnými výsledky.

## Požadavky na testování

- Test musí ověřit: cold/warm běh a změna worker/rule/config/classpath.
- Spusť nejmenší relevantní testy, potom celý `python3 -m pytest -q`; worker/build task navíc spustí příslušný skutečný toolchain test.
- Ověř `git diff --check`, nulové implicitní procesy v offline cestách a nulovou mutaci store při chybě.
- Chybějící povinný toolchain je FAIL/BLOCKED/SKIP dle matice, nikdy PASS. Do change note napiš přesné příkazy, výsledky a neprovedené kontroly.

## Akceptační kritéria

- **T003-S10-W01-AC01:** Hit nastane jen při shodném úplném klíči; miss nemění poslední validní generaci.
- **T003-S10-W01-AC02:** Staré podporované vstupy a graph/store schema zůstávají čitelné nebo mají výslovně otestovanou migraci.
- **T003-S10-W01-AC03:** Negativní a nejednoznačný případ nevytvoří silnější evidence ani dostupnost, než dovolují vstupy.
- **T003-S10-W01-AC04:** Stavová matice odkazuje na konkrétní test/fixture/verzi a nepovýší celý milník nad skutečně ověřený scope.

## Dílčí ověření Linux JDK

Stávající otisk explicitní JVM inspekce váže také obsah
`lib/libjava.so`, `lib/libjimage.so` a `lib/libzip.so` standardního
Linux JDK. Testy pokrývají nedostupnost souborů a změnu otisku
s uchováním poslední platné generace. AC01 zůstává `PARTIAL`.
[Kontroly a omezení](../changes/213_bindObservedJdkLibraries.md) ·
[#116](https://github.com/p-rum/kgmaker/issues/116)

## Dílčí kontrola neúplného otisku launcheru

Explicitní inspekce hlídá během živého běhu a publikace dostupné otisky
launcheru a zachycené hodnoty prostředí i při
`BYPASS / INCOMPLETE_INPUT_CLOSURE`. Nativní zkouška s Javacem 21 ověřuje
změnu locale po skutečné analýze a po výměně výstupu Mermaid. Oba případy
vrátí `STALE` a zachovají předchozí JSON, Markdown a Mermaid. W01-AC01
zůstává `PARTIAL`. [Rozsah a kontroly](../changes/261_guardIncompleteLaunchInputs.md) ·
[#116](https://github.com/p-rum/kgmaker/issues/116)

## Dílčí omezení nákladů neúplných vstupů

Při `BYPASS / INCOMPLETE_INPUT_CLOSURE` živý stupeň zachovává validaci
výsledku včetně kanonického UTF-8 JSON a kontrol čerstvosti. Vynechá tvorbu
klíče a otisků kandidáta. Při úplných vstupech má záznam původní formát
a velikostní limity. W01-AC01 zůstává `PARTIAL`.
[Cílené ověření a měření](../changes/262_skipDiscardedCacheWork.md).

Při ověření limitů sloučení pokryj souběh početního a velikostního limitu.
Kontrola sleduje pořadí přijatých kandidátů, zachování kontextů a jednu
kontrolu každé skutečně zkrácené sady. [Cílené ověření](../changes/266_avoidRepeatedCachePrefixValidation.md).

Při zachování compiler kontextu ověří `status` a `check` platný obal
cache bez nadbytečné kopie uvnitř sloučení. Oba příkazy pracují offline.
Test porovnává uložené bajty a časy souborů před čtením a po něm.
[Formát a limity](../stage-content-cache.md#store-kompatibilita-a-limity).
[Ověření s Javacem](../changes/274_validateMergedCacheWithoutCopy.md).

## Větev, PR a Definition of Done

- Implementuj výhradně v samostatné větvi, doporučeně `feat/t003-s10-01-stage-content-cache`; do stejné větve nepřidávej jiný work package.
- Na konci vytvoř samostatný pull request do aktuálně určené cílové větve. PR musí odkázat na tento soubor, `T003-S10`, nadřazenou acceptance a nový change note; bez explicitního pokynu jej nemerguj.
- Hotovo znamená implementovaný omezený kontrakt, zelené požadované kontroly, aktualizované docs, ověření v odděleném cílovém projektu podle aktuálního AGENTS.md a zdokumentované zbývající hranice.
