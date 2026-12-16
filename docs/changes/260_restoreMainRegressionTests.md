# Oprava kontrol souběhu workspace a instalace instrukcí

16. prosince 2026. Výchozí `main` byl
`c83c1b533d2e29c5d9ce4f646e36b971757900af`, strom
`2878dbd54c84304e04292ff1b7506001323012c6`. Oba testy selhaly v Cloud
Environment a ve standardní sadě GitHub Actions pro #241 i následný `main`.
[CI větve #241](https://github.com/p-rum/kgmaker/actions/runs/49164871470/job/151241917208) ·
[CI po sloučení](https://github.com/p-rum/kgmaker/actions/runs/49164964964/job/151242220786).

## Souběh workspace · T003-R07

`tests/test_graph_publication_concurrency.py` mění obsah manifestu po návratu
ze skutečného `workspace.read_regular_bytes`. Dosavadní zásah do metod
`Path.read_text` a `Path.read_bytes` se po přechodu na čtení přes deskriptor
běžného souboru nespustil. Test předává snapshotu původní bajty a na disku
zapíše manifest pro jiný checkout. Ověřuje kód 3 a konkrétní diagnostiku,
původní bajty a revizi grafu, odstranění pracovních souborů a zámku,
indikaci zastaralého grafu a úspěšný nový zápis po stabilizaci vstupu.
Součástí běhu jsou i tři další varianty změny identity manifestu z testovací
sady T003-S10-W02-S04.
[Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) ·
[Původní ochrana publikace](254_guardWorkspaceSourcePublication.md).

## Cílové instrukce · T049-S02/S04 a kontroly T049-AC02/AC11

`tests/test_scanner.py` ověřuje ve vygenerovaných instrukcích přímý postup
u ohraničené úpravy a použití `kgmaker-architect` při významné nejistotě
v architektuře, kontraktu nebo dopadu napříč moduly. Kontrola stále
ověřuje ochranu předem vytvořeného hooku, instalaci agentů a zápisy do
`.gitignore`. Stávající `test_repeated_init_keeps_bytes_mtimes_and_user_edits`
ověřuje při opakovaném `init` bajty i časy změny souborů včetně instrukcí
upravených uživatelem po prvním běhu.
[Zadání T049](../tasks/49_separateTargetAgents.md) ·
[Povolený způsob práce cílových agentů](258_repairTargetAgentQuality.md).

## Ověření a dopad

- **Před opravou oba testy selhaly.** Na `c83c1b5` vrátily kód 1,
  JUnit SHA-256 `8c9bbd9cb698adea161299b4c1ed4674de96fb8697389ab74d56bb2f0ccc7450`.
- **Po opravě prošlo šest testů.** Běh v Cloud Environment na CPythonu 3.13.18
  s pytest 8.3.4 měl kód 0 a žádné přeskočení. JUnit SHA-256
  `6c3ca4d1495a87ee1319b10aa90a672ac24d3a2f0ddb7bee758b758a00a4a8aa`.
- Kontrola `git diff --cached --check` prošla.
- Úplná sada, Actions kandidáta a nezávislé review mají v tomto dokladu
  stav `NOT_RUN`. Rozsah této opravy tvoří testy dosavadních kontraktů
  načtení workspace a instalace cílových instrukcí.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_graph_publication_concurrency.py::test_workspace_manifest_authority_change_preserves_generation \
  tests/test_scanner.py::ScannerTests::test_init_preserves_existing_user_files \
  tests/test_skills.py::test_repeated_init_keeps_bytes_mtimes_and_user_edits
```
