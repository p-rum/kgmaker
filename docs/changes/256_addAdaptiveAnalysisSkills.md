# Přidání adaptivních analytických skillů a Rovo handoff

Původní základna `67540f7a4f2e8ec7e1bd214b514db4cea59442ee`. Revize 2 navazuje
na [#241](https://github.com/p-rum/kgmaker/pull/241) s předchozím HEAD
`5b0434a859add7f7a19c715e710d21420f3d0973`. Po [#153](https://github.com/p-rum/kgmaker/pull/153)
proběhlo ověření proti `7d0beefc40315b9042c47e5b8ed418428907994c`. Poslední
integrační základna je `fa6679ead13d16f0ac26219717372b2468c210bc` po
[#242](https://github.com/p-rum/kgmaker/pull/242) a [#243](https://github.com/p-rum/kgmaker/pull/243).

## T060-S01 / AC01

Deset analytických skillů rozšiřuje kontroly požadavků, evidence, licencí,
rozhodnutí, připravenosti a review. Jejich samostatné příklady jsou v
[`examples/rovo/skills`](../../examples/rovo/skills/), kde je lze vybrat pro
Rovo bez automatické aktivace ve vývojovém repozitáři. Šablony v
[`src/kgmaker/skills.py`](../../src/kgmaker/skills.py) zachovávají cestu
`.agents/skills` v cílovém projektu i stávající ochranu uživatelských úprav.
`tests/test_skills.py` ověřuje paritu, upgrade z vydání bez těchto skillů a
neměnnost instalace s lokální úpravou každého z nich. Instalace i upgrade se
ověřují také v `tests/test_installation_distribution.py` nad izolovaným wheelem.

## T060-S02 / AC02

[`src/kgmaker/rovo_handoff.py`](../../src/kgmaker/rovo_handoff.py) čte externí
snapshot přes sdílené `read_regular_bytes` a `decode_json` se striktním UTF-8.
Validuje celé schéma v1 včetně identity, typů, referencí, cyklů a provenance
deklarovaného schválení. Odděluje strukturální validaci od omezené expanze
blokérů skrze závislosti a evidenci vybraného výřezu. Rozpočet účtuje i opakované
přenosy blokérů, takže překryv závislostí nemůže vytvářet nadměrnou práci mezi
malým vstupem a velkým výstupem. Plný nebo cílený výstup má kód 2 bez částečného
JSON při překročení limitu. Tvar snapshotu a výstupu v1 zůstává stejný. CLI
přijímá jen běžný soubor do 8 MiB a 50 000 explicitních referencí, projekce
zpracuje nejvýše 100 000 přenosů ID blokérů a vydá nejvýše 16 MiB UTF-8.
Výsledek nese `external_evidence_verified: false` a `implementation_authorized:
false`. Příklad `python -m kgmaker.rovo_handoff analysis.json --item P1`
používá ID balíčku v dodaném snapshotu. Snapshot, graf a task store zůstávají
beze změny. `tests/test_rovo_handoff.py` ověřuje neplatný vstup, limity, vazby,
lidské schválení bez provenance, nezávislý výřez a skutečný CLI příkaz.

## T060-S03 / AC03

Aktualizováno [README](../../README.md), [návod a příklad CLI](../agent-skills.md#adaptivní-analýza-a-rovo-t060),
[projektové workflow](../project-workflows.md#t060--adaptivní-preimplementační-analýza),
[zadání a závislosti](../tasks/60_addAdaptiveAnalysisSkills.md),
[registr](../tasks/README.md), [stav](../production-analysis-progress.md#t060--adaptive-analysis-skills)
a [acceptance](../acceptance-inventory.md#t060--adaptive-analysis-skills).
Modul má vlastní `--help`. Příkaz není součástí hlavního `kgmaker` parseru
a verze výměny nemění veřejný graph/store kontrakt, migraci ani práci s DB.
Příklady používají syntetická data. Živý pilot Atlassian Rovo je `NOT_RUN`,
protože v ověřovacím prostředí není dostupný Rovo host. Případné automatické
napojení na feature/trace zůstává samostatné zadání.

### Ověření revize 2

- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" python -m pytest -p no:cacheprovider -q tests/test_skills.py tests/test_rovo_handoff.py tests/test_installation.py tests/test_installation_distribution.py tests/test_workflow_profiles.py tests/test_workflow.py tests/test_t040_add_agent_process_instructions.py` proti základně `7d0beefc` na zdrojovém headu `7e9eb83d`. **183 PASS, 0 SKIP** na Pythonu 3.12.14. Zahrnuje stávající role/handoff, sestavení offline wheelu a běh `python -I -m kgmaker.rovo_handoff` mimo checkout. Před #153 prošla užší sada se čtyřmi prvními soubory na základně `47781efd`, **136 PASS, 0 SKIP**.
- Místní pilot v Codexu ručním načtením tří přenosných skillů na `7e9eb83d`. Syntetické FX zadání oddělilo podmíněnou integraci od nezávislého zobrazení, jednoduchý popisek potřeboval jediný balíček a revize rozsahu zachovala původní ID a přidala otázku k historii. Pět čistých příkazů `python -m kgmaker.rovo_handoff SNAPSHOT [--item ID]` ověřilo výřezy, přenos blokérů, digesty obou revizí, nezměněné vstupy a žádné schválení. Automatické objevení skillů a běh v připojené Atlassian organizaci `NOT_RUN`.
- `git diff --check origin/main...HEAD` a kontrola aktivních `.agents`, `.github/hooks`, `.junie` a `.kgmaker` cest prošly na integrovaném kandidátovi. Celá pytest sada a Actions nového headu `NOT_RUN` v tomto ověření.
- Nezávislé review aktuální dvojice base/head navazuje na dokončené kontroly kandidáta.

### Ověření po sloučení #242 a #243

Do publikovaného `678dcf94c42258b66ffecde9c2aeda12cb489e91` byla začleněna
skutečná základna `fa6679ead13d16f0ac26219717372b2468c210bc` jako
`8849ff93fee85d2c0818774bfe8fa30c1776c81b`. T060-S01 až S03 zachovávají místní
instalaci i v1 formát na základně po cílených změnách pravidel cíle a obnovy
workflow. T060-S02 / AC02 nyní ve standalone i instalovaném skillu vyjadřuje
stejná pravidla jako validátor pro neprázdnost textu, jedinečnost odkazů, uzavření
odkazů v jediném snapshotu a nepřítomnost cyklů. T060-S03 / AC03 sjednocuje zápis
dodání #243 ve stavové matici a acceptance se skutečným merge, bez změny rozsahu
již ověřených scénářů.

- **PASS:** 276 testů, bez SKIP a FAIL, exit 0, CPython 3.12.14 a pytest 8.3.4.
  Běh zahrnuje oba opisy skillu, předávku přes CLI, offline wheel, instalační
  ochrany, pracovní postup bez publikace, obnovu review a diagnostiku workspace.
  JUnit SHA-256 `6e002bae41b185ac74445fb739381845ef8f08be0ea1e3e2a7531dde8e9d6545`.

  ```sh
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" python -m pytest -p no:cacheprovider -q \
    --junitxml /tmp/kgmaker241-fa6679ea-contract.xml \
    tests/test_skills.py tests/test_rovo_handoff.py tests/test_installation.py \
    tests/test_installation_distribution.py tests/test_workflow_profiles.py tests/test_workflow.py \
    tests/test_t040_add_agent_process_instructions.py tests/test_init.py tests/test_completion.py \
    tests/test_completion_handoff.py tests/test_workspace.py
  ```

- **PASS:** `git diff --check` proti `fa6679ea` a kontrola, že se nevrátila
  žádná ze spravovaných instalačních cest do kořene vývojového repozitáře.
- **NOT_RUN:** automatické objevení skillů, živý Atlassian Rovo, úplná pytest
  sada a Actions nového headu v tomto checkpointu.
