# Otisk verifikační knihovny standardního Linux JDK

5. prosince 2026. [T003-S10-W01](../tasks/T003-S10-01-stageContentCache.md),
kroky 1–5, W01-AC01 až AC04 a T003-AC10. Příprava proběhla nad skutečným
sloučením [#238](https://github.com/p-rum/kgmaker/pull/238)
`d49de3e7e602885334504d89c3b3a39dc1e4ab05` se stromem
`4a26feb153b9b99b92a88ec0ee4c78345dba6c48`.

## Ověření výchozího stavu

Skutečný stock Javac 21 po výběru standardního Linux JDK mapoval při
`analyze` knihovnu `lib/libverify.so`. Dvojice běžných veřejných volání
`inspect code` měla shodný klíč i payload, provedla handshake a analyze
při každém volání a vrátila u všech stupňů `BYPASS / UNVERIFIED_REPLAY`.
Pozorování mapování vlastního procesu dává dolní mez běhových vstupů.

Při pozdní změně po skutečném nahrazení Mermaid se odložil jen odkaz na
knihovnu v soukromé fixture. Živý worker už dokončil analýzu. Dokud byl
odkaz odložený, Java se nespustila a bajty stock JDK se nezměnily.
Původní otisk se nezměnil a příkaz s kódem 0 nahradil dřívější graf.
Stabilní kontrola po obnovení odkazu vrátila stejný aktuální graf.
SHA-256 pozorování `345e943dffaa5cba25715cd9dda74dcdc66bf109e091230a4b74961fba5e1358`.
SHA-256 dokladu pozdní změny
`e6f9a607069c94efcf27c0536d3ca20226c7bed8948f68101c6ed66b86f9dd25`.

## Otisk, ochrana zápisu a formáty

[Otisk launcheru](../../src/kgmaker/extraction_cache.py) na Linuxu zahrnuje
také obsah standardního `lib/libverify.so`. Používá stejný průběžný SHA-256
a stávající ochranu výměny grafu. Jednotkové kontroly ověřují původní, změněné
a obnovené bajty, chybějící nebo nečitelnou knihovnu a nezměněný rozsah na
jiných platformách. Pokud se živá inspekce s neúplným otiskem podaří,
může dál vrátit svůj živý výsledek s `BYPASS / INCOMPLETE_INPUT_CLOSURE`.

Při pozdním zmizení zachycené knihovny vrátí `inspect code` stav `STALE`
a kód 3. Předchozí autoritativní JSON zachová stejnou generaci. Store obnoví
předchozí bajty Mermaid, i když je před zjištěním změny již nahradil.
Nativní test ověřuje také bajty Markdownu a vyčištění zámku i dočasných
souborů. Stabilní opakování publikuje aktuální graf se skutečným výsledkem
Javacu a otiskem knihovny. Graph/store v1–v3 a cache envelope v1 mají
stejný formát.

## Přípravné běhy a další rozsah

- Přesný původní produkt a nové testy měly 5 FAIL / 0 SKIP, raw kód 1.
  Nativní případ došel přes skutečnou výměnu Mermaid a odložení privátního
  odkazu až k ověření kódu `STALE`.
  JUnit SHA-256 `130aa11bc2d40e5fc1575712445d95ce7d3425d314e2fd7a7cd75948b5ad4c79`.
- Po opravě prošlo všech 102 jednotkových testů cache bez přeskočení s raw
  kódem 0. JUnit SHA-256
  `87a945f8f7e2010a4cbacf43eb5abbbfdb8a170378f66512906bd1681cd30093`.
- Po opravě prošlo 7 vybraných nativních testů bez přeskočení s raw kódem 0.
  Výběr obsahuje nový případ, obě dřívější kontroly `jvm.cfg`, kontroly
  classpath s K1 a K2 i dva případy TypeScriptu. Šest dalších případů
  nativního souboru nebylo ve výběru. JUnit SHA-256
  `a1804c393f82b540c88c93f2d9cf50e4e6aa7ff2725e6281400734532e2e7daa`.

## Ověření přenosu na aktuální `main`

Dne 11. prosince 2026 se přesná oprava aplikovala v izolované kopii
aktuálního `main` `67540f7a4f2e8ec7e1bd214b514db4cea59442ee` se stromem
`b95f49f49b5ceb103b74e44ca028f68c56192757`. Produktová změna zůstala v seznamu
vstupů Linux JDK. Pouze dva aliasy stávajících volání v novém nativním
testu upravily jeho zápis pro přesné vazby ve zdrojovém grafu.

- `python -B -m pytest --assert=plain -p no:cacheprovider -q tests/test_stage_content_cache.py`
  má 102 PASS, 0 SKIP a raw kód 0. JUnit SHA-256 `41d6ee7fbcc00a65b2b6425a98c4abc584715ca9d55f7a5306324bd85b3030e5`.
- `KGMAKER_REQUIRE_WORKERS=1 python -B -m pytest --assert=plain -p no:cacheprovider -q tests/test_stage_content_cache_actual.py`
  má 13 PASS, 0 SKIP a raw kód 0 se stejnými Javac 21, JVM K1/K2 a
  TypeScript workery. Kontrola 156 vstupů potvrdila stejné bajty nástrojů
  před během i po něm. JUnit SHA-256 `bc2218717c8bd9550f1ada62d1c3bc069ce333f135fd8b704610808f4f83f6a4`.

## Přenos na přijatý `main` po W02

Aktuální výchozí revize je skutečné sloučení PR #239
`47781efd92a3e817f1f58608c3aaa9a912f4b9df` se stromem
`83db3ed007ebe36bb3e6501578bb2128d6db74ca`.
Jeho strom se shoduje se zveřejněným stromem W02 použitým při přípravě.
Ověřený přenos obou změn v obou pořadích vytvořil stejný kombinovaný
strom `5992e1252744a086234078bc11f5a81e434f195c`. Všechny soubory měněné
pouze opravou W02 si zachovaly stejné bajty.

- `python -B -m pytest --assert=plain -p no:cacheprovider -q tests/test_stage_content_cache.py`
  má na přesném kombinovaném stromu 102 PASS, 0 SKIP a raw kód 0.
  Všechny názvy a výsledky se shodují s předchozí jednotkovou sadou.
  JUnit SHA-256
  `6325644017bd9a2415c788eec1626215914ece6ccd8f6030b19ec7c76ef20b15`.
  Nativní běh 13 PASS výše patří izolovanému stromu na základně `67540f7`.

```sh
kgmaker inspect code --root ./service --format json
python -B -m pytest --assert=plain -p no:cacheprovider -q tests/test_stage_content_cache.py
KGMAKER_REQUIRE_WORKERS=1 python -B -m pytest --assert=plain -p no:cacheprovider -q \
  tests/test_stage_content_cache_actual.py -k 'verify_library_disappears or jvm_config_drift or jvm_cold_warm or typescript'
```

[README](../../README.md#obsahová-cache-explicitní-inspekce-t003-s10-w01) ·
[Kontrakt cache](../stage-content-cache.md#klíč-a-kontrola-odvozených-údajů) ·
[Compiler inspekce](../compiler-inspection.md#obsahová-cache-inspekčních-stupňů-t003-s10-w01) ·
[Acceptance](../acceptance-inventory.md#t003-s10-w01--obsahová-cache-explicitních-inspekčních-stupňů) ·
[Matice stavu](../production-analysis-progress.md)

Na tomto přípravném checkpointu mají nativní a úplná sada pro novou
zveřejněnou revizi, nezávislé review, hostované CI a přímá kontrola merge
stav `NOT_RUN`.
W01 a W01-AC01 zůstávají `PARTIAL`. Kladný persistentní HIT vyžaduje
nezávislý doklad původu přesné odpovědi a vynucené vymezení účinných
běhových a kompilačních vstupů.
[Issue #116](https://github.com/p-rum/kgmaker/issues/116)

## Integrace po vypnutí vývojové integrace KGMAKERu

T003-S10-W01, kroky 2–5, AC01–AC04 a T003-AC10. Dne 13. prosince 2026
byl head `b74f205d77201ea8e21b3a5baed6fbb5b44abe23` integrován se skutečným
`main` `7d0beefc40315b9042c47e5b8ed418428907994c`, sloučením
[#153](https://github.com/p-rum/kgmaker/pull/153) pro T049-S08. Konflikty v
`.kgmaker/GRAPH.md` a `.kgmaker/semantic.json` řeší jejich odstranění podle
nových vývojových pravidel. Vlastní graf ani sémantika se znovu negenerují.

`src/kgmaker/extraction_cache.py`, workery i oba cache testy zůstaly bajtově
shodné s předchozím headem. README, acceptance a stavová matice spojují popis
změny `libverify.so` s novou vývojovou základnou. Příklady v README, návodech
k inspekci a cache nadále platí pro oddělený cílový projekt. API ani formáty
uložených grafů se touto integrací nemění. W01 a AC01 zůstávají `PARTIAL`.

- **PASS:** 102 jednotkových testů, bez SKIP a FAIL, raw exit 0, CPython
  3.12.14 a pytest 8.3.4. JUnit SHA-256
  `6c80b50da1914de48c3412917273b6845c06c8779970f98f2b9f56fd4e67fef8`.

  ```bash
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" /workspace/kgmaker-tools/bin/python -m pytest -q \
    -p no:cacheprovider --tb=short -ra --basetemp /tmp/kgmaker-pr242-unit \
    --junitxml /tmp/kgmaker-pr242-unit.xml tests/test_stage_content_cache.py
  ```

- **PASS:** `git diff --cached --check 7d0beefc`, kontrola shody zdrojů,
  workerů a cache testů s `b74f205d` a nulového počtu verzovaných souborů
  v `.kgmaker`, `.agents/skills`, `.github/agents`, `.github/hooks` a
  `.junie/commands`.
- **Bez výsledku v tomto checkpointu:** nové nezávislé nativní ověření, review
  a případné CI pro aktuální pár base/head. Živý worker ani hostitelský scan
  nebyly spuštěny nad vývojovým checkoutem.
