# Dílčí přejímka exportu Kafka fan-outu dvou skupin

19. prosince 2026. T042-S03 až S05, dílčí T042-AC01, AC03 a AC05.
Výchozí commit PR `04b016a15519a38f26ea3a97f9b1cb60f4eb1f74`.
[Zadání T042](../tasks/T-042_verify-process-acceptance.md).

Sloučený [#231](https://github.com/p-rum/kgmaker/pull/231) dodal nativní
přejímku jedné importované skupiny Kafka s retry/DLT. Dvě skutečné skupiny
ověřovala fixture T028 na úrovni modelových cest. Nový test v
`tests/test_t042_verify_process_acceptance.py` použije tutéž fixture
Javac 21/K1 a předá její `ProcessView` veřejnému `process export`.

Oba odběry jsou dosažitelné ze společného vstupu. Každý se přímo váže na
správný trigger a má cestu k vlastnímu konci. V JSON z exportu nevede cesta
mezi skupinami v žádném směru, včetně spojení samotných odběrů. Uzly a hrany
Kafka zachovávají `NOT_OBSERVED` pro běh i doručení a `UNKNOWN` pro dokončení.
Markdown zachová výchozí podklad, produkční scope, vybrané kontexty, stav
`PARTIAL` a neprázdné zdrojové odkazy obou odběrů. Vložený Mermaid je bajtově
shodný se samostatným diagramem. Připnutý parser a SVG ověří výskyty, orientaci
hran a dvě servisní dráhy. Export v dočasném cílovém projektu zachová bajty
i mtime dodaného pohledu.

```bash
KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_MARKDOWN_PARSER=1 \
  python3 -m pytest -q tests/test_t042_verify_process_acceptance.py
```

Sada používá skutečný Javac 21/K1, místní připnuté závislosti a Mermaid
11.4.1/jsdom 26.0.0. Před změnou obsahoval modul jeden existující test,
po přidání nové regrese obsahuje dva. Cílený běh kandidáta má 2 PASS,
0 SKIP a raw exit 0.

Mimo sadu prošla kontrola, která ověřila devět záměrných variant platného
modelu se skutečným exportem. Test zachytil pořadí v obou směrech,
prohozené triggery a nepodložené změny běhu, doručení a dokončení zvlášť
na uzlech i hranách. Kontrola měla 1 PASS, 0 SKIP a raw exit 0.

Tento krok upravuje test a evidenci přejímky. Dosavadní CLI příklady v README
a návody exportu platí i pro tento dodaný pohled. Sonda při auditu použila
stejný zachycený workspace i pro `architecture explain`. Topologický pohled
vysvětlila s kódem 0. Exportovaný `ProcessView` odmítla kódem 2. Vysvětlení
stejného procesu potřebuje podporovaný kontrakt.

Úplná T042 má stav `PLANNED/NOT_RUN`. Samostatně zůstává kombinovaný scénář
HTTP, persistence, vzdálené volání, fan-out, retry/DLT a nedostupná hranice.
Běžící broker a živé prostředí či model T040 zůstávají `NOT_RUN`. Úplná sada
pro publikovanou revizi a GitHub Actions mají v této izolované přípravě stav
`NOT_RUN`.
[Cílený test](../../tests/test_t042_verify_process_acceptance.py) ·
[Akceptační inventář](../acceptance-inventory.md#t042--přípravná-přejímka-importovaného-procesu-retrydlt).
