# Obnova implementace po změně revize během testu

[T052](../tasks/52_addCompletionOrchestrator.md), S02 a AC02. Výchozí
`main` je `cd27d81e096feef3325ce0ac5a6b61cfc5685ae7`, strom
`e524ac3bf97eff01d883cfc58a7795ba2285e5be`.

## Reprodukce

Při zpracování [#223](https://github.com/p-rum/kgmaker/pull/223) se HEAD
a otisk zdrojů změnily po přechodu do testu. Handoff vydal testovací packet
pro novou revizi. Úspěšný test umožnil přechod do review, ale původní
implementační artefakt patřil ke staré revizi. Ověření platnosti posudků
hlásila chybějící přiřazení implementátora i v tomto případě. Úloha už
vyčerpala iterace a pokračovala přes návaznou úlohu.

## Změna předání T052-S02 / AC02

[`completion handoff`](../../src/kgmaker/completion_handoff.py) v testu
a v review s aktuálním testem ověřuje poslední dokončenou implementaci
ze stejné iterace. Chybějící nebo zastaralý doklad vrátí další legální
`implement` s diagnostikou. Při vyčerpaném limitu vrátí `hold` bez packetu
a bez zápisu. Diagnostika rozlišuje chybějící implementaci, její starou
vazbu a následný požadavek přiřadit aktéra k aktuální implementaci.
Historické artefakty, jejich vazby a přiřazení aktérů zůstávají dohledatelné.

Sdílená [brána workflow](../../src/kgmaker/workflow_profiles.py) kontroluje
aktuální implementaci přímo při přechodu do testu, review a `done`.
Při zápisu se porovnává očekávaná živá vazba HEAD a inventáře zdrojů
s aktuální vazbou. [Příprava packetu](../../src/kgmaker/context.py) používá
stejnou ochranu pro test a review. Změna zdrojů po výběru role odmítne
přípravu packetu. Pokud změna nastala až po platném zápisu fáze, další
handoff vyhodnotí už uloženou fázi proti nové revizi.

Při akci `retry` lze použít existující ID úlohy a zapsat výsledky
implementace proti vrácenému packetu. Potom lze připravit aktuální test.

```bash
kgmaker completion handoff "$task_id" --root "$worktree"
kgmaker completion handoff "$task_id" --apply --root "$worktree"
kgmaker task record "$task_id" --role implementation --artifact "$current_artifact" --root "$worktree"
kgmaker completion attribute "$task_id" "$artifact_id" --actor "$host_agent_id" --root "$worktree"
kgmaker completion handoff "$task_id" --apply --root "$worktree"
```

Kompatibilita zahrnuje dosavadní formát profilů, artefaktů a packetů a
stávající příkazy. Přísnější podmínku přímo pocítí profilovaná úloha, která
má v nové revizi aktuální test s původní implementací. Pouhé přiřazení
aktéra k aktuální implementaci zůstává součástí review. Stav `MERGED`
následuje až po samostatném posouzení T045. Oprava zachovává stávající
otisk celého zdrojového inventáře, tedy i zdrojovou identitu po změně běžné
dokumentace. [Zadání](../tasks/52_addCompletionOrchestrator.md) a jeho
registr používají stejnou revizi, ID a závislosti.

## Lokální ověření připravené změny 5. prosince 2026

- CPython 3.13.18 a pytest 8.3.4 na výchozím zdroji s novými regresními testy
  zachytily 10 FAIL a jeden PASS kontrolního případu, návratový kód 1.
  JUnit SHA-256 `eda09c5c63de4cfa25eb0687da14adf8b8fd0e72da84fa577ece60ef85d4dc2d`.
- Čtyři uvedené moduly na připravené opravě mají 95 PASS, 0 SKIP, 3,30 s
  a návratový kód 0. JUnit SHA-256
  `8e17dba07ddde3ea8b5b6dd438cc3f5af5fb074094d5cc0e07f1ec04f3e25854`.
  Případy zahrnují úspěšný test po změně zdroje, souběžnou změnu při zápisu
  přechodu i při přípravě packetu, vyčerpaný limit, starší uložené review
  a průchod nápravou ke dvěma nezávislým schválením.
- `kgmaker completion plan --jobs 32` v čistém a přípravném inventáři
  vrátil totožných 135 položek a pořadí 32 akcí. Hash inventáře se změnil
  po aktualizaci stavového dokumentu.
- `git apply --check --whitespace=error` prošel nad bajty výchozího commitu.
  Hash každého dotčeného souboru po lokální aplikaci se shoduje s připraveným
  zdrojem.

```bash
python3 -B -m pytest -q -p no:cacheprovider tests/test_completion_handoff.py \
  tests/test_workflow_profiles.py tests/test_completion.py tests/test_workflow.py
```

## Přenos zdrojové vrstvy 5. prosince 2026

Skutečný základ přenosu byl `dbc522dad289d9b4fe3241d6b901b2abcd9702ce`, strom
`75d02078e0e57c32b16b9d2208bbbdcc1f202820`. Původní bajty všech pěti
měněných zdrojových a testovacích souborů odpovídaly původní reprodukci.
Kontrola aplikovatelnosti, vratnosti patchu a mezery v připraveném diffu prošly.
Stejné čtyři moduly v Cloud Environment nad připravenou zdrojovou vrstvou
vykázaly 95 PASS, 0 SKIP, 3,42 s a návratový kód 0. JUnit SHA-256
`146d1ff3880f33d35a6e19f73788cf6a59b757a3b3136bfe6cb5126d9f4d2134`. Lokální task, packet a evidence zůstaly bajtově shodné.

Při přenosu samotné zdrojové vrstvy byly úplná sada, obnova grafu, GH CI,
nezávislé review a skutečné ověření publikované revize ve stavu `NOT_RUN`.
Výsledky uvedené výše patří ke zdrojové vrstvě připravené vůči uvedenému základu.

## Oprava po nezávislém review 5. prosince 2026

První posudky correctness a steelman vrátily `REQUEST_CHANGES`. Potvrdily,
že zdroj se může změnit po sestavení nebo během čtení packetu, že výpočet
inventáře může zakrýt dříve zaznamenaný blocker a že obnovení práce může
vynechat důvod nové implementační iterace.

Handoff ověřuje zdrojovou vazbu po sestavení testovacího nebo review
packetu a po načtení znovu použitého společného review packetu. Pokud
mezitím zjistí změnu zdroje, pracovní packet nevydá. Dříve zaznamenaný
blocker implementační nebo testovací role vrátí i při nedostupném
inventáři. Při obnově porovná implementaci předchozí iterace s aktuální
vazbou, aby mohl ohlásit chybějící či zastaralý implementační doklad i bez
testu nebo při aktuálním úspěšném testu. Zachová související připsané
review nálezy a existující feedback platného neúspěšného testu.

Na zdrojové vrstvě prvního review byly nové cílené případy RED s 9 FAIL,
3 PASS kontrolních případů a kódem 1. JUnit SHA-256
`6054ab7210cf8904abb6f8a2b7611ade067f627a327f1a9ea72ca00c7aa7688c`.
Ve čtyřech stejných modulech na opravené zdrojové vrstvě téhož základu
prošlo 101 testů bez přeskočení v čase 3,42 s, kód 0. JUnit SHA-256
`a57f3d465e9ebf24e46cf10bda77894d54e7baeff466b3485b527b511239038b`.
Při přípravě opravené zdrojové vrstvy měla úplná sada, obnova grafu,
ověření publikované revize a nezávislé opakované posudky stav `NOT_RUN`.

## Zachování původního selhání po další úpravě

Oba předběžné posudky zdrojové vrstvy nalezly zbývající případ. Po
oprávněném retry mohl upravený zdroj vést ke ztrátě původní neúspěšné
validace a přesného příkazu. Obnovení vrací tento výsledek jako historickou
zpětnou vazbu, pokud byl uložen se stejnou vazbou HEAD a inventáře zdrojů
jako dokončená implementace předchozí iterace. Nelze použít neúspěšný test
z jiné revize. Případná diagnostika zastaralé implementace popisuje
aktuální stav zdrojů samostatně.

Na předchozí zdrojové vrstvě měl cílený RED dva FAIL a dva PASS
kontrolních případů, kód 1. JUnit SHA-256
`a30bd25408eaab044c2181651a33a013aeb3fbaecdfbfc57b08133f78f064691`.
Ve čtyřech stejných modulech po poslední opravě prošlo 103 testů bez
přeskočení v čase 3,50 s, kód 0. JUnit SHA-256
`ca98c5abec46cdd963087595327a2e7fb7fe913399f382131fe129de2d82a643`.
Při přípravě této zdrojové vrstvy měla úplná sada, obnova grafu,
ověření publikované revize a nezávislé opakované posudky stav `NOT_RUN`.

[README](../../README.md#repository-completion-workflow) ·
[Completion Orchestrator](../completion-orchestrator.md) ·
[Předání mezi rolemi](../project-workflows.md#předání-mezi-rolemi) ·
[Stav](../production-analysis-progress.md) ·
[Akceptace](../acceptance-inventory.md).
