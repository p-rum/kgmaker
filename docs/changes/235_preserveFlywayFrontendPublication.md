# Zachování Flyway důkazů při lokální frontend inspekci

Oprava pokrývá část `T003-S10-W02` a `T003-AC10`. W02 zůstává `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) · [Podmínka W03](../tasks/T003-S10-03-negativeLookupInvalidation.md)

## Krok 1 — výchozí stav a reprodukce

Na `2f01a78b1d52bb689006354147a8f0bea046c289` lokální `scan` uložil oba přesné Flyway důvody FK. Následující `inspect frontend` se skutečným TypeScriptem 5.7.3 uložil compiler call site a oba Flyway důvody z grafu zmizely. `impact --evidence-only` pro stejnou změnu migrace přestal uvádět dřívější `RECHECK`. Všechny čtyři příkazy reprodukce skončily kódem 0. SHA-256 výstupu diskové sondy je `f283d6d848a012fc54185c2a15b079e71ab3cdb4ebc1468190d9b8eefc17259a`. [Předchozí ochrana lokální JVM publikace #219](https://github.com/p-rum/kgmaker/pull/219)

## Krok 2 — projekce a kompatibilita

`T003-S10-W02-AC01` a `T003-S10-W02-AC02`. Lokální `inspect frontend` po sloučení compiler kontextů používá stejně jako JVM inspekce aktuální offline Flyway replay. Když je replay aktivní, zapíše typované FK důkazy spolu s novým TypeScript kontextem a platnými dřívějšími compiler kontexty. Úplná deklarace může doložit vlastnictví indexu ve stejném schématu. Formáty grafu v1/v2/v3 a uložených dat zachovávají stávající kompatibilitu bez migrace. [Sestavení grafu inspekce](../../src/kgmaker/inspection.py) · [Flyway projekce](../../src/kgmaker/feature.py)

## Krok 3 — atomický zápis a rozsah

`T003-S10-W02-AC01` a `T003-S10-W02-AC03`. Frontend i JVM zápis ověří migrační plán, dostupnost vstupů a jejich bajty ve stávající publikační stráži. Pozdní drift nebo nejednoznačná konfigurace dříve doloženého Flyway schématu vrátí `STALE` a zachová poslední platnou generaci. Čitelné odebrání vlastní deklarace a běžný projekt bez Flyway umožní compiler zápis. Rozsah opravy je obyčejná lokální inspekce se zápisem bez manifestu. Manifestový příkaz, workspaces a čtecí Python volání s `publish=False` mají vlastní vstupní kontrakty. [Vstup CLI](../../src/kgmaker/inspection_cli.py) · [Publikační stráž](../../src/kgmaker/inspection.py)

## Krok 4 — přesné ověření

Nativní fixture na zmrazeném stromu `66a26649d91286c5aa015bd1233e6d4ce4dbb0a8` spojila Javac 21.0.6 a TypeScript 5.7.3 pod Node 24.22.3. Zachovala obě rozpoznaná volání a porovnala celé Flyway důvody před a po frontend zápisu. Důkaz pro smazanou původní migraci našel právě index ve správném schématu. Doprovodné případy ověřily stejné vstupní bajty a časy změny, ochranu autoritativního JSON, obnovení bajtů po zahájené výměně výstupu a vědomé vypnutí Flyway. [Trvalé testy](../../tests/test_reverse_dependency_index.py)

| Kontrola | Kód | Výsledek | SHA-256 dokladu |
| --- | --- | --- | --- |
| Regrese před opravou na výchozím zdroji | 1 | 5 FAIL, 4 PASS, 165 mimo výběr | `6fdd56d24291a21fa0556519662661a345d47468461f868b0edaec005611fa29` |
| Cílená sada frontend a JVM s povinnými workery | 0 | 46 PASS, 0 SKIP, 128 mimo výběr | `156bc584ea8efab9262624a0ef2311277eaa93d560b5142fb4b8be508a07ca6f` |
| Doprovodná Flyway, CAS, cache a inspekční sada | 0 | 127 PASS, 0 SKIP | `7c1a1c8edc4b8c3c08104ec4184a41f6b8c59c6bf89bfcc0248b451951597335` |

Disková sonda kandidáta zopakovala stejné čtyři příkazy se skutečným TypeScriptem. Oba FK důvody zůstaly v grafu, stejná změna migrace dál vrátila shodný `RECHECK` a čtení zachovalo bajty i časy výstupů. SHA-256 výsledku je `d21e620e86aa00494909bf0c01144973521c4a9e916e5ea7c2fcd08a5ce549f8`.

Běhy v Cloud pracovním stromu používaly `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, připnutý worker home a `PYTHONPATH` ukazující na testovaný zdroj.

```bash
KGMAKER_REQUIRE_WORKERS=1 python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_reverse_dependency_index.py -k 'frontend_publication'
KGMAKER_REQUIRE_WORKERS=1 python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_reverse_dependency_index.py -k 'frontend_publication or jvm_publication or actual_javac_publication_retains_flyway'
python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_flyway.py tests/test_graph_publication_concurrency.py tests/test_stage_content_cache.py tests/test_inspection_contract.py
git diff --cached --check
```

## Krok 5 — dokumentace a stav

`T003-S10-W02-AC04`. Tento přípravný doklad zachycuje ověření zdroje. Úplná sada, nezávislé review a ověření výsledné integrace jsou v něm `NOT_RUN`. Stav předchozí JVM opravy a její přejímku uvádí změna 234. [Acceptance inventář](../acceptance-inventory.md) · [Stav produkční analýzy](../production-analysis-progress.md) · [Změna 234](234_preserveFlywayJvmPublication.md)

```bash
kgmaker inspect frontend --root ./service --tsconfig tsconfig.json --format json
kgmaker impact --root ./service --evidence-only --format json src/main/resources/db/migration/V1__account.sql
```

[README](../../README.md) · [Frontend inspekce](../compiler-inspection.md#flyway-důkaz-při-lokální-frontend-publikaci) · [Flyway důkazy](../flyway-workspace-proofs.md#flyway-schema-reconstruction) · [Selektivní dopad](../stage-content-cache.md#selektivní-dopad-změn)
