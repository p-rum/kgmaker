# Kontrola textových zdrojů při lokálním zápisu grafu

[T003-S10-W02](../tasks/T003-S10-02-reverseDependencyIndexes.md), kroky 1–5,
AC01–AC04 a nadřazené T003-AC10. Výchozí revize reprodukce je
`c83c1b533d2e29c5d9ce4f646e36b971757900af`. Příprava čtvrté revize se
čistě přenesla na základ `0f23a4beb0094d5099426fa90762871bd9c1e759`.
Oprava přenáší princip [kontroly zápisu workspace](254_guardWorkspaceSourcePublication.md)
na odpovídající lokální cestu.

## Krok 1 — výchozí chování

Lokální `update` a session hook na výchozím zdroji uložily již zachycenou
verzi obyčejného Python souboru i po další editaci po skutečné výměně Mermaid.
Oba public CLI příkazy v samostatných fixture vrátily kód 0. Hook vydal
`additionalContext` ze zastaralé generace. Následný čtecí `status` vrátil
kód 2. Teprve stabilní `update` uložil novější otisk.

## Krok 2 — identita zachycených zdrojů

`src/kgmaker/scanner.py` opětovně používá vlastní výběr cest, omezení velikosti,
dekódování a výpočet otisku bez nové extrakce grafu. Omezený odečet pravidelného
souboru používá existující `read_regular_bytes`. `src/kgmaker/cli.py` porovnává
původní bajtové otisky zachycené ve scanneru a seznam odpovídajících cest.
Volba `--confluence-report` označí konkrétní zvolený výstup pro dosavadní
ochranu výstupů publikace. Graf a cache používají stejné formáty.

## Krok 3 — publikace a diagnostika

Lokální `scan`, `build`, `update` a `hook-context` volají nový odečet jednou
v konečném callbacku před výměnou `graph.json` pod existujícím zámkem store.
Zjištěná změna nebo chyba závěrečného průchodu zdroji odmítne autoritativní
zápis. Store obnoví odvozené bajty, které stále patří tomuto zapisovači.
První oprava kontrolovala zdroje před Flyway. Nezávislé ověření reprodukovalo
změnu obyčejného souboru při posledním ověření aktivního Flyway replaye.
Druhá oprava kontrolovala Flyway před zdroji. Nezávislá zkouška v této revizi
provedla běžnou změnu migrace v explicitním `target/local-migrations`
během čtení textových zdrojů. Lokální příkazy znovu uložily neaktuální graf.

Třetí oprava v `src/kgmaker/cli.py`, `src/kgmaker/flyway.py` a
`src/kgmaker/store.py` zachovává stávající opakovanou kontrolu Flyway před
přípravou a při výměně odvozených výstupů. Před závěrečným `graph.json`
lokální příkazy zaznamenají změnová metadata Flyway. Provedou jednu plnou
kontrolu Flyway, jeden průchod bajtovými otisky scanneru a porovnají metadata
Flyway. Kontrola sleduje známé i chybějící konfigurační a migrační cesty,
identitu cesty a změny adresářových položek v aktivních umístěních. Používá
umístění a inventář z existujícího plánu. Porovnání metadat nečte znovu
obsah migrací. Pokud kontrola zjistí změnu nebo nedostupnost, zápis se odmítne.
Kontrola vlastnictví výstupů následuje po lokálním callbacku. Zapisovače
workspace zachovají své pořadí. Zámek koordinuje zapisovače grafu. Jiné
procesy mohou měnit vstupy po posledním odečtu.

Nezávislé ověření třetí opravy zjistilo dvě odmítnutí dříve platné
publikace. Stabilní nepřístupný nesouvisející adresář přerušil průchod
scanneru. Změna souboru za symlinkem odmítnutým pravidly Flyway vyvolala
odmítnutí, i když účinné Flyway vstupy zůstaly stejné. Čtvrtá oprava
používá dosavadní výběr scanneru. Při ztrátě již zachyceného zdroje se
změní souborové otisky a zápis se odmítne. Čte identitu předků cest Flyway
od kořene k cíli a zastaví odečet u odmítnutého odkazu nebo nedostupné
části cesty. Nahrazení odmítnuté cesty novým platným umístěním se projeví
změnou identity. Porovnání rozlišuje pozorovanou absenci a nedostupnost.

Finální T045 na `a07c97568e2e69590c9725b7922eb814d5710832` ověřilo další
případ. Po prvním zápisu reportu Confluence uvnitř projektu vyčerpal
závěrečný průchod limit zdrojů ještě před vynecháním reportu. Oprava v
`src/kgmaker/scanner.py` uplatní výjimku pro zvolený report už při výběru
souborů před kontrolou jejich počtu. Výchozí strukturální scan nadále
používá svůj obvyklý výběr a limit.

Explicitní zápis vrací kód 3. Hook hlásí přeskočení na stderr a vrací `{}`
s kódem 0. Obnova používá stejné příkazy po ustálení zdrojů.

```bash
kgmaker update --root ./service
kgmaker hook-context --root ./service
```

## Krok 4 — testy kompatibility a chování

`test_local_source_publication_preserves_previous_generation` v
`tests/test_graph_publication_concurrency.py` provádí změnu v samostatném
projektu po skutečném zápisu Mermaid. Pokrývá úpravu, přidání, odstranění a
změnu LF na CRLF. Fixture odmítá spuštění externího procesu. Regrese porovnává
revizi CAS a bajty všech tří výstupů, ověřuje nezávislý zdroj a porovnává
stabilní obnovení se samostatným studeným scanem. Dva další případy mění
textový zdroj po poslední kontrole Flyway a ověřují skutečnou offline projekci
aktivní migrace při opakování. Sedm dalších případů provádí změnu Flyway
během závěrečného čtení skutečného textového souboru po výměně obou pohledů.
Ověřují upravený, vyměněný a odstraněný migrační soubor, přidání do vnořeného
adresáře, vznik konfiguračního souboru a vznik výchozího migračního adresáře.
Obě lokální varianty příkazu zachovají původní revizi a všechny výstupní bajty.
Stabilní zápis uloží aktuálně projektované tabulky a `status` vrátí 0.
Výchozí i nahrazený závěrečný callback zachovávají kontrolu vlastnictví
výstupů.

`test_local_source_limit_accounts_for_confluence_report_as_an_output`
ověřuje první zápis reportu uvnitř repozitáře na hranici limitu. Regrese
používá dva soubory místo produkčního limitu 20 000 a po zápisu ověřuje
výchozí limit běžného scanu. Při aktualizaci přidává běžné zdroje po
skutečné výměně reportu i indexu Confluence. Ověřuje odmítnutí změněného
inventáře v limitu i odmítnutí překročení limitu se zachováním všech pěti
výstupů a původní revize grafu.

| Cloud Environment | Raw kód | Výsledek | SHA-256 JUnit |
| --- | ---: | --- | --- |
| Testy přidané k výchozímu zdroji bez opravy | 1 | 5 FAIL, 66 nevybráno, 0 SKIP | `782435c3342b4518a22702545d0895c75c93e3fdb2905df183e7f466e308a928` |
| První oprava a cílený souběh s Confluence a Flyway | 0 | 13 PASS, 58 nevybráno, 0 SKIP | `9704c63225312be6b724475b28300439d264dd7aab66573fc72bb619a63dd32f` |
| Dodatečné aktivní Flyway případy na první opravě | 1 | 2 FAIL, 71 nevybráno, 0 SKIP | `e39dd5fef712018b01c427ed8acf854110301bf0b083c9300c987802d63dc318` |
| Druhá oprava, Flyway, Confluence a obě pořadí ve store | 0 | 17 PASS, 57 nevybráno, 0 SKIP | `491d71d5f4b4b1cf7b1cebad1a327bdaa369400709a53a2f0c5b84166c961182` |
| Sedm regresí na rekonstruované druhé opravě | 1 | 7 FAIL, 74 nevybráno, 0 SKIP | `ab3ae8a82c55b6c34a836e771f59bc56b810c5b81c333180138e85b72723bc01` |
| Třetí oprava, řízené změny Flyway a textových vstupů i související zápisy | 0 | 24 PASS, 57 nevybráno, 0 SKIP | `ed31959e47106163d6aff01c74c71ca7bf9cfa5c41844626e697edda0397fe32` |
| Případy kompatibility publikace na rekonstruované třetí opravě | 1 | 2 FAIL, 3 PASS, 81 nevybráno, 0 SKIP | `6ed769413e1312ccd4178fbadb3c2d1e3c90e985c891fa9faaae5b78fccaff3e` |
| Čtvrtá oprava včetně případů přístupu a symlinků | 0 | 29 PASS, 57 nevybráno, 0 SKIP | `a57348166c8f64e7b6f547969f50cb48cb93485b6e3155f94e0c46c7ac890f31` |
| Třetí oprava na `11ec5387`, širší výběr pěti modulů | 0 | 291 PASS, 36 SKIP při výchozím prostředí bez JDK 21 | `5e39c0654bfebe33334de17546bf06c8f3cda473dafc5348d04fe810ecc06df0` |
| Čtvrtá oprava na `0f23a4be`, širší výběr pěti modulů | 0 | 296 PASS, 36 SKIP při výchozím prostředí bez JDK 21 | `31f4e59bfe8be9f396260ff24435644622c29ec630da72da851839c9f368271e` |
| Čtvrtá oprava na `0f23a4be`, skutečný Javac a frontend TypeScript | 0 | 2 PASS, 179 nevybráno, 0 SKIP | `279ef9f680d2366faf2f081e7880bf5c9d0f88ad2b57bd83bca2c971e56ec659` |
| Případy limitu zdrojů s reportem na `a07c9756` | 1 | 2 FAIL, 1 PASS, 86 nevybráno, 0 SKIP | `5c5b3a9f2c3b38701bc161b404723f03ef30c0c78766db1b086af49e196d8427` |
| Opravený limit reportu a cílené kontroly publikace | 0 | 41 PASS, 48 nevybráno, 0 SKIP | `9f14ff307447451b953b03d89abeab02f4907700063654c101106c8c8cdbd281` |

```bash
PYTHONDONTWRITEBYTECODE=1 /workspace/kgmaker-venv313/bin/python -B -m pytest \
  --assert=plain -p no:cacheprovider -q --tb=short -o tmp_path_retention_policy=none \
  tests/test_graph_publication_concurrency.py \
  -k test_local_source_publication_preserves_previous_generation
PYTHONDONTWRITEBYTECODE=1 /workspace/kgmaker-venv313/bin/python -B -m pytest \
  --assert=plain -p no:cacheprovider -q --tb=short -o tmp_path_retention_policy=none \
  tests/test_graph_publication_concurrency.py \
  -k 'test_local_source_publication_preserves_previous_generation or confluence_scan_stages or test_local_flyway_publication_rejects_late_owner_drift or test_hook_flyway_publication_rejects_late_owner_drift'
PYTHONDONTWRITEBYTECODE=1 /workspace/kgmaker-venv313/bin/python -B -m pytest \
  -p no:cacheprovider -q --tb=short -o tmp_path_retention_policy=none \
  tests/test_graph_publication_concurrency.py \
  -k 'test_local_source_publication_preserves_previous_generation and during-final-flyway'
PYTHONDONTWRITEBYTECODE=1 /workspace/kgmaker-venv313/bin/python -B -m pytest \
  -p no:cacheprovider -q --tb=short -o tmp_path_retention_policy=none \
  tests/test_graph_publication_concurrency.py \
  -k 'test_local_source_publication_preserves_previous_generation or confluence_scan_stages or test_local_flyway_publication_rejects_late_owner_drift or test_hook_flyway_publication_rejects_late_owner_drift or test_store_final_guard_checks_relative_graph_target_after_existing_callbacks'
PYTHONDONTWRITEBYTECODE=1 /workspace/kgmaker-composed-venv313/bin/python -B -m pytest \
  -p no:cacheprovider -q --tb=short tests/test_graph_publication_concurrency.py \
  -k 'test_local_source_publication_preserves_previous_generation or test_local_source_publication_preserves_unreadable_directory_policy or test_local_source_recheck or confluence_scan_stages or test_local_flyway_publication_rejects_late_owner_drift or test_hook_flyway_publication_rejects_late_owner_drift or test_store_final_guard_checks_relative_graph_target_after_existing_callbacks'
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q --tb=short -p no:cacheprovider \
  tests/test_graph_publication_concurrency.py tests/test_flyway.py tests/test_workspace.py \
  tests/test_scanner.py tests/test_reverse_dependency_index.py
PYTHONDONTWRITEBYTECODE=1 KGMAKER_REQUIRE_WORKERS=1 python -B -m pytest -q \
  tests/test_reverse_dependency_index.py \
  -k 'test_actual_javac_publication_retains_flyway_fk_and_deleted_owner_witnesses or test_actual_frontend_publication_retains_javac_flyway_and_index_owner'
git diff --cached --check
```

Testy běžely s worktree jako pracovním adresářem test runneru a s oddělenými
dočasnými cílovými projekty. Širší sada první opravy má 199 PASS, 2 FAIL a
raw kód 1. Obě selhání starších testů jsou reprodukována na výchozím zdroji
a mají vlastní opravu. SHA-256 širšího JUnit je
`f1d8f281d9a9a454d56a52afd1523407b990e6fda248d67033cd86ec5aafe257`.
Git diff prošel s raw kódem 0. Dva nativní případy běžely s Temurin
21.0.6+7, Node 24.22.3 a TypeScriptem 5.7.3. Úplná sada, formální T045,
CI a přímé ověření merge mají na tomto přípravném checkpointu stav `NOT_RUN`. Nezávislá veřejná sonda na stromu
`2d6ec6fc318da0359b43fa91973f367f77edfaae` doložila odmítnutí obou cest po
změně při závěrečné kontrole Flyway. SHA-256 sondy je
`07e14844123dc00a8bde91073340aa6b6b941a25124c51cbf8f26bf75964553b`.
Samostatná sonda `build --no-docs` vrátila kód 3, zachovala původní JSON
a revizi a nevytvořila odvozené pohledy. Stabilní `update --no-docs` vrátil
kód 0. SHA-256 sondy je
`64abaee7758c36ff9f6e394cc481a66a8a6d0e0af9067162862210afd9e9a61e`.
Na čtvrté přípravné revizi nad `0f23a4be` vrátil `build --no-docs` po
změně aktivní migrace během čtení textových zdrojů kód 3, zachoval předchozí
revizi i bajty a nevytvořil pohledy. Stabilní `update --no-docs` uložil
`public.latest` s kódem 0 a `status` vrátil 0. SHA-256 sondy je
`322fa23cb636ddd8fa00f7dca82399c64eebf90b52e9bbbbeb6dafc9348fc361`.

## Krok 5 — návody a meze

README, [návod a příkazy](../stage-content-cache.md#lokální-zápis-grafu),
[acceptance](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy)
a [stav](../production-analysis-progress.md) popisují doložené chování.
Lokální kontrola pokrývá textové zdroje, které vybírá strukturální scanner,
včetně jeho omezení velikosti a UTF-8. Flyway kontrola používá metadata lokálních cest a stávající ověření jejich
obsahu. Workspace, sešity a validace compiler kontextů mají vlastní rozsahy. W02-AC01 zůstává `PARTIAL`
a W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
Samostatný stávající dluh Confluence byl potvrzen na výchozím zdroji. Pokud
už v cíli existuje skenovaný report uvnitř project root, jeho výměna může
bezprostředně po úspěšném scanu způsobit, že `status` vrátí kód 2.

Ve výchozí revizi `0f23a4be` vrací lokální `scan` s nepřístupným
nesouvisejícím adresářem kód 0. Nepřístupný `src/main/resources` vede ke
kódu 3 při ověření výchozí Flyway cesty. S odmítnutým symlinkem na tomto
umístění vracejí `scan` a `update` kód 0. Čtecí `status` na téže výchozí
revizi skončí kódem 1 s `AnalysisError` při čtení konfigurace. Tento
stávající dluh čtecí cesty zůstává samostatný. SHA-256 výchozí sondy je
`a1bfbe73952da223aa34fda2b57c0351c7a4e0d3bf8ee44e9d3196a99aaa4fea`.
