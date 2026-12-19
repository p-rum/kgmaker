# Dílčí přejímka HTTP vstupu, fan-outu a deklarovaného retry

19. prosince 2026. T042-S01, S03 až S05, dílčí T042-AC01, AC03 a AC05.
Výchozí commit PR `7195129a3a63e3dc5ee59034418879bd2c10b0fc`.
[Zadání T042](../tasks/T-042_verify-process-acceptance.md) ·
[Akceptační inventář](../acceptance-inventory.md#t042--přípravná-přejímka-importovaného-procesu-retrydlt).

Společný test ve `tests/test_t042_verify_process_acceptance.py` znovu
používá nativní zachycení T028. Javac ověří HTTP trigger a dvě větve
CFG. V jedné vznikne statický fan-out Kafka a ve druhé podmíněné
volání RestClient. Skupiny Kafka mají různé Java ownery. První
listener má doloženou deklaraci retry a DLT s přesným kontextem
repozitáře. Normální konec ani druhá skupina k retry nevedou. Vstupy
držely samostatné cesty obou skupin a dostupnost zůstala `UNKNOWN`.
Kontrola počítá původní odběry před vytvořením mapy skupin.
Běh a doručení zůstávají `NOT_OBSERVED` na uzlech i hranách.
Dokončení zůstává `UNKNOWN` tam, kde jej datový model výslovně nese.
Doklady retry/DLT jsou zachycené reference k původním dokladům.

Veřejný `process export` vydá JSON, Markdown a Mermaid. Vysvětlení
výskytu retry nad exportovaným JSON drží stejný otisk a baseline.
Současný stav zdroje zůstává `NOT_CHECKED`. Vysvětlení vrátí stejný
JSON pro běžný režim s kódem 0 a režim `--strict` s kódem 4.
Dílčí dodávka přidává
test a dokumentaci. Používá existující formáty a argumenty CLI.

```sh
KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_MARKDOWN_PARSER=1 \
  python3 -m pytest -q tests/test_t042_verify_process_acceptance.py \
  -k test_native_http_branch_and_kafka_fanout_with_declared_retry
```

Po doplnění kontrol prošly oba původní nativní případy T042 s kódem 0
a 0 SKIP. Další zkouška v jediném skutečném zachycení Javac/K1 prošla
s kódem 0 a 0 SKIP. Ověřila nový výřez včetně exportu, Mermaid SVG a
vysvětlení retry. Poté zopakovala společný test nad sedmi záměrně
pozměněnými platnými pohledy. Test zachytil třetí odběr s cestou do
druhé skupiny i falešná tvrzení o běhu, doručení nebo dokončení.
Vadné varianty nepublikovaly export.

Běžné a přísné vysvětlení zachovalo stejné bajty výstupu, baseline
a doklady i beze změny zdroje, indexu nebo artefaktů. Dřívější sada
stejné fixture T028 měla 60 PASS včetně nativních K1 a K2.
`git diff --check` prošel.

Úplná S01 a úplné vysvětlení jejích hranic mají stav `NOT_RUN`.
Samostatně zůstává propojení persistence s touto fixture, explicitně
nedostupná hranice HTTP a opakování celého S02 na společném vstupu.
Živý broker, běh aplikace, živý T040 host nebo model mají stav `NOT_RUN`.
V době soukromé přípravy měly úplná sada pro publikovanou revizi
a GitHub Actions stav `NOT_RUN`. Stav kontrol publikované revize
je uvedený v [PR #277](https://github.com/p-rum/kgmaker/pull/277).
T042 a T044 zůstávají `PLANNED/NOT_RUN`.
[Kontrakt procesu](../process-paths.md#explain-a-supplied-process-occurrence-t042).
