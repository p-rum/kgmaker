# Otisk konfigurace JVM launcheru na Linuxu

[T003-S10-W01](../tasks/T003-S10-01-stageContentCache.md), kroky 1–5,
W01-AC01 až AC04 a T003-AC10. Zdrojová příprava vychází z přijatého
`7e6bd8f062f179d4e6a64cc12f888b5ef3a5be9d` se stromem
`94c532ac28e4380419041251d26e39258d344b2a`.

## Krok 1 — výchozí chování (AC01, AC03)

Na Linuxu dokončila živá inspekce testovacího zdroje s Temurinem
21.0.6+7 a připnutým K1 JVM workerem analýzu před zápisem. Po dočasném
odložení soukromé kopie `lib/jvm.cfg` se otisk launcheru nezměnil.
`java -version` ohlásilo chybějící `lib/jvm.cfg` a vrátilo kód 1. Stávající
finální kontrola přesto přijala výsledek, skutečný store změnil graf a
veřejná funkce vrátila kód 0. Po vrácení původních bajtů vrátil launcher
opět kód 0. Otisk samostatného dokladu je
`32fdab3826d115f0dc4d555f0fffc22f62fc54fada7bafda7bc20ee181a30417`.
Všechny stupně tehdy používaly `BYPASS / UNVERIFIED_REPLAY`.

## Krok 2 — otisk a kompatibilita (AC01, AC02)

[Otisk launcheru](../../src/kgmaker/extraction_cache.py) na Linuxu zahrnuje
přesný obsah `lib/jvm.cfg` relativně k vybranému skutečnému launcheru Java.
Používá stávající průběžný SHA-256 a stejný souborový klíč jako ostatní
platformní vstupy. Podporuje čitelný symbolický odkaz na konfiguraci.
Zachovává kompatibilitu graph/store v1–v3 a cache envelope v1.
Dřívější kandidáty je možné číst. Nově zachycená deklarace s jiným
obsahem vytvoří jiný klíč.

## Krok 3 — změna během publikace (AC01, AC03)

Chybějící nebo nečitelná konfigurace vyřazuje platný živý výsledek
z ukládání kandidátů. Samotné spuštění JVM může selhat dříve, pokud
chybí jeho vyžadovaný soubor. Při zmizení či změně konfigurace po
zachycení se u stávajícího ověření zápisu projeví rozdíl otisku a
`inspect code` vrátí `STALE` s kódem 3. Před první výměnou tak zůstanou
bajty a časy `graph.json`, `GRAPH.md` a `GRAPH.mmd` beze změny. Test
ověřuje skutečný store, uvolnění zámku i odstranění pomocných souborů.
Po stabilním opakování se zachytí platná konfigurace. Shodné bajty
v testu vrátí stejný klíč a platná změna obsahu vytvoří jiný klíč.

## Krok 4 — přípravné kontroly (AC01 až AC04)

- Šest vybraných regresí na původních produkčních bajtech vrátilo
  6 FAIL / 0 SKIP, raw kód 1. JUnit SHA-256
  `9a6ca2b872775d7ed1ee8c3fc37dca2dd95a926f7f4b46925c87fe816fa12f0b`.
  Dva parametry se skutečným workerem dospěly k okamžiku skutečného zápisu,
  ale původní kód nevrátil očekávaný stav `STALE`.
- `tests/test_stage_content_cache.py` má po opravě 98 PASS / 0 SKIP, raw kód 0.
  Pokrývá přesný otisk, změnu obsahu, symbolický odkaz, chybějící a nečitelné
  bajty, dosavadní platformní soubory a chování mimo Linux. JUnit SHA-256
  `f19c4ca6dab978dd458c106e1ea280d0ee4957665ec72cefc5bc68fbe6109f42`.
- Nativní soubor `tests/test_stage_content_cache_actual.py` má 12 PASS / 0 SKIP,
  raw kód 0. Zahrnuje oba případy `test_actual_jvm_config_drift_before_replace_preserves_generation`,
  dřívější kontroly launcheru, skutečný Javac 21, Kotlin K1/K2 a TypeScript.
  JUnit SHA-256 `d0bb02b77732cc82d0902569728193477f08f7955a7a361d00b2a421678a9781`. Po úpravě názvů lokálních
  proměnných v nové fixture kvůli přesnosti grafu prošlo znovu všech 12 případů.
  První přípravný běh se stejnými identitami má JUnit SHA-256 `91171d3a2363106b89f0e7fea8d8e35d4b69cd5a81c0d8a7e93b0df0cfd31b49`.

```sh
python -B -m pytest -q -p no:cacheprovider --assert=plain \
  -o tmp_path_retention_policy=failed tests/test_stage_content_cache.py
PATH="$jdk_root/bin:$PATH" JAVA_HOME="$jdk_root" KGMAKER_REQUIRE_WORKERS=1 \
  python -B -m pytest -q -p no:cacheprovider --assert=plain \
  -o tmp_path_retention_policy=failed tests/test_stage_content_cache_actual.py
```

Nativní ověření používá připravené distribuce v `workers`, Temurin
21.0.6+7 a CPython 3.13. V přípravě mají úplná sada pro zveřejněnou revizi,
formální review, hostované CI a přímá kontrola merge stav `NOT_RUN`.

## Krok 5 — návody a mez rozsahu (AC04)

Se standardním Linux JDK použijte stávající `kgmaker inspect code --root ./service`.
[README](../../README.md#obsahová-cache-explicitní-inspekce-t003-s10-w01) ·
[Kontrakt cache](../stage-content-cache.md#použití) ·
[Compiler inspekce](../compiler-inspection.md#obsahová-cache-inspekčních-stupňů-t003-s10-w01) ·
[Acceptance](../acceptance-inventory.md#t003-s10-w01--obsahová-cache-explicitních-inspekčních-stupňů) ·
[Matice stavu](../production-analysis-progress.md)

Tento krok ověřuje konkrétní vstup Linux JDK. Používá stávající syntaxi CLI a formáty
úložiště. W01-AC01 a W01 zůstávají `PARTIAL`. Úplné vymezení běhových vstupů a
nezávislý doklad původu persistentního výsledku zůstávají otevřené.
[Issue #116](https://github.com/p-rum/kgmaker/issues/116)
