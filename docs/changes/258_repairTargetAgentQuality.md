# Oprava cílových instrukcí a obnovy lokální práce

2026-12-13 · [PR #243](https://github.com/p-rum/kgmaker/pull/243).
Výchozí head `604039c79f4d1801ae0bc43de7034e96f817501b`, původní base
`47781efd92a3e817f1f58608c3aaa9a912f4b9df`. Číslo 258 následuje po
change256 v #241 a change257 v #242.

## T049-S02/S04, T050-S01/S02, T051-S03

T049-AC01/02/12, T050-AC01/02/04/05, T051-AC04/05. Cílové instrukce
přebíraly interní registry a konvence KGMAKERu. Obecné vstupy navíc
vyžadovaly architekta a historické operace i při drobné lokální změně.
Instalované Copilot a Junie šablony používají pravidla cílového projektu.
Před úpravou kontrolují graf, pokud je pro zadání relevantní, a skutečné zdroje.
Obvyklé změny používají cílené ověření, explicitní durable workflow zachovává
své brány. Následné připomínky pokračují v existujícím kontextu.
Implementace a review ověřují využití stávajících mechanismů, úplnost,
zdůvodnění kompatibility, absenci nové deprecation v aplikaci a potřebnost
mezistavů migrací. Výjimka z deprecation se vztahuje na doložený veřejný
kontrakt vyvíjené knihovny nebo frameworku s nutným přechodným obdobím.
Pokyny k migracím zachovávají bezpečnost již aplikovaných skriptů.

Soubory `agent_rules.py`, `agents.py`, `analysis_agent.py`, `cli.py`,
`delivery_instructions.py`, `skills.py` a [příručka](../agent-skills.md).
Aktualizace spravovaných instrukcí používá existující `kgmaker upgrade`.
Běžný `init` zachovává vlastní obsah. Doklad parity porovnává vygenerované
instrukce s jejich šablonami v externím projektu a respektuje oddělení T049-S08.
Na výchozím headu selhala lokálně původní kontrola parity, 195 dalších testů
prošlo. Stejnou chybu vykázal [hostovaný job Pythonu 3.13](https://github.com/p-rum/kgmaker/actions/runs/49150457473/job/151195916154).

## T051-S02, T052-S02

T051-AC02/03, T052-AC02. Chybějící spustitelný Git dříve ukončil `task add`
chybou. Sonda nyní vrací prázdnou Git vazbu; otisk zdrojů, evidenci testu a
review a výslovná schválení nástroj dál kontroluje. Změna zdrojů po vstupu
do review dříve držela `completion handoff` ve fázi bez postupu.
Existující omezený retry nyní obnoví implementaci a test. Zachová nálezy
předchozí iterace, současné schválení vyžaduje doklady aktuální verze.
Při vyčerpání retry vrací `hold` s důvodem. Profilované packety uchovávají
přesný původní požadavek a referenci plánu, pokud se vejdou do rozpočtu.
V kompaktním packetu zůstává stejné ID pro obnovení kompletního kontextu.

Soubory `workflow.py`, `context.py`, `completion_handoff.py` a
[příručka T051](../project-workflows.md), [příručka T052](../completion-orchestrator.md)
a [README](../../README.md#implementation-memory-and-workflow).
Například `kgmaker task advance <task-id> done` po příslušných lokálních
kontrolách, případně `kgmaker task show <task-id>` pro načtení plánu a dokladů.
Formát uložených úloh, role, názvy profilů a identita tasku zůstávají.
Platí stávající validační, schvalovací a verifikační brány. Rozsah T052
zachovává požadavek samostatného T045 po dvojím místním review.
Před opravou cílené reprodukce selhaly při chybějícím Gitu a zastaralém testu
ve fázi review.

## Diagnostika manifestu

T049-AC02 a T050-AC04. `load_workspace` načte skutečný běžný soubor pomocí
existujícího čtecího kontraktu. Chybný adresář na místě manifestu vrátí
diagnostiku s `--root`; nečitelný či chybějící soubor uvede cestu a důvod.
Příkaz `kgmaker project inspect --workspace . --format json` vrátí kód 2
a `INVALID_INPUT` bez zápisu. Volba `--workspace` stále přijímá cestu k
manifestu a zachovává dosavadní interpretaci JSON a konců řádků.
Soubory `workspace.py`, `tests/test_workspace.py` a
[návod pro workspace](../flyway-workspace-proofs.md).

## Stav ověření

Cílené ověření přesného integrovaného stromu proběhne před předáním.
[Stavová matice](../production-analysis-progress.md) a
[acceptance inventář](../acceptance-inventory.md) vedou původní a aktuální doklady.
Živé chování agentů, technické vynucení Git oprávnění hostitelem a
automatická revize jednotlivých požadavků zůstávají mimo doložený rozsah.
