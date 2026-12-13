# Vlastnictví oddělených zdrojů v inventáři monorepa

Příprava 27. listopadu 2026, přenos 2. prosince 2026. [T007](../tasks/T-007_define-service-ownership.md) AC01–02,
[T008](../tasks/T-008_project-service-inventory.md) S01–02, S04–05,
AC01, AC04–05 a AC08. [T041](../tasks/T-041_verify-architecture-acceptance.md)
S02–04 a AC01–05 zahrnují popsaný přípravný HTTP scénář. Výchozí commit přípravných testů
`8fba8bbd51a85e60eabd378b83439eb95413822b`. Základ přenosu je skutečný
merge [#203](https://github.com/p-rum/kgmaker/pull/203)
`ec7e9a9c6ad8d8a0405fb54b73a5eeb44ec7a8cb`.
Úkol T052 `task:f1f4caf09ea932b5b6b2df29833befbe2ae29ec1fd170969abdca6032cb1767d`.

## T008-S01 a S02 — jednoznačné zdroje a skutečný překryv

První nativní scénář na schváleném headu [#200](https://github.com/p-rum/kgmaker/pull/200)
`6d45a6a8d56e99d9b5e7576a0c3fe8cfcf7c4656` se stromem
`39430e0aa583b3445b2435512e2e00e075e61b53` měl 1 FAIL / 0 SKIP,
raw exit 1 za 34,01 s. Produkční Spring provider a testovací handler byly
v různých zvolených kontextech. Deklarované OpenAPI v1 dalo přesnou vazbu
checkout → orders a nekompatibilní v2 neměla kandidáta. T016 zadržel
statickou v1 hranu s důvodem `TOPOLOGY_SERVICE_OWNER_UNPROVEN`.
T008 označil oba vlastníky jako `AMBIGUOUS`, protože souhrnný kontext
monorepa zahrnoval samostatné, jednoznačně vlastněné soubory obou služeb.

[`project_service_inventory`](../../src/kgmaker/views.py) rozlišuje tuto
situaci v implicitním `SOURCE_ONLY` kontextu, který nemá modul ani vlastní
seznam souborů. Každá jednoznačná cesta přispívá do dílčího pokrytí své služby.
Dvě deklarace pro stejnou cestu ponechají dotčené služby `AMBIGUOUS` a
přesnou sadu kandidátů. Zdrojový kontext zůstává `PARTIAL` s module
coverage `UNKNOWN`. Kompilátorové kontexty dál podléhají kontrolám
přesného výběru, otisků a nejednoznačnosti. T016 dál vyžaduje doložené
vlastnictví obou konců. Formáty manifestu, indexu a veřejných příkazů
migraci nepotřebují.

## T008-S04 — regresní důkaz

[Čtyři nové případy](../../tests/test_t008_project_service_inventory.py)
používají skutečný source-only workspace snapshot. Ověřují disjunktní
kořeny, skutečný překryv jedné cesty, jednoznačné kompilátorové kontexty
s explicitními piny i bez nich a nulovou mutaci vstupů. Před změnou
produktu měly 3 FAIL / 1 PASS / 0 SKIP a raw exit 1. Prošel skutečný
překryv. První běh po změně měl 106 PASS / 2 FAIL, raw exit 1.
Dva nové testovací kontexty používaly legacy zachycení celého scope
a freshness kontrola je správně označila jako `STALE`. Testovací vstupy
nyní používají existující kontrakt oddělených source setů.

Finální stejné testy nad původním `views.py` měly opět 3 FAIL / 1 PASS /
0 SKIP, raw exit 1, a 12 deselected. V opraveném zdrojovém stromu prošla
sada T006/T007/T008/T010/T016 s 108 PASS / 0 SKIP, raw exit 0. Finální
RED JUnit má SHA-256 `a5b0f4eff8575d10021e8c08a0dc5306ec50a5933b03d5b2c40343721203d5ef`
a GREEN JUnit `68cdbf6ce7510367a3cbd480f86667b9a0c654a5edea98b4009ec8f90d89e928`.
Přípravný strom zdrojů a testů `d167a28fefa1921d42f646d323bdac11fef5a47f`
má patch SHA-256 `2a0881377d0b01afe597ad8150b199bb54f631f1295fb3a3db3aea4d59953c08`.
`git diff --cached --check` i kontrola aplikace patch na výchozí commit
vrátily raw exit 0. Nezávislý čtecí replay původních nativních indexů
na opraveném zdroji obnovil stejnou v1 hranu s piny i bez nich.
V2 zůstala nekompatibilní, vysvětlení ukázalo Java klienta a provider.
Replay i následné ověření osmi vstupních souborů mají raw exit 0.

Lokální příkazy na výchozím a opraveném zdroji používají připravený CPython
3.13.18. Proměnná `proof` odkazuje na externí adresář s doslovnými
příkazy, JUnit a ověřenými otisky. Wrapper `pytest-with-original-views.py`
načítá přesný původní modul vypsaný přes `git show`.

```sh
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src"
git show 8fba8bbd51a85e60eabd378b83439eb95413822b:src/kgmaker/views.py > "$proof/base-views.py"
python -B "$proof/pytest-with-original-views.py" -q -p no:cacheprovider \
  --basetemp "$proof/final-red-pytest" --junitxml "$proof/final-red-junit.xml" \
  tests/test_t008_project_service_inventory.py -k repo_wide_source_coverage
python -B -m pytest -q -p no:cacheprovider \
  --basetemp "$proof/final-green-pytest" --junitxml "$proof/final-green-junit.xml" \
  tests/test_t006_select_service_contexts.py tests/test_t007_define_service_ownership.py \
  tests/test_t008_project_service_inventory.py tests/test_t010_catalog_http_providers.py \
  tests/test_t016_aggregate_service_topology.py
python -B "$proof/replay-saved-native-indexes.py" "$original_http_checkouts" "$proof"
git diff --cached --check
```

## T041-S02 až S04 — nativní HTTP scénář na přípravném stromu

Původní externí scénář má SHA-256
`9f83641a76c2244dc29b55ccd8b63c9b1405ba279cf98b4f645483eb3c5692fc`.
Opakovaný běh nad přípravným staged stromem `d167a28fefa1921d42f646d323bdac11fef5a47f`
má 1 PASS / 0 SKIP za 35,42 s. Použil Javac z Temurin 21.0.6+7,
K1 worker, deset připnutých Maven JAR/POM párů, markdown-it-py 3.0.0
a Node 24.22.3 s Mermaid 11.4.1 a jsdom 26.0.0. Pytest a jeho runner
vrátily raw exit 0. Samostatná kontrola otisků zdroje a celé fixture
vrátila také raw exit 0. Nadřazený Cloud tool zaznamenal exit 1.
JUnit má SHA-256 `95893b22dedb76cf600b5717ea3eaa0f5fa41437e36146c676d5bd3ba40e6810`.
Ověřovací doklad s oddělenými stavy má SHA-256
`ff36b5176e0bb90608c709b4306277347ee17bfef2a293d395a7f6a9404beb80`.

Čtyři skutečné kompilátorové kontexty ve dvou dočasných Git checkoutech
předaly nativní důkaz do katalogu, topologie a vysvětlení. Výsledná v1
hrana spojuje checkout → orders, v2 zůstává bez kandidáta a vysvětlení
v1 obsahuje původní Java lokátory. Příkaz `architecture export` uložil
stejnou topologii jako veřejné čtení, včetně scope a statické vazby
`NOT_OBSERVED` / `UNKNOWN`. Source-only kontexty služeb zůstaly
`PARTIAL`; celková coverage tohoto T016 zachycení měla stav `UNKNOWN`.
Odmítnutí nesprávného scope zachovalo
předchozí generaci. Markdown obsahuje stejný blok Mermaid bajt po bajtu
a nativní renderer vytvořil platný diagram. Ověřený export měl:

| Artefakt | SHA-256 |
|---|---|
| Manifest | `2619f980f9f45a7a51de1970ce615271c8ee4322c9c8d4550197a241c8ac7f55` |
| JSON | `c81e382a3592b7c5ca40c1ca14ae1c906246fbdaec2d4e1b4467b850a96d250c` |
| Markdown | `aefb0943296a5109c186f81bb72113e6a218dbfbc0893fd2fda0c57e208718d3` |
| Mermaid | `48389aa7d3d0eda16a8417b66040ebb897b1bd8c2a387b72dcedd5a017da1cbb` |

Pro přesnou reprodukci použij původní `run-http-lane.sh` a jeho externí
soubory se zachovaným manifestem SHA-256. V Cloud Environment nastav
`JAVA_TOOL_OPTIONS=-XX:-UsePerfData`, připnuté `JAVA_HOME` a `PATH`,
`KGMAKER_WORKERS_HOME`, `KGMAKER_TEST_MAVEN_REPOSITORY`,
`KGMAKER_T041_PYTHON` a `KGMAKER_T041_RENDERING_DIR` podle README fixture.
Příkaz `bash "$http_fixture/run-http-lane.sh" "$source" "$proof"` použije
povinný worker a uloží doslovný pytest příkaz, raw status a JUnit.
Ověřený konkrétní pytest příkaz byl:

```sh
/workspace/kgmaker-composed-venv313/bin/python -B -m pytest -q -p no:cacheprovider \
  --basetemp "$native_receipt_dir/pytest" --junitxml "$native_receipt_dir/junit.xml" \
  "$http_fixture/test_t041_http_architecture_pipeline.py"
```

## T008-S05 — dokumentace a rozsah přejímky

[README](../../README.md), [vlastnictví a pokrytí](../architecture.md#service-ownership-and-coverage)
a [architektonické CLI](../architecture-json-cli.md) popisují chování
jednoznačného monorepa. [Stav](../production-analysis-progress.md) a
[acceptance](../acceptance-inventory.md#t041--první-http-scénář-architektonické-přejímky)
vedou přípravné ověření u T008 a T041. Zadání i závislosti si zachovávají
původní Task ID. Syntaxe CLI, formáty a ukázky zůstávají použitelné se
stejným explicitním zachycením.

T008 zůstává `PARTIAL` v širším rozsahu. Úplná T041 přejímka zůstává
`NOT_RUN`, včetně variant Kafka realms, DB, externího systému a
chybějícího checkoutu. Přesný kandidátní běh, úplná sada, nezávislé review a GitHub Actions
mají v této fázi stav NOT_RUN.
