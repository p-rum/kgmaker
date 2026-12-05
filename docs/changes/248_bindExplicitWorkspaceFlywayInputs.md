# Obsahová identita explicitní Flyway cache ve workspace

5. prosince 2026. [T003-S10-W02](../tasks/T003-S10-02-reverseDependencyIndexes.md),
kroky S01–S05, AC01–AC04. Dokumentační základ je přijaté
[#232](https://github.com/p-rum/kgmaker/pull/232)
`5a45aa6ca824aaea6e86bd9378167cae5703aae7`. Výchozí zdrojové běhy mají
přijaté [#231](https://github.com/p-rum/kgmaker/pull/231)
`9fa4f0efe542fb8977a630e4736558e9eeb0fc11`. Opravené přípravné výsledky
patří zdrojovému a testovacímu stromu
`29573495a2894c6f3457e0518c7d5fc2222e588a` nad #231.

## S01 — výchozí mezera v cache (AC01, AC03)

Flyway cesta výslovně zadaná v manifestu workspace může ležet v místě,
které strukturální skener vynechává. Samostatné procesy `status` a
`update` po změně této migrace vracely kód 0 a zachovaly zastaralý důkaz
cizího klíče pro repozitář Alpha. Studený `scan` téhož manifestu při
stejných aktuálních vstupech obsahoval nový cíl. Nezávislý Beta byl
kontrolním repozitářem. Samostatná offline replay sonda zachytila stav
`COMPLETE` s objekty z bajtů B a hashem původních bajtů A po řízené změně
počátečního snapshotu na hranici mezi dekódováním a výpočtem hashe.

## S02 — klíč repozitáře a kompatibilita (AC02)

`src/kgmaker/workspace.py` zahrnuje do klíče každého repozitáře s účinnou
výslovnou deklarací Flyway otisk zachyceného plánu a případný raw SHA-256
aktivního počátečního snapshotu. Kontrola identity checkoutu předchází
čtení těchto vstupů. Běžný strukturální inventář a formát workspace cache,
grafu a manifestu zůstávají použitelné. Starý explicitní klíč se nepoužije
pro novou identitu. Běh zachoval předchozí diskový artefakt i klíč a doklad
nezávislého Beta do chvíle, kdy byla upravena jeho vlastní migrace.

## S03 — stejný replay a kontrola driftu (AC01, AC03)

Při přepočtu použije workspace stejný zachycený plán jako při vytvoření
klíče. `src/kgmaker/schema_replay.py` dekóduje počáteční snapshot a
počítá jeho provenance ze stejné dávky surových bajtů. Nesouhlas s
předem zachyceným SHA vrací kód 3 před uložením nové cache. Při neplatném
plánu se neaktivní počáteční snapshot nečte. Workspace před přijetím
snapshotu znovu ověří výslovné plány a jejich vstupy. Doložený drift
uvnitř tohoto kroku končí kódem 3 a zachová poslední platný graf i diskovou
workspace cache. Příprava nadále čte existující lokální Git identitu.
Nezahajuje build, migraci ani připojení k databázi.

## S04 — veřejné a regresní ověření (AC01–AC03)

`tests/test_workspace.py` ověřuje teplý a studený veřejný průchod,
oddělený klíč druhého repozitáře, neplatný plán s neaktivním snapshotem,
prioritu ověření checkoutu, zachování uloženého stavu při driftu a
počáteční snapshot čtený jednou pro stejnou provenance. Dosavadní
diagnostika neplatného UTF-8 a duplicitních polí JSON zůstala zachována.

| Přípravný běh | Raw kód | Výsledek bez SKIP | SHA-256 JUnit |
| --- | ---: | --- | --- |
| Šest případů nad nezměněným #231 | 1 | 4 FAIL, 2 PASS | `2fbd0b8d569431254cb264be635d4f48d12cb7c780604391331812956ed2075e` |
| Stejných šest případů na opraveném přípravném stromu | 0 | 6 PASS | `0b94fe62f97c90b862e3f772de9c19cd6179c0d8b7c83f83cfb52fe252bb4e35` |
| Workspace a Flyway | 0 | 36 PASS | `6481807bc49368052f24fdb29b1da38717bc95761138687755b20bc09930664c` |
| Související CAS a dřívější parser/cache | 0 | 5 PASS | `e1f3c3b5dbaa38b72d6cbb806d419a748832afc34c652da9a1536fd02991fc1f` |

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider \
  tests/test_workspace.py -k test_explicit_workspace_flyway
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider \
  tests/test_workspace.py tests/test_flyway.py
```

Opravená samostatná disková sonda měla osm návratů CLI v pořadí
`0, 0, 2, 0, 0, 2, 0, 0`. Teplé a studené průchody pro upravený Alpha
měly shodnou typovanou vazbu i nový otisk migrace. Očekávané kódy 2
patří čtecímu rozpoznání neaktuální uložené generace. Řízená změna
počátečního snapshotu byla odmítnuta kódem 3 před uložením replay prefixu
nebo nové workspace cache. Přípravná kontrola diffu a obrácení patch
prošly s kódem 0. Ke konci přípravy nad #232 zůstaly testy finální
zveřejněné revize, úplná sada pro tuto revizi, nezávislé review a merge
`NOT_RUN`.

## S05 — návody a meze (AC04)

[README](../../README.md), [Flyway workspace](../flyway-workspace-proofs.md#workspace-manifest),
[příkazy W02](../stage-content-cache.md#selektivní-dopad-změn),
[acceptance](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy)
a [stav](../production-analysis-progress.md) uvádějí doložený výslovný
rozsah. Implicitní lokální Flyway detekce uvnitř workspace a čas mezi
přijetím snapshotu a pozdější výměnou grafu mají dosavadní hranice.
Finální výměna grafu používá stávající ochranu revize. Task registry,
instalované instrukce a formáty příkazů nemají dopad. W02 a W02-AC01
zůstávají `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
