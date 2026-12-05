# Hostitelský postup pro návrhy popisků z dodaného pohledu procesu

[T040, revize 1](../tasks/T-040_add-agent-process-instructions.md) ·
[Instalované skilly](../agent-skills.md) · [Příklady CLI](../process-paths.md#prepare-and-validate-supplied-process-files-t034)

Integrační základ `main` je `cd27d81e096feef3325ce0ac5a6b61cfc5685ae7`, strom `e524ac3bf97eff01d883cfc58a7795ba2285e5be`.
Zdrojová příprava vyšla z `c9692ed817202028e7ccd28ff4a26d2e12be8712`,
strom `a5a351bc443e003bbb38871695bacdeed9d8f57a`. Souborové příkazy T034 jsou v
main z [#213](https://github.com/p-rum/kgmaker/pull/213) na
`9ecf1163d0dbc0d5f6a405b8db74c080409e23be`. [#221](https://github.com/p-rum/kgmaker/pull/221)
na `d5a720b4674477d7079aa082506f9adf37a68fa9` přidal čtecí výběr současného ID.
Souborový postup T040 vychází z výslovně dodaného pohledu. Technický Markdown T036 je
v main z [#190](https://github.com/p-rum/kgmaker/pull/190) na
`71ace79093f853c385566dd90c25e0178cec8fca`. Původní přípravný zdroj
`44557081de5fc1e5aaea3d35ea36e6ddd7a1e0bf` a opravený zdroj
`33373cbe365d852918d29aa79a063233c0ead87a` jsou v kontrolách rozlišené.
Oba předcházejí připojení release dokumentace.

## T040-S01 / AC01 — souborový postup v kgmaker-context

Instalovaná rekognoskace dosud neměla vlastní postup od doloženého pohledu k
návrhu a skutečnému rozhodnutí. [Šablona](../../src/kgmaker/skills.py) a její
[spravovaná kopie](../../.agents/skills/kgmaker-context/SKILL.md) vedou od
explicitního `ProcessView` přes `prepare` a `validate` k odděleným `apply` a
`review`. Čerstvost lze ověřit čtecím `process render` nad přesným `--entry`
nebo dodaným `--process-view` ve zvoleném workspace. Čtyři souborové příkazy
pracují se stejnou zachycenou evidencí. Pro všechny čtyři je potřeba POSIX
s deskriptorovými operacemi `O_NOFOLLOW` a `O_DIRECTORY`. Příkazy `apply`
a `review` vyžadují také POSIX zámky. Obsahové tokeny se odvodí stávajícím
`prepare_process_review`. Technický výkaz T036 lze vytvořit čistým Python API
ze stejného pohledu a výsledek zapsat na výslovný požadavek.

## T040-S02 / AC03, AC05 — doklady a skutečné rozhodnutí

Postup zachovává přesné ID procesu a revize, scope, kontext, zdrojové odkazy
a nevyřešené nebo zkrácené hranice. Povolené cíle a citace určuje paket.
Popisek s nejasným významem vyžaduje rozhodnutí odpovědné osoby. Návrh má
stav `PROPOSED` a `apply` ukládá revizi návrhu bez účinného schválení.
Při `review` hostitel předá výslovné rozhodnutí člověka, lokálně deklarovanou
identitu, přesné tokeny a podmínku pro příslušný head. Test používá explicitní
rozhodnutí, které zadává fixture. Ověření identity schvalovatele je mimo
kontrakt CLI. Technické hrany a míra evidence vycházejí z dodaného pohledu.

## T040-S03 / AC02 — spravovaná instalace

Rozšíření patří do stávajícího skillu `kgmaker-context`, který už pokrývá
zdrojovou rekognoskaci. Starší projekt po aktualizaci balíčku použije
`kgmaker upgrade` pro nezměněné spravované soubory, čistý projekt `kgmaker init`. `init` zachovává lokální
uživatelské úpravy. Výslovný `--force` může obnovit spravovanou šablonu.
Instalovaný text nepotřebuje vývojovou složku `docs/`. Formáty, store a
stávající instalační vlastnictví umožňují nasadit text bez datové migrace.
[Návod instalace](../project-installation.md) se měnit nemusí: pravidla init,
upgrade, vlastnictví a obnovy zůstávají stejná. Dodávaný skill má samostatný
text pro cílový projekt bez vývojových dokumentů KGMakeru.

## T040-S04 / AC01–05 — kontroly veřejné cesty

| Kritérium | Provedená kontrola |
|---|---|
| T040-AC01 | `test_t040_init_preserves_local_context_and_restores_managed_copy` ověří čistý a opakovaný `init`. `test_t040_installed_examples_preserve_evidence_and_require_explicit_review` spouští čtyři příkazy z instalovaného souboru nad reprodukčním `fixtures/process-model/checkout.json` s pokrytím `PARTIAL`. |
| T040-AC02 | `test_t040_init_preserves_local_context_and_restores_managed_copy` ověří shodu bajtů šablony s instalací, zachování lokálních bajtů a mtime a obnovu spravované kopie přes `--force` se zachováním cizího souboru. |
| T040-AC03 | `test_t040_installed_examples_preserve_evidence_and_require_explicit_review` odmítne nepovolený cíl, citaci, klientské `APPROVED` a pokus přidat technickou hranu. Potvrdí neaktivní `PENDING` po `apply`, účinné odmítnutí po `review`, a schválení až po výslovném `approve`. |
| T040-AC04 | Týž test u chybných podkladů, cizí technické revize a CAS konfliktu porovná bajty a mtime vstupů, grafu a posledního artefaktu. V zápisové cestě navíc kontroluje předchozí store a po konfliktu jeho neměnnost. Stávající `test_explicit_process_apply_failures_leave_no_store` kontroluje nulový vznik store při chybném vstupu. |
| T040-AC05 | Týž test ověří `process:checkout` revize 3, produkční scope, kontext `ctx-prod`, stav `PARTIAL`, příznak zkrácení a identifikátor nevyřešené hranice `send`. `test_explicit_validate_failure_preserves_files[cross-context-PACKET_REDERIVATION_MISMATCH]` ověří odmítnutí jiného kontextu. Čistý technický Markdown uchová pokrytí a Mermaid ze stejného pohledu. |

Přímý [test T040](../../tests/test_t040_add_agent_process_instructions.py)
používá veřejný CLI vstup a v souborové cestě zakazuje implicitní pořízení
snapshotu, `subprocess.Popen` a socket. Existující
[regrese T034](../../tests/test_t034_add_process_cli.py) ověřují i neplatnou
revizi, záměnu kontextu, původní artefakty a přesně přiznané výsledky zápisu.

| Běh | Výsledek | SHA-256 JUnit |
|---|---|---|
| RED na výchozím `c9692ed8` se stejným testem | 1 FAIL / 1 PASS / 0 SKIP, raw exit 1. Instalace je funkční, chybí právě čtyři příklady. | `aeb70677dfa335fe0b606708386255cdb2e5f742a7d88bb1d944c7f3e4500955` |
| GREEN T040 na původním `44557081` | 2 PASS / 0 SKIP, raw exit 0. | `41c430b3c307ebaf18d63ce937fffdc6b15d1c62b84303b054a4d748518d4469` |
| Regrese instalace a souborových příkazů na `44557081` | 110 PASS / 0 SKIP, raw exit 0. | `849ea9e2f1b0926c33fb8108addbcf0863fe65d01932cde8323267f6c3741dd7` |

### T040-S01 / AC01 a T040-S04 / AC01 — oprava platformního omezení

Nezávislá revize přípravného zdroje zjistila, že instalovaný návod
neuvádí skutečný požadavek POSIX. Čtení vstupů vyžaduje deskriptorové
operace a zápisové příkazy používají POSIX zámky. V obou spravovaných
kopiích přibyl shodný odstavec. `test_t040_init_preserves_local_context_and_restores_managed_copy`
ověřuje omezení přímo v čistě instalovaném textu. Příklady příkazů,
pravidla rozhodnutí i podporované platformy zůstávají stejné.

| Běh opravy | Výsledek | SHA-256 JUnit |
|---|---|---|
| Opravený test nad původním `44557081` | 1 FAIL / 1 PASS / 0 SKIP, raw exit 1. Návod neuvádí POSIX. | `59f443ec6a5f1c76c2fe30971c558c729bbc0bd7b02874620a61afc92bae0b74` |
| T040 nad `33373cbe` | 2 PASS / 0 SKIP, raw exit 0. | `bdb348b7166dfc4893937bbca8acbaeede5ea42a90938cf871bd39c516d60f18` |
| Stejné regrese nad `33373cbe` | 110 PASS / 0 SKIP, raw exit 0. | `7fb79b7559a0b2867d43d047984504be3ccb5702d2de7d0cbde1c6ea02593707` |

Čtecí nezávislá kontrola opraveného zdroje ověřila skutečné balené bajty
a `prepare` na Linuxu s raw exit 0. Simulace nepodporované platformy
vrátila 2 (`EXPORT_PLATFORM_UNAVAILABLE`) s prázdným stdout a beze změny
vstupů. Simulace neověřuje nativní Windows. Obě nezávislé revize
`correctness` a `steelman` ve druhém kole schválily tento zdrojový strom.

### T040-S01 / AC01 a T040-S04 / AC01 — rozlišení voleb `process render`

Instalované instrukce rozlišují výběr přes `--entry` a výběr dodaného pohledu
přes `--process` s `--process-view`. Kontrola dodaného pohledu zachovává
nastavení `--workspace`, `--scope` a `--context-selection`. Nová kontrola
instalovaného textu měla nad původním zněním očekávaný výsledek 1 FAIL / 1 PASS,
raw exit 1. Na opraveném integračním stromu prošly 2 cílené testy. Externí
náhled se shodnými zdrojovými bajty měl 110 regresních PASS. Oba opravené
běhy měly raw exit 0 a 0 SKIP.

Reprodukce v Cloud Environment s CPythonem 3.13:

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_t040_add_agent_process_instructions.py
python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_skills.py tests/test_installation.py \
  tests/test_t034_add_process_cli.py::test_explicit_prepare_and_validate_keep_capture_evidence_and_require_review \
  tests/test_t034_add_process_cli.py::test_explicit_prepare_failure_preserves_files \
  tests/test_t034_add_process_cli.py::test_explicit_validate_failure_preserves_files \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_approves_once_from_supplied_files \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_rejects_conflict_without_activating_new_labels \
  tests/test_t034_add_process_cli.py::test_explicit_process_apply_records_pending_without_review_or_execution \
  tests/test_t034_add_process_cli.py::test_explicit_process_apply_failures_leave_no_store
git diff --cached --check
```

## T040-S05 / AC06 — dokumentace a přejímka

Aktualizované [README](../../README.md), [návod skillů](../agent-skills.md),
[návod k procesu](../process-paths.md), [stav](../production-analysis-progress.md)
a [akceptace](../acceptance-inventory.md) vymezují explicitní souborovou cestu
a odkazují na tuto změnu. Registr zadání si ponechává stávající identitu,
revizi i závislosti.
Úplná sada `python3 -m pytest -q`, nový běh skutečného nativního rendereru,
přesná release sada a formální review výsledného PR mají v tomto
zdrojovém dokladu stav `NOT_RUN`. Ověřená příprava opakovacího spouštěče
stanovila identity 112 cílených lokálních případů a vazbu na schválené
zdrojové bajty. V době této přípravy čekal běh sady na přesnou zveřejněnou revizi.
Scope nevyžadoval změnu compileru ani rendereru. Automatické zjištění
skillu, reload, `$` navázání a hostitelské odpovědi modelů mají `NOT_RUN`.
T040-AC06 má v tomto přípravném záznamu `PARTIAL`.
Výběr historické uložené revize se řídí T034. Markdown se schválenými
popisky zůstává samostatným rozsahem T036-AC02.
