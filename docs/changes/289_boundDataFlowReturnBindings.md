# Omezení přílohy vazeb návratové hodnoty v data-flow

19. prosince 2026. T043-S02, S04 a S05, dílčí T043-AC01, AC04, AC05 a AC06.
Výchozí commit PR `198c6715f91a46316bf21ad2b7b244730370fed7`.
[Zadání T043](../tasks/T-043_bound-view-performance.md) ·
[Akceptační inventář](../acceptance-inventory.md#t043--limity-velikosti-a-výkonu-pohledů).

## S02 — příloha vztahového reportu

Pohled `data-flow` mohl i při jediném vybraném uzlu vydat všechny vazby
návratové hodnoty ze zvoleného scope a kontextu. Společná finalizace v
`src/kgmaker/flow_report.py` uchová v `return_consumer_bindings` nejvýše
256 původních řádků v dosavadním pořadí podle zdroje, cíle a druhu vazby.
`FLOW_RETURN_ANNEX_LIMIT` uvádí mez, počet vynechaných řádků a SHA-256
kanonického UTF-8 pole jejich ID. Stejná mezera je v JSON, Mermaid a
Markdownu. Výřez zachová původní scope reportu, kontexty a compiler proof
uchovaných řádků.
Neplatný typ vynechaného řádku, chybějící ID nebo neserializovatelná
vynechaná hodnota přeruší publikaci před výměnou výstupu.

Limit platí pro samostatnou přílohu. Význam příznaku `truncated`,
uzlový a hloubkový rozpočet, grafové schéma, uložené důkazy a HTTP příloha
zachovávají existující kontrakty. Dílčí stav zůstává `MERGED / PARTIAL`.
Per-call vazby reportu `process`, strukturální mezery a souhrnný bajtový
rozpočet mají vlastní rozsah.

## S04 — reprodukce a kontroly

Základní nativní sonda s Javacem 21.0.6/K1 ukázala při limitu jednoho
viditelného uzlu 301 vazeb a 549 498 bajtů JSON pro 100 běžných řetězců
`supply → assignment → consume`, bez vlastního záznamu o vynechání.

Izolovaná regrese před opravou skončila kódem 1 (4 FAIL a 3 PASS).
Po opravě cílená sada `test_t043_bound_view_performance.py` a
`test_unified_flow_views.py` s připnutým Javacem, TypeScriptem, Reactem
a Mermaid prošla s kódem 0 (135 PASS a 0 SKIP). Sada ověřuje původní
HTTP přílohu, pořadí, tři formáty,
přesný souhrn, opakovanou finalizaci a zachování předchozího souboru
při neplatné vynechané hodnotě. `git diff --check` prošel.

Při přesně 256 vazbách vydal základ a kandidát bajtově shodné JSON,
Mermaid i Markdown. Při 259 vazbách ponechal kandidát stejných prvních
256 řádků a ve všech formátech uvedl počet tří vynechaných vazeb
a shodný otisk jejich ID.
Veřejný příkaz ve všech případech vrátil kód 0. Formáty pohledů
`integrations`, `control-flow` a `process` měly bajtově shodný výstup
před i po změně. Atomický zápis měl kód 0. Zrušení náhrady s kódem 4
zachovalo bajty i časy zdroje, indexu a posledního reportu. Skutečný
parser Mermaid 11.4.1/jsdom 26.0.0 ověřil nadlimitní výstup s jedním
viditelným uzlem a bez hrany, kód 0. Samostatná kontrola skutečného SVG
vrátila stejný výsledek s testovacím `maxTextSize=1000000`. Celková
velikost dokumentu nadále závisí i na velikosti jednotlivých důkazů.

Úplná sada pro publikovanou revizi a GitHub Actions mají v přípravě
stav `NOT_RUN`.

## S05 — veřejný příklad a rozsah

```sh
kgmaker flow render --root project --entry METHOD_ID --context CONTEXT_ID --view data-flow --max-nodes 1 --format json
```

[Kontrakt reportu](../unified-flow-views.md) ·
[Stav projektu](../production-analysis-progress.md).
