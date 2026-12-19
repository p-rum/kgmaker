# Historické důvody přímých a tranzitivních JVM callerů

19. prosince 2026. Dílčí oprava T003-S10-W02, kroky 3 až 5 a AC01 až AC04. Výchozí commit PR je `99745b2ddfcd3fa28a3c86550eeeaf3d130f46cd`. Izolovaná příprava navazuje na [#261](https://github.com/p-rum/kgmaker/pull/261) a jeho merge `729bc35952a6cdfea60ca2da8fe179f19b1a4342`. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md#akceptační-kritéria).

## Krok 3 — zápis původního důvodu

Místní aktualizace grafu při potvrzené změně dříve vybraného raw JVM vstupu označí starý compiler kontext jako zastaralý a vyřadí jeho aktivní vrstvu. Předchozí oprava uložila do `STALE_COMPILER_CONTEXT` potvrzené historické cesty. Důvody k opětovnému ověření dříve doložených přímých a tranzitivních volání po zápisu chyběly.

`graph_provider.py` sdílí s `dependency_impact` ověření compiler důkazů a průchod podle ID. `cli.py` a `feature.py` zapínají odvození při místním `scan`, `update` a `build`. Zapisovač získá z potvrzené změny bajtů nebo fyzické absence původní raw zdrojový svědek. Důkaz o deklaraci volání či reference a jeho rozlišení musí patřit do jednoho původního kontextu. V dalším kroku rozhoduje přesné ID volajícího symbolu. Samotná společná cesta s nezávislou metodou průchod nerozšiřuje.

Volitelné pole `historical_jvm_caller_rechecks` ponechá v dosavadní verzi grafu cesty, ID symbolů, call-site ID, ID historických dokladů, původní `context_id` a `dependency_raw_sha256`. Stav `RECHECK` označuje volání k ověření při nové inspekci. Doklad pokrývá dřívější vztah a změnu vstupního souboru. Aktuální compiler fakta mají dosavadní validaci. U nepodporované hodnoty `kind`, chybějícího lokátoru nebo nesouhlasícího dokladu zachová zápis potvrzenou historickou cestu. Pro tento vstup nezaloží důvod volání. Místní zapisovač používá již načtenou generaci a existující pozorování zdrojů. Tím zachová současný rollback, formát grafu a nativní chování inspekce.

```bash
kgmaker update --root ./service
```

Diagnostiku najdeš v `.kgmaker/graph.json`. [CLI, uložený záznam a rozsah](../stage-content-cache.md#historické-důvody-volání-jvm) · [Ověření rozsahu](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy).

## Krok 4 — test skutečného Javacu

Výchozí nativní regrese použila skutečný řetězec `Consumer → Bridge → Target`, nezávislé metody se stejnou cestou, samostatný compiler kontext a změny Flyway a OpenAPI. Po platné aktualizaci chybělo pole s volajícími. Případ skončil očekávaným raw kódem 1. První přípravná revize měla 13 cílených průchodů bez přeskočení s raw kódem 0. Ověřila také zachování starého grafu při pozdní změně po výměně výstupu Mermaid.

Nezávislé review reprodukovalo další konkrétní případ. Starší čitelný graf obsahoval JSON pole v `Edge.kind` u vyřazovaného kontextu. Původní zapisovač po #261 vrátil kód 0. První návrh auditu skončil výjimkou a kódem 1. Doplněná kontrola typu před členstvím v množině zachovala dosavadní vyřazení staré hrany i stav `STALE`. Cílený test `test_actual_javac_records_historical_callers_only_in_local_publication` na R2 prošel se stock Javacem bez přeskočení, kód 0. Samostatné sondy stejného Javac capture rozlišily platný doklad, nepodporované pole a objekt, zachování potvrzené historické cesty a vyřazení starých aktivních důkazů. Nezávislé přípravné sady na merge #261 měly 4 a 3 průchody bez přeskočení, obě s raw kódem 0. R2 má předběžné nezávislé Correctness a Steelman schválení nad těmito zdroji.

## Krok 5 — hranice ověření

Cílená sada zaznamenává skutečný Javac se zachováním samostatného kontextu a předchozí generace při odmítnutém zápisu. Ověřuje rovněž nezměněný veřejný `impact` pro compiler a migrační důkazy a blokuje spuštění procesu v offline příkazech. V této přípravné revizi měly úplná sada pro zveřejněný head a GitHub Actions stav `NOT_RUN`. W02-AC01 zůstává `PARTIAL`. Samostatné ověření vyžadují ostatní vztahy, selektivní revize závěrů podle W05 a shoda celé generace při čistém a opakovaném běhu.
