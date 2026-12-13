# Oprava cílových instrukcí a obnovy lokální práce

2026-12-13 · [PR #243](https://github.com/p-rum/kgmaker/pull/243).
Výchozí head `604039c79f4d1801ae0bc43de7034e96f817501b`, původní base
`47781efd92a3e817f1f58608c3aaa9a912f4b9df`. První integrace po #153 má base
`7d0beefc40315b9042c47e5b8ed418428907994c`; aktuální base po #242 je
`81e097ead957a381686f065625b9eb1c3c0f6bd9`. Číslo 258 následuje po change256
v #241 a change257 v #242. Původní číslo kolidovalo s #241.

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
`delivery_instructions.py`, `skills.py`, [příručka](../agent-skills.md)
a [postup upgradu](../project-installation.md).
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

- **PASS** Lokální průchod nad cílovým projektem bez Git repozitáře s Kotlinem
  2.1.10 a Temurin JDK 21.0.6. `kgmaker scan --no-docs` a
  `kgmaker query formatTrade --scope all` našly upravovaný symbol.
  `kotlinc Main.kt -Werror -include-runtime -d fixture.jar` prošel před i po
  úpravě, `java -jar fixture.jar` nejprve potvrdil reprodukci chyby oddělovače,
  po opravě prošel pro běžný i prázdný symbol. Profilovaná úloha přešla přes
  skutečnou kontrolu a lokální review do `done`.
- **PASS** `kgmaker init` z původní distribuce `47781efd` a `kgmaker upgrade`
  z kandidáta v externím projektu aktualizovaly spravované instrukce. Nad druhým
  projektem s vlastní úpravou `init` zachoval stav a `upgrade` vrátil kód 2
  s cestou upraveného souboru a bez zápisu.
- **326 PASS / 1 SKIP** na base `7d0beefc`, návrat 0. JUnit SHA-256
  `be947aab3ed62c2fac5758bdd6c3eebe664599cfa4b2f9bcea84261dd8a18514`.
  Zopakování nad base `81e097ea` a headem `9fbbfe1410a76e6de914f6d9fb5224806f955a7a`
  má **326 PASS / 1 SKIP**, návrat 0 a JUnit SHA-256
  `2b442f2db8b8ff1cd3f2301ffac8c9655f63c6639a559b02adf569c7a0ecd10c`.
  Přeskočená volitelná kontrola `test_actual_maven_surefire_pass_and_fail`
  neměla připravený exporter a offline Maven repozitář.

  ```bash
  PYTHONPATH="$PWD/src" KGMAKER_REQUIRE_MARKDOWN_PARSER=1 python -m pytest -q \
    tests/test_init.py tests/test_workflow_profiles.py tests/test_workflow.py \
    tests/test_context_roles.py tests/test_completion.py tests/test_completion_handoff.py \
    tests/test_workspace.py tests/test_installation.py tests/test_installation_distribution.py \
    tests/test_skills.py tests/test_delivery.py tests/test_provenance.py \
    tests/test_t040_add_agent_process_instructions.py tests/test_verification_records.py
  ```

- **PASS** `git diff --check 81e097ead957a381686f065625b9eb1c3c0f6bd9 HEAD`.

[Stavová matice](../production-analysis-progress.md) a
[acceptance inventář](../acceptance-inventory.md) vedou původní a aktuální doklady.
Živé chování agentů, technické vynucení Git oprávnění hostitelem, nový průchod
Windows a úplná sada mají stav NOT_RUN. Změny jednotlivých požadavků se
automaticky nerevidují. Handoff zachovává původní požadavek a předchozí doklady.
