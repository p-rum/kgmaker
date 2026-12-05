# Ověření vstupů Flyway před zápisem workspace grafu

5. prosince 2026. Dílčí oprava [T003-S10-W02](../tasks/T003-S10-02-reverseDependencyIndexes.md), kroky S01–S05 a AC01–AC04. Příprava vychází z přijatého [#234](https://github.com/p-rum/kgmaker/pull/234) `8455529298ec906c93b2a5d41981241776e6ea6e`. Reprodukce a zdrojové běhy použily obsahově shodný zveřejněný head `7f6f2c4e5b026b65d8164ff1055432a6286cfc3c` se stromem `9829956711b5eed21fe843c2165eebd8817b5e27`.

## S01 — změna po sestavení snapshotu (AC01)

Veřejný `update --workspace` mohl po zachycení vstupu B uložit jeho vnitřně konzistentní graf i tehdy, když se před zápisem vybraná migrace změnila na C. V přípravné reprodukci příkaz vrátil kód 0 a uložil cizí klíč k `public.supplier`. Bezprostřední `status` vrátil kód 2. Studený `scan` a opakovaný `update` se stabilním C oba doložily vazbu k `public.archive`.

## S02 — zachování klíčů a rozhraní (AC02)

Klíč aktivního výslovného i implicitního plánu používá otisk plánu spolu se zachycenou diagnostikou. Dřívější aktivní klíče se při aktualizaci jednou přepočítají i při prázdné diagnostice. Stejnou dřívější položku mohl obsadit platný záznam `PARTIAL` pro jinou dostupnost umístění. Starší položky mohou zůstat na disku. Repozitář bez aktivního replaye používá dosavadní klíč a pravidla Change249. Oprava používá současné formáty cache, grafu, manifestu i metadat a veřejné příkazy. `status --workspace` pracuje v režimu čtení. Počáteční chyby čtení a replaye používají dosavadní diagnostiku. [Kompatibilita cache](249_bindImplicitWorkspaceFlywayInputs.md).

Zapisující příkaz může před pozdním odmítnutím uložit platný snapshot B pod vlastním klíčem. Při stabilním C použije nový klíč. V sondě položka B po opakování zachovala bajty i čas změny. Položka nezávislého repozitáře zachovala bajty a běžný zápis cache mohl obnovit její čas změny.

## S03 — kontrola při výměně výstupů (AC01, AC03)

V přípravném návrhu workspace `scan`, `build`, `update` a `docs` předávají do stávající ochrany zápisu kontrolu manifestu a zachycené identity výslovných i implicitních vstupů Flyway. Součástí identity výslovného plánu je aktivní počáteční snapshot a stejná diagnostika jako v klíči cache. Implicitní kontrola zápisu porovnává celý zachycený plán. Zámek dál ověřuje očekávanou revizi grafu. Kontrola před výměnou výstupu zopakuje cílený odečet manifestu a vstupů Flyway. Ověřené změny vracejí kód 3 a stávající vrácení zápisu obnoví už nahrazený pohled. Předchozí graf si ponechá revizi a bajty. [Zachycení](../../src/kgmaker/workspace.py) · [Příkazy](../../src/kgmaker/workspace_cli.py) · [Zápis a vrácení](../../src/kgmaker/store.py).

## S04 — veřejné a regresní ověření (AC01–AC03)

Tři případy pokrývají změnu výslovné migrace před voláním ukládání, změnu implicitní migrace po skutečné výměně výstupu Mermaid a změnu výslovného výběru v manifestu. V implicitním případě se obnoví předchozí bajty Mermaid a graf i Markdown zachovají metadata. U výslovné veřejné sondy zůstaly při odmítnutí beze změny revize grafu, bajty i časy změny všech publikovaných výstupů. Po ustálení vstupů se graf C shoduje se studeným během. [Regresní test](../../tests/test_graph_publication_concurrency.py#L721).

| Přípravná kontrola v Cloud Environment | Raw kód | Výsledek bez SKIP | SHA-256 dokladu |
| --- | ---: | --- | --- |
| Tři nové případy na výchozím kódu #234 | 1 | 3 FAIL | `026211a5cc87844317ed9cdc6f83070a3f6672b1849879225a3e8eef170559ed` |
| Stejné případy po opravě | 0 | 3 PASS | `bd524b63a210da32905f7402e2836e65c01c84fc74f2017ac7c66d4c5d4f81f9` |
| Kontroly souběhu včetně tří nových případů | 0 | 48 PASS | `01179c428339cfb939c48d4a968c2700062f2cb29f1e30e894fb575cdc64f94c` |
| Workspace a Flyway | 0 | 42 PASS | `cd3b0dc7c5c38ac06aa552786c6dfb0fb3c04db16f2f76d2ffe3ecfdf9d501ff` |
| Doprovodné offline kontroly compiler cache, hooku a dopadu | 0 | 20 PASS | `38e03f3d0eeb2cd8cf9bf80b562dda2941dc6d171b456b11d7d6a3bf23bc4d03` |
| Veřejná disková reprodukce před opravou | 0 | CLI `0, 0, 2, 0, 0` | `5b77e3f421314eedd8efbd124099d869435e8bb228cba64dc334235f38dc4e67` |
| Stejný scénář s opravou | 0 | CLI `0, 3, 2, 0, 0` | `cab0741a5c218cea9dcf5640a9f1a6dcc56f0d9df3da33f43d73da697eec67bc` |

Pět CLI kódů odpovídá počátečnímu scanu A, pokusu uložit B po změně na C, čtecímu `status`, studenému scanu C a opakovanému update na C.

Následná nezávislá předběžná kontrola našla stejný otisk plánu po odstranění prázdného vybraného umístění. Studený průchod vracel `PARTIAL`. První návrh mohl u výslovného plánu uložit `COMPLETE` a u implicitního plánu vrátit při dalším zápisu starý výsledek z cache i po správném odmítnutí pozdní změny. Revidovaný návrh odmítl oba pozdní zápisy, oba stabilní teplé průchody odpovídaly studenému výsledku `PARTIAL`. Druhá disková sonda obnovila původně chybějící prázdné umístění nad skutečnou starší cache s dokladem. Starý záznam `PARTIAL` zůstal uložený a nový správný výsledek `COMPLETE` použil odlišný klíč. Oba režimy uchovaly dosavadní klíč nezávislého repozitáře bez replaye. [Test diagnostiky](../../tests/test_graph_publication_concurrency.py#L836).

| Kontrola revize po nezávislém nálezu v Cloud Environment | Raw kód | Výsledek bez SKIP | SHA-256 dokladu |
| --- | ---: | --- | --- |
| Dva nové případy na prvním návrhu | 1 | 2 FAIL | `5efc6a854247502d92ea0d364e1da9912066e3b7a1239cac87a7d8763c8213eb` |
| Cílené původní i nové případy | 0 | 5 PASS | `a5018707f61619c2309541b3ae4dd0f0bf4f60aa599a91213f527d03201b683c` |
| Kontroly souběhu včetně pěti cílených případů | 0 | 50 PASS | `f22c4bc1a26594f1fd5feb1e07f77ada9693dbccd68d361b06f88470662b8175` |
| Workspace a Flyway | 0 | 42 PASS | `4567a9ba2e500ff9f445abe7747677670d76a77c85f84c44f5d61ed0835d8212` |
| Doprovodné offline kontroly | 0 | 20 PASS | `0abc7d69645b349b29ce943829bafa8b535a426625f27b57d14246e228b272fb` |
| Nové klíče nad starší diskovou cache, oba režimy | 0 | CLI `0, 0, 0, 2, 0, 0, 0` | `c0c70096aff86522d17b3599a9e8dfd1e400f53c65cbe3ec2843af8c9936f98c` |
| Opakování původní diskové sondy na revidovaném návrhu | 0 | CLI `0, 3, 2, 0, 0` | `6ae6f3e45a771e1331aec2ec58697ac3cb3dce44d57514cfc8c7e848ac24bf43` |

Sedm CLI kódů popisuje původní seed, původní `status` po obnově adresáře, původní studený scan, opravený `status`, opravený update, opravený studený scan a závěrečný opravený `status`.

```sh
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  tests/test_graph_publication_concurrency.py \
  -k 'workspace_flyway_late_publication or binds_diagnostics_after_selected_location_disappears'
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_graph_publication_concurrency.py
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_workspace.py tests/test_flyway.py
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  tests/test_graph_provider.py \
  tests/test_scanner.py::ScannerTests::test_hook_emits_session_context_json \
  tests/test_production_scope.py::ProductionScopeTests::test_bc01_existing_build_scan_and_hook_never_launch_project_tools \
  tests/test_reverse_dependency_index.py::test_public_impact_uses_verified_raw_flyway_owner_history \
  tests/test_reverse_dependency_index.py::test_flyway_cli_rejects_unstable_captured_migration
kgmaker status --root ./coordinator --workspace ./workspace.json
kgmaker update --root ./coordinator --workspace ./workspace.json
```

## S05 — návody a meze (AC04)

Při přípravě měly úplná sada, nativní kontrola, testy přesné publikované revize této nové změny, formální review a ověření merge stav `NOT_RUN`. W02 a W02-AC01 zůstávají `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`. Návody a příklady používají stávající veřejné příkazy a registr pokrývá tento rozsah stávajícím zadáním. [README](../../README.md) · [Flyway](../flyway-workspace-proofs.md#workspace-manifest) · [Cache](../stage-content-cache.md#selektivní-dopad-změn) · [Acceptance](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) · [Stav](../production-analysis-progress.md).

První úplný běh publikované revize [#236](https://github.com/p-rum/kgmaker/pull/236) `47268c37da959eabdfea05986822cb1e99ab90ca` dne 5. prosince 2026 skončil s raw kódem 1, 3 050 PASS, 1 415 SKIP, jedním očekávaným XFAIL a jedním FAIL v případu `manifest` (JUnit SHA-256 `fc1e1c0a522046ef28c6aeff3df21d79dfe40e74103094df9c5a8891fc038c08`). Při `-o tmp_path_retention_policy=failed` standardní běh může znovu použít dočasnou cestu po úspěšném parametru. V původním testu tak pozdější parametr převzal platný snapshot B z paměťové cache, i když jeho nový adresář položku B na disku ještě neměl. Test nyní pro každý parametr izoluje paměťovou cache, aby ověřil skutečný zápis položky na disk i její zachování při odmítnutí publikace. Tři cílené případy při stejném nastavení v Cloud Environment před úpravou skončily 2 PASS a 1 FAIL s raw kódem 1 (JUnit `dfa5e04b0dc8a1a7c545ab23858af881e7cff6091dbf637c053ace522e27c9ef`), po úpravě prošly 3 bez přeskočení s raw kódem 0 (JUnit `7adeb4b2a760871894293d1f6f7366544eb58150489534e74f96331be95336db`).
