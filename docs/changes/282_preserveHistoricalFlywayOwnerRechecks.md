# Historické důvody vlastněných omezení Flyway

19. prosince 2026. Dílčí oprava T003-S10-W02, kroky 3 až 5 a AC01 až AC04. Výchozí commit PR je `111759b6d67461be9b018a2f2a4a872534668910`. Příprava R2 nad `2fda5080d2d9b5a18bbd16cb8e0075a9f11003b7` navazuje na místní ochranu publikace grafu. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md#akceptační-kritéria).

## Krok 3 — potvrzená změna migrace při zápisu

Lokální `scan`, `update` a `build` při úplném verzovaném replayi mohou uchovat historický důvod `SCHEMA_DEPENDENT / RECHECK` pro samostatně deklarované omezení vlastní Flyway tabulky. Původní graf musí doložit přesné operace vytvoření tabulky a jejího omezení v témže místním replayi. Zachycený plán musí doložit bajtovou změnu dříve vybrané migrace vytvoření tabulky a shodné bajty samostatné deklarace omezení. Nová úplná projekce musí zachovat tutéž vazbu ve stejné konfiguraci. Příkaz vytvoření téže tabulky musí stále patřit do původní migrace. Jeho řádek se může posunout.

`HISTORICAL_FLYWAY_OWNER_RECHECK` v `.kgmaker/graph.json` obsahuje `affected`, původní operaci, identitu tabulky a omezení a starý i nový raw otisk migrace. `source_line` odpovídá původní samostatné deklaraci omezení. `operation_line` ukazuje na původní příkaz vytvoření tabulky. Navazující místní `scan`, `update` a `build` při stejném `schema_snapshot_fingerprint` uchovají již uložený záznam. Jiný zapisovač může mezitím záznam vyřadit. Po `hook-context` bez záznamu potřebuje nový lokální zápis znovu potvrzenou změnu. Studený běh sestaví aktivní schéma a pohledy ze současných vstupů. Stávající kontrola revize, zdrojů a Flyway chrání původní JSON a pohledy při odmítnutí zápisu.

```bash
kgmaker update --root ./service
```

Rozsah patří k lokálnímu úplnému replayi s dostupnou původní migrací. Samostatný důkaz vyžaduje smazání vlastníka, přejmenování, index, neúplný plán, změna konfigurace a jiné druhy závislostí. `impact --evidence-only` dál porovnává právě uloženou generaci. [Diagnostika a příklad](../stage-content-cache.md#historické-důvody-vlastněných-omezení-flyway) · [Ověření rozsahu](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy).

## Krok 4 — testy nad odděleným cílovým projektem

Výchozí veřejná sonda doložila přesnou `contains_constraint` vazbu pro dřívější `CREATE TABLE customer` a samostatnou deklaraci `UNIQUE(code)`. Před opravou `impact --evidence-only` vrátil přesný historický důvod a běžný `update` správně promítl typ `BIGINT`. Uložený graf tento důvod ztratil. Test `test_local_publication_preserves_historical_flyway_owner_recheck[update]` na výchozím zdroji skončil raw kódem 1 právě na chybějícím záznamu.

Revize R1 měla dvě další reprodukované regrese. U čitelné starší operace s číselným ID skončil `update` kódem 1. Po přesunu vytvoření tabulky z V1 do V0 vrátil kód 0 a nesprávně uchoval důvod pro V1. `test_local_flyway_rebuild_ignores_unqualified_historical_owners` na R1 ověřil oba nevyhovující výsledky, raw kód testovacího běhu 1. Ve veřejném porovnání R2 obě aktualizace vrátily kód 0. Nový aktivní graf odpovídal aktuální migraci a oba případy vynechaly historický důvod.

Přípravná veřejná sonda nad R2 měla sedm běžných volání s raw kódem 0. Potvrdila přesný starý a nový otisk, uchování záznamu při druhém zápisu, aktivní shodu se studeným během a shodné bajty Markdown a Mermaid pohledů. Nezávislá sonda ověřila posunutý řádek `CREATE`, následné vyřazení záznamu příkazem `hook-context` a další `scan` s raw kódem 0 v každém kroku. Cílené případy pokrývají tři veřejné aliasy, pozdní změnu odmítnutou raw kódem 3, zachování předchozích bajtů a případy neúplného replaye, fyzické absence a změny samostatné deklarace či konfigurace. Cílená sada zaznamenala 149 průchodů bez přeskočení s raw kódem 0. Dva přípravné testy s Temurin Javacem 21.0.6+7 prošly bez přeskočení s raw kódem 0.

## Krok 5 — stav pokrytí

W02-AC01 zůstává `PARTIAL`. Příprava pokrývá dříve doložené vlastněné omezení při potvrzené změně bajtů jeho stále existující verzované migrace. V době izolované přípravy měly ověření přesného zveřejněného headu, integrační revize, úplná sada a GitHub Actions stav `NOT_RUN`.
