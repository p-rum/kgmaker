# Čtecí porovnání dvou dodaných snímků procesu

5. prosince 2026. [T039](../tasks/T-039_diff-architecture-and-processes.md),
kroky S01–S05, AC01–AC06. Cílené zdrojové výsledky níže používají přijaté
`main` [#229](https://github.com/p-rum/kgmaker/pull/229)
`575b2c7ffeb0da0eabf0aa45a712cfc57f1d1b84` a připravený zdrojový a testovací
strom `4577195e866242d56bc04056b334151a4b30344c`. První dokumentační příprava použila strom #230
`11a4594ace350f99df4badf814c004c1bbacff43`. Výsledky případné další revize
se vážou na její přesný zdrojový strom.

## S01–S03 — výchozí stav a veřejný kontrakt (AC01–AC05)

Dílčí [#199](https://github.com/p-rum/kgmaker/pull/199) dodal čisté Python
porovnání dvou `ProcessView`. Příkaz uvedený v zadání T004 na výchozím
`main` vracel `INVALID_ARGUMENTS` s kódem 2 a prázdným stdout i pro dva
platné procesní snímky. Stejné vstupy ve stávajícím Python API správně
odlišily změnu popisku od změny technických záznamů.

`src/kgmaker/architecture_cli.py` přidává `architecture diff` pro dva
výslovně zadané soubory `ProcessView` se schema 1. Používá stávající čtení,
validaci, meze vstupů a výstupu a stejný Python komparátor. Výsledek drží
obě zachycené vazby, coverage a původní důkazy. `INCOMPARABLE` má důvody a
prázdný objekt `changes`. Neúplný výřez může vrátit `not_observed_after`, když
absence nepotvrzuje odebrání. Platný výsledek má exit 0. Chybný vstup nebo
překročený limit mají exit 2, prázdný stdout a ohraničenou diagnostiku JSON.
Existující kontrola souboru měněného při čtení používá exit 3.

```sh
kgmaker architecture diff --root ./snapshots --before before.json --after after.json --format json
```

Soubory jsou explicitní vstupy a JSON report míří na stdout. Procesní a
architektonické formáty zůstávají kompatibilní se stávajícími verzemi.
Migrace grafu ani exportu není potřeba.

## S04 — veřejné a regresní ověření (AC01–AC05)

Nové případy v `tests/test_t039_diff_architecture_and_processes.py` na
nezměněném kódu #229 měly 9 očekávaných FAIL a 1 PASS, raw exit 1.
Kontrola nepodporované volby workspace už vracela bezpečnou chybu.
Na uvedeném přípravném stromu prošlo stejných 10 testů bez přeskočení.
Stávající případy T039, T019, T023 a veřejný export T038 společně daly
134 PASS bez přeskočení, raw exit 0. Manifesty 283 vstupů se shodují.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider \
  tests/test_t039_diff_architecture_and_processes.py tests/test_t019_add_architecture_json_cli.py \
  tests/test_t023_define_business_process_model.py \
  tests/test_t038_publish_architecture_export.py::test_public_export_matches_three_read_formats_and_retains_generations
```

- Pořadí, oddělenou změnu popisku a hrany, odlišný scope a kvalifikovanou
  absenci ověřují varianty `test_public_diff_reports_only_changes_in_the_supplied_pair`.
- Vadný JSON, nesprávnou verzi schématu, chybějící vstup a odmítnutí live
  workspace ověřuje `test_public_diff_rejects_bad_inputs_without_stdout_or_store_writes`.
- Omezení vstupu i výstupu a nulový implicitní capture, subprocess a socket
  ověřuje `test_diff_uses_cli_limits_without_starting_live_work`.

SHA-256 JUnit pro výchozí běh je
`f4329dd01e9bc5f0391d08b56d0eef2bb038b0c7bac61f9a5058593b0fc587db`, pro cílený
běh `1c223e1b96d869655c1a6da619456b306f9465855c209762c919acb9155f4a76`
a pro širší běh `a20e98f7474c1d6af74002e1f6a4bcd0d47598bbf831b869ef9650a55e38d413`.
`git diff --cached --check` a zkouška reprodukce a obrácení zdrojového patche
prošly na přípravném zdrojovém stromu. Ke konci této přípravy měly úplná
sada, nativní worker a nezávislé review revize určené ke zveřejnění stav `NOT_RUN`.

## S05 — návody a zbývající rozsah (AC06)

[README](../../README.md), [procesní návod](../process-paths.md#compare-supplied-process-views-t039),
[návod pro veřejné CLI](../architecture-json-cli.md#compare-supplied-process-views-t039),
[acceptance](../acceptance-inventory.md#t039--porovnání-dodaných-processview) a
[stav](../production-analysis-progress.md) uvádějí rozsah a odkaz na přípravu.
Identita zadání, závislosti a instalované instrukce mají stejné použití.
Agregované T039 zůstává `PARTIAL`. Architektonické párování release a změn
kontraktů i účinné review T032 mají vlastní rozsah. T044 dál vyžaduje T039.
