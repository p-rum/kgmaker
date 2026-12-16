# Čtecí porovnání dvou zachycení servisní topologie

16. prosince 2026. [T039](../tasks/T-039_diff-architecture-and-processes.md),
kroky S01–S05, AC01–AC06. Výchozí `main` byl
`c83c1b533d2e29c5d9ce4f646e36b971757900af`, strom
`2878dbd54c84304e04292ff1b7506001323012c6`. Závislosti [T037](../tasks/T-037_invalidate-derived-views.md)
a [T038](../tasks/T-038_publish-view-artifacts-atomically.md) mají sloučený
rozsah potřebný pro tento čtecí výřez v [#103](https://github.com/p-rum/kgmaker/pull/103)
a [#200](https://github.com/p-rum/kgmaker/pull/200).

## S01 — explicitní vstupy a zaznamenaná identita (AC01, AC04, AC05)

Původní `architecture diff` odmítl dvojici platných vstupů T016 jako
`INVALID_INPUT`, kód 2. `src/kgmaker/architecture_cli.py` teď přijímá dva
soubory `service-topology-capture-1`. Soubory vytvoří dosavadní
`capture_topology_inputs` s výslovnými piny kompilátorových kontextů.
`src/kgmaker/view_diff.py` používá stávající agregaci T016 a výchozí
omezený filtr T017, nejvýš 200 uzlů. Porovnání čte dodané soubory a
zapisuje na stdout. Uvádí původní ID záznamů, kontext, limity, coverage a
hranice včetně `UPSTREAM_TRUNCATION`. Přeskládání platných řádků dává
prázdný rozdíl.

```sh
kgmaker architecture diff --before before-topology-capture.json --after after-topology-capture.json --format json
```

## S02 — rozlišení hrany a jejího dokladu (AC02, AC05)

Ve skutečném zachycení se čtyři evidované hrany změnily na dvě. Soubor před
změnou i soubor po ní mají coverage `UNKNOWN`. Tři služby zůstaly ve
výstupu. Dvě dříve evidované hrany Kafka mají stav `not_observed_after`,
dvě nové nevyřešené hranice stav `not_observed_before`. U dvou zachovaných
hran jsou změny pouze v původních dokladech. Výsledek odděluje prezentaci,
technickou změnu, vyřešení a doklady. T016 sám vydává standardní titulky.
Výstup dál uvádí původní stav evidence. Běžící služba, doručení, dostupnost
ani aktuálnost fyzického checkoutu se z něj neodvozují.

## S03 — kompatibilita a známé hranice vstupu (AC03–AC05)

T016 odpovídá autoritě `LOCAL_COMMON_CAPTURE`. Identifikátory a pravidla
obou upstream pohledů odpovídají uváděnému workspace a scope. Porovnání
vyžaduje shodné workspace, scope, celý normalizovaný výběr kompilátorových
kontextů včetně nevyřešených řádků a shodný úplný seznam deklarovaných
release vazeb. Každý skutečně vybraný kontext má shodný výslovný pin a
ověřenou vazbu. Tři nevybrané řádky s `context_id: null` zůstanou v reportu.
Kontroly otisků potvrzují konzistenci dodaných důvěryhodných zachycení.

Samostatný výstup `architecture topology` ani `view.json` z T038 úplný
seznam deklarovaných release nenese. Skutečné kontrolní zachycení měnilo
`orders-alpha` z `orders-v1` na `orders-v2`, zatímco odvozený výstup T017
zobrazoval stejné evidované logické hrany. Skutečná dvojice s rozdílným
release vrací `INCOMPARABLE` a `RELEASE_BINDINGS_MISMATCH`. Skutečná dvojice
production/test vrací `INCOMPARABLE` a `SCOPE_MISMATCH`. Platné výsledky
mají kód 0 a prázdné `changes`. Dodání samotného výstupu T017, smíšený
formát nebo neplatná autorita mají kód 2 a prázdný stdout. Platí také
existující meze a ochrana změny souboru při čtení.

## S04 — veřejné a regresní ověření (AC01–AC05)

`tests/test_t039_diff_service_topology.py` pokrývá přeuspořádání,
nepozorovaný výskyt, nevyřešenou hranu po zkrácení, odmítnutí nesouhlasící
identity nebo výběru a zachování vstupních bajtů a mtime. Běh nových testů proti
výchozímu `c83c1b5` potvrdil sedm očekávaných selhání a tři stávající
odmítnutí, kód 1. Na kandidátu prošlo v Cloud Environment 214 případů
bez přeskočení, kód 0. Zahrnují regresi ProcessView, HTTP katalogu,
T013, T016, T017 a T019.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_t039_diff_service_topology.py tests/test_t039_diff_architecture_and_processes.py \
  tests/test_t016_aggregate_service_topology.py tests/test_t017_filter_topology_scope.py \
  tests/test_t019_add_architecture_json_cli.py tests/test_t013_attach_interface_contracts.py
```

Všech sedm veřejných volání `python -m kgmaker architecture diff` běželo
v odděleném dočasném projektu na dříve zachycených fixture. Čtyři
výsledky měly kód 0 a tři očekávaná odmítnutí kód 2. Bajty výstupů
se shodovaly s referenčními scénáři. Bajty ani mtime vstupů a dřívějšího
artefaktu se nezměnily. Nový běh workeru a pozorování běžících služeb mají
stav `NOT_RUN`.

| Kritérium | Cílená kontrola |
| --- | --- |
| T039-AC01 | `test_topology_reordering_keeps_records_and_no_implicit_io` a stejné skutečné zachycení na obou stranách mají prázdný rozdíl. |
| T039-AC02 | `test_topology_public_recorded_edges_stay_unobserved_with_partial_capture`, změna Kafka 4 → 2 a regresní test popisku `test_label_and_supplied_review_are_independent_of_parallel_edge_removal` dokládají rozdíl prezentace, hrany a jejího dokladu. |
| T039-AC03 | `test_topology_public_rejects_incompatible_captures` a veřejné dvojice s jiným scope nebo release mají prázdné `changes`. |
| T039-AC04 | `test_topology_public_refuses_invalid_or_unbound_authority` zachovává bajty i mtime. Čistý test přeuspořádání zakazuje souborové I/O, subprocess a socket a ověřuje oddělení vstupních a výstupních objektů. |
| T039-AC05 | `test_topology_public_retains_upstream_truncation_and_unresolved_edges` a změna Kafka 4 → 2 zachovávají nepozorované výskyty, nevyřešené hranice, zkrácení a původní doklady. |
| T039-AC06 | Lokální kroky a omezení dokládá tento change note. Celá sada a integrační ověření čekají. |

| Doklad běhu v Cloud Environment | SHA-256 |
| --- | --- |
| Výchozí JUnit | `1012335c5591619f08fd2c6a3e02ad22e67590669d92c260bd09e10a3971c0d9` |
| Cílený JUnit kandidáta | `dd37aaa4a2f91c27d179b66d6987b0f4e394bb989594cf94483fd06e95dfddcc` |
| Protokol cíleného běhu a sedmi veřejných kontrol | `43f002e9dc0480f55631d9abcd59ed5aedd03d2b3605339819fe5d1942c87aa8` |

## S05 — návody a zbývající rozsah (AC06)

Dokumentaci doplňují [README](../../README.md),
[návod CLI](../architecture-json-cli.md#compare-supplied-service-topology-captures-t039),
[acceptance](../acceptance-inventory.md#t039--porovnání-dodaných-processview)
a [stav](../production-analysis-progress.md). Původní ProcessView a HTTP
katalog používají své dosavadní vstupy a formát. Snímky T016 se čtou ve
stávajícím schématu. Nepotřebují migraci grafu, indexu ani exportu.

Úplná sada, formální review, zveřejnění a ověření merge tohoto kandidáta
mají v tomto dokladu stav `NOT_RUN`. Párování odlišných release, vstup samotného
filtrovaného T017 a účinná rozhodnutí T032 zůstávají mimo tento výřez.
T039 zůstává `PARTIAL`. T044 dál vyžaduje dokončení T039.
