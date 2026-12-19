# Zachování historického důvodu změny JVM při místním zápisu

19. prosince 2026. Dílčí krok T003-S10-W02, AC01 až AC04. Izolovaná příprava vychází z commitu `645d95d403bec703187bea4666eb47a59e56b7be`. Výchozí commit PR je `153e2b82a3bb2bca7ab0598cff9bb8a2daaecf02`. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md#akceptační-kritéria).

Místní `scan` a `update` při změně dříve zachycených JVM zdrojů vyřadily compiler vrstvu starého kontextu. Uložená diagnostika však přebírala jen obecný text chyby a po zápisu nebyly dostupné ani již ověřené cesty.

`graph_provider.py` u `STALE_COMPILER_CONTEXT` zachová původní `context_id` a v `historical_jvm_source_drift` uloží relativní `changed_paths` a `deleted_paths`. Seřazené cesty popisují potvrzenou zdrojovou část důvodu, která vyplývá ze změny bajtů nebo skutečné nepřítomnosti. Pokud se současně změní JAR, diagnostika může doložit zdrojovou část. Samotná změna JAR či konfigurace, nedostupný vstup bez doložené absence a dříve uložený obecný důvod mají dosavadní diagnostiku. Pro aktivní compiler symboly, volání a jejich doklady platí stávající výběr. Použije se stávající offline ověření, verze grafu i pravidla nativní inspekce.

```bash
kgmaker update --root ./service
```

Diagnostika je v `.kgmaker/graph.json`. [Podporovaný rozsah](../stage-content-cache.md#historická-změna-jvm-zdrojů) · [Ověření rozsahu](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy).

## Ověření a zbývající rozsah

Nativní izolovaný test založil dva kontexty skutečným Javacem 21. Současně změnil signaturu v jednom vybraném Java souboru, skutečně odstranil jiný vybraný soubor, změnil Flyway typ a OpenAPI operation ID. Při pozdní změně po výměně výstupu Mermaid skončil `update` kódem 3 se zachováním všech původních bajtů a revize. Při následném úspěšném zápisu výchozí základ očekávané pole neobsahoval, což reprodukoval jeden cílený test s raw kódem 1. Test blokoval spuštění procesu v offline příkazech, ověřil zachování nezávislého kontextu a pokryl i náhradu odstraněného souboru adresářem a stabilní přečtení staré diagnostiky.

Na připravené revizi prošlo deset cílených testů bez přeskočení s raw kódem 0. Zahrnují nativní Javac, stávající ochranu cílené K1 publikace, ověření nedostupné cesty a sedm kontrol zachování lokální generace. Nativní testy použily JDK 21.0.6 a dříve připnutý K1 worker. `git diff --check` prošel. Předběžná nezávislá review potvrdila rozsah opravy. Po suchém přenesení na merge #258 prošla klíčová nativní regrese. Nezávislé sondy dále ověřily dvě seřazené LF → CRLF změny a oddělení důvodu při samotné změně JAR. Při souběžné změně JAR a signatury uložily pouze potvrzenou změněnou zdrojovou cestu. Obě offline aktualizace v sondě s JAR skončily kódem 0. Sonda sama skončila kódem 0 a její obal následně vrátil kód 1.

Na stromu přijatého #260 s přenesenou opravou prošly oba cílené případy se skutečným Javacem. Jeden ověřil historický důvod po místním zápisu, druhý zachoval postup výslovné obnovy feature packetu. Oba prošly bez přeskočení s raw kódem pytest 0. Nadřazená relace po vypsání výsledku skončila kódem 1.

```bash
python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_reverse_dependency_index.py tests/test_graph_publication_concurrency.py \
  -k 'test_actual_javac_offline_update_retains_historical_source_drift or test_compiler_input_absence_distinguishes_unavailable_paths or (test_actual_jvm_isolated_stale_peer_publication_and_guards and k1) or test_local_source_publication_preserves_previous_generation'
```

Ověření přesného zveřejněného headu, úplná sada pro tento head a GitHub Actions mají v přípravě stav `NOT_RUN`. W02-AC01 zůstává `PARTIAL`. Samostatné ověření vyžaduje selektivní zápis důvodů pro doložené tranzitivní callery, shoda celé generace při čistém a opakovaném běhu a revize závěrů podle W05.
