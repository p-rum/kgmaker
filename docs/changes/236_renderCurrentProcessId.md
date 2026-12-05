# T034 — vykreslení aktuálního procesu podle ID z katalogu

Integrační základ je sloučené `main` po #220
`c9692ed817202028e7ccd28ff4a26d2e12be8712`. Původní zdrojový doklad
vznikl po #213 na `9ecf1163d0dbc0d5f6a405b8db74c080409e23be`.
Samotné `--process` vracelo `PROCESS_VIEW_REQUIRED` i pro přesné
aktuálně vypsané ID. [Zadání T034](../tasks/T-034_add-process-cli.md).

## T034-S03, AC01 a AC05 — aktuální proces podle přesného ID

`src/kgmaker/process_cli.py` zpracuje revizi 1 z deterministického
`process:<64 lowercase hex>` odpovídajícího aktuálnímu spouštěči.
V explicitním workspace využije stávající T024 výběr a stejný T025
builder jako `--entry`. Chybějící shoda nebo cizí scope vrátí exit 2
a prázdný stdout. Striktní režim zachovává shodný JSON a používá
exit 4 pro `PARTIAL`. Výběr připnutých kontextů, kontrola otisku a
kanonický formát využívají stávající cesty.

```bash
kgmaker process list --workspace workspace.json --scope production \
  --context-selection contexts.json
kgmaker process render --workspace workspace.json --scope production \
  --context-selection contexts.json --process "$PROCESS_ID"
```

`PROCESS_ID` je přesné pole `process_id` z výpisu. `--process-view`
umožňuje ověřit dodaný pohled s vlastním ID a přesnou revizí. Změna
nevytváří trvalé úložiště a nevyžaduje migraci. Samostatné vyhledání
uložené nebo historické revize zůstává otevřené. T034-AC01 zůstává
`PARTIAL`. [Návod pro čtecí příkaz](../process-paths.md#read-only-process-render-t034).

## T034-S04, AC01/AC03/AC04/AC05 — zdrojový doklad

Cloud Environment, CPython 3.13.18, připnutý Javac 21.0.6 a existující
JVM worker. `pytest -q -p no:cacheprovider --tb=short` s novým
`--basetemp` a JUnit dokladem. Rozšíření jsou součástí
`tests/test_t034_add_process_cli.py`.

- Trvalá regrese `-k 'workspace_entry_and_stored_process or bare_id_requires'`
  před změnou měla 3 FAIL, 3 PASS a raw exit 1. Přesná aktuální volba
  nevydala očekávaný výstup a obě typované záporné kontroly skončily
  před výběrem inventáře.
- Stejný výběr po změně měl 6 PASS, 0 SKIP a raw exit 0. Jeden nativní
  případ doložil shodný JSON a otisk po skutečném `list` v připnutém
  Javac workspace se dvěma službami. Prošly také cizí scope, chybný pin,
  neznámé ID, neplatný otisk, chybějící index, vzájemně výlučné
  selektory a legacy flow. Explicitní výběr udržel vlastní ID i revizi 3.
  Soubory a indexy zachovaly obsah a mtime. Pět offline případů
  dokládá syntaktické odmítnutí, nepřítomnou shodu a odmítnutí
  vstupního inventáře s duplicitním ID.
- Celý offline výběr T033 a T034 měl 93 PASS, 0 SKIP a raw exit 0.
  Nativní Javac případ byl v tomto samostatném běhu výslovně vynechán.
- `git diff --cached --check` a zkouška dokumentačního patche nad
  přesným indexem prošly. Dvě nezávislá posouzení T052 schválila
  zdrojový výřez ve stromu `f2fc8356d936dc28a91f3c33e298ece469c1e243`.
  Úplná sada, širší nativní přejímka, produktový graf a ověření
  integrační revize mají v tomto dokladu stav `NOT_RUN`.

## T034-S05 a AC06 — dokumentace a zbývající rozsah

Popis aktuálního výběru a jeho ověření mají přímé odkazy z těchto ploch.

- [README a příkazy](../../README.md)
- [Příručka procesních cest](../process-paths.md#read-only-process-render-t034)
- [Příklad veřejného příkazu T004](../tasks/4_addHighLevelProjectViews.md)
- [Zadání T034 a původní rozsah](../tasks/T-034_add-process-cli.md)
- [Stav dodání](../production-analysis-progress.md)
- [Akceptační doklady](../acceptance-inventory.md)

Registr zadání dál eviduje stejné T034, revizi zadání a závislosti.
Příručka T032 popisuje zápis návrhů a rozhodnutí. T035 a T036 popisují
samostatná API rendererů. Instalované instrukce a jejich šablony
patří k T040. Tyto plochy jsou bez dopadu tohoto čtecího výřezu.
Vyhledání uložených a historických revizí má samostatný rozsah.
Celé T034 zůstává `PARTIAL` a úplné T040 `NOT_RUN`.
