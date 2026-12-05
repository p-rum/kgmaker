# Ochrana lokálního zápisu Flyway při změně vstupů

Dílčí oprava T003-S10-W02 nad přijatým main
`dbc522dad289d9b4fe3241d6b901b2abcd9702ce`.
W02 a W02-AC01 zůstávají `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) · [Podmínka W03](../tasks/T003-S10-03-negativeLookupInvalidation.md)

## Krok 1 — nesoulad mezi čtecím dopadem a zápisem

T003-S10-W02-AC01 a T003-AC10. Převod dříve zachycené migrace vlastníka
z LF na CRLF nechal v čtecím příkazu prázdné `changed_sources` a vrátil
dva důvody `RECHECK` pro zákaznickou větev. Na výchozím zdroji mezitím
změněná migrace prošla příkazem update s kódem 0. Uložený raw otisk
byl už při zápisu zastaralý. Druhá cesta ztratila čtyři typované FK
hrany po jediném bajtu NUL v původní konfiguraci vlastního umístění.
SHA-256 původní veřejné sondy je
000cf04c905f866990ad68da3780765c3c867376704669e8158dabed9ec636d3.
[Předchozí čtecí doklad](237_recheckRawFlywayOwnerChanges.md)

Předběžná nezávislá kontrola navíc reprodukovala raw kód 0 pro místní
`build`, když chyba syntaxe v `flyway.toml` způsobila implicitní přechod
z vlastního umístění na existující výchozí migrace. Dva předchozí doklady
FK zmizely. SHA-256 sondy je
`a01ba06c94179bbe6772c1bbf2ddc647b8187cccd002b7fc0c4ba4d12d0ec477`.

Další předběžné review reprodukovalo stejnou ztrátu i pro čitelný TOML
s hodnotou `flyway = 42`, s výchozími migracemi i bez nich. SHA-256
dřívější sondy je `9f64f6e28522efb12c4c1e170fa04fdf23f1bf6320cce635b86a2d52d4fb9a1d`.

## Krok 2 — ochrana existujícího zápisu

T003-S10-W02-AC01, AC02 a AC03. Zapisující místní scan, build a update
zachytí plán Flyway a ověří autoritu dosavadní revize. Sestaví schéma ze
zachyceného plánu a porovnají vstupy ve stávající kontrole před
nahrazením výstupů. Změněné nebo nedostupné vstupy vrátí kód 3 a
diagnostiku Flyway. Nejednoznačná konfigurace bez čitelného plánu
nepřepíše předchozí doložený replay. Čitelná deaktivace, projekt bez
aktivace a stabilní částečný replay projdou.
Místní CLI při zachycení vstupů a před nahrazením výstupů považuje
hodnotu `flyway`, která v `flyway.toml` netvoří tabulku, za nedostupnou
deklaraci. Používá stávající diagnostiku a raw otisk vstupu. Čitelný
soubor bez deklarace a prázdná tabulka umožňují deaktivační zápis.
Ochrana při chybě syntaxe nebo neplatném tvaru odmítne implicitní
výchozí plán, pokud by vynechal cestu migrace mimo výchozí umístění.
Cestu musí doložit uložený uzel migrace a odpovídající místní databázový
realm se shodným otiskem konfigurace v téže revizi. Čitelný výslovný výběr
výchozího umístění i použitelný výchozí `PARTIAL` replay jsou přípustné.
[Klasifikace TOML](../../src/kgmaker/flyway.py)
[Dispatcher a zápis](../../src/kgmaker/cli.py) · [Projekce](../../src/kgmaker/feature.py) · [Použité stráže](../../src/kgmaker/inspection.py) · [Doklad předchozí migrace](../../src/kgmaker/schema_replay.py)

Formát v1/v2/v3 a dosavadní transakce grafu i volitelných výstupů
Confluence mají stejný kontrakt. Při odmítnutí před prvním nahrazením
se shodují bajty, mtime i revize. Při pozdějším odmítnutí zachová
dosavadní rollback také bajty výstupů. Již nahrazený a obnovený
výstup může dostat nový mtime. Čtecí projekce, hook, manifestové
příkazy a workspace používají své dosavadní trasy. W04 a W05 mají
samostatná zadání. [Lokální Flyway](../flyway-workspace-proofs.md#flyway-schema-reconstruction)

## Krok 3 — výsledky a použití

T003-S10-W02-AC04. Testy používají veřejný dispatcher s malou
diskovou fixture a zákazem implicitních procesů. Pokrývají časnou
i pozdní změnu, zachování nezávislé větve FK i výstupů Confluence,
stabilní opakování, čitelnou deaktivaci a stabilní `PARTIAL`. Nové
případy `build` zahrnují poškozený TOML, opravu konfigurace, čitelné
vypnutí, prázdnou tabulku, smazání i čitelný výslovný výběr výchozího
umístění. Číselná a řetězcová hodnota místo tabulky jsou otestované
s dostupným výchozím umístěním i bez něj. Doprovodné testy zahrnují
dosavadní chování místní JVM inspekce s obyčejnou nebo částečnou konfigurací.
[Regrese](../../tests/test_graph_publication_concurrency.py)

| Kontrola | Raw exit | Výsledek | SHA-256 dokladu |
| --- | ---: | --- | --- |
| Regrese před opravou na výchozím zdroji | 1 | 5 FAIL, 1 PASS, 18 mimo výběr | 8e811bafa61bee4d1a05ab31f055e2c4bc13a6cd8ed1b3d74f4dcfb9b906f9e8 |
| Nové případy na předchozí přípravné opravě | 1 | 1 FAIL, 5 PASS, 24 mimo výběr | e0134eeec66182f3797c6237204b2facb85090bae857cbd5ce0f1cc7b5a13eaa |
| Neplatný tvar TOML na předchozí přípravné opravě | 1 | 4 FAIL, 9 PASS, 24 mimo výběr | 097f3b07131ab565b19d15e3f84c3e143dded7a9ed6b8c165d8a48946f18f209 |
| Publikace grafu a Flyway po opravě | 0 | 50 PASS, 0 SKIP | 9b155bea43e326f07c17bad05ea0981e5acbc6766dbe4e9ab9d13966dcede60c |
| Čtecí dopad, grafové důkazy a konfigurace JVM | 0 | 23 PASS, 0 SKIP, 167 mimo výběr | 59176c8a5d07525f6ecde5ceb09cd6ca43a1687e68f8658def1ffb634d4e08e4 |
| Samostatná veřejná offline sonda na opraveném zdroji | 0 | pozdní zápis raw 3, stabilní opakování raw 0, nejednoznačná konfigurace raw 3, čitelná deaktivace raw 0 pro scan i update | c963e6710b0860942080a5a47ee14fda86201beccb68d656c1a062d137d49ecb |
| Opakování nezávislé sondy fallbacku na opravě | 0 | poškozený TOML raw 3, 2 FK zachovány, čitelné vypnutí a smazání raw 0 | 032412fc20c92ff958227b868f6eb7db086937608ae23f9b46b728a82f34d1ac |
| Opakování sondy neplatného tvaru TOML | 0 | dva případy raw 3, 2 FK a předchozí generace zachovány, čitelná deaktivace a smazání raw 0 | babdf21c41fb74f26554ae1f9d6b3756f5512394e3acc5aad832fe74373148eb |

Běhy v Cloud Environment použily `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`
a import z přesné kopie zkoušeného zdroje.

~~~bash
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_graph_publication_concurrency.py -k 'test_local_flyway_publication'
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_graph_publication_concurrency.py -k 'test_local_flyway_build'
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_graph_publication_concurrency.py tests/test_flyway.py
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_reverse_dependency_index.py tests/test_graph_provider.py -k 'public_impact_uses_verified_raw_flyway_owner_history or flyway_publication or flyway_proof or graph_provider or jvm_publication_accepts_ordinary_configs_without_activated_flyway or jvm_publication_reports_partial_for_independently_active_replay'
~~~

~~~bash
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V1__owners.sql
kgmaker update --root ./service
~~~

Pokud update vrátí kód 3, ponechte poslední generaci a po ustálení
vstupů příkaz zopakujte. V dokladu přípravy z 2026-12-05 mají úplná sada, nativní
compiler matice, nezávislé review výsledné revize a ověření integrace
stav `NOT_RUN`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[README](../../README.md) · [Acceptance inventář](../acceptance-inventory.md) · [Stav analýzy](../production-analysis-progress.md)

## Ověření kandidáta 2026-12-05

Úplná sada původní revize PR #226 `9a79b8f3c546fbf6215647700ddd2e6a8243563c`
skončila raw kódem 1. Výsledek byl 3012 PASS, 1411 SKIP, 1 očekávaný XFAIL
a 2 FAIL. Selhaly původní případy `cold` a `warm` testu
`test_flyway_replay_stops_before_unstable_migration_capture`.
SHA-256 úplného JUnit je `164a69fd584483cfa3d7ad412f2d75e3f7e80c9a95cd7e9c9e3c5641d9814f29`.

Původní test měnil migraci uvnitř plánovače rekonstrukce. Zabezpečený
`scan` předává rekonstrukci už zachycený plán. Testy nyní zkoušejí
obě cesty. Původní případy ověří v paměti bezpečný částečný prefix
bez zápisu. Pro zkoušku čtecího dopadu uloží částečnou fixture
výslovně. Zachovávají kontrolu opakovaného použití checkpointů.
Nové případy `cold` a `warm` mění V3 po skutečném zachycení plánu
příkazem `scan` nebo `update`. Oba ověřují kód 3, zachování výstupů
a případné předchozí revize, nulové implicitní procesy a úspěšný
zápis po obnovení stabilního vstupu. [Testy](../../tests/test_reverse_dependency_index.py)

| Kontrola | Raw exit | Výsledek | SHA-256 JUnit |
| --- | ---: | --- | --- |
| Opakování původních případů na publikované revizi | 1 | 2 FAIL, 177 mimo výběr | f431db2aa59291d73e55df1bb2be59e3e7c67bb80e95a07fc7c78cdd676db88a |
| Čtecí prefix a zápis CLI po opravě testů | 0 | 4 PASS, 0 SKIP, 177 mimo výběr | 7ff9dc98304470a1df60f49c933d5c928131354ade31c475ec892fdf52589391 |
| Grafová publikace a Flyway | 0 | 50 PASS, 0 SKIP | 2ffc9b336c7dd0d8db58ef361c5876322166a940b5e4290b1ec0743756b91a54 |
| Doprovodné čtecí a grafové případy | 0 | 23 PASS, 0 SKIP, 169 mimo výběr | e7a6e1d367d68da88584b9eddc37767b5ac834df789719c43e8b21791fdc5dfe |

~~~bash
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short tests/test_reverse_dependency_index.py -k 'test_flyway_replay_stops_before_unstable_migration_capture or test_flyway_cli_rejects_unstable_captured_migration'
~~~

Úplný běh a nezávislé review opravené revize měly v tomto záznamu
stav `NOT_RUN`. W02 a W02-AC01 zůstávají `PARTIAL`.
