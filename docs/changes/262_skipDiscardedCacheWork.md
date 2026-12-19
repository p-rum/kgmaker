# Vynechání otisků neuloženého kandidáta W01

19. prosince 2026. Dílčí rozsah kroků 3 a 4 [zadání W01](../tasks/T003-S10-01-stageContentCache.md). Vztahuje se k T003-S10-W01-AC01, AC03 a AC04.
Výchozí `main` má commit `11ec538713e9b25b67cd575458429e5b3ca2799f`,
strom `972cc9db00489a637726cb799c6d4784bf2bab36`. Strom připravené změny je
`c1553de7d51c61bb72e21af640a9281183bab328`. Patch zdroje a testů má SHA-256
`4555b92f35d24ba63a1c5484993235e584f0a22031d0813d7e6b48da3fca9e2a`.

## Změna a kompatibilita

`InspectionStages.run` v `src/kgmaker/extraction_cache.py` dříve sestavoval
klíč a počítal otisky normalizovaného výchozího grafu, upstream odpovědi a
výsledku pro každý stupeň. Při `INCOMPLETE_INPUT_CLOSURE` se připravený
záznam zahodil. V této větvi teď proběhne živá analýza nebo projekce,
validace, kontrola čerstvosti a ověření kanonického UTF-8 JSON. Klíč
ani otisky nepotřebné pro uložení se nevytvářejí. Přípustný klíč nadále
vzniká před vykonáním stupně. Pro `extraction-stages-1` platí původní
obsah, velikostní limity a `BYPASS`. Čtení a offline cesty `scan` a `hook`
zachovávají existující kontrakty.

`tests/test_stage_content_cache.py` zaznamenává volání tvorby klíče a
kontrol živého stupně. Dvě varianty ověřují odmítnutí nekonečného čísla a
neplatného znaku UTF-8 v živém payloadu a zachování předchozí generace
souborů. Formát grafu, CLI, veřejný JSON, konfigurační hodnoty a instalované
instrukce mají shodné chování. Migrace se nevyžaduje. Důkaz o nezávislém
vydavateli pro trvalý HIT a úplné vymezení běhových vstupů zůstávají
otevřené v [#116](https://github.com/p-rum/kgmaker/issues/116).

## Ověření v Cloud Environment

- Pouze nové testy nad `11ec5387` skončily kódem 1. Cílené ověření vynechání
  cache práce správně selhalo. Obě kontroly odmítnutí neplatného živého
  výsledku prošly. JUnit má SHA-256
  `9baf0f20f655e6a3fa2596fe2c0dd4a30a08438a0eb0a7a75b730376a12575df`.
- Na připraveném stromu proběhlo 121 testů bez přeskočení s kódem 0. Sada
  zahrnuje dosavadní limity cache, obnovu grafu a protokol workeru.
  JUnit má SHA-256 `721917d4156d8897f81b27a12baddf8b4058fa8097813ff712da917fcecbed3a`.
- Na obou stromech běžela výslovná živá JVM inspekce samostatné cílové
  fixture se skutečným Javacem Temurin 21.0.6+7 a release 17 zvoleným přes
  Python API. `JAVA_TOOL_OPTIONS=-Duser.timezone=UTC` ponechal vstupy cache
  neúplné. Oba běhy s kódem 0 doložily `JAVAC_ATTRIBUTED_SYMBOL` pro
  `Math.abs`. Všechny tři stupně měly `BYPASS/INCOMPLETE_INPUT_CLOSURE`
  a uložený graf neměl cache. Po vyloučení `generated_at` byl celý výsledek
  shodný po bajtech, SHA-256
  `b7c92d1cc00c55b27981b09194f3bead57d977f21c58b91b75fefa475e1ae04e`.
- Stejná živá JVM fixture s `JAVA_TOOL_OPTIONS=-XX:-UsePerfData` měla pro
  obě revize úplný známý otisk, kód 0 a tři uložené kandidáty s důvodem
  `BYPASS/UNVERIFIED_REPLAY`. Při porovnání jsme vyloučili `generated_at`,
  otisk extraktoru a odvozený otisk klíče, které se při změně zdroje
  očekávaně liší. Zbytek celé odpovědi a všech uložených kandidátů včetně
  otisků jejich výsledků se shodoval po bajtech. SHA-256 porovnání je
  `a82fe1edf83ca94cb7acc5fca1c44587c3cb476c0338fe964536aca163eda91e`.
- Medián syntetického stupně s 10 000 uzly klesl z 37,86 ms na 16,38 ms.
  Sedm vzorků mělo po třiceti opakováních. Měření na sdíleném Cloud runneru
  vynechalo čas workeru a kontrol čerstvosti a vztahuje se pouze na měřený
  vnitřní stupeň.
- Úplná místní sada na připraveném stromu skončila kódem 0. Prošlo
  3 149 testů, 1 435 se přeskočilo a jeden skončil očekávaným XFAIL.
  Porovnání s plnou sadou shodného stromu schváleného v #246 potvrdilo
  4 582 stejných výsledků a tři nové průchody.
- `git diff --cached --check` skončil kódem 0. GitHub Actions této přípravné
  revize mají stav `NOT_RUN`.

```bash
python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_stage_content_cache.py -k 'test_incomplete_stage_'
python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_stage_content_cache.py tests/test_worker_protocol.py
```

Příklad API na oddělené Javac fixture s připraveným workerem.

```bash
JAVA_TOOL_OPTIONS='-Duser.timezone=UTC' python - <<'PY'
from pathlib import Path
from kgmaker.inspection import inspect_jvm

result = inspect_jvm(Path('target-project'), java_release=17)
print(result['cache']['stages'])
PY
```

## Navazující dokumentace

[Chování stupňů](../stage-content-cache.md) a [uživatelský návod](../../README.md)
popisují vynechání práce pro neuloženého kandidáta. Rozsah evidují [inventář](../acceptance-inventory.md)
a [stavová matice](../production-analysis-progress.md). T003-S10-W01-AC01 zůstává
`PARTIAL`. [Zbývající ověření persistentního HIT](https://github.com/p-rum/kgmaker/issues/116)
