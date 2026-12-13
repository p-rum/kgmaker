# Obnova implementačního předání po změně zdroje

[T052](../tasks/52_addCompletionOrchestrator.md), S02 a AC02. Skutečný integrační základ tvoří `main` po [#207](https://github.com/p-rum/kgmaker/pull/207) na commitu `56466c7f6f5c8e2bbe402e5463bd3a8d3494bb72` se stromem `33cf90ff82aaa63fcaa465b2c78010f18472e03f`.

## Krok 1 — reprodukce T052-S02 / AC02

Při přípravě dalšího předání po zveřejnění revize mohl `completion handoff` poslat starý dokončený implementační artefakt do testu. Následující review vyžaduje aktuální implementační artefakt a `task record` povoluje nový implementační výsledek ve fázi implementace. Přípravné Cloud testy 2. prosince 2026 na revizi `59a1f5bb7e380ef9bdf623330aa13d5bc639d93c` reprodukovaly původní přechod při změně HEAD se shodnými bajty, při změně zdroje se shodným HEAD a při změně těsně před zápisem. Zaznamenaly 3 FAIL, kód 1, JUnit SHA-256 `10f6a729833a1060826daf4adcbf52eb622469080ee228e75b7550330d078f71`.

## Krok 2 — aktuální implementační packet a kontrola zápisu T052-S02 / AC02

[`completion_handoff.py`](../../src/kgmaker/completion_handoff.py) porovnává vazbu dokončeného implementačního artefaktu s aktuálním HEAD a otiskem zdroje. Při nesouladu vrátí roli `implementation` ve stejné fázi a iteraci. Náhled zachová soubory. `--apply` připraví packet pro aktuální záznam implementace. Přechod do testu používá stávající kontrolu očekávané vazby při uzamčeném zápisu. Dřívější artefakty se zachovají. Podmínky ručního `task advance`, formát úlohy i čas připsání aktéra zůstávají stejné.

Po změně HEAD nebo zdrojů použij existující ID úlohy a zapiš implementační doklad svázaný s nově vráceným packetem.

```bash
kgmaker completion handoff "$task_id" --apply --root "$worktree"
kgmaker task record "$task_id" --role implementation --artifact "$current_artifact" --root "$worktree"
kgmaker completion attribute "$task_id" "$artifact_id" --actor "$host_agent_id" --root "$worktree"
kgmaker completion handoff "$task_id" --apply --root "$worktree"
```

## Krok 3 — přípravné ověření T052-AC02 a AC04

V Cloud Environment 2. prosince 2026 prošlo na opraveném přípravném zdroji 87 cílených testů bez přeskočení s CPythonem 3.13, kód 0. JUnit SHA-256 `bd8483eb64cc093af0ff344a60d4f147e7c6b91c1961d78f5c490bc5c880cf8c`. Testy ověřily nulový zápis při náhledu, obnovu skutečného uloženého packetu, zachování původního artefaktu i funkční přechod s novým artefaktem. Kontrola `git diff --check` prošla. Úplná sada, graf a formální nezávislé review měly v této přípravné fázi stav `NOT_RUN`. Případy používají místní Git a stávající Python workflow.

```bash
python3 -B -m pytest -q -p no:cacheprovider tests/test_completion_handoff.py \
  tests/test_completion.py tests/test_workflow_profiles.py tests/test_workflow.py
```

## Krok 4 — přenos na skutečný integrační základ T052-AC01 a AC04

Dne 3. prosince 2026 se oba zmrazené soubory a čtyři dokumentační změny přenesly na `main` po #207. `kgmaker completion plan --jobs 32` skončil kódem 0. Všech 135 položek i pořadí 32 akcí se shodují s přímým ověřením #207. W03 nadále vyžaduje `VERIFIED_IN_SCOPE` u W02 a blokery T044 zůstávají stejné. Ověření přesné publikované revize a posudky sleduje příslušný pull request.

[Návod](../completion-orchestrator.md) · [README](../../README.md#repository-completion-workflow) · [Akceptace](../acceptance-inventory.md) · [Stavová matice](../production-analysis-progress.md).
