# Jedna kontrola každé zkrácené sady kandidátů W01

19. prosince 2026. Dílčí kroky 3 a 4 T003-S10-W01 s doklady pro krok 5 a AC02–AC04.
Výchozí commit `9179c14577ba77aa323994edae1db965ac814494`, strom
`45624ced3ac892e5cc5e1e13dd561675f060f915`. Připravený zdrojový strom
`00c6d403591760993ef5901aeb8059f5dd0f381a`, patch zdroje a testů
`6d4851eb766e9f7453a640eb018fe752353bb83a604129b909112aa03d3e1f0b`.
Výchozí commit vydání `d05f2a5973348e1351678fbb49d633711b5f8157`, připravený strom
zdroje a testů `5719b61c7611e29b25812a1c6017d40b52832e03`. [#250](https://github.com/p-rum/kgmaker/pull/250)
změnilo dokumentaci. Patch zdroje a testů se přenesl bajtově shodně.

## Změna

Při souběhu početního limitu a limitu velikosti slučování ověřovalo stejnou
první část seznamu opakovaně. Po neúspěšném ověření nejprve odstraňovalo
položky za početním limitem. Obsah předávaný validátoru se až do jejich
odstranění neměnil. `src/kgmaker/graph_provider.py` nyní po deduplikaci uplatní
početní limit jednou. Pokud velikost nebo jiná kontrola obalu vyžaduje další
zkrácení, použije stávající ověření a odebere vždy posledního kandidáta.

Přednost mají dosavadní kandidáti aktuální generace v původním pořadí.
Kontroly schématu, velikosti a platnosti obalu používají stávající dekodér.
Sloučený graf obsahuje ověřené compiler kontexty nezávisle na tom, kolik
kandidátů se vejde do obalu. Výstupy explicitní inspekce používají známé
`BYPASS` a formát `extraction-stages-1`. Ověřený trvalý HIT má vlastní
otevřenou podmínku v [#116](https://github.com/p-rum/kgmaker/issues/116).
W01-AC01 zůstává `PARTIAL`.

## Ověření v Cloud Environment

- V `tests/test_stage_content_cache.py` skládá regrese dva platné záznamy
  z explicitních inspekcí s testovacím transportem. Nad základem má případ,
  který se vejde do limitů, výsledek PASS. Případ nad limitem bajtů má
  očekávaný FAIL, protože se tatáž část obsahující čtyři kandidáty ověřila
  třikrát. Raw exit `1`.
- Na připraveném zdroji prošlo 123 testů cache a protokolu workeru bez
  přeskočení s raw exitem `0`. Rozsah zahrnuje dosavadní chování pro příliš
  velké obaly, početní limit, cizí kontexty a obnovu po chybě.
- Na obou stromech vznikly v oddělené Javac fixture dva skutečné compiler
  kontexty. Temurin 21.0.6+7 s release 17 vydal evidence atribuce symbolu.
  Při zkušebním limitu 4 kandidátů a 130 375 bajtů vyžadovala první čtveřice
  147 455 bajtů. Počty kandidátů při jednotlivých ověřeních byly dříve
  `[3, 3, 4, 4, 4, 3]`, po změně `[3, 3, 4, 3]`. Oba běhy s raw exitem `0`
  zachovaly dva compiler kontexty a tři přijatelné kandidáty. Celý výsledek
  je bajtově shodný po vynechání času generování a otisku extraktoru a jeho
  klíče, které se odvozují od změněného zdroje. SHA-256 porovnání
  `44a38f3062d4ee2a32296294575011ff423c11f161712322172e3bd6cdffe882`.
- Ve 25 opakováních na každý strom klesl počet kontrol stejné odmítnuté
  části ze tří na jednu. Samostatné nezávislé opakování potvrdilo shodu
  výstupu a stejný počet kontrol. Kontroly se zkušebními limity pokrývají
  práci uvnitř slučování. Celková doba slučování v oddělených bězích kolísala.
- Úplná sada přípravného stromu skončila raw kódem 0. Prošlo
  3 181 testů, 1 435 se přeskočilo a jeden skončil očekávaným XFAIL.
  Všech 4 615 společných výsledků proti ověřenému stromu #249 se
  shodovalo a oba nové případy prošly.
- Na přeneseném stromu po #250 prošlo sedm cílených testů bez přeskočení
  s raw kódem 0. Opakování pokrylo zachování pořadí při limitu počtu a bajtů
  i platné a starší formáty metadat. `git diff --cached --check` skončil
  kódem 0 na obou stromech.
- GitHub Actions a ověření zveřejněného headu mají v tomto přípravném
  záznamu stav `NOT_RUN`.

```bash
python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_stage_content_cache.py::test_entry_count_cap_validates_the_retained_prefix_once
python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_stage_content_cache.py tests/test_worker_protocol.py
```
