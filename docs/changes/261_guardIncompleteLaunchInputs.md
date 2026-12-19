# Kontrola čerstvosti při neúplném otisku launcheru

Záznam změny pro [T003-S10-W01](../tasks/T003-S10-01-stageContentCache.md),
kroky 1–5, W01-AC01 až AC04 a T003-AC10. Základem přípravy je `main`
`c83c1b533d2e29c5d9ce4f646e36b971757900af` se stromem
`2878dbd54c84304e04292ff1b7506001323012c6`.

## Krok 1 — reprodukce na výchozím kódu

Stock Javac 21 s K1 dokončil izolovanou inspekci s volbou
`-XX:-UsePerfData -Duser.timezone=UTC` a vydal skutečný compiler důkaz
pro volání metody. Výsledkem byl `BYPASS / INCOMPLETE_INPUT_CLOSURE`.
Při druhém běhu, po analýze a první výměně Mermaid, změnila sonda
`LC_ALL` z `C` na `C.utf8`. Původní kontrola vracela u všech třinácti
zachycení `None` a publikovala novou generaci. Kontrolní běh s volbou
`-XX:-UsePerfData` zachytil oba otisky prostředí, vrátil `STALE`
a obnovil bajty všech tří předchozích výstupů.
SHA-256 nezávisle čitelného výsledku sondy
`a860d24780a2fc7d813c6fd9ade6a58fc5f9c1410e19de3f79f026b4a105cafb`.

Nové regresní případy na původním produktu měly 4 jednotkové FAIL a
2 nativní FAIL, obě sady bez přeskočení a s raw kódem 1. V obou nativních
případech chyběl očekávaný `STALE` po dokončení živé analýzy nebo po první
výměně odvozeného pohledu. JUnit SHA-256 jednotkových testů
`7977a0aa715e10e58f70097e491b581f193b53fa0a1d4b9662b4e8258e3afb21`.
JUnit SHA-256 nativních testů
`aec908bd2bbb3e63a782a762886d8ca0bef4508be62ba40969d16b16a1871d45`.

## Kroky 2 a 3 — pozorování vstupů a ochrana publikace

`src/kgmaker/extraction_cache.py` uchová dostupné otisky vybraného
spustitelného souboru, platformních souborů a zachyceného prostředí také při
neúplném vstupu. Stávající kontroly před a po živých stupních a během
publikace porovnají tato pozorování. Zjištěná změna vrátí `STALE`.
Již vyměněný odvozený výstup předchozí generace obnoví stávající ochrana
zápisu.

Způsobilost k uložení kandidáta dál vyžaduje úplný otisk ve stávajícím
rozsahu. Čerstvá stabilní inspekce s neúplným otiskem zůstává proveditelná
s `BYPASS / INCOMPLETE_INPUT_CLOSURE`. Hodnoty prostředí vstupují do
pozorování jako souhrnný SHA-256. Stejné vstupy se předávají workerům.
Formáty graph/store v1–v3 a cache envelope v1 mají původní kontrakt.
Porovnání záznamů launcheru pro skutečné `java` a `node` na výchozím
a upraveném kódu mělo shodný SHA-256
`520bec39a146db58fc4484f057fffbe216d0724d33bc16f4163f51043dafbbd8`.

### Nezávislá kontrola a oprava druhé iterace

Nezávislý nález v první iteraci měl výsledek `REQUEST_CHANGES`. Při
stabilním `NODE_OPTIONS=--no-warnings` se skutečný frontend inspektor
spustil z lokální cesty k Node s bajtem mimo UTF-8. Výchozí kód
publikoval graf s oběma stupni v `BYPASS / INCOMPLETE_INPUT_CLOSURE`
a raw kódem 0. První iterace se pokusila serializovat pozorovanou cestu
uvnitř dočasného klíče a skončila s `INVALID_INPUT`, raw kódem 2,
a bez publikace grafu. SHA-256 veřejného výsledku první iterace
`eacb1caf1091c21685ebd99ea28d3a154598cea87695634e1ee4d9a767c81b24`.
JUnit reprodukce na první iteraci měla 1 FAIL a raw kód 1
se SHA-256 `86fc6dbf4baa567f1ed622313b429756d0b881404e0fb99bb8744486ad5d5e5c`.

Druhá iterace uchovává neúplné pozorování pro kontroly čerstvosti v paměti
a do klíče kandidáta předává `None` při neúplném otisku. Stejná
nezávislá sonda na výchozím a opraveném kódu dvakrát vrátila raw kód 0,
publikovaný graf a shodný JSON se dvěma stupni
`BYPASS / INCOMPLETE_INPUT_CLOSURE`. Oba výsledky mají SHA-256
`5610bd4d320be1f4e2432b48254789edc49999dd364a4412fa49ca4032fc613d`.

## Krok 4 — přípravné výsledky v Cloud Environment

Ověřený přípravný patch druhé iterace má SHA-256
`7ebd91b8ed7bb6480a8b8e2ac1e3ba7b7b091db648d5c67b2ac985b6a306c686`.
Běhy použily CPython 3.13.18, Temurin 21.0.6+7, Node 24.22.3 a TypeScript
5.7.3. Nativní K1 případy ověřily změnu locale po skutečné analýze i po
výměně Mermaid pro úplný i neúplný otisk. Kontrola ověřila nezměněnou
revizi `graph.json`, původní bajty grafu, Markdownu a Mermaid. Další
nativní případy pokryly cyklický launcher, zmizení `libverify.so` a
skutečný TypeScript project preflight a analýzu.

- Přímá regrese neúplných otisků a POSIX cesty mimo UTF-8 má 5 PASS,
  0 SKIP a raw kód 0. JUnit SHA-256
  `5dfae1cf0e59e2944a03e6f8818ccf6e9bfe18ef67a858c9735af7a614eeae43`.
- `tests/test_stage_content_cache.py` a `tests/test_worker_protocol.py`
  mají 118 PASS, 0 SKIP a raw kód 0 za 61,71 s. JUnit SHA-256
  `4bad3cbcc710d9fb64bb42c8ba50e3a9fee4ac00802d0640afb00f9bb13c8178`.
- Cílená nativní sada má 8 PASS, 0 SKIP a raw kód 0 za 340,40 s.
  Sedm případů souboru bylo mimo výběr. JUnit SHA-256
  `773bb406e08aa59c94cce8ef4143b3c197117272e743f20961c72846f46a8860`.
- `tests/test_graph_publication_concurrency.py` má 65 PASS, 1 FAIL
  a raw kód 1. Selhal převzatý případ
  `test_workspace_manifest_authority_change_preserves_generation[manifest-bytes]`
  na kontrole očekávaných událostí. JUnit SHA-256
  `22d9aaa9f1c9c3077eb6c9acbfed0e74d93c7b65d97042b5a48bbe7650572028`.
  Dřívější společný pokus v omezeném exportu měl 164 PASS a 20 FAIL
  kvůli chybějícímu modulu `test_workspace`. Opakování použilo export
  všech testů a fixtures.
- `git diff --cached --check` prošel. Úplná sada projektu,
  GitHub Actions, nativní Windows a JVM K2 mají v této přípravě
  stav `NOT_RUN`.

```bash
python -B -m pytest --assert=plain -p no:cacheprovider -q --tb=short \
  tests/test_stage_content_cache.py tests/test_worker_protocol.py
KGMAKER_REQUIRE_WORKERS=1 python -B -m pytest --assert=plain -p no:cacheprovider \
  -q --tb=short tests/test_stage_content_cache_actual.py \
  -k 'test_actual_jvm_locale_drift or test_actual_typescript_preflight or test_actual_jvm_verify_library or test_actual_jvm_cyclic_launcher'
python -B -m pytest --assert=plain -p no:cacheprovider -q --tb=short \
  tests/test_graph_publication_concurrency.py
```

## Krok 5 — stav kontraktu a předání

[Kontrakt cache](../stage-content-cache.md) popisuje kontrolu dostupných
vstupů i při neúplném otisku. Dílčí rozsah evidují také [návod](../../README.md),
[návod pro inspekci](../compiler-inspection.md), [inventář](../acceptance-inventory.md)
a [stavová matice](../production-analysis-progress.md). Historické výsledky
v tomto záznamu jsou vázané na výše uvedenou přípravnou revizi.

W01-AC01 zůstává `PARTIAL`. Persistentní warm HIT vyžaduje nezávisle
ověřitelný důkaz o vydání přesného výsledku a doložený úplný rozsah
běhových vstupů. Tento krok pokrývá změny pozorovatelných vstupů mezi
stávajícími kontrolami živého běhu a publikace.
[#116](https://github.com/p-rum/kgmaker/issues/116)
