# T042 a dílčí přejímka importovaného procesu retry/DLT

Výchozí přijatý commit pro přípravné ověření po #227 je
`07be42b5941399f52d424be0930de7dd2ff51b72`. Dílčí testovací scénář a níže
uvedené výsledky patří k izolované přípravě na tomto základu. [Zadání T042](../tasks/T-042_verify-process-acceptance.md).

## T042-S02 a T042-S04

Dosavadní instalační scénář T040 ověřuje explicitní přezkum nad připraveným
snímkem. Nový test ověřuje stejný postup nad skutečně zachycenou cestou T029
pro jedinou importovanou skupinu Kafka. Sdílená příprava v T029 umožňuje znovu
zachytit změněný zdroj a zachovává původní scénář a výstupy fixture.
[Test T042](../../tests/test_t042_verify_process_acceptance.py) · [Test T029](../../tests/test_t029_project_process_failures.py).

- T042-AC01 a AC05 v doloženém výřezu. Javac 21/K1 zachytí jednu importovanou
  skupinu konzumenta. Retry a DLT navazují na výjimečný výstup. Z normálního
  výstupu k retry nevede cesta. Výsledek zachovává kontext a zdrojové doklady,
  běhový stav zůstává `NOT_OBSERVED` nebo `UNKNOWN`.
- T042-AC02 a AC04. Návrh prochází validací a uložením ve stavu `PENDING`.
  Podvržené klientské schválení selže s `INVALID_PROPOSAL_STATUS`.
  Schválení zapisuje výslovný krok s místní testovací identitou. Po skutečné
  změně Java zdroje a novém zachycení se staré návrhy a schválení proti novému
  podkladu odmítají. Výslovně předaný původní podklad, export a historie
  zůstávají čitelné. Test kontroluje shodu původních souborů a uložených
  artefaktů včetně časů změny při odmítnutém zápisu.
- T042-AC03 v rozsahu exportu. Technické JSON, Markdown a Mermaid mají
  společný podklad. Výslovně vyžádaný Mermaid render přidá místně schválený
  popisek. Jeho uzly, hrany i metadata zůstanou shodné s technickým exportem.
  Oba diagramy zpracoval skutečný parser a renderer Mermaid.

Použité formáty, rozhraní CLI, ukládání dokladů i požadavky na migraci zůstávají
stejné. T042 používá stávající veřejné příkazy a testovací identitu s doloženým
statusem `LOCAL_DECLARATION_NOT_AUTHENTICATED`.

## T042-S03 a T042-S05

První nativní pokus měl 5 PASS a 1 FAIL, raw exit 1. Nový test nesprávně
očekával pole `context_ids` na koncovém bodu T014. Opravený test použil kontext
`code_ref.context_id` z doloženého manifestu, převedl ho na identitu
workspace a ověřil zachycenou hranu a hranici retry. T029 fixture i produkční
kód zůstaly shodné mezi oběma pokusy.

Opravený izolovaný běh na stejném základu měl 6 PASS a 0 SKIP za 64,34 s, raw
exit 0. Použil připnuté Javac 21/K1, Mermaid 11.4.1 a jsdom 26.0.0. Záznam
nástrojů obsahuje i kontrolní součty místních závislostí Maven.
Zdrojové bajty a kontrolní součty nástrojů zůstaly shodné. První JUnit má
SHA-256 `12b4ac87d2081f50de7e093c3147472d3335e13990b3e0548e2e66ed824fd2a5`.
Opravený JUnit má SHA-256
`6c4a08508361c6aaed57b454e5c614d886164a203fbf5b71359bcd693d956554`.
Opravený patch má SHA-256
`b39ee9c4c35fe6a60ab6bcc4996595290a9800733be9b1b0e15bf55f708df6a3`. Připravený
kandidát používá pro stejnou funkci `write_json` vyhrazený alias. Ten odstranil
pět chybných grafových vazeb na pomocnou funkci nesouvisejícího Excel testu.
Kontrola syntaktického stromu potvrdila shodu volání po zpětném převodu aliasu.

Pro ověření budoucího zveřejněného kandidáta spusť stejné případy s připnutými
nástroji, lokálním Maven repozitářem a nastavením `KGMAKER_REQUIRE_WORKERS=1`.
Následující příkaz vybírá přesně těchto šest případů.

```bash
python3 -m pytest -q \
  'tests/test_t042_verify_process_acceptance.py::test_native_imported_retry_review_export_and_recapture' \
  'tests/test_t029_project_process_failures.py::test_actual_imported_entry_and_ordinary_same_method_are_distinct' \
  'tests/test_t035_render_business_process_mermaid.py::test_real_t029_javac_retry_dlt_keeps_static_boundary_and_exception_path[java]' \
  'tests/test_t032_persist_process_review.py::test_public_changed_explicit_baseline_needs_revalidation' \
  'tests/test_t038_publish_view_artifacts_atomically.py::test_native_export_preserves_partial_boundaries_in_all_artifacts' \
  'tests/test_t040_add_agent_process_instructions.py::test_t040_installed_examples_preserve_evidence_and_require_explicit_review'
```

Stav úplné T042 na přijatém main je `PLANNED/NOT_RUN`. Stav přípravy z
5. prosince 2026 evidoval nový nativní běh na zveřejněné revizi, úplnou
sadu, publikaci a přejímku jako `NOT_RUN`.
Vysvětlení stejného `ProcessView`, plná S01 kombinace, Kafka fan-out, živý
broker a živé prostředí či model T040 mají samostatný nedoložený rozsah.
Přejímkový scénář používá již dokumentované příkazy. Registr odkazuje na
existující zadání T042 a jeho závislosti.
[Akceptační inventář](../acceptance-inventory.md#t042--přípravná-přejímka-importovaného-procesu-retrydlt) · [Stavová matice](../production-analysis-progress.md).
