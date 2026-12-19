# Místní čtení při nedostupné volitelné konfiguraci Flyway

19. prosince 2026. Dílčí kroky 3 a 4 zadání T003-S10-W02, ověření pro krok 5.
Rozsah odpovídá T003-S10-W02-AC02, AC03 a AC04. Výchozí reprodukce běžela
na `707c236d734e269f5c768389843315f4bdec4963`. Cílené a širší ověření
zdrojového stromu proběhlo nad `d05f2a5973348e1351678fbb49d633711b5f8157`.
Aktuální výchozí commit je `a10e7e3fb53a19ff6f832b05a35f4540ba50a425`,
strom `be233f4406dce7eae68099562deb12e9463f5945`. [Sloučení #251](https://github.com/p-rum/kgmaker/pull/251).

[Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) ·
[Podporovaný rozsah](../stage-content-cache.md#místní-čtení-s-volitelnou-konfigurací-flyway).

## Problém

Lokální `scan` a stabilní `update` uspěly při neaktivním Flyway, když cesta
k volitelné konfiguraci `src/main/resources` vedla přes vynechaný odkaz na
vedlejší adresář. `status` a `check` při čtení stejného projektu skončily
výjimkou s kódem 1. `query`, entitní `impact` a `feature prepare` vrátily
kód 2. Příprava feature packetu četla konfiguraci i migrace samostatně
pro graf a pokrytí.

První oprava umožnila čtení neaktivního projektu. Nezávislá revize doložila,
že po nahrazení dříve použitého `src/main/resources` odmítnutým odkazem
vrátila tato oprava prázdný výsledek `query` a připravila nový packet bez
schématu. Uložený graf přitom dokládal přehrání migrace pro tabulku
`public.seed_inventory` aktivované pouze konfigurací `application.properties`.
Druhá revize rozpoznala čitelný uložený doklad. Revize ověřila také uložený
graf, který kvůli zákazu čtení nebo nepodporované verzi nelze zkontrolovat.
Před třetí opravou v těchto případech stále vznikl packet bez schématu.

## Změna

- `src/kgmaker/feature.py` používá zachycený `local_migration_plan` i pro
  živý místní graf. Pokud je konfigurace nedostupná a plán se nepodařilo
  sestavit, platný uložený doklad o místním Flyway replayi vyvolá chybu
  s cestami k nedostupným vstupům. Kontrola odliší existující, ale
  neověřitelný uložený graf od skutečně chybějící generace. Při skutečném
  odstranění konfigurace lze pokračovat se strukturálním grafem. Jediný replay v přípravě feature
  packetu slouží grafové projekci i veřejnému pokrytí.
- `src/kgmaker/schema_replay.py` používá jednu projekci veřejných operací
  pro výsledky přímého replaye i pokrytí ve feature packetu. Graf zachová
  vnitřní vazbu operace přejmenování tabulky.
- `status` a `check` v `src/kgmaker/cli.py` vracejí kód 2 s diagnostikou na
  stderr při odmítnuté cestě k volitelné konfiguraci aktivního nebo dříve
  doloženého Flyway nebo při odmítnutém či nečitelném aktivním migračním
  adresáři. Příprava nového feature packetu se v těchto případech zastaví
  s kódem 2.
- `tests/test_graph_publication_concurrency.py` a `tests/test_feature.py`
  ověřují neaktivní konfiguraci, odmítnutý aktivní odkaz, ztrátu dřívější
  aktivace a úspěšnou přípravu po skutečném odstranění konfigurace.
  Dvě regrese ověřují také nečitelný, nepodporovaný a skutečně chybějící
  uložený graf.
  `test_flyway_replay_stops_before_unstable_migration_capture` ověřuje
  částečný výsledek a obnovu při změně migrace po zachycení novým společným
  plánovačem. Veřejný tvar operací při přejmenování má samostatnou regresi.

Souborový `impact` včetně `--evidence-only` čte uloženou generaci.
Workspace používá vlastní výběr Flyway vstupů a u odmítnuté konfigurační
cesty vrátí vlastní řízenou diagnostiku. Pro graf, cache, CLI volby a
feature packet se zachovávají existující formáty.

## Ověření v Cloud Environment

| Výběr | Raw kód | Výsledek |
| --- | ---: | --- |
| Pět nových případů nad původním `707c236d` | 1 | 5 očekávaných selhání |
| Dva nové případy ztráty dřívější aktivace na první opravě | 1 | 2 očekávaná selhání |
| Dva nové případy neověřitelného uloženého grafu na druhé opravě | 1 | 2 očekávaná selhání |
| Cílené ověření třetí opravy nad `d05f2a59` | 0 | 16 průchodů bez přeskočení |
| Flyway, feature, workspace, publikace grafu, reverse dependency, scanner a memory nad `d05f2a59` | 0 | 356 průchodů, 36 přeskočení kvůli JDK 21 |
| Cílené ověření třetí opravy nad `a10e7e3` včetně stage cache | 0 | 128 průchodů bez přeskočení |
| Sondy živého čtení v oddělených projektech | 0 | Potvrdily chyby prvních revizí, správné odmítnutí třetí revize a úspěch při skutečné absenci generace |

Na první revizi vrátily `query` a `feature prepare` při ztrátě předchozí
aktivace kód 0. Na druhé revizi vrátily obě akce spolu s `status` a `check`
kód 2 s názvem nedostupné konfigurace a packet nevznikl. `update` vrátil
kód 3 a zachoval revizi, bajty i časy zápisu grafu a pohledů. Po skutečném
odstranění konfigurace prošla příprava packetu s kódem 0. Následný `update`
skončil kódem 0 a odstranil dříve přehrané schéma z nové generace.
Na třetí revizi skončí příprava kódem 2 také tehdy, když uložený graf
existuje pod nepodporovanou verzí nebo ho systém odmítne otevřít.
Při skutečně chybějícím uloženém grafu se packet připraví s kódem 0.
Nezávislá sonda na čerstvém cíli s vynechanou volitelnou konfigurací
ověřila `status` s kódem 1 bez čitelného grafu a `check` s kódem 2 bez
vygenerovaných pohledů. Po `scan` vrátily oba příkazy kód 0.

Samostatná sonda pokryla neaktivní konfiguraci bez dřívějšího replaye,
aktivní odmítnutou konfiguraci, aktivní odmítnuté umístění a aktivní
adresář s režimem `000`. Workspace i nadále používá svůj kontrakt a u
odmítnuté volitelné cesty vrací kód 2. Evidence-only vrací kód 0 nad
uloženou generací.

```bash
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_flyway.py tests/test_feature.py tests/test_workspace.py \
  tests/test_graph_publication_concurrency.py tests/test_reverse_dependency_index.py \
  tests/test_scanner.py tests/test_memory.py
```

Úplná sada a kontroly po vydání měly v přípravě stav `NOT_RUN`.
W02-AC01 zůstává `PARTIAL`.

## Příklad

Na cílovém projektu ověřte stav uloženého grafu a pohledů.

```bash
kgmaker status --root ./service
kgmaker check --root ./service
```
