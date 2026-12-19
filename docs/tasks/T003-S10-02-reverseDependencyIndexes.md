# T003-S10-W02 — Reverse dependency indexy

- Work package ID: `T003-S10-W02`
- Milník: `T003-S10`
- Revision: 1
- Datum: 2026-10-16
- Stav: SPECIFICATION; tento soubor popisuje cílové chování, nikoli hotovou implementaci.
- Baseline: pracovní větev nad `8ac80ca30f6f680539deb7fb3590519d3a5c1460`; před zahájením ověř aktuální cílovou větev a otevřené PR.
- Závislosti: T003-S10-W01; průřezové požadavky `T003-R01–R10`.
- Nadřazená acceptance: `T003-AC10`.

## Cíl

Indexovat callers, schema/contract evidence a feature conclusions pro selektivní invalidaci.

## Rozsah a konkrétní kontrakty

- Primární místa změny: `src/kgmaker/store.py, src/kgmaker/graph_provider.py, src/kgmaker/feature.py`.
- Reuse existující model/store/provider/workspace/evidence vrstvy; nevytvářej paralelní katalog ani odlišnou identitu entity.
- Zachovej SOURCE_ONLY, nulové implicitní spouštění buildů, instalací, migrací a aplikace a atomickou publikaci poslední validní generace.
- Výsledek s neúplnou evidencí musí být PARTIAL/UNKNOWN s konkrétním důvodem; confidence nesmí nahrazovat chybějící důkaz.
- Veřejnou změnu současně promítni do README, capability dokumentace, CLI příkladů a stavové/acceptance matice.

## Implementační kroky

1. Před kódem ověř současný kontrakt ve zdroji a testech v oddělených cílových projektech podle AGENTS.md. Zapiš přesnou podporovanou matici a failing acceptance.
2. Rozšiř stávající datový model a versioned protocol pouze o pole nutná pro tento work package; popiš migraci a kompatibilitu v1/v2/v3.
3. Implementuj pozitivní cestu, lokalizovanou diagnostiku a nulovou mutaci při invalidním vstupu, timeoutu nebo zrušení.
4. Přidej produkčně věrnou fixture a negativní/ambiguous variantu: změna signatury, schema a contractu s nezávislým modulem.
5. Aktualizuj acceptance inventář, `docs/production-analysis-progress.md` a nový český `docs/changes/<N>_<shortName>.md` skutečnými výsledky.

## Požadavky na testování

- Test musí ověřit: změna signatury, schema a contractu s nezávislým modulem.
- Spusť nejmenší relevantní testy, potom celý `python3 -m pytest -q`; worker/build task navíc spustí příslušný skutečný toolchain test.
- Ověř `git diff --check`, nulové implicitní procesy v offline cestách a nulovou mutaci store při chybě.
- Chybějící povinný toolchain je FAIL/BLOCKED/SKIP dle matice, nikdy PASS. Do change note napiš přesné příkazy, výsledky a neprovedené kontroly.

## Akceptační kritéria

- **T003-S10-W02-AC01:** Invalidují se všechny a pouze doložené dependents; důvod je auditovatelný.
- **T003-S10-W02-AC02:** Staré podporované vstupy a graph/store schema zůstávají čitelné nebo mají výslovně otestovanou migraci.
- **T003-S10-W02-AC03:** Negativní a nejednoznačný případ nevytvoří silnější evidence ani dostupnost, než dovolují vstupy.
- **T003-S10-W02-AC04:** Stavová matice odkazuje na konkrétní test/fixture/verzi a nepovýší celý milník nad skutečně ověřený scope.

## Dílčí odvolání sémantické podpory

Pro T047-S03 ověř lokální sémantický artefakt v3 se dvěma nezávislými
citacemi stejné relace. Po ztrátě libovolné z nich zůstává samotná relace
a identita dosud aktuálního důkazu. Poslední ztráta relaci odvolá.
Ověř přesné raw otisky, kompatibilní jednocitační vstupy, opakování a
odmítnutí staršího patche po novějším zápisu nebo odvolání téže relace.
Paket připrav před běžnou obnovou grafu. Jde o dílčí rozsah W02-AC01.
[Souvislost s T047-S03](47_addReliableIncrementalContext.md#t047-s03--odvolání-podpory-a-zachování-sdílených-entit) ·
[Doklad lokálního CLI](../changes/287_supportIndependentSemanticCitations.md).

## Dílčí lokální zápis grafu

Před závěrečnou výměnou `graph.json` lokální `scan`, `build`, `update` a
`hook-context` ověřují běžné textové vstupy a Flyway plán. Kontrola
porovná metadata před oběma čteními i po nich. Pokud sledovaný vstup
během jedné z kontrol prokazatelně změní stav, zapisovač zachová předchozí
generaci. Testy v `tests/test_graph_publication_concurrency.py` zahrnují
změnu po ověření Flyway i změnu migrace nebo konfigurace během čtení
zdrojů. W02-AC01 zůstává `PARTIAL`.
[Rozsah a příkazy](../stage-content-cache.md#lokální-zápis-grafu) ·
[Záznam změny](../changes/263_guardLocalSourcePublication.md).

Pro kroky 3 a 4 ověř změnu běžného OpenAPI souboru během čtení dalšího
zdroje v závěrečném odečtu, vznik nového podporovaného souboru a změnu
dříve nepodporovaného či označeného výstupu na běžný zdroj. Kód 3
zachová revizi grafu i bajty pohledů.
Vynechaný výstup zápisu nebrání. Po ustálení vstupů ověř opakování.
[Záznam ověření](../changes/284_guardLateOrdinarySourceSelection.md).

Pro kroky 3 a 4 ověř odmítnutí aktivního migračního adresáře Flyway při
selhání výčtu v kořeni umístění i jeho podadresáři. `update` vrátí kód 3,
`hook-context` přeskočí obnovu a oba zachovají předchozí generaci. Po obnovení
přístupu ověř novou generaci, čitelný prázdný vstup a původní diagnostiku pro
chybějící umístění. Kontrola zahrnuje relativní cestu k projektu a diagnostiku
relativní k repozitáři. [Podporovaný rozsah](../stage-content-cache.md#nedostupný-migrační-adresář-flyway) ·
[Záznam ověření](../changes/264_guardActiveFlywayInventory.md).

Dílčí ověření místního zápisu zachovává v diagnostice s ID starého JVM
kontextu potvrzené změněné a odstraněné cesty. Při současné změně JAR a
zdroje tyto cesty dokládají zdrojovou část. Samotná změna JAR a nedostupný
vstup bez potvrzené absence zachovávají dosavadní diagnostiku. Tento doklad
pokrývá jen část W02-AC01.
[Podporovaný rozsah](../stage-content-cache.md#historická-změna-jvm-zdrojů) ·
[Záznam ověření](../changes/276_preserveHistoricalJvmSourceDrift.md).

Pro kroky 3 a 4 ověř, že místní zápis zachová historický důvod `RECHECK`
pro přímé i tranzitivní volání z doloženého původního raw JVM kontextu.
Průchod má rozlišit přesné ID ve stejné cestě a zachovat nezávislý compiler
kontext. Chybějící lokátor, nepodporovaná hrana či nesouhlasící doklad
nemají vytvářet důvod volání. Pozdní změna musí zachovat předchozí graf.
Tento rozsah pokrývá dílčí část W02-AC01.
[Podporovaný rozsah](../stage-content-cache.md#historické-důvody-volání-jvm) ·
[Záznam ověření](../changes/279_preserveHistoricalJvmCallerRechecks.md).

Pro kroky 3 a 4 ověř historický `RECHECK` vlastněného omezení Flyway při
bajtové změně existující verzované migrace vytvoření téže tabulky.
Vyžaduj čitelnou původní vazbu, stejnou samostatnou deklaraci omezení
a úplný replay ve stabilní místní konfiguraci. Původní a aktuální
příkaz vytvoření tabulky musí náležet k téže migraci a omezení musí
vytvářet stejná operace. Zkoušej opakovaný i studený běh, pozdní
změnu, starší čitelné ID operace, změnu migrace vytvoření tabulky
a přesun působnosti deklarace při změně `search_path`. Ověř opakovanou
úpravu CRLF s doloženým předchozím raw otiskem a výsledným ID
příkazu vytvoření, jehož pořadí se může změnit, i studený případ bez
tohoto dokladu. Tento důkaz pokrývá dílčí část W02-AC01.
[Podporovaný rozsah](../stage-content-cache.md#historické-důvody-vlastněných-omezení-flyway) ·
[Záznam ověření](../changes/282_preserveHistoricalFlywayOwnerRechecks.md).

## Historický místní člen složeného cizího klíče

Pro kroky 2 až 4 ověř důvod `RECHECK` při změně dřívější vytvořující
operace nutného místního sloupce. Vyžaduj úplný lokální verzovaný replay,
přesnou vlastnící tabulku, obě seřazené strany složeného klíče a skutečné
cíle operací v témže snapshotu. Název omezení může přidělit replay. Zahrň stejně pojmenovaný sloupec mimo
vlastnící tabulku, starší graf a zachování čtecích výstupů. Jde o dílčí
rozsah W02-AC01 a T047-S03. [Doklad](../changes/291_indexLocalForeignKeyMembers.md).

## Dílčí místní čtení Flyway

Pro kroky 3 a 4 ověř shodu lokálního výběru Flyway při publikaci i živém
čtení. Odmítnutá cesta k volitelné konfiguraci při neaktivním Flyway má
umožnit čtení strukturálního grafu, pokud uložený graf nedokládá předchozí
místní replay. Ověř řízenou diagnostiku a zachování uložené generace při
odmítnuté cestě k volitelné konfiguraci aktivního nebo dříve zachyceného
Flyway a při odmítnutém nebo nečitelném aktivním migračním adresáři. Ověř také úspěšný
průchod po skutečném odstranění volitelné konfigurace. Při odmítnuté
konfiguraci odliš chybějící uložený graf od nečitelné či nepodporované
generace. Ověř společný zachycený replay pro graf i veřejné pokrytí packetu.
[Podporovaný rozsah](../stage-content-cache.md#místní-čtení-s-volitelnou-konfigurací-flyway) ·
[Záznam změny](../changes/267_alignLocalFlywayReaders.md).

Pro kroky 3 a 4 ověř závěrečný zápis `update --workspace` při souběhu čtení
Flyway a zdrojového inventáře. Po výměně pohledů musí v obou pořadích
pozorované změny vrátit kód 3 a zachovat předchozí revizi i bajty. Ověření
zahrnuje změnu manifestu, výměnu checkoutu a přírůstek v migračním
adresáři. Přírůstek odpovídající aktivnímu plánu musí vrátit kód 3, běžný
soubor mimo plán může přibýt při úspěšném zápisu. Nezávislý repozitář
zůstane shodný. Po ustálení vstupů porovnej opakovaný zápis se studeným během.
[Podporovaný rozsah](../stage-content-cache.md#závěrečná-kontrola-zápisu-workspace) ·
[Záznam ověření](../changes/268_guardWorkspaceFinalPublication.md).

Pro kroky 3 a 4 ověř diagnostiku relativní cesty při zamítnutém čtení
vybraného SQL souboru po jeho nalezení v migračním adresáři. Místní i
workspace zápis mají při odmítnutí zachovat předchozí generaci. Po obnovení
přístupu ověř novou generaci a běžný výběr migračních souborů.
[Popis kontraktu](../stage-content-cache.md#nečitelný-migrační-soubor-flyway) ·
[Záznam změny](../changes/269_diagnoseUnreadableFlywayFile.md).

Pro kroky 3 a 4 ověř změnu běžného inventáře dříve přečteného checkoutu
během čtení pozdějšího checkoutu. Kód 3 musí zachovat předchozí revizi
grafu a bajty pohledů. Přidání vynechaného reportu mohou stávající
pravidla inventáře přijmout. Ověř opakovanou změnu dřívějšího checkoutu
během podmíněné kontroly takového reportu, přidání skrytého či
generovaného výstupu v závěrečném výčtu a shodu stabilního opakování se
studeným během.
[Podporovaný rozsah](../stage-content-cache.md#závěrečná-kontrola-zápisu-workspace) ·
[Záznam ověření](../changes/271_guardWorkspaceCheckoutSourceSweep.md).

## Větev, PR a Definition of Done

- Implementuj výhradně v samostatné větvi, doporučeně `feat/t003-s10-02-reverse-dependency-indexes`; do stejné větve nepřidávej jiný work package.
- Na konci vytvoř samostatný pull request do aktuálně určené cílové větve. PR musí odkázat na tento soubor, `T003-S10`, nadřazenou acceptance a nový change note; bez explicitního pokynu jej nemerguj.
- Hotovo znamená implementovaný omezený kontrakt, zelené požadované kontroly v oddělených cílových projektech podle AGENTS.md, aktualizované docs a zdokumentované zbývající hranice.
