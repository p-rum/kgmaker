# Vysvětlení výskytu v dodaném procesním pohledu

19. prosince 2026. T018-S01 až S03, T019-S01 a dílčí T042-S03 až S05,
T042-AC03 až AC05.
Výchozí commit PR `f8819260f227475d8b4a068e61875aa7800cc067`.
[Zadání T042](../tasks/T-042_verify-process-acceptance.md) ·
[Zadání T019](../tasks/T-019_add-architecture-json-cli.md).

`architecture explain` přijímá kanonický `ProcessView` z veřejného exportu.
Zadané ID vyhledá mezi technickými kroky a přechody. Výsledek zachová
otisk celého pohledu, výchozí otisk, revizi, scope, kontexty, stav pokrytí
a doklady vybraného výskytu. Lokátor ze zachyceného dokladu má stejný
formát jako v Markdownu. Aktuální stav zdroje je `NOT_CHECKED`.
Topologický režim dál vyžaduje příslušný T016 capture podklad.

```sh
kgmaker architecture explain --root "$PWD" --process-view process.json --element ELEMENT_ID
```

Použij JSON jmenovaný exportním manifestem v `artifacts.json.path`.
Cesta může být relativní k `--root`. Zkontroluj `view_fingerprint` vůči
manifestu. Při chybě vstupu má příkaz kód 2. Cizí očekávaný otisk
vrátí 3 a režim `--strict` vrátí 4 pro neúplné vysvětlení. Výstup
rozlišuje zkrácení pokrytí celého pohledu (`truncated`) a zkrácení
vybraného výskytu (`element.truncated`). Každý z těchto příznaků vede
ve striktním režimu ke kódu 4. Výpis neznámého ID zachová přesnou
baseline a stav `UNKNOWN_ELEMENT`.
Argumenty topologické autority vrátí v procesním režimu kód 2 před čtením.
[Veřejný kontrakt](../architecture-json-cli.md#explain-a-supplied-process-occurrence-t042).

Na výchozím kódu dvě nové kontroly přijetí procesního pohledu selhaly
s návratovým kódem 1. Na třetí revizi kandidáta následně neprošla
kontrola samotného zkráceného výskytu. Tři kontrolní varianty prošly.
Pátá revize má 105 PASS v sadách T018 a T019 a 1 PASS v nativním
testu T042 vybraném filtrem. Oba běhy měly kód 0 a 0 SKIP.
Nativní test používá Javac 21/K1 a Mermaid 11.4.1/jsdom 26.0.0.
Vysvětlení zachovalo doklady odběru a hrany i zachycený Java lokátor
přijímače s hashem a řádkem. Při čtení otevřelo pouze dodaný JSON.

U stejného exportu se zkráceným výskytem se návratový kód
`--strict` změnil z 0 na 4. JSON vysvětlení i bajty exportu JSON,
Markdown a Mermaid byly shodné. Pět veřejných kontrol původního
topologického režimu mělo shodné výstupy a kódy. `git diff --check`
prošel.

Úplná kombinovaná přejímka T042-S01, vysvětlení všech jejích hranic,
zdrojové ověření dodaného procesu, běžící broker a živý host nebo model
T040 mají samostatný rozsah. Celý T042 i T044 zůstávají `PLANNED/NOT_RUN`.
Úplná sada na publikované revizi a GitHub Actions mají v přípravě
stav `NOT_RUN`.
[Akceptační inventář](../acceptance-inventory.md#t042--přípravná-přejímka-importovaného-procesu-retrydlt).
