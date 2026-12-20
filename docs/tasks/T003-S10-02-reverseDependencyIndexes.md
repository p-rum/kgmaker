# T003-S10-W02 — Reverse dependency indexes

- Work package ID: `T003-S10-W02`
- Milestone: `T003-S10`
- Revision: 1
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S10-W01; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC10`.

## Goal

Index callers, schema and contract evidence and feature conclusions for selective invalidation.

## Scope and contracts

- Primary files: `src/kgmaker/store.py, src/kgmaker/graph_provider.py, src/kgmaker/feature.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Před kódem ověř současný kontrakt ve zdroji a testech v oddělených cílových projektech podle AGENTS.md. Zapiš přesnou podporovanou matici a failing acceptance.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. signature, schema and contract changes with an independent module.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: signature, schema and contract changes with an independent module.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S10-W02-AC01:** Invalidate exactly the evidenced dependents with an auditable reason.
- **T003-S10-W02-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S10-W02-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S10-W02-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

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

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s10-02-reverse-dependency-indexes`.
- Open a separate PR against the verified target. Link this file, `T003-S10`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Hotovo znamená implementovaný omezený kontrakt, zelené požadované kontroly v oddělených cílových projektech podle AGENTS.md, aktualizované docs a zdokumentované zbývající hranice.
