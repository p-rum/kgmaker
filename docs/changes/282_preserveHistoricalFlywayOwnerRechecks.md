# Historické důvody vlastněných omezení Flyway

19. prosince 2026. Dílčí oprava T003-S10-W02, kroky 3 až 5 a AC01 až AC04. Výchozí commit PR je `1f2eadc646c2e00bfb0020c304831fa4cfe108fd`. Izolovaná příprava R4 nad `111759b6d67461be9b018a2f2a4a872534668910` navazuje na místní ochranu publikace grafu. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md#akceptační-kritéria).

## Krok 3 — potvrzená změna migrace při zápisu

Lokální `scan`, `update` a `build` při úplném verzovaném replayi mohou uchovat historický důvod `SCHEMA_DEPENDENT / RECHECK` pro samostatně deklarované omezení vlastní Flyway tabulky. Původní graf musí doložit přesné operace vytvoření tabulky a jejího omezení v témže místním replayi. Zachycený plán musí doložit bajtovou změnu dříve vybrané migrace vytvoření tabulky a shodné bajty samostatné deklarace omezení. Nová úplná projekce musí potvrdit stejné vlastnictví v nezměněné konfiguraci, stejnou migraci vytvoření tabulky a přesnou operaci vytvoření omezení včetně pořadí příkazu. Řádek příkazu `CREATE TABLE` se v jeho migraci může posunout. `cli.py` předá už načtený graf do `inspection.py`. `graph_provider.py` ověří deklarace z původního grafu i z již zachyceného replaye.

`HISTORICAL_FLYWAY_OWNER_RECHECK` v `.kgmaker/graph.json` obsahuje `affected`, identitu tabulky a omezení a starý i nový raw otisk migrace. `source_line` odpovídá původní samostatné deklaraci omezení. `operation_id` a `operation_line` ukazují na původní příkaz vytvoření tabulky. `after_operation_id` dokládá přesný příkaz `CREATE TABLE` ve výsledném replayi, k němuž náleží `after_sha256`. Navazující místní `scan`, `update` a `build` při stejném `schema_snapshot_fingerprint` uchovají již uložený záznam. Jiný zapisovač může mezitím záznam vyřadit. Po `hook-context` bez záznamu potřebuje nový lokální zápis znovu potvrzenou změnu. Studený běh sestaví aktivní schéma a pohledy ze současných vstupů. Stávající kontrola revize, zdrojů a Flyway chrání původní JSON a pohledy při odmítnutí zápisu.

Při další úpravě CRLF může předchozí záznam doložit původní raw otisk. Musí patřit ke stejnému starému Flyway snapshotu, stejné tabulce, omezení a cestám. `after_operation_id` a `after_sha256` musí souhlasit s uloženým vznikem tabulky. U staršího záznamu s jediným ID musí tomuto vzniku odpovídat `operation_id`. Při studeném záchytu CRLF, u něhož je k dispozici pouze normalizovaný otisk scanneru a tento doklad chybí, důvod nevznikne.

```bash
kgmaker update --root ./service
```

Rozsah patří k lokálnímu úplnému replayi s dostupnou původní migrací. Samostatný důkaz vyžaduje smazání vlastníka, přejmenování, index, neúplný plán, změna konfigurace a jiné druhy závislostí. `impact --evidence-only` dál porovnává právě uloženou generaci. [Diagnostika a příklad](../stage-content-cache.md#historické-důvody-vlastněných-omezení-flyway) · [Ověření rozsahu](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy).

## Krok 4 — testy nad odděleným cílovým projektem

Výchozí veřejná sonda doložila přesnou `contains_constraint` vazbu pro dřívější `CREATE TABLE customer` a samostatnou deklaraci `UNIQUE(code)`. Před opravou `impact --evidence-only` vrátil přesný historický důvod a běžný `update` správně promítl typ `BIGINT`. Uložený graf tento důvod ztratil. Test `test_local_publication_preserves_historical_flyway_owner_recheck[update]` na výchozím zdroji skončil raw kódem 1 právě na chybějícím záznamu.

Revize R1 měla dvě další reprodukované regrese. U čitelné starší operace s číselným ID skončil `update` kódem 1. Po přesunu vytvoření tabulky z V1 do V0 vrátil kód 0 a nesprávně uchoval důvod pro V1. `test_local_flyway_rebuild_ignores_unqualified_historical_owners` na R1 ověřil oba nevyhovující výsledky, raw kód testovacího běhu 1. Ve veřejném porovnání R2 obě aktualizace vrátily kód 0 a vynechaly historický důvod. Tyto kontroly prošly také na R3.

Nezávislá kontrola revize R2 `bc8a3ec50ba9f1c5662a79bdfcb7d7977b15b25f` doložila dvě další odchylky. Změna `search_path` přesměrovala nezměněnou deklaraci V2 na jinou tabulku a veřejné omezení vytvořila V4. Aktuální schéma bylo správné. Záznam u veřejného omezení odkazoval na V2. Při druhé doložené úpravě CRLF se záznam ztratil. Cílený běh nad přesnou R2 skončil dvěma očekávanými selháními, třemi průchody a raw kódem 1.

Veřejné porovnání prvního případu mělo na R2 i R4 pět volání s raw kódem 0. Aktivní replay a původní `impact` se shodovaly. R4 vynechala chybný nový historický důvod. Samostatná přípravná sonda nad R4 zahrnula 22 veřejných volání s raw kódem 0, včetně druhé úpravy CRLF, návratu CRLF na LF, opakování, studeného běhu a ztráty záznamu po `hook-context`.

Kontrola R3 našla ztrátu důvodu při následné úpravě po vložení příkazu `SET search_path` před `CREATE TABLE`. První zápis správně uložil původní operaci. Druhý zápis vrátil kód 0 a už další důvod nedoložil. `test_local_flyway_recheck_after_owner_statement_moves` měl na R3 dvě očekávaná selhání a raw kód 1. Ve srovnání po 21 veřejných voláních na R3 a R4 vrátila všechna volání kód 0. R4 při následující čistě bajtové úpravě CRLF na LF i při změně hodnoty v CRLF doložila přesnou dvojici otisků a identitu výsledného příkazu vytvoření. Posun pouze o komentářový řádek fungoval v obou revizích.

Běžná místní sonda měla sedm volání s raw kódem 0 a potvrdila shodu aktivního grafu a pohledů se studeným během. Cílená sada R4 měla 154 průchodů bez přeskočení s raw kódem 0. Ověřila také pozdní změnu odmítnutou raw kódem 3 a zachování předchozích bajtů. Dva testy s Temurin Javacem 21.0.6+7 prošly bez přeskočení s raw kódem 0.

## Krok 5 — stav pokrytí

W02-AC01 zůstává `PARTIAL`. Příprava pokrývá dříve doložené vlastněné omezení při potvrzené změně bajtů jeho stále existující verzované migrace. V době izolované přípravy měly ověření přesného zveřejněného headu, integrační revize, úplná sada a GitHub Actions stav `NOT_RUN`.
