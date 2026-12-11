# Ověření běžných zdrojů před výměnou workspace grafu

5. prosince 2026. [T003-S10-W02](../tasks/T003-S10-02-reverseDependencyIndexes.md),
kroky S01–S05, AC01–AC04. Výchozí přijatý [#238](https://github.com/p-rum/kgmaker/pull/238)
`d49de3e7e602885334504d89c3b3a39dc1e4ab05` používá stejné dotčené
zdrojové bloby jako dřívější reprodukční základna `90a76a241a112ea9cec12b1fd7a1f96f3f6afddb`.
Oficiální úkol T052 má identitu
`task:8cd8421066161586850da80e6da982c12e4be40db8666eaef83137f37b6f1d8c`.
Implementační paket je `packet:f592d936581e1ed5c0aa82ab0032416b329e68cd327fd05bf5fe607217f02cab`.

11. prosince 2026. Aktualizace PR [#239](https://github.com/p-rum/kgmaker/pull/239)
navazuje na `24794102a5109695ed10e00419eae4504a0b2eca` a aktuální
`main` na `67540f7a4f2e8ec7e1bd214b514db4cea59442ee`.

## S01 — chyba při pozdní změně běžného zdroje (AC01, AC03)

Původní veřejný `update --workspace` uložil graf zachyceného Java zdroje B,
přestože před skutečným uložením vznikla verze C. Stejnou mezeru doložil
běh s úpravou až po fyzické výměně výstupu Mermaid pod publikačním zámkem.
Oba běhy vrátily kód 0, bezprostřední `status` kód 2. Studený scan a
stabilní opakování doložily C. Včasnější změnu při sestavování snímku už
předchozí kontrola odmítala. [Předchozí kontrola Flyway](251_guardWorkspaceFlywayPublication.md)

## S02 — zachování klíčů a rozhraní (AC02)

`scan`, `build`, `update` a `docs` nad workspace používají stávající
publikaci grafu. Závěrečné ověření porovnává přesný zachycený běžný inventář
a identitu kořenového adresáře checkoutu. Deklarovaná cesta se posuzuje
včetně částí před `..`. Změna dostupnosti, nepodporovaný symbolický odkaz
nebo nesoulad identity deklarované cesty a zachyceného kořene odmítne
publikaci.
Je-li samotný manifest dostupný přes platný symbolický odkaz, relativní
checkouty se kotví ke skutečně načtenému souboru. Jiný vybraný soubor se
stejným obsahem v jiném adresáři je změna identity. Parsování a SHA-256
manifestu vycházejí ze stejných načtených bajtů a používají současný UTF-8
a existující kontrolu JSON. Příprava ověřila shodné chybové výsledky
pro neplatné bajty, BOM, odlišné kódování i dvojí klíč a shodný obsah
při CRLF se SHA-256 původních bajtů. Čtecí `status` dál používá snímek bez
publikace. Veřejný kontrakt `snapshot_workspace` a formáty manifestu,
workspace cache a grafu zůstávají čitelné. Platný snímek B smí po odmítnutí
zůstat pod vlastním obsahem vázaným klíčem. Stabilní C dostane jiný klíč.
[Workspace](../../src/kgmaker/workspace.py) · [Příkazy](../../src/kgmaker/workspace_cli.py)

## S03 — jediná závěrečná kontrola v existujícím zámku (AC01, AC03)

Store ověří běžný obsah jedním inventárním průchodem před výměnou
autoritativního `graph.json`. Identitu zachyceného kořene a jeho
deklarovanou cestu ověří před čtením i po něm. Tento průchod hlásí chyby
čtení adresářů. Běžné soubory, které prošly předběžnou kontrolou velikosti,
čte stávajícím ověřeným čtením s limitem pro daný typ souboru.
Nadlimitním sešitům zůstává proudový výpočet otisku. Náhrada zdrojového
souboru rourou skončí jako chyba čtení. Kontroly Flyway, manifestu a
výstupů běží ve své dosavadní frekvenci. Kontrola manifestu ověří cíl před
výpočtem stabilního otisku souboru i po něm a odhalí i výměnu souboru na
stejné cestě během čtení.
Dřívější kontroly výstupů běží ve svém původním pořadí a počtu. Tím se
běžný inventář pod zámkem neprochází před každým pohledem. Pokud je při
finálním čtení zjistitelná změna inventáře nebo checkoutu, nebo čtení
skončí I/O chybou, příkaz vrátí kód 3. Předchozí graf si ponechá svou
revizi. Store obnoví bajty vlastních už nahrazených pohledů. Vrácená kopie
pohledu může mít nový čas změny. [Publikace a vrácení](../../src/kgmaker/store.py)
[Inventář](../../src/kgmaker/feature.py) · [Čtení souboru](../../src/kgmaker/analysis_model.py).

## S04 — veřejné a regresní ověření (AC01–AC03)

Původních deset nových případů zahrnuje oba okamžiky skutečné změny Java zdroje,
ztrátu či vznik checkoutu, pozdní přesměrování deklarované cesty, zmizení
prázdného checkoutu uvnitř čtení inventáře a dvě změny identity manifestu.
Případy s checkouty a manifestem používají režim bez generování pohledů.
Již zadaný nepodporovaný symlink na cestě checkoutu má v samostatném
`status` dosavadní kód 2. Store test sleduje pořadí a opakování dosavadních
callbacků u relativního kořene a ověřuje cíl po jednorázovém callbacku.
Testy zdrojů sledují bajty grafu a pohledů, revizi autoritativního grafu,
diskovou položku B s původním obsahem, shodu stabilního C se studeným
průchodem a shodu nezávislého repozitáře. U úspěšného průchodu pod zámkem
pozorují právě jednu kontrolu každého přítomného checkoutu.

Následující revize přidaly chybu čtení adresáře, ztrátu části deklarované
cesty bez symbolického odkazu, přechodný nesoulad kořenů, náhradu zdroje
rourou, přesměrování manifestu během výpočtu otisku a náhradu manifestu
na stejné cestě. Při odmítnutí ověřují zachování předchozích bajtů a revize
grafu. Po stabilizaci vstupu ověřují úspěšný průchod.

| Příprava v Cloud Environment | Raw kód | Výsledek bez SKIP | SHA-256 JUnit nebo dokladu |
| --- | ---: | --- | --- |
| Pět nových případů na původním kódu | 1 | 5 FAIL | `b402b49dd6a74f15c7664004089e4d151831f6cbe1e45bea1cfbda1363badd92` |
| Nový případ symbolického odkazu na první revizi opravy | 1 | 1 FAIL | `91bf553b1bbc27c4d0dc5075445e38a9a5f532818cab53e91cfbbd62562d221c` |
| Zmizení prázdného checkoutu při čtení a přesměrování deklarované cesty na předchozí revizi | 1 | 2 FAIL | `7b1a49f55f3ad42c9d180dbb4b933245a6bfdd16dd007857a530fed7003a178c` |
| Bajtově shodný přesun manifestu a edit při načítání na předchozí revizi | 1 | 2 FAIL | `2bfad6f097e9521c1fa9b168fd0855c95e5d203f8c87e21dfec4e184dd9ad1fb` |
| Kontroly souběhu po revizi | 0 | 60 PASS | `f2fea800743e882fbe7b714015f819dae24598ae09d31fb21fde4e3f5b1cfd9a` |
| Workspace a Flyway | 0 | 42 PASS | `ebb81a0a0b7c0ed7dd5590eee0fda6eb808f8abac734a56fb75f5421a9bf5a43` |
| Doprovodné kontroly store, cache, provideru, hooku a dopadu | 0 | 118 PASS | `fc281f93cc3aa9dadba42c17a445b17aaf9e463eb2b5800a55a671c7fd759647` |
| Veřejná disková sonda před opravou | 0 | Pozdní `update` v obou případech 0 | `b8bec4d31af3f0de7ae417aa94c60cc3dd435810944a33019a7cccbfb1641f63` |
| Stejná disková sonda po opravě | 0 | Pozdní `update` v obou případech 3 | `96b6b57aa7e28a1ddbffc57efd61b654d88ab4f2c5cce5ef339eed3032b34fbe` |

Publikovaná revize `f741c08fe941eba212e82bf747d830057435eb51` měla
5. prosince 2026 v Cloud Environment 60 kontrol souběhu, 42 testů
workspace a Flyway a 118 doprovodných kontrol bez přeskočení. Úplná sada
vrátila kód 0 s 3 082 PASS, 1 417 SKIP a jedním očekávaným XFAIL.
SHA-256 úplného JUnit je
`003a8c50006d0cfa44cfbb74d47c0f9e2afbdd51c1aa1b8a4bb26026913fdf88`.
Tyto výsledky jsou historické a mají vlastní dvojici base/head.

Tři dodatečné regrese proti kódu `24794102a5109695ed10e00419eae4504a0b2eca`
vrátily kód 1. Dvě sondy zachytily neočekávaný kód 0 po výměně manifestu
nebo zachycení odlišného kořene checkoutu. Sonda s rourou zachytila pokus o blokující
čtení během závěrečné kontroly a ukončila ho testovací pojistkou.
SHA-256 JUnit je
`f9ce712db4870017327e44fe740c34a8be15f43382bd7ac52fd558448b250f09`.

| Připravený přenos na `67540f7a` | Raw kód | Výsledek bez SKIP | SHA-256 JUnit nebo dokladu |
| --- | ---: | --- | --- |
| Kontroly souběhu včetně tří dodatečných regresí | 0 | 66 PASS | `0c06a6dfc227016dbc91d989f8dccec79271a14cf218966599e8301f6b43da0c` |
| Workspace a Flyway | 0 | 42 PASS | `d9d57a0aebfee02d4a9e04409e17e141a7e9c7ee8209347c72c03742231bbbf6` |
| Doprovodné kontroly | 0 | 118 PASS | `036d8a92d468ed648682d854a52efb426d1e6809cd493175f4e06b728ee98c86` |
| Samostatná kontrola hranice čtení a zachování otisku nadlimitního sešitu | 0 | PASS | `7c1a309702d32488bb694d15342aaebf85c00df93e837d23ce2e0d4f32ce9b71` |

Před opravou mají pozdní scénáře kódy `0, 2, 0, 2, 0, 0, 0`. Po opravě
mají `0, 2, 3, 2, 0, 0, 0`. Pořadí je počáteční scan, status verze B,
řízený update, status verze C, studený scan, stabilní update a závěrečný
status. Přípravná sonda s opraveným kódem při prvním pokusu vlastní
testovací funkcí zachytila i druhou výměnu Mermaid během rollbacku a
opakovala vloženou editaci. Opakování upravilo pomocnou funkci sondy,
zachytilo první výměnu i samostatné vrácení a provedlo jedinou editaci.

```sh
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  -o tmp_path_retention_policy=failed tests/test_graph_publication_concurrency.py
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  -o tmp_path_retention_policy=failed tests/test_workspace.py tests/test_flyway.py
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  -o tmp_path_retention_policy=failed tests/test_stage_content_cache.py tests/test_graph_provider.py \
  tests/test_scanner.py::ScannerTests::test_hook_emits_session_context_json \
  tests/test_production_scope.py::ProductionScopeTests::test_bc01_existing_build_scan_and_hook_never_launch_project_tools \
  tests/test_reverse_dependency_index.py::test_public_impact_uses_verified_raw_flyway_owner_history \
  tests/test_reverse_dependency_index.py::test_flyway_cli_rejects_unstable_captured_migration
kgmaker status --root ./coordinator --workspace ./workspace.json
kgmaker update --root ./coordinator --workspace ./workspace.json
```

## S05 — návody a meze (AC04)

Popsaný stav odpovídá změnám pozorovaným v závěrečné kontrole. Editoři
jednotlivých checkoutů se neúčastní zámku koordinátoru. Pro aktualizovanou
revizi se úplný standardní běh, formální review a přímé ověření merge
zaznamenají samostatně. W02 a W02-AC01 zůstávají `PARTIAL`. W03 vyžaduje
`MERGED/VERIFIED_IN_SCOPE`.
[README](../../README.md) · [Workspace a Flyway](../flyway-workspace-proofs.md#workspace-manifest) ·
[Cache a příkazy](../stage-content-cache.md#selektivní-dopad-změn) ·
[Acceptance](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) ·
[Stav](../production-analysis-progress.md)
