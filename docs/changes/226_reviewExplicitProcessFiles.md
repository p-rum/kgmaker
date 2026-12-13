# Explicitní lokální rozhodnutí o anotacích procesu

Přípravná revize vychází z `59a1f5bb7e380ef9bdf623330aa13d5bc639d93c`,
stromu `11998c727fd9dfe4bf01bd6649da7ca291fbda23` po #205.
[T034](../tasks/T-034_add-process-cli.md) · [T032](../tasks/T-032_persist-process-review.md)

Integrační základ `6700a655571e6a79c005f92b6f219be647468ee1` je sloučený
`main` po [#209](https://github.com/p-rum/kgmaker/pull/209), strom
`51e1372b5a737f3f721f6d38813cb7eb6c178cc0`. Přenos zachovává zmrazené
CLI i testy iterace 1 a doplňuje doporučení v dokumentaci navazující na
[sloučení přípravy a validace #205](223_recordMergedEvidence.md).

## T034-S01 — CLI pro souborové review

`process review` načte explicitní ProcessView, paket a kandidáta stejnou
čtečkou jako `process validate`. Volající zadá `--decision approve` nebo
`--decision reject`, místní identitu `--reviewer`, jedinečný `--operation-id`,
očekávaný `--payload-hash` a `--expected-baseline-hash`. Pro první rozhodnutí
zadá `--expect-empty`. Při navazujícím rozhodnutí předá aktuální head přes
`--expected-head`.

Čtečka zachovává omezení na zvolený POSIX koordinátor, limity, kontrolu změny
při čtení a striktní UTF-8/JSON. T032 znovu vypočte úplný T031/T030 paket a oba
obsahové otisky z explicitních souborů. Rozhodnutí přidá jednu semantic revision
do stávajícího store. Identita schvalujícího je lokální deklarace. Technický
ProcessView, původní revize, graf a zdrojové soubory si zachovají své bajty.
Store schema, názvy souborů a idempotence jsou stejné jako v T032 Python API.

## T034-S02 — podmínky zápisu a skutečný výsledek

Existující T032 porovná očekávaný předchozí head pod zámkem. Opakování stejné
operace vrátí původní doklad bez zápisu a změny mtime. Chybný vstup vrací kód 2.
Konflikt předchozího headu, obsahového otisku nebo opětovné použití operation ID
s odlišným významem vrací kód 3. Předem neplatný požadavek nevytvoří review store.

Kód 0 má potvrzené `COMMITTED` JSON. Chyba před atomickým přepnutím vrátí
`STORE_IO_ERROR` s kódem 1 a zachová dřívější JSON. Po potvrzeném přepnutí
s nepotvrzeným flush adresáře se vrátí `INDETERMINATE` JSON s kódem 1. Obnova
použije přesně stejný operation ID, podklady, rozhodnutí a očekávané hodnoty.
Přímo vydaný malý T032 doklad zachová platné neprůhledné ID jako
`repo:review-fixture` bez dodatečné interpretace grafové reference po zápisu.
Na běžný výstup posílá doklad jako kanonický UTF-8 bez závislosti na textovém
kódování. Přerušené doručení oznamuje `REVIEW_OUTCOME_UNKNOWN`. Zavřená roura má
kód 141, ostatní nedostupný stream kód 1 a přerušení po zahájení zápisu kód 130.
Doklad může být nedostupný i při uloženém rozhodnutí. Zopakování totožné operace
vrátí ověřený doklad a zachová bajty i mtime původní uložené revize.

## T034-S04 — reprodukce a ověření

První připravený strom `4e79ed7209afa0a3db45b08816a490947125d4b7` měl CLI
`3041d7e8aa80f9f6d80f8c1fa7e5af89f5c3119d` a test
`ef1ab18971155805d00a7b8e05c8713e8273e4c5`. Opravený strom ve workflow
iteraci 1 je `c88dc90f0cb82d93332a5588191fb02dae486ec6` a obsahuje CLI
`88a36259c20b9dff0bafd747da9405c6846ce9a9` a test
`569148e50d783d429ad326967d975e421010ad89`.

| Výsledek | Provedená kontrola |
|---|---|
| RED 10 FAIL, 3 PASS, 0 SKIP, raw exit 1 | Výchozí zdroj s novými regresními testy. JUnit `1bc16c1c77f6689aa051d2a88f2d94f291ab74a767302a20422e24fd44a48f05`. |
| GREEN 18 PASS, 0 SKIP, raw exit 0 | Čtyři nové skupiny veřejných testů a související T032/T034 regrese včetně skutečného CAS dvou procesů. JUnit `d906087e52f1b124a66f39eb6548ad121fa269e6966f2c1b1b90deeae8a93678`. |
| Nezávislá chyba prvního provedení | `repo:žlutá` při `PYTHONIOENCODING=ascii:strict` uložilo schválení, ale první CLI vrátilo `INVALID_INPUT`, raw 2 a prázdný stdout. Přesné opakování s UTF-8 vrátilo 0 bez změny store. SHA-256 manifestu dokladů `06dd16d80a697ef31a25eaab1d118dae6668bcf706f44df874c333e94ec761c3`. |
| RED iterace 1, 3 FAIL, 1 PASS, 0 SKIP, raw exit 1 | Kromě ASCII lze vyvolat skutečnou zavřenou rouru a nedostupný textový stream. První verze změnila kód při ukončení procesu na 120 u roury a vrátila 2 u textového streamu. Obě revize byly uložené. JUnit `67d68dbc7b2878063f7c40e4d47e23f33bca60f5603b21a6069f091f3233ddf5`. |
| GREEN iterace 1, 21 PASS, 0 SKIP, raw exit 0 | Kanonický UTF-8 při ASCII, kód 141 u skutečné zavřené roury a kód 1 u zavřeného textového výstupu. Opakování ověřila tutéž revizi a neměnnost bajtů i mtime. JUnit `d6ca22a2212526be47c907098182a614a4289b05e5ae0bc9d96fbad880c5b090`. |
| Ukázka v Bashi raw exit 0 a 0 | S `PYTHONIOENCODING=ascii:strict` ověřuje `review:první` jako `COMMITTED` a totožné opakování bez změny uložené revize. |

T034-AC02 má `PARTIAL` pro explicitní `review`. Testy odmítnutí ověřují
typované kódy a neměnnost vstupů a posledního validního store. T034-AC04/AC05
pokrývá bezpečné čtení, přesnou scope/revision/context identitu, uchování
nejistoty a oddělení schválené anotace od technického pohledu. T034-AC03
si ponechává stávající regresní pokrytí v širší sadě.

Pro cílený reprodukční běh použij CPython 3.13 a stávající testy:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  python -B -m pytest -q -p no:cacheprovider --assert=plain \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_approves_once_from_supplied_files \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_rejects_conflict_without_activating_new_labels \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_failures_preserve_files \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_preserves_store_failure_accounting \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_emits_utf8_receipt_with_ascii_stdout \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_lost_pipe_receipt_allows_exact_retry \
  tests/test_t034_add_process_cli.py::test_explicit_process_review_recovers_unavailable_text_stream \
  tests/test_t034_add_process_cli.py::test_explicit_prepare_and_validate_keep_capture_evidence_and_require_review \
  tests/test_t032_persist_process_review.py::test_invalid_candidate_and_stale_initial_head_leave_no_coordination_state \
  tests/test_t032_persist_process_review.py::test_public_persists_normalized_capture_and_rechecks_raw_binding \
  tests/test_t032_persist_process_review.py::test_real_processes_cas_exactly_one_publishes \
  tests/test_t032_persist_process_review.py::test_publication_failure_is_old_or_complete_new_with_honest_status
git diff --cached --check
```

## T034-S05 — dokumentace a další rozsah

Na aktuálním integračním základu proběhla kontrola aplikace i reversibility
připraveného patche, `git diff --cached --check`, kontrola relativních odkazů
a výstupů `process`, `process review` a `process validate --help` bez spuštění
zápisu. `kgmaker completion plan --jobs 32` zachoval 135 položek a pořadí
32 dispatch akcí. Integrační nativní a úplný běh, obnova grafu a formální
review jsou pro tento mezikrok `NOT_RUN`.

[Návod](../process-paths.md#review-supplied-process-files-t034) popisuje
výpočet tokenů, rozhodnutí, očekávaný head a obnovu. [T032](../process-review-store.md)
popisuje formát store a [T031](../process-annotations.md) odkazuje na již
dodanou validaci explicitních souborů. [Stavová matice](../production-analysis-progress.md)
a [acceptance](../acceptance-inventory.md#t034--lokální-technický-json-render)
vedou výsledky přípravného výřezu. T034 zůstává `PARTIAL`.

`apply` s uložením samostatného neschváleného návrhu, dohledání uložené revize,
další vstupy externí dokumentace a úplné T040 mají samostatný rozsah. Celý
testovací běh, opakování nativního Javacu/Mermaid, audit sémantického grafu
a nezávislé review mají v tomto přípravném záznamu stav `NOT_RUN`.
