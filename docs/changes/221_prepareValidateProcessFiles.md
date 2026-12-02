# Příprava a validace anotací z dodaných souborů procesu

[T034](../tasks/T-034_add-process-cli.md), kroky S01, S02, S04 a S05 a
kritéria AC03–AC06. Příprava proběhla 27. listopadu 2026 a přenos 2. prosince 2026.
Výchozí revize přípravných kontrol je skutečné sloučení
[#200](https://github.com/p-rum/kgmaker/pull/200)
`eaf6dce8f0914fb0da8ac4d727c1e67672fe8ac5`, strom
`39430e0aa583b3445b2435512e2e00e075e61b53`. Základ přenosu je skutečný
merge [#204](https://github.com/p-rum/kgmaker/pull/204)
`a09ff98c408ecf499fe36ff00b98814ffa45425a`.
Implementační úkol T052
`task:614638311ac4f1680a67d8ef56c59e025d09d3abf5eb688193c3bb12441bbbb9`.

## T034-S01 — příprava a validace z jednoho ProcessView

Na výchozím stromu veřejné `process prepare` a `process validate` s přesnými
argumenty vrátily `INVALID_ARGUMENTS`, obě raw exit 2 a prázdný stdout.
Funkce T030 a T031 již dokázaly vytvořit obálku i ověřit kandidáta nad
dodaným ProcessView. Výřez je zapojuje do stávajícího
[CLI](../../src/kgmaker/process_cli.py).

`prepare --process ID --process-view process.json` ověří ID a vrátí obálku
s poli `packet` a `candidate_template`. Výchozí `--token-budget` je 8 000.
Překročení měkkého rozpočtu nese důvod a povinnou identitu. Volající uloží
člen `packet` do `packet.json` a z členu `candidate_template` připraví
`candidate.json` s doplněnými `annotations`. `validate --process-view
process.json --packet packet.json --candidate candidate.json` znovu odvodí
paket ze stejného ProcessView a zaznamenaného rozpočtu. Vyhodnotí návrh
se zachovanou vazbou na technický otisk, vybraný kontext, scope a nejistotu.
Platný výsledek může mít `PENDING` nebo `CONFLICT`. Návrh zůstává `PROPOSED`
a vyžaduje review. [Úplný příklad](../process-paths.md#prepare-and-validate-supplied-process-files-t034).

## T034-S02 — čtecí hranice, chyby a kompatibilita

Oba příkazy používají existující
[čtečku s deskriptory](../../src/kgmaker/view_store.py), přísný UTF-8/JSON
dekodér a výstupní kontroly `process_cli._output_payload`. Čtou jen výslovné
soubory uvnitř koordinátoru. Volající může použít relativní cestu nebo absolutní
cestu uvnitř kořene. Ověřená platforma je Linux s POSIX deskriptory. Příkazy
odmítnou soubory mimo kořen, symlinky i neplatný vstup. Zastaralá revize,
jiný zachycený kontext, klientem přepočítaný paket nebo zamítnutý kandidát
vrátí exit 2 s pevným kódem. Změna razítka během čtení vrátí exit 3 s
`EXPORT_FILE_CHANGED`.

Výstup se celý sestaví, ověří a kanonizuje před zahájením zápisu na stdout.
Selhání v této fázi ponechá stdout prázdný. Přerušená roura může doručit část
již zapisovaného dokumentu. Shell může přesměrovaný soubor otevřít dříve než
program. Čtecí operace nezapisuje uložené objekty ani nespouští workspace,
worker, model, síť nebo databázi.

Formáty ProcessView, T030, T031 a graph/store používají dosavadní schémata.
Migrace není potřeba. Procesní seznam, render, export a původní `flow render`
používají dosavadní cesty. Dohledání uložených revizí, adresář packetu,
podklady documents/conflicts, `apply` a `review` zůstávají samostatné.

## T034-S04 — provedená ověření

Přípravný [test](../../tests/test_t034_add_process_cli.py) ověřil celý veřejný
průchod, měkké překročení limitu, `PENDING / PROPOSED`, zavádějící paket,
neplatný pozdní návrh, odmítnutí cesty a shodu bajtů i mtime předchozího
artefaktu. Závislé kontroly T030/T031 zachovaly existující význam důkazu.

| Běh | Skutečný výsledek | SHA-256 |
| --- | --- | --- |
| RED s novými testy na výchozím zdroji | 12 FAIL, 2 PASS kontrol chybějícího argumentu, 0 SKIP, raw exit 1 | JUnit `fb9e9bceb2245ce844ca2cec01bd1cee70dd5c5795160f6909a0ff272d5707de` |
| Zdrojový GREEN | 165 PASS, 0 SKIP, raw exit 0. T034 15, T030 47, T031 76, T038 26 a legacy flow 1. Dva stávající nativní případy byly mimo výběr. | JUnit `1b407506f01affa8a3b3bfdcfe3454725cbc91a2a464d6c2831156d2f59a771f` |
| Přímý veřejný příkaz v samostatném procesu | Příprava raw 0 s výchozím rozpočtem a 18 344 bajty. Validace raw 0 s `VALID / PENDING`. Nesprávný `packet_hash` raw 2 s `CANDIDATE_PACKET_MISMATCH` a nulovým stdout. Bajty i mtime vstupu a předchozího artefaktu souhlasí. | Doklad `9843ec346829cee1a26975b7012c65645ad25ab2fd576953d9e477f140ff6d92` |
| Nezávislá kontrola stejné dvojice zdroje a testu | Osm cílených případů, raw exit 0. Pokryty `CONFLICT`, změněná revize a sada zdrojů, symlink v kořeni, FIFO, traversal, limit výstupu a změna při čtení. Samostatná legacy regrese má 1 PASS. | Doklad `de3b806445027b3bee91808ea6501b90fd96e231216d0f22e6f1ee04f9c645f2` |
| `git diff --check` a zpětná kontrola patche | Raw exit 0. | Zdrojový patch `6ae0c8eda355a4aa74bfc09fe05977bb14e2ef78a71343b04d689b1924b2338b` |

Výsledky patří k daným zdrojovým bajtům na základu po #200. Přípravný
strojový doklad má SHA-256
`5788ad8c7fd03ea5e6fbdf4b57d636b5762cdc7e7f6616e7c44e5e23d960dcf2`.
Publikovaná revize, její nativní běh, úplná sada a formální review
mají v tomto záznamu stav `NOT_RUN`.

Tvrzení pro AC04 a AC05 pokrývají pouze explicitní čtecí příkazy.
Dřívější čtecí katalog z [#198](https://github.com/p-rum/kgmaker/pull/198)
je sloučen jako `e63a82176623af8f6cd768868c282ac272749a6d`. Jeho historický
přímý běh po merge má 57 PASS, 0 SKIP a raw exit 0. SHA-256 JUnit
`f767d6056f262472377e8babe40e6d1d9388565982430ce92638aec171eca998`.
[Dřívější dokumentace katalogu](214_listCurrentProcessCandidates.md).

### Zopakování předintegračních kontrol

Na výchozí revizi přenes `implementation-red.patch` do oddělené kopie a
spusť první příkaz. Druhý příkaz je pro izolovaný zdrojový strom s hotovou
změnou. `PYTHON` ukazuje na Python s pytestem a `PROOF` na zapisovatelný
adresář mimo checkout.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  "$PYTHON" -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_t034_add_process_cli.py -k explicit \
  --junitxml="$PROOF/implementation-red.xml" --basetemp="$PROOF/implementation-red-tmp"

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  "$PYTHON" -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_t034_add_process_cli.py tests/test_t030_prepare_process_label_packet.py \
  tests/test_t031_validate_process_annotations.py tests/test_t038_publish_view_artifacts_atomically.py \
  tests/test_unified_flow_views.py::test_three_formats_share_cfg_order_provenance_and_gaps \
  -k 'not workspace_entry_and_stored and not native_export' \
  --junitxml="$PROOF/implementation-green.xml" --basetemp="$PROOF/implementation-green-tmp"
```

## T034-S05 a AC06 — rozsah dodávky

Použití je v [README](../../README.md) a v
[návodu](../process-paths.md#prepare-and-validate-supplied-process-files-t034).
[Acceptance](../acceptance-inventory.md#t034--lokální-technický-json-render)
a [stavová matice](../production-analysis-progress.md) rozlišují zdrojové
ověření od sloučeného seznamu a renderu. T034 zůstává `PARTIAL`.
T034-AC02 má stav `NOT_RUN`. Širší užití a kompletní životní cyklus T040
mají vlastní ověření.
