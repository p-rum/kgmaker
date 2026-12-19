# Ochrana inventáře před znepřístupněním migračního adresáře Flyway

19. prosince 2026. Dílčí kroky 3 a 4 zadání T003-S10-W02, aktualizace
dokladů pro krok 5. Rozsah odpovídá T003-S10-W02-AC02, AC03 a AC04.
Výchozí commit prvního ověření `a07c97568e2e69590c9725b7922eb814d5710832`,
strom `5eca36b0301c73090b63cd359164035844f749b1`. Podkladem vydání je
sloučený commit `707c236d734e269f5c768389843315f4bdec4963`. Jeho strom
`09c575bb15d8b067ad458be789958c0ee47f8c2d` je shodný s headem #248
`2a506188f947a116056146c3dbcf8d4012af80eb`. [Sloučení #248](https://github.com/p-rum/kgmaker/pull/248).

## Problém a změna

Při ztrátě přístupu ke zvolenému migračnímu adresáři znepřístupněná větev
zmizela z inventáře. Na skutečném POSIX cílovém projektu vrátil výčet
adresáře `EACCES`, plán přesto vydal prázdný inventář a offline replay
stav `COMPLETE`. `update` skončil kódem 0 a uložil novou generaci bez
původně zaznamenané tabulky `public.seed_inventory`.

- `src/kgmaker/flyway.py` prochází zvolený adresář s explicitním hlášením
  chyby výčtu a řadí nalezené cesty před čtením migrací. `os.walk` nechává
  adresářové symbolické odkazy mimo podstrom. Kontrola přípustné cesty
  dál odmítá symbolický odkaz na soubor před čtením obsahu. Normalizace
  kořene v plánovači sjednotí diagnostiku a plán pro relativní i absolutní
  zadání kořene. Pro nedostupný podadresář má API `AnalysisError` kód 3 a
  zprávu `Unavailable Flyway migration location` s relativní cestou.
- `tests/test_flyway.py` ověřuje deterministický inventář, prázdnou,
  chybějící a neadresářovou cestu i obě varianty symbolických odkazů.
  Po obnovení přístupu porovná celý plán z relativního a absolutního kořene.
- `tests/test_graph_publication_concurrency.py` ověřuje ztrátu přístupu
  v kořeni umístění i jeho podadresáři prostřednictvím `update` a
  `hook-context`. Při skutečném POSIX režimu `000` kontrolují zachování
  doložené revize, grafu i obou pohledů. Opakování přehraje upravenou migraci.

Lokální `scan`, `build` a `update` vrátí při chybě kód 3. `hook-context`
zachová poslední generaci, vypíše důvod na stderr a vrátí `{}` s kódem 0.
`schema inspect` a zápis obou konfigurací workspace vracejí kód 3 s cestou
k nedostupnému adresáři. Workspace zachová předchozí graf i diskovou cache.
Čitelný prázdný adresář zůstane platným prázdným vstupem. Chybějící cesta
nebo běžný soubor na místě adresáře mají původní diagnostiku
`Missing migration location`. Formát plánu, grafu a diskové cache nevyžaduje migraci.

## Ověření v Cloud Environment

| Výběr | Raw kód | Výsledek |
| --- | ---: | --- |
| Čtyři zápisové případy `location/nested × update/hook-context` na výchozím commitu | 1 | 4 očekávaná selhání a 2 průchody, nečitelné vstupy se neodmítly |
| Všech sedm testů z finálního patche na výchozím commitu | 1 | 5 očekávaných selhání a 2 průchody |
| Test relativního kořene na první revizi opravy | 1 | Namísto řízené chyby odmítl neočekávaný `ValueError` |
| Přesný opravený strom `c63d42ea204ea710d138981fd5c31cc5ea783441` | 0 | 7 cílených průchodů bez přeskočení |
| Flyway, souběh publikace, workspace, reverse dependency a feature | 0 | 306 průchodů a 36 přeskočení kvůli výchozímu prostředí bez JDK 21 |
| Temurin 21.0.6+7, Node 24.22.3 a TypeScript 5.7.3 | 0 | 2 nativní průchody bez přeskočení |
| Přípravný přenos na merge #248 `707c236` | 0 | 7 cílených průchodů bez přeskočení a samostatné CLI sondy |

První oprava při `Path('.')` vracela obyčejný `ValueError` také po obnovení
přístupu, protože nalezený soubor měl absolutní cestu. Opravený plánovač
pro nedostupnou větev vrací řízenou chybu. Po obnovení je plán s relativním
kořenem shodný s absolutním kořenem.

Veřejné sondy běžely v oddělených cílových projektech. Výchozí sonda
doložila nesprávnou publikaci bez tabulky. Obě konfigurace workspace
na opraveném zdroji potvrdily shodnou revizi, bajty i časy zápisu grafu,
pohledů a cache. Samostatný `schema inspect` vrátil stejný kód 3 a stejnou
relativní cestu. Na přípravném přenosu nad merge #248 potvrdily skutečné lokální `scan`, `build`,
`update`, `hook-context` i `schema inspect` uvedené návratové kódy a
zachování revize, bajtů a časů zápisu grafu a pohledů. Po obnovení přístupu
repozitáře i workspace vydaly novou generaci se změněnou tabulkou.

```bash
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_flyway.py tests/test_graph_publication_concurrency.py \
  tests/test_workspace.py tests/test_reverse_dependency_index.py tests/test_feature.py
KGMAKER_REQUIRE_WORKERS=1 PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider \
  tests/test_reverse_dependency_index.py::test_actual_javac_publication_retains_flyway_fk_and_deleted_owner_witnesses \
  tests/test_reverse_dependency_index.py::test_actual_frontend_publication_retains_javac_flyway_and_index_owner
```

Úplná sada a ověření po integraci mají v této přípravě stav `NOT_RUN`.
T003-S10-W02-AC01 zůstává `PARTIAL`.

## Příklad

Po obnovení přístupu aktualizujte cílový projekt a ověřte přehrané schéma.

```bash
kgmaker update --root ./service
kgmaker schema inspect --root ./service --format json
```
