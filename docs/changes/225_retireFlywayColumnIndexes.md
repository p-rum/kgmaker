# Vyřazení doložených Flyway indexů po odstranění sloupce

## Vymezený krok T003-S10-W02

**T003-S10-W02-AC01, AC02, AC03 a AC04**. Výchozí zdroj `7f56be802cb28ad56898c87c9a15c3595f0d62f2`. Work package je stále `MERGED / PARTIAL`. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) · [Nadřazený T003-S10](../tasks/3_finishProductionAnalysis.md#L166) · [T003-AC10](../tasks/3_finishProductionAnalysis.md#L176)

Offline rekonstrukce po `DROP COLUMN` dříve vracela `COMPLETE` se stále
aktivním indexem odkazujícím na již vyřazený sloupec. Chybný uzel a hrana
`contains_index` zůstaly v následném scanu. Workspace cache mohla stejný
dřívější výsledek převzít při shodných bajtech zdroje.

V `schema_replay.py` získá jednoduchý index s explicitním seznamem sloupců
interní vazbu ID tabulky, indexu a sloupců z právě aktivní inkarnace. Replay
vyřadí jen indexy se shodným vlastníkem a členstvím odstraňovaného sloupce.
Přejmenování přenáší tuto vazbu díky stabilní identitě. Nové inkarnace mají
vlastní vazbu. Vyřazení použije existující historii `DROPPED` a doklad stejné
DDL operace. Když je vztah neprůhledného indexu téže tabulky neověřitelný,
replay vrací `PARTIAL` s jeho jménem a obnoví celý stav před příkazem včetně
interních vazeb. Výraz, `INCLUDE`, částečný index, opclass, řazení nebo
starší snapshot bez členské vazby představuje takovou hranici.

Checkpoint obnovuje soukromé vazby z ověřeného prefixu. Starý tvar checkpointu
se dopočítá. Parser `postgres-ddl-5-index-column-lifecycle` vytváří nový klíč
workspace cache se stejnou strukturou uloženého artefaktu. Starší grafy
v1/v2/v3 lze číst a interní vazba se neukládá jako součást veřejných objektů
`schema inspect`. Záznamy ve výstupu mají status `MIGRATION_DERIVED`.

## Příklad

Ve Flyway migracích po vytvoření tabulky `customer` deklarujte
`CREATE INDEX ix ON customer(retired, id)` a později
`ALTER TABLE customer DROP COLUMN retired`. Výstup ukáže `ix` v `history`
jako `DROPPED`. Index založený pouze na `id` zůstane aktivní.

```bash
kgmaker schema inspect --root backend --target latest --format json
kgmaker scan --root backend --no-docs
```

`schema inspect` čte migrace bez spuštění aplikace nebo databáze.
`scan` výslovně obnoví aktivní graf v daném checkoutu. Čtecí `impact` používá
uloženou generaci dostupnou při volání. [Návod](../flyway-workspace-proofs.md#flyway-schema-reconstruction) · [Hranice dopadu](../stage-content-cache.md#selektivní-dopad-změn)

## Lokální ověření a rozsah

Na původním produkčním zdroji selhalo 11 nových případů s raw kódem 1.
Přímá CLI regrese dosáhla rozdílu v aktivních indexech. Opravený replay
bez posunu verze workspace cache měl 11 PASS / 0 SKIP, raw 0. Dodatečná
trvalá regrese nad platným uloženým klíčem parseru v4 před posunem verze
selhala s raw kódem 1 při shodě původního a očekávaného nového klíče.

```bash
python3 -m pytest --assert=plain -q -p no:cacheprovider tests/test_reverse_dependency_index.py -k 'test_flyway_drop_column'
python3 -m pytest --assert=plain -q -p no:cacheprovider tests/test_flyway.py tests/test_schema_compatibility.py tests/test_reverse_dependency_index.py tests/test_graph_provider.py tests/test_completion.py -k 'not test_actual and not test_malformed_stored_compiler_graph_keys_fail_closed_in_public_cli'
git diff --check
```

Konečný přípravný běh v Cloud Environment na CPythonu 3.13 zaznamenal
136 PASS / 0 SKIP a 38 nativních případů mimo tento výběr. Obnova z paměťových
checkpointů odpovídala studenému běhu. Starý checkpoint bez interní vazby se
odmítl. Uložený graf i jeho časy zůstaly stejné při čtecí kontrole dopadu.
Blokované změny sloupce se po výrazu či starším snapshotu vrátily po celém
příkazu. Kontrola pohledu zachovala soukromou vazbu pro následné opakování.

Samostatná sonda vytvořila platný diskový artefakt z přesného zdrojového
archivu `7f56be8` ve vlastním interpretu. Před posunem verze ho novější
zdroj se stejnou verzí parseru převzal bez rekonstrukce a vrátil původní chybný
index. Po posunu verze sonda doložila nový klíč, jeden nový offline replay,
pozdější načtení nové cache z disku bez replaye a stejné bajty i časy
původního artefaktu a fixture. Přechod skončil kódem 0.

V přípravné fázi mají přesný nativní běh JDK 21 s K1/K2, úplná standardní
sada, graf projektu, formální posudky a ověření integrační revize stav
`NOT_RUN`. Revalidace z čtecího reportu po odmazání migrace vlastní tabulky
zůstává samostatný krok. Podmínka W03 na `VERIFIED_IN_SCOPE` W02 dále platí.
[Návod](../flyway-workspace-proofs.md#flyway-schema-reconstruction) · [Kompatibilita](../schema-compatibility.md) · [Acceptance inventář](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) · [Stavová matice](../production-analysis-progress.md)

## Přenos W02-AC02 a W02-AC04 na sloučený základ

Integrační základ je `257c36edf1107b8795d29ab3882df048e842adfc` po sloučení
T052. Oba zdrojové soubory z přípravného běhu se přenesly bajtově shodné.
Dokumentace zachovává doložené výsledky W02 do tohoto základu. Přímých
87 úspěšných testů sloučeného T052 se vztahuje k předávání práce.
[Sloučený T052](https://github.com/p-rum/kgmaker/pull/208) · [Záznam T052](224_refreshStaleImplementationHandoff.md)

Při přenosu prošel `git diff --cached --check` a
`kgmaker completion plan --jobs 32` skončil kódem 0. Všech 135 položek
i pořadí 32 akcí se shodují se sloučeným základem. Přísná závislost W03
a blokery T044 platí dál. Přesný nativní a úplný běh, regenerace grafu a
formální posudky jsou samostatné kontroly této integrační revize.
