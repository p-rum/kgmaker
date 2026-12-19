# Stav grafu po zachycení offline exportu Confluence

19. prosince 2026. Dílčí změna T001-S03 pro T001-FA-20.
Výchozí commit `fca989ee8a890a7b85beafd93ed9e3f55719523f` (merge #252),
strom `fda6d15396bb947083a346b1cc7a7ca42540dd00`. Připravený zdrojový
strom `d4a3feb1f8243c10b66acd1bdfedb2bf821703af`.
Výchozí revize tohoto PR je `a2459616b8a175f6f396dc6e2db75ef125ea9e12`,
strom `b414162d0fd1354a6755180dbc8c2dedf0f4c21a` po [sloučení #254](https://github.com/p-rum/kgmaker/pull/254). Samostatná sonda na shodném
stromu ověřila aktuální zachycený export s čitelnou Flyway migrací,
diagnostiku nečitelného SQL souboru a úspěšné čtení po obnovení přístupu.
[Zadání T001](../tasks/1_featureAnalysis.md) ·
[CLI příklady](../architecture.md#captured-confluence-views).

## T001-S03, T001-FA-20 — zachycená dokumentační evidence

Při scanu s reportem mimo projekt byly otisky zdrojů stabilní. `status`
přesto porovnával celý uložený a aktuální graf a hlásil zastarání.
`check` generoval živý pohled bez zachycených tvrzení, takže odmítl uložené
pohledy s vazbou `documented_calls` mezi dvěma produkčními uzly.

`src/kgmaker/confluence.py` pro srovnání zdrojů vynechává uzly zachyceného
exportu se známou identitou a přiřaditelné vztahy. Vazba mezi dvěma uzly kódu
vyžaduje doložení subjektu přes `documented_in` pro stejný dokument a jeho
cestu. Běžné sémantické vazby `references` zůstávají v porovnání.
`src/kgmaker/cli.py` při `check` vyžaduje aktuální zdroje, sémantiku
a compiler kontexty. Potom z aktuálních metadat a zachycených uzlů a vazeb
vytváří očekávaný Markdown i Mermaid. Oba příkazy upřesňují původ
dokumentační evidence.

Běžné pohledy lze ověřit bez lokálního grafu JSON. Ověření pohledů se
zachycenými tvrzeními využívá uložený graf ve stávajícím formátu.
`docs check` samostatně přečte aktuální export a obnoví validační index
a report. K publikaci nového zachycení v grafu slouží `scan` se zvoleným
exportem. Nový report uvnitř projektového kořene může při následném
čtení vstoupit do inventáře zdrojů. Tato překážka má samostatný rozsah.

## T001-S03, T001-FA-20 — jedna načtená generace po review

První revize `check` načetla celý uložený graf po jeho předchozím načtení
kvůli compiler kontextům. Posudek reprodukoval dva odečty i u projektu bez
exportu. Když se mezi odečty změnil uložený graf, druhý odečet mohl načíst
novější generaci pro dokumentační vazby.

`status` a `check` předávají jednu načtenou generaci přes
`src/kgmaker/feature.py` do `src/kgmaker/graph_provider.py`, aby
projekce compiler kontextů i srovnání zachycených vazeb vycházely ze stejného
pozorování. Už zjištěná absence grafu umožňuje běžné ověření pohledů bez
dalšího čtení. Vstupy Flyway dál používají vlastní kontrolu #252 při odmítnuté
konfiguraci, včetně ověření dokladu uloženého dřívějšího replaye.

## Ověření v Cloud Environment

- První regrese nad `a10e7e3` měla čtyři očekávaná selhání a dvě průchozí
  kontroly, raw exit 1. Na první opravě prošlo šest případů bez přeskočení.
  Pokrývají změnu zdroje, sémantiky, obou pohledů, vazbu mezi produkčními
  uzly a pozdější přezkoumání exportu.
- Sedm nových případů nad první revizí přenesenou na zdroj odpovídající
  #252 mělo šest očekávaných selhání a jednu průchozí kontrolu, raw exit 1.
  Pět případů odhalilo duplicitní odečet běžného, zachyceného nebo
  chybějícího grafu. Šesté selhání použilo novou generaci ze skutečného
  `scan --no-docs` mezi odečty. Aktuální kontrola po opravě dokončí
  ověření nad původní generací a další kontrola odhalí staré pohledy.
- Na připravené opravě prošlo 14 cílených testů bez přeskočení, raw exit 0.
  Po bajtově shodném přenesení na merge #252 prošlo 199 testů z šesti
  relevantních modulů bez přeskočení, raw exit 0. Tato sada pokrývá
  také čtecí kontroly #252. `git diff --cached --check` prošel.
- Skutečný Temurin 21.0.6+7 doložil atribuci `JAVAC_ATTRIBUTED_SYMBOL`.
  Příkazy `status` a `check` vracejí kód 0 po původním scanu i po
  přezkoumání exportu a přemístění jeho adresáře. Validační index zachytil
  verzi 2. Zveřejněný graf a oba pohledy zachovaly verzi 1 a stejné bajty
  i čas poslední změny. Změna konců řádků Java vstupu zachovala
  normalizované otisky zdrojů, vyvolala compiler `STALE` a oba příkazy
  vrátily kód 2. Celá sonda doběhla s raw exitem 0.
- Ve společné fixture s Confluence a aktivním Flyway prošly scan
  i oba čtecí příkazy. Skutečná ztráta čitelnosti migračního adresáře
  vedla k diagnostice s jeho cestou a kódu 2 u obou příkazů. Po obnovení
  práv opět oba vrátily 0. Bajty i časy zápisu grafu a pohledů zůstaly
  shodné. Celá sonda doběhla s raw exitem 0.
- Veřejné relativní příklady s externím reportem prošly s raw exitem
  sondy 0. Kontrola běžných pohledů prošla po odebrání `graph.json`.
  Při výchozím interním reportu uvedl `status` nový soubor
  `docs/generated/confluence-inconsistencies.md` a spolu s `check`
  skončil očekávaným kódem 2.
- Úplná sada, GitHub Actions a ověření zveřejněného headu mají v tomto
  přípravném záznamu stav `NOT_RUN`. T001-FA-20 zůstává `PARTIAL`.

```bash
python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_scanner.py \
  -k 'captured_confluence or check_command_works_without_local_json_index'
python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_scanner.py \
  tests/test_confluence_configuration.py tests/test_confluence_sync.py \
  tests/test_graph_publication_concurrency.py tests/test_graph_provider.py tests/test_feature.py

kgmaker scan --root ./service --confluence-dir ../export --confluence-report ../confluence-report.md
kgmaker status --root ./service
kgmaker check --root ./service
kgmaker docs check --root ./service --confluence-dir ../export --confluence-report ../confluence-report.md
```
