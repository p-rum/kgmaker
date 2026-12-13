# Ověření zrušení exportu v4 před nahrazením manifestu

5. prosince 2026. Dílčí ověření [T003-S13-W03](../tasks/T003-S13-03-runtimeValueFlow.md) v rámci T003-AC13 pokrývá negativní scénář AC03 a doklad pro AC04. Test byl připraven nad `8eb8e040b898e8aa54e80c53435dc7674c90000c` po [#230](https://github.com/p-rum/kgmaker/pull/230). Přenos shodného testu byl ověřen nad přijatým `5708988fa89db590bf3ca8d5f8e0c994cce32be1` po [#233](https://github.com/p-rum/kgmaker/pull/233).

## Regresní test

`test_actual_java_value_capture_cancels_before_manifest_replace` nastaví signál zrušení příkazu `runtime produce` po návratu instrumentované Java aplikace a po synchronizaci dočasného manifestu v4. Stávající kontrola před atomickým nahrazením souboru vrátí kód 3 s diagnostikou `RUNTIME_PRODUCER_CANCELLED: no artifact was published`. Předchozí doklad `PRESENT`, graf i odvozené pohledy zachovají bajty a metadata a graf stejnou revizi. Dočasný soubor zmizí. Po odstranění signálu opakovaný export uspěje a uloží platný doklad `ABSENT`. Test přidává ověření existujícího příkazu, volby `--cancel-file` a formátu v4 ve stávající Java fixture. [Test](../../tests/test_runtime_value_presence.py#L464) · [Návod a příklad](../runtime-trace.md#přítomnost-hodnoty-po-přímém-přiřazení-v-javě)

## Přípravné běhy

Příprava proběhla v Cloud Environment s Java a Javacem 21.0.6, JVM workerem K1, CPythonem 3.13.18 a pytest 8.3.4. Cílený běh měl 1 PASS, 0 SKIP a kód 0. Při izolovaném odpojení závěrečné kontroly stejný test zaznamenal 1 FAIL, 0 SKIP a kód 1. Příkaz v upravené kopii uložil nový doklad `ABSENT` i po nastavení signálu zrušení. Zásah sloužil pouze k ověření citlivosti testu.

Stejný výběr lze spustit s připravenou distribucí JVM workeru a JDK 21. Pro kontrolu citlivosti se stejný výběr spustil v oddělené kopii.

```bash
PATH="$JAVA_HOME/bin:$PATH" PYTHONPATH="$PWD/src:$PWD" KGMAKER_REQUIRE_WORKERS=1 \
  python3 -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  --basetemp PROOF/pytest --junitxml PROOF/late-cancel.xml \
  tests/test_runtime_value_presence.py::test_actual_java_value_capture_cancels_before_manifest_replace
```

SHA-256 přípravného JUnit je `920a331dc6a5f78b81aa1e5e470b9f5d5ae76cab7e858e8eb002fc67cfa218c3`. SHA-256 JUnit kontroly citlivosti je `93bb01ab1514706d841b7abf31228dcf0c47ad8c6894c15a3dd40557efff6ec6`.

Dne 5. prosince 2026 měl stejný test v samostatném archivu připraveného stromu `17e0bc4ef4534f5752534a44ebbeac3a25d41ce9` nad přijatým `main` po #233 1 PASS, 0 SKIP a kód 0. SHA-256 tohoto JUnit je `137c70c294a1e42460fccfec46ea283ab3a9664fc35637e5b363b865a8c85058`. Původní vydávací recept vyžadoval commit. Kontrola Git vrátila kód 128 a recept skončil kódem 1 před spuštěním pytestu. Nativní test poté spustil samostatný adaptér nad archivem téhož stromu.

Ke dni této přípravy měly stav `NOT_RUN` nativní běh na přesné publikované revizi, úplná standardní sada, nezávislé review a kontrola T045 včetně ověření po sloučení. Ověřený scénář je omezen na pozdní zrušení jednoho exportu v4. T003-S13-W03 zůstává `IN_PROGRESS/PARTIAL`. [Inventář](../acceptance-inventory.md#t003-s13-w03--přítomnost-hodnoty-po-přímém-přiřazení) · [Stav implementace](../production-analysis-progress.md)
