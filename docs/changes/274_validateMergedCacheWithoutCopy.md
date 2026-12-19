# Validace sloučené cache W01 bez nadbytečné kopie

19. prosince 2026. Dílčí výkonnostní oprava T003-S10-W01. Krok 3 upravuje slučování
metadat. Krok 4 pokrývá nativní čtecí kontroly. Krok 5 eviduje
rozsah ověření AC02 až AC04. Příprava nad skutečným main
`645d95d403bec703187bea4666eb47a59e56b7be` po [#257](https://github.com/p-rum/kgmaker/pull/257).
Strom zdroje, testů a dokumentace `d02065687b68992ae39536eaef702e019ec411c9` před doplněním odkazů ve vydání.
Výchozí commit PR je `18fedd5a81c71bd8ae6029fc7e644c201b76b45e` po [#258](https://github.com/p-rum/kgmaker/pull/258). Bajty změn zdrojového kódu a testů odpovídají ověřené přípravě.

## Změna

Slučování compiler kontextů potřebuje výsledek kontroly platnosti vybraného
obalu. Dosavadní dekodér po úspěšné kontrole vytvářel kopii všech jeho
položek, přestože slučování dál použilo původní vybraný seznam. Funkce
`valid_envelope` nyní sdílí stejné kontroly schématu, velikosti a obsahu
s dekodérem. Sloučení volá validátor přímo. Načtení a zachování obsahu
cache mají stále oddělené kopie. Při překročení limitu se nadále ověří
každá zkrácená sada a graph facts zůstávají dostupné. Formát cache,
uloženého grafu a parametry CLI zůstávají kompatibilní.
[Validace cache](../../src/kgmaker/extraction_cache.py) ·
[Sloučení kontextů](../../src/kgmaker/graph_provider.py) ·
[Kontrakt cache](../stage-content-cache.md#store-kompatibilita-a-limity) ·
[Zadání W01](../tasks/T003-S10-01-stageContentCache.md) ·
[Evidence akceptace](../acceptance-inventory.md#t003-s10-w01--obsahová-cache-explicitních-inspekčních-stupňů).

## Ověření v Cloud Environment

- Nad původním zdrojem `9eed59a1` po [#256](https://github.com/p-rum/kgmaker/pull/256)
  oba nové nativní případy skončily očekávaným FAIL s raw kódem 1. `status`
  i `check` po živé inspekci kopírovaly tři obálky se třemi položkami.
  Jedna kopie vznikala uvnitř sloučení.
- Samostatný běh veřejnými příkazy nad čistou Java fixture použil stock
  Temurin 21.0.6+7 a JVM worker K1. Studený i teplý běh vrátil kód 0,
  provedl `handshake` a dokončil skutečný `analyze` s atribucí dvou
  volání. Oba uložily stejný graf po vynechání času generování a vrátily
  tři stupně `BYPASS / UNVERIFIED_REPLAY`.
- Ve třech bězích `status` a jednom `check` na původním stromu jedno
  sloučení zkopírovalo obálku se třemi položkami o velikosti 179 388 bajtů
  v kompaktním JSON. Naměřený čas zbytečné kopie byl 2,09 až 4,14 ms v
  této fixture. Tato čísla popisují pouze kopírování uvnitř validace.
- Na přípravné opravě oba čtecí příkazy opět vrátily kód 0 bez
  spuštění workeru a bez zápisu. Všechny čtyři běhy vynechaly kopii
  uvnitř sloučení a provedly dvě používané kopie při načtení a výběru
  kontextu. Čistě strukturální kontrola měla na obou stromech počet
  kopií nula. Veřejné výstupy `status` a `check` se shodovaly.
- Nový nativní test zachycuje požadavky na worker a kopie obálky při
  skutečné inspekci, následném čtení a čtení grafu pouze z běžného scanneru.
  Uložený JSON, Markdown a Mermaid při čtení zachovají bajty a časy.
  Případy početního a velikostního limitu sledují tutéž sdílenou validaci.
- Přípravný Cloud běh nad shodnými zdroji a testy měl 140 PASS,
  0 SKIP a raw pytest kód 0. Zahrnul stock Javac, K1/K2, TypeScript,
  protokol workeru, nadlimitní cache a zachování grafu po odmítnutí
  publikace. Zaváděcí relace po vypsání výsledku skončila kódem 1
  bez další diagnostiky.
- Persistentní warm HIT má samostatnou podmínku v [#116](https://github.com/p-rum/kgmaker/issues/116).
  Nativní inspekce vykonává `analyze` při každém výslovném běhu a
  W01-AC01 zůstává `PARTIAL`.
- Předchozí doklady úplné sady v Change266 patří k tehdejšímu stromu.
  Úplná sada pro zveřejněný head a GitHub Actions mají v tomto
  přípravném záznamu stav `NOT_RUN`.

```bash
python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_stage_content_cache.py tests/test_worker_protocol.py \
  tests/test_stage_content_cache_actual.py
```
