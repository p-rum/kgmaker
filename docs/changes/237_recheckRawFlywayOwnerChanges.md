# Čtecí kontrola Flyway omezení po změně konců řádků

Tento krok pokrývá dílčí `T003-S10-W02` a `T003-AC10`. W02 zůstává `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) · [Podmínka W03](../tasks/T003-S10-03-negativeLookupInvalidation.md)

## Krok 1 — výchozí stav a reprodukce

Integrace vychází z přijatého `main` `d5a720b4674477d7079aa082506f9adf37a68fa9` po sloučení #221. [Předchozí změna T034](236_renderCurrentProcessId.md) · [Předchozí změna W02](235_preserveFlywayFrontendPublication.md)

Na `9ecf1163d0dbc0d5f6a405b8db74c080409e23be` veřejný `impact` v obou případech vrátil důvod `contains_constraint` po změně textu, ale vynechal jej při čisté změně LF→CRLF. Uložený raw SHA-256 byl přitom shodný s původním strukturálním otiskem. Sonda pokrývá samostatné omezení na tabulce doložené operací `CREATE TABLE` i přesné poslední `ALTER TABLE … RENAME TO …`. SHA-256 původní diskové sondy je `bb60b5d91a2e6050b1cb6542e480d1602866d9c205c6f35c1de785be04b4ca94`. [Dřívější doklad vlastnictví](218_recheckOwnedFlywayConstraints.md) · [Dřívější doklad přejmenování](222_recheckOwnedFlywayTableRename.md)

## Krok 2 — uložený doklad a kompatibilita

`T003-S10-W02-AC01` a `T003-S10-W02-AC02`. Čtecí index předává již ověřený historický raw SHA-256 z příkazu vytvoření tabulky nebo z dokladu jejího přesného posledního přejmenování. Používá stávající výběr podle cesty a identity vlastnící tabulky. Formáty grafu v1/v2/v3 a uložených dat zachovávají stávající podobu. [Čtecí index](../../src/kgmaker/graph_provider.py) · [Původ migračního dokladu](../../src/kgmaker/schema_replay.py)

## Krok 3 — čtecí dopad a hranice

`T003-S10-W02-AC01` a `T003-S10-W02-AC03`. Čistá změna LF→CRLF může vrátit `SCHEMA_DEPENDENT / RECHECK` v `affected` při prázdném `changed_sources`. Stávající průchod zahrne již doložené vazby téže cesty a identity tabulky. Jiná tabulka ze stejného souboru se tímto výběrem neaktivuje. Důvod vlastněného indexu dál vyžaduje potvrzené smazání původní migrace. Odlišný historický raw a strukturální otisk, například při původní migraci s CRLF, a cesta mimo strukturální inventář neposkytují doklad potřebný pro tento případ. Čtení zachovává bajty, časy i revizi uloženého grafu a migrační vstupy. [Podporované příkazy a rozsah](../stage-content-cache.md#selektivní-dopad-změn) · [Flyway replay](../flyway-workspace-proofs.md#flyway-schema-reconstruction)

## Krok 4 — přesné ověření

Cílené veřejné testy spustily `scan` a `impact` v dočasných repozitářích. Ověřují oba případy vlastnictví, původní CRLF, cestu mimo scanner, nezměněný vstup, běžnou změnu textu, nezávislou tabulku ve stejném souboru a index po potvrzeném smazání. `impact` v testu nespustil proces, nový scan ani replay. Na zmrazeném stromu `c19bac373334958854d2991738d04bf5394bf273` veřejná disková sonda zachovala shodný výsledek po bajtové i textové změně v obou doložených případech. SHA-256 sondy je `e4059572b6fbf1fd717f9f0523f4923b4daa61882a15bb8e506412ab1c1e8cc8`. [Trvalé testy](../../tests/test_reverse_dependency_index.py)

| Kontrola | Kód | Výsledek | SHA-256 dokladu |
| --- | --- | --- | --- |
| Regrese před opravou na výchozím zdroji | 1 | 2 FAIL, 3 PASS, 165 mimo výběr | `566557519d99c7331d020da3b16073907bea270f925d6417c2f515fedb3a3403` |
| Cílené čtecí regrese | 0 | 50 PASS, 0 SKIP, 120 mimo výběr | `d44915bfda1b40c965b659ec50f6792124c9fc0a96629758274593979b060bf3` |
| Doprovodné Flyway a publikační CAS testy | 0 | 31 PASS, 0 SKIP | `dee46a46231dd98727d0b3fefb84ae2ae55d8e94b4cc51ccdd69571cc3ad7e56` |

Běhy v Cloud pracovním stromu používaly `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` a ověřený import ze zkoušeného zdroje.

```bash
python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_reverse_dependency_index.py -k 'public_impact_uses_verified_raw_flyway_owner_history'
python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_reverse_dependency_index.py -k 'public_impact_requires_proven_owned_flyway_constraint or public_impact_uses_verified_raw_flyway_owner_history or public_impact_requires_exact_captured_table_rename or public_impact_requires_versioned_index_of_confirmed_deleted_owner or schema_dependency_follows_prior_migration_operations'
python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_flyway.py tests/test_graph_publication_concurrency.py
git diff --cached --check
```

## Krok 5 — použití a stav

`T003-S10-W02-AC04`. Po změně konců řádků spusťte čtení nad poslední uloženou generací, ještě před dalším scanem. Zmrazená zdrojová změna má dvě nezávislá schválení nad stromem `c19bac373334958854d2991738d04bf5394bf273`. SHA-256 souhrnu je `8b2c980f9de3fc38502400b2113fcaeabceb73c6a8f90052971e34405fc0a855`. Pro výslednou revizi je připraveno 127 cílených testů a 25 volání veřejného CLI v pěti diskových scénářích. K okamžiku přenosu mají nativní běh, úplná sada, nezávislé review kandidáta a ověření sloučeného stromu stav `NOT_RUN`. [README](../../README.md) · [Acceptance inventář](../acceptance-inventory.md) · [Stav produkční analýzy](../production-analysis-progress.md)

```bash
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V1__customers.sql
```
