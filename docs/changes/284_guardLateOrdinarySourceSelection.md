# Závěrečná kontrola načtených lokálních zdrojů

T003-S10-W02, kroky 3 až 5 a AC01 až AC04. Výchozí commit PR
`5c5a0f3ecb22ea303bfca1b05169c65c86fa2564`. Izolovaná reprodukce na
`111759b6d67461be9b018a2f2a4a872534668910`.
[Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md#akceptační-kritéria).

Místní `update` po výměně výstupu Mermaid nejdřív načetl `openapi.json`
a potom samostatný Python soubor. Úprava již načteného OpenAPI při čtení
Pythonu dovolila uložit zastaralou deklaraci, přestože příkaz vrátil kód 0.
Následující `status` vrátil kód 2 a pojmenoval změněný soubor. První
oprava zachytila změnu již načteného souboru. Samostatná regrese pak
doložila, že v téže fázi mohl přibýt nový podporovaný zdroj a chybět
v právě uloženém grafu. Druhá revize rozpoznala nový soubor. Kontrola
této revize navíc prokázala tři změny existujících cest, které dříve
nezměnily metadata adresáře. Nadlimitní a nedekódovatelný soubor se
staly podporovanými a generovaný Markdown ztratil značku.

Závěrečný odečet sleduje adresáře a cesty posuzované podle existujících
pravidel scanneru. Zaznamená i metadata cesty, kterou scanner vynechá po
kontrole značky generovaného reportu nebo po čtení nepodporovaného obsahu.
Při doložené změně může výběr jednou zopakovat. U nezměněných cest
použije původní výsledek kontroly značky. Prefix a případně celý obsah
znovu načte jen u příslušných změněných či nových cest. Změna načteného
souboru a nový podporovaný vstup zastaví zápis a dosavadní rollback obnoví
bajty pohledů. Zápis končí kódem 3 i při další změně během potvrzovací
kontroly. Výslovný výstup reportu nadále zůstává vynechaný. Když změnu
zachytí dosavadní závěrečná kontrola Flyway, zachová se její diagnostika.
Jiné procesy mohou měnit vstupy i po poslední kontrole metadat.
[Kontrakt lokálního zápisu](../stage-content-cache.md#lokální-zápis-grafu).

```bash
kgmaker update --root ./service
```

Po konfliktu kód 3 zachová revizi předchozího grafu. Po ustálení vstupů
příkaz zopakujte.

Regrese `test_local_update_checks_openapi_after_later_source_read` používá
skutečný lokální scanner a veřejný příkaz. Na výchozím zdroji vedla změna
obsahu i samotný přechod na CRLF k nechtěnému zápisu s kódem 0. Nad první
přípravnou revizí takto prošel i vznik `fresh_module.py` při pozdějším čtení.
Třetí revize ve všech doložených případech vrátí kód 3, zachová původní revizi
grafu i bajty Markdown a Mermaid a po ustálení vstupů uloží aktuální stav.
Vynechaný výstup, vlastní nebo nově vytvořený generovaný report a
nadlimitní i nedekódovatelný soubor, který zůstane nepodporovaný, prošly
s kódem 0. Regrese aktivace Flyway zachovala diagnostiku změny vstupů
Flyway. Cílená sada zaznamenala 80 průchodů bez přeskočení s raw kódem 0.
Cílená OpenAPI fixture nespouštěla compiler worker. Po přenosu na merge
#267 prošlo všech 174 testů scanneru a publikace bez přeskočení s raw kódem
0. Samostatná sada stávajících historických důvodů včetně dvou testů se
skutečným Javacem prošla 9 testů bez přeskočení s raw kódem 0. Při
opakovaném výběru v sondě CLI se nezměněné značky reportů znovu nečtou.

Samostatný čtecí audit v izolovaném projektu ověřil dosavadní životnost
`impact --evidence-only`. Před běžným přepsáním grafu vrací důvod deklarace
OpenAPI a dva důvody přímo či odvozeně ovlivněných použitých závěrů feature.
Po přepisu grafu report porovnává novou generaci. Oba důvody závěrů feature
zůstaly shodné, protože používají vlastní původní revizi a potvrzení.
Pravidla reportu se v této opravě nemění.

W02-AC01 zůstává `PARTIAL`. Úplná sada pro publikovaný head a GitHub
Actions mají v této přípravě stav `NOT_RUN`.
[Regrese](../../tests/test_graph_publication_concurrency.py) ·
[Ověření rozsahu](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy).
