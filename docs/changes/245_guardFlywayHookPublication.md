# Ochrana Flyway grafu při startu Copilotu

Přípravné ověření dílčí opravy T003-S10-W02 proběhlo nad přijatým main
`a4fa44eae26b1131629877ded91e77ef92182fb4` po #228.
W02 a W02-AC01 zůstávají `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) · [Podmínka W03](../tasks/T003-S10-03-negativeLookupInvalidation.md)

## Krok 1 — původní chování

T003-S10-W02-AC01, AC03 a T003-AC10. Lokální `hook-context` na výchozím
zdroji obnovil graf s kódem 0 a předal bootstrap i po změně migrace mezi
zachycením a zápisem. Zapsaný raw otisk odpovídal starým bajtům, přestože
migrace už na disku měla nový obsah. Po poškození předchozí konfigurace
vlastního umístění přepsal graf a čtyři typované vazby cizích klíčů zmizely.
Poškození zahrnovalo NUL v `application.properties`, chybu syntaxe TOML
a hodnotu `flyway`, která v TOML netvoří tabulku.
[Předchozí ochrana pro scan, build a update](241_guardLocalFlywayScanPublication.md)

## Krok 2 — společná ochrana zápisu

T003-S10-W02-AC01 až AC03. Zapisující místní hook zachytí tentýž plán
Flyway jako `scan` a předá ho běžné offline projekci. Ve stávající
kontrole před výměnou výstupů se ověří plán, dostupnost konfigurace a
bajty migrací. U revize s doloženým replayem může nedostupná konfigurace
zastavit i implicitní přechod na výchozí umístění, pokud by z něj zmizela
dříve uložená vlastní migrace. Čitelný výslovný výběr, čitelná deaktivace
a použitelný výchozí `PARTIAL` replay mohou publikovat.

Při přeskočené obnově hook zachová poslední platnou generaci, vrátí
`{}` s kódem 0 a vypíše důvod na stderr. Změna před prvním nahrazením
ponechá bajty i časy všech tří výstupů. Změna po prvním nahrazení
použije stávající rollback. Obnovený výstup může dostat nový mtime.
Grafové schéma, čtecí API, manifest a workspace nemění kontrakt.
Příkaz nevyžaduje spuštění workeru, buildu, migrací nebo připojení k síti.
[Lokální dispatcher](../../src/kgmaker/cli.py) · [Ověření vstupů](../../src/kgmaker/inspection.py)

## Krok 3 — offline ověření a meze

T003-S10-W02-AC04. Veřejný dispatcher pracoval s reálnou diskovou
fixture a zákazem implicitních procesů. Samostatná sonda zakázala
také otevření socketu. Na opraveném zdroji všech pět odmítnutých
obnov ponechalo původní revizi, bajty výstupů a čtyři typované FK
vazby. Pozdní odmítnutí obnovilo bajty už nahrazeného diagramu.
Stabilní opakování uložilo nový raw otisk a ponechalo nezávislé vztahy.
Doprovodné kontroly ověřily výslovnou volbu default umístění, studený
i předchozí výchozí `PARTIAL` replay a zachování compiler vrstvy.
[Regrese](../../tests/test_graph_publication_concurrency.py)

| Kontrola v Cloud Environment | Raw exit | Výsledek | SHA-256 záznamu |
| --- | ---: | --- | --- |
| Přesný #228, nové testy bez opravy | 1 | 5 FAIL, 3 PASS, 37 mimo výběr | c794334a46abd36feebdee8e689dfd7da000726f2afe3dac2015402596411747 |
| Stejné cílené testy po opravě | 0 | 8 PASS, 0 SKIP, 37 mimo výběr | e4f3e11b12747ed76f7ea791069f8111a65ec5dcddbddf4ded114649a07df9a2 |
| Publikace grafu a Flyway | 0 | 58 PASS, 0 SKIP | ba62a8b48d7aa670f7a10deb2737fe92239c84d62d49c4668496c25500ecf404 |
| Další offline kontroly hooku, dopadu a compiler cache | 0 | 20 PASS, 0 SKIP, 205 mimo výběr | dfc1164645fa2e9ecc0c5bc1dd006009b81b340392694bffb4ae3b7db79f2633 |
| Samostatná disková sonda před opravou a po ní | 0, 0 | Prokázaný původní přepis a zachování poslední generace po opravě | a9cf1094e73dac9d3756830985d0726cd712c5b98bc66989dc10e7139822d069 · 766d98d2c979a76017b75ea7675981208fc458cabe15126cf2d643bfa4d4c14c |

~~~bash
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  tests/test_graph_publication_concurrency.py -k test_hook_flyway_publication
kgmaker hook-context --root ./service --token-budget 500
~~~

Přípravný doklad z 2026-12-05 eviduje úplnou sadu, nativní compiler
matici, review zveřejněné revize a přímé ověření integrace jako `NOT_RUN`.
[Použití hooku](../../README.md) · [Flyway](../flyway-workspace-proofs.md#flyway-schema-reconstruction) · [Inventář](../acceptance-inventory.md) · [Stav analýzy](../production-analysis-progress.md)
