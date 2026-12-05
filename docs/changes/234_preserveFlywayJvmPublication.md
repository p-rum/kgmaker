# Zachování doložených Flyway vazeb při lokální JVM inspekci

Oprava pokrývá část `T003-S10-W02` a dílčí `T003-AC10`. W02 zůstává `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) · [Podmínka W03](../tasks/T003-S10-03-negativeLookupInvalidation.md)

## Krok 1 — výchozí stav a reprodukce

Na základě `a80591254ba50a3aeb413f4c0c909130458a8f8b` Javac 21.0.6 uložil jeden call site a compiler kontext `CONTENT_VERIFIED`. Dopad stejné změny migrace V1 potom ztratil oba dříve doložené důvody `foreign_key_references_column` a `foreign_key_to`. Offline scan je obnovil a ponechal call site. Sonda před opravou skončila kódem 1. SHA-256 jejího výstupu je `a6df765b22df31316c22b329240b1e8d785cc898a2d365a7e928abeeba227445`. [Původní změna dokladu indexu #211](https://github.com/p-rum/kgmaker/pull/211)

## Krok 2 — projekce a kompatibilita grafu

`T003-S10-W02-AC01` a `T003-S10-W02-AC02`. Lokální JVM zápis po sloučení compiler kontextů používá stejnou Flyway projekci jako offline scan. Do jedné generace uloží compiler důkazy a pojmenované FK cíle. Úplná deklarace zároveň zachová doklad vlastnictví indexu z #211. Formáty grafu v1/v2/v3 a uložených dat zachovávají stávající podobu bez migrace. Oprava se týká zapisující lokální JVM inspekce bez manifestu a importovaných kořenů bytecode. [Sestavení grafu](../../src/kgmaker/feature.py) · [Flyway replay](../../src/kgmaker/schema_replay.py)

## Krok 3 — diagnostika a atomická publikace

`T003-S10-W02-AC01` a `T003-S10-W02-AC03`. Před každou atomickou výměnou se ověřuje plán a dostupnost vstupů. Nedostupná konfigurace, nevyhodnotitelné XML nebo TOML a NUL bajty mohou zabránit potvrzení aktivace. Pokud předchozí platná generace dokládá lokální Flyway schéma, nejednoznačný vstup vede k `STALE` a její výstupy se zachovají. Čitelné odebrání vlastní deklarace umožní publikovat novou generaci. Při jinak doložené aktivaci zůstávají syntaktické chyby v diagnostice `PARTIAL`. Nepovinný symbolický odkaz se kontroluje bez čtení cíle. [Flyway konfigurace](../../src/kgmaker/flyway.py) · [Publikační stráž](../../src/kgmaker/inspection.py)

## Krok 4 — přesné ověření

`T003-S10-W02-AC01` až `T003-S10-W02-AC03`. Soukromý Cloud běh použil commit `c063407d4412531eb84689c41019c97385c5708e`, strom `11a8525a9450a007967048794698edb383ce08dd`, Python 3.13.18, pytest 8.3.4 a skutečný Javac 21.0.6. Sada s povinným workerem má 56 PASS, 0 SKIP a návratový kód 0. Pozitivní sonda veřejného CLI zachovala oba přesné FK důvody, jednu typovanou hranu a jeden deklarovaný Javac call site. Regrese indexu potvrzuje doklad po smazání původní migrace a vylučuje stejnojmenný index jiného schématu. [Trvalé testy](../../tests/test_reverse_dependency_index.py)

Čtyři sondy veřejného CLI skončily kódem 0. V sondě nejednoznačné konfigurace vrátilo všech pět aktivních vstupů `STALE` a kód 3. Šlo o vadný Maven XML, vadný Flyway TOML, samotný NUL a UTF-16 LE i BE bez BOM. `graph.json`, `GRAPH.md` a `GRAPH.mmd` měly v těchto případech stejné bajty i časy změny. Kontroly potvrdily čitelné vypnutí, `PARTIAL` při nezávislé aktivaci i compiler publikaci běžných neaktivních projektů s Latin-1, UTF-16 POMem, `flyway = false` a nepovinným symbolickým odkazem.

| Kontrola | Kód | Výsledek | SHA-256 dokladu |
| --- | --- | --- | --- |
| Regrese na odmítnutém stromu `994afc2372313ee9f0c9434b942c8ebd926e78b2` | 1 | 5 FAIL, 4 PASS, 156 mimo výběr | `0507eaf9af0db77b3ebace0abb1e91ddb9eeb390debdc21619f4aa6c612309c7` |
| Cílená offline sada na zmrazeném zdroji | 0 | 36 PASS, 0 SKIP, 129 mimo výběr | `ecd0835401e45a42e072f663fd68a0c893a907c8d32f98f791c3550ad2c1ffef` |
| Doplňkové Flyway a CAS testy na zmrazeném zdroji | 0 | 31 PASS, 0 SKIP | `91028092a577b87a15b7947727ac6261c4fec2241307587329a632c1c8c4baf6` |
| Sada s Javacem, JUnit | 0 | 56 PASS, 0 SKIP | `7a89754fcca3ad53a55070f3826668710eeea556a44a154a8bf7eab5bbeea5ad` |
| Souhrnný nativní doklad | 0 | Worker a čtyři veřejné sondy | `c0784636a39aaa66de173d5fa2e543daf1b8fb869c698c43283579b1e57861fc` |
| Sonda nejednoznačné konfigurace | 0 | Pět `STALE` s kódem 3, výstupy zachovány | `56332392be0f81791c8c7f3f30da3047b8677eed925dace4c298333373018e18` |

Příkazy použily `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` a ověřený import ze zkoušeného stromu. Nativní běh použil seznam 56 konkrétních pytest node ID s SHA-256 `70a0566ca57de0c097fbe515669d60183ad90c3fa6032fb2df5dfcfd87c5a812`. V příkladu `cases` obsahuje tyto node ID. `proof` je adresář výstupů a `PYTHONPATH` ukazuje na odpovídající archivované zdroje.

```bash
python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_reverse_dependency_index.py -k 'keeps_prior_custom_schema_on_ambiguous_config or reports_partial_for_independently_active_replay or readable-deactivation'
python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_reverse_dependency_index.py -k 'jvm_publication and not actual_javac'
python -B -m pytest -o "pythonpath=$PYTHONPATH" --assert=plain -q -p no:cacheprovider --tb=short tests/test_flyway.py tests/test_graph_publication_concurrency.py
KGMAKER_REQUIRE_WORKERS=1 python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short --basetemp "$proof/pytest" --junitxml "$proof/native.xml" "${cases[@]}"
git diff --cached --check
```

## Krok 5 — dokumentace a stav dodání

`T003-S10-W02-AC04`. T052 eviduje nezávislé `APPROVE` rolí `correctness` a `steelman` pro soukromý zdrojový strom. SHA-256 záznamu schválení je `47bb14aae19c214b131b1dcbe60956b981763247d99780d4e730fb55cff254a4`. Úplná sada, nativní ověření výsledné integrace a review konkrétního PR podle T045 jsou pro tento doklad `NOT_RUN`. Stav dodání opravy se odvozuje od výsledného PR a jeho přesné integrace. [Completion workflow T052](../tasks/52_addCompletionOrchestrator.md) · [Review PR T045](../tasks/45_addCodeReviewAgent.md) · [Acceptance inventář](../acceptance-inventory.md) · [Stav produkční analýzy](../production-analysis-progress.md)

```bash
kgmaker inspect code --root ./service --format json
kgmaker impact --root ./service --evidence-only --format json src/main/resources/db/migration/V1__account.sql
```

Podporované konfigurace a podmínky čtecího dopadu popisuje dokumentace. [README](../../README.md) · [JVM inspekce](../compiler-inspection.md#flyway-důkaz-při-lokální-jvm-publikaci) · [Flyway důkazy](../flyway-workspace-proofs.md#flyway-schema-reconstruction) · [Selektivní dopad](../stage-content-cache.md#selektivní-dopad-změn)
