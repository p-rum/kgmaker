# Obsahová identita implicitní Flyway cache ve workspace

5. prosince 2026. Dílčí oprava [T003-S10-W02](../tasks/T003-S10-02-reverseDependencyIndexes.md), kroky S01–S05 a AC01–AC04. Příprava dokumentace používá zveřejněný head [#233](https://github.com/p-rum/kgmaker/pull/233) `7e021487afe7a1f0eb6fc3480f00df44661acd53`. Přípravné běhy pracovaly na obsahově shodných výchozích zdrojích ve stromu `a1f7f9f8bfe6f839a0152fdf0cdefe35dec3a2fa` nad přijatým #232 `5a45aa6ca824aaea6e86bd9378167cae5703aae7`.

## S01 a S03 — implicitní plán a ochrana zápisu (AC01, AC03)

Výchozí Flyway replay může při rekurzivním průchodu najít migraci v `src/main/resources/db/migration/build`, kterou obecný zdrojový inventář kvůli adresáři `build` vynechává. Změnu jejího obsahu teplá cache dříve nezachytila. Veřejný `status --workspace` hlásil aktuální stav a `update --workspace` ponechal původní FK důkaz. Studený `scan --workspace` se stejnými zdroji už načetl novou vazbu.

Workspace nyní před vyhledáním v cache zachytí místní Flyway plán. Aktivace dál vychází z výchozího migračního adresáře nebo rozpoznaného nastavení Flyway v čitelné lokální konfiguraci, například `application.properties`. Aktivní místní plán přispívá vlastním otiskem i vedle nezávislého streamu výslovně zadaného v manifestu workspace. Nová projekce replayuje zachycený plán s dosavadními volbami `capture_table_renames=True` a `_named_fk_columns=False`.

Kontrola před přijetím workspace snapshotu znovu ověří místní plán i jeho aktivaci. Zjištěný drift plánu nebo nesouhlas migračních bajtů při replayi vrátí exit 3 před uložením nové workspace cache. Obyčejná I/O chyba při počátečním čtení nebo replayi dál prochází existující diagnostikou s kódem 1. Kód 3 má zjištěná změna nebo ztráta vstupu při závěrečném ověření. Ochrana revize při pozdější výměně federovaného grafu má stejný rozsah. [Implementace](../../src/kgmaker/workspace.py) · [Předchozí výslovný kontrakt](248_bindExplicitWorkspaceFlywayInputs.md).

## S02 — kompatibilita (AC02)

Repozitář bez aktivního místního replaye zachová původní klíč cache. Starší cache pod tímto klíčem může obsahovat důkaz z dřívějšího implicitního replaye. Stačí odstranit celou výchozí cestu, pokud její migrace ležely mimo běžný inventář zdrojů. Nová disková položka nese v payloadu doklad o ověření místního replaye zahrnutý do dosavadního kontrolního součtu. Položka bez dokladu se přepočítá, `status` na disk nepíše. Úspěšný zapisující příkaz uloží ověřený záznam k aktuálnímu klíči a další běhy jej mohou použít. Verze cache a formáty manifestu i grafu zůstávají stejné. U aktivního plánu změna klíče vyvolá nový replay vedle dřívějšího záznamu. Workspace dál čte lokální Git metadata a replay zůstává offline. [Návod pro workspace](../flyway-workspace-proofs.md#workspace-manifest).

## S04 — veřejné a regresní ověření (AC01–AC03)

Cílená sada porovnává výchozí umístění, konfiguraci aplikace a souběh s nezávislým výslovným streamem. Čtvrtý případ změní migraci během sestavování workspace snapshotu a ověří odmítnutí i nezměněný uložený graf a cache. Samostatná veřejná disková sonda po opravě naměřila v pořadí `0, 0, 2, 0, 0, 0` pro původní seed, opravený seed, warm status, warm update, cold scan a stabilní status. Warm a cold mají stejný nový typovaný FK důkaz. Změněný repozitář má nový klíč cache a původní obecný otisk zdrojů. Nezávislý repozitář bez místního replaye má po opravě přesně původní klíč. [Cílené testy](../../tests/test_workspace.py).

| Přípravná kontrola v Cloud Environment | Raw kód | Výsledek bez SKIP | SHA-256 dokladu |
| --- | ---: | --- | --- |
| Čtyři nové případy na původním produkčním kódu | 1 | 4 FAIL | `aab2e682df02d5385e0e2ee71257fc870fa3c6a83833a757048d87f270ce9dd2` |
| Stejné případy po opravě | 0 | 4 PASS | `3f6c60118876f0e3eea890f7ca6e9dce606b5af4349163914e51cda205702799` |
| Workspace a Flyway | 0 | 40 PASS | `b994edbaadaa947d44742ef724219e24f72d099433b097209d23fc1a2bf3d03a` |
| Dosavadní offline kontroly compiler cache, hooku a dopadu | 0 | 20 PASS | `43e3e7713ebc11aeed52624c3a7e5a76dd336e3325e068dc798bf45d95857826` |
| Opravená veřejná disková sonda | 0 | shoda FK a zachovaný klíč neaktivního repozitáře | `c52d24a4b9e98c2185f0879d6f17f257008930efa95170e65d743a767e7d4145` |

Následná kompatibilitní sonda vytvořila skutečnou starší cache na přijatém #233
`5708988fa89db590bf3ca8d5f8e0c994cce32be1` a odstranila výchozí migrační adresář.
První návrh Change249 vrátil z teplé cache dva staré implicitní FK. Upravený
návrh hlásí neaktuální graf, zachová při `status` uložené bajty i časy změny
a při `update` získá stejný graf jako studený `scan`. Všechna ID položek
cache i výslovný FK zůstala shodná. U repozitáře bez replaye se při prvním
zápisu změnil pouze čas sestavení a doklad v payloadu. Test ověřil další
čtení ověřených diskových záznamů bez opětovné analýzy repozitáře.

| Kontrola následné kompatibility v Cloud Environment | Raw kód | Výsledek bez SKIP | SHA-256 dokladu |
| --- | ---: | --- | --- |
| Nové případy na prvním návrhu Change249 | 1 | 2 FAIL | `3fd19db252c5fd737ab80dbde0723aa6d790d32aed0749ceb8c2027266aaafba` |
| Všechny cílené implicitní případy s opravou | 0 | 6 PASS | `2af9a50414e7aab92b5355604478088c4c197279a0b263fb21c05321a3497b29` |
| Workspace a Flyway s opravou | 0 | 42 PASS | `5b69b5de0d96711da383eb976872aa57817eaca05b813babfae207c9e91313e6` |
| Doprovodné offline kontroly s opravou | 0 | 20 PASS | `5b80c0ba28b5957da3c47672e70d890fd16301f2c4f732340334cd5df3102e62` |
| Disková sonda prvního návrhu | 1 | CLI `0, 0, 0, 0, 0`, rozdílné grafy | `4fb2f097db598a306c6d453046470f920000ea2ce5cf6a9b208acf78bff77758` |
| Disková sonda s opravou | 0 | CLI `0, 2, 0, 0, 0`, shodné grafy | `be2c0a20c0d75c1292d013df36eaf1482b929d0516c7cc4e094fb51bf80c3b81` |

```sh
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_workspace.py -k rebuilds_legacy_cache
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_workspace.py -k implicit_workspace_flyway
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_workspace.py tests/test_flyway.py
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  tests/test_graph_provider.py \
  tests/test_scanner.py::ScannerTests::test_hook_emits_session_context_json \
  tests/test_production_scope.py::ProductionScopeTests::test_bc01_existing_build_scan_and_hook_never_launch_project_tools \
  tests/test_reverse_dependency_index.py::test_public_impact_uses_verified_raw_flyway_owner_history \
  tests/test_reverse_dependency_index.py::test_flyway_cli_rejects_unstable_captured_migration
kgmaker status --root ./coordinator --workspace ./workspace.json
kgmaker update --root ./coordinator --workspace ./workspace.json
```

## S05 — návody a meze (AC04)

Při přípravě měly úplná sada, nativní kontrola, testy přesné zveřejněné revize této implicitní změny, formální review a ověření merge stav `NOT_RUN`. W02 a W02-AC01 zůstávají `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`. Návody a příklady používají stávající veřejné příkazy. Registr zadání a instalované instrukce tuto opravu již pokrývají svými existujícími odkazy a kontrakty. [README](../../README.md) · [Flyway](../flyway-workspace-proofs.md#workspace-manifest) · [Cache a příkazy](../stage-content-cache.md#selektivní-dopad-změn) · [Acceptance](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) · [Stav](../production-analysis-progress.md).
