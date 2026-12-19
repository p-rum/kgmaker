# Technický Mermaid v příkazu process render

19. prosince 2026. T034-S01 až S05, dílčí T034-AC01 a AC03 až AC06,
T035-AC01 a AC03 a T004-R07. Výchozí commit PR `86e214bc2266cb5f7ac88793d9218856b2312d77`.
[Specifikace T034](../tasks/T-034_add-process-cli.md) ·
[Specifikace T035](../tasks/T-035_render-business-process-mermaid.md).

Příkaz `process render` uměl vybrat a ověřit aktuální technický pohled a
vydat JSON. Samotný Mermaid diagram ze stejného pohledu byl k dispozici
přes renderer T035 nebo souborový export T038. Veřejný přepínač
`--format mermaid` končil kódem 2 s `INVALID_ARGUMENTS`.

`src/kgmaker/process_cli.py` nabízí technický `--format mermaid`. Stejný
postup ověří spouštěč nebo přesné ID procesu, scope, piny, případný dodaný
pohled a očekávaný otisk. Po průchodu kontrolami předá ověřený `ProcessView`
dosavadnímu rendereru T035. Diagram zachová větve, vlastníky, stav pokrytí
a vazby na důkazy. JSON je výchozí. `--strict` vydává stejný zvolený výstup
s kódem 4 pro neúplný pohled. Chyby výběru a rendereru vrátí strukturovanou
diagnostiku na stderr, zastaralý pohled nebo otisk vrátí kód 3.
[Formáty a limity](../process-paths.md#read-only-process-render-t034).

```bash
kgmaker process render --workspace workspace.json --entry "$ENTRY_ID" \
  --context-selection contexts.json --format mermaid
```

Regrese `test_workspace_entry_and_stored_process_use_one_current_canonical_view`
na výchozím zdroji doložila raw kód 2 pro požadavek Mermaid. Rozšíření testu
ověřuje spouštěč, aktuální ID a dodaný pohled v témž Javac workspace, shodu
bajtů s Mermaid z T038, původní JSON i legacy `flow render`, shodný výstup
s kódem 4, limit hran a odmítnutí chyb s prázdným stdout. Čtecí příkazy
zachovávají bajty a mtime vstupů a uložených indexů. Doplňková RED
kontrola ověřila, že první přípravná revize převzala limit serializace JSON
pro samostatný Mermaid. Opravený příkaz používá limit JSON pro výstup JSON
nebo pro porovnání výslovně dodaného pohledu. U výběru spouštěčem nebo
aktuálním ID platí pro Mermaid limity rendereru T035.

V Cloud Environment prošlo 102 testů `test_t034_add_process_cli.py`,
`test_t035_render_business_process_mermaid.py` a
`test_t038_publish_view_artifacts_atomically.py`, bez přeskočení s raw kódem
0. Samostatná nativní sonda použila skutečný Javac 21.0.6 a předala výstup
veřejného CLI připnutému Mermaid 11.4.1/jsdom 26.0.0. Parser a vykreslení
SVG prošly s raw kódem 0 pro 9 uzlů, 8 hran a jednu servisní dráhu.
Při předběžné kontrole revize s výstupem CP1252 ztrácely popisky znaky při
čtení parserem v UTF-8. Nový výstup používá dosavadní zapisovač UTF-8.
Samostatné procesy s nastavením ASCII i CP1252 vydaly shodné bajty diagramu
jako export T038. `--strict` zachoval bajty a vrátil kód 4. Zavřená roura
vrátila kód 141. Výchozí JSON používá dosavadní textový výstup.

T034 zůstává `PARTIAL`. Přímý Markdown, dohledání historických revizí a
širší ověření T034-AC02 mají samostatný rozsah. Úplná sada pro publikovaný
head a Actions mají v přípravě stav `NOT_RUN`.
[Acceptance](../acceptance-inventory.md#t034--lokální-technický-json-render).
