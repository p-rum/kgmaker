# Skilly KGMakeru v cílovém projektu

`kgmaker init --root /cesta/k/projektu` instaluje devatenáct samostatných skillů do
`.agents/skills/`. Každý obsahuje `SKILL.md` s name/description; podrobné kontrakty
pro semantic, data audit a testgen jsou v jeho `references/`. Tyto soubory jsou
součástí distribuce, nepotřebují checkout ani vývojovou dokumentaci KGMakeru.
Dodávka: [T050](tasks/50_addTargetProjectSkills.md), [change117](changes/117_addTargetProjectSkills.md).

| Skill | Kdy jej použít | Příklad požadavku agentovi |
|---|---|---|
| `kgmaker-context` | Orientace ve zdrojích, architektura, dopad změny a rekognoskace před implementací | „Použij $kgmaker-context a najdi volající této služby; dolož zdroje.“ |
| `kgmaker-semantic` | Prvotní nebo inkrementální údržba doložených sémantických vazeb | „Použij $kgmaker-semantic pro změny oproti merge-base s origin/main.“ |
| `kgmaker-feature-analysis` | Posouzení požadavku, návrh změn a otevřených otázek bez implementace | „Použij $kgmaker-feature-analysis pro requirements/exposure.md.“ |
| `kgmaker-data-audit` | Audit požadovaných vstupů a business nejasností ze schválených lokálních zdrojů | „Použij $kgmaker-data-audit a ověř podklady k tomuto požadavku.“ |
| `kgmaker-testgen` | Návrhy testů existující funkcionality, syntetických dat a volitelný export | „Použij $kgmaker-testgen pro src/calculator.py; zatím jen návrh.“ |
| `kgmaker-excel-migration` | Statická analýza zadaných sešitů, ověřený Kotlin/JVM plán a Jira CSV | „Použij $kgmaker-excel-migration pro Fakturace.xlsm a závislost Sazby.xlsx.“ |
| `kgmaker-kotlin-concurrency` | Návrh a audit thread safety, sync/async, coroutines, Spring, transakce a multi-pod | „Použij $kgmaker-kotlin-concurrency a prověř souběh této služby.“ |
| `kgmaker-task-analysis` | Analýza zadání, varianty, odpovědi a blokující discovery úkoly, volitelný rozpad implementace | „Použij $kgmaker-task-analysis a připrav analýzu tohoto požadavku.“ |
| `kgmaker-fx-architecture` | RTDS-first audit, návrh a inkrementální implementace FX lístku | „Použij $kgmaker-fx-architecture, nejdřív prověř RTDS klienta a failover.“ |

Pro popisky z výslovně dodaného ProcessView požádej o `$kgmaker-context`.
Skill vede přes citovaný návrh, validaci, případné výslovně vyžádané uložení
a záznam rozhodnutí odpovědné osoby. Souborové příkazy vyžadují POSIX.
Nezměněnou spravovanou instalaci po aktualizaci balíčku obnoví `kgmaker upgrade`. [Postup a ověření T040](changes/238_addAgentProcessInstructions.md).

## Instalace a použití

Po instalaci Python balíčku spusť v cílovém projektu:

```bash
kgmaker init
# Samostatná explicitní příprava/obnova strukturálního grafu:
kgmaker scan
kgmaker status
kgmaker query "calculator"
```

`init` vrací vytvořené cesty; samotná instalace nevytváří graf ani nespouští
aplikaci, instalaci závislostí, compiler worker, migraci nebo testy. `scan` skilly
neinstaluje. Při práci s existujícím compiler indexem nejprve ověř status a zdroje;
neobnovuj index jen kvůli přečtení compiler dat. Zastaralý graf lze při čistě
informační otázce použít jako vodítko a závěry ověřit přímo ve zdroji.

Automatické objevení `.agents/skills/`, reload i syntaxe `$skill` závisejí na
hostiteli. Pokud je nenabízí, zadej například:
„Otevři `.agents/skills/kgmaker-data-audit/SKILL.md` a postupuj podle něj pro tento
požadavek.“ Skills nevyžadují custom-agent delegaci, registraci služby ani modelové
API. Konkrétní Copilot/Codex/Junie discovery a odpovědi modelů zatím nemají živé
ověření; lokální testy dokazují soubory a nástrojové kontrakty, nikoli hostitele.

Excel skill funguje bez grafu. Používá statické CLI a Java worker, makra nikdy nespouští. [Workflow migrace Excelu](excel-migration.md#jeden-pokyn-pro-copilot)

### ID entity pro impact

Místní `query` vypisuje deklarace, jejich umístění a dostupné signatury. Pro
směrový dopad vyhledej v aktuálním uloženém `.kgmaker/graph.json` odpovídající
uzel v `nodes` a použij jeho přesné `id`. Shodu ověř podle cesty, řádku,
signatury a zvoleného compiler kontextu. Při chybějícím či nejednoznačném ID
ověř vodítka ve zdroji a uveď omezení.

```bash
kgmaker query --scope production "calculator"
kgmaker impact --scope production --entity "$ENTITY_ID" --include-data-flow --format json
```

Dosaď do `ENTITY_ID` vybrané ID. Ve workspace nastav `WORKSPACE` na zvolený
manifest a ověř uložený graf příkazem `kgmaker status --workspace "$WORKSPACE"`
z koordinátoru nebo jej urči pomocí `--root`. Dotaz i dopad nad tímto
manifestem fungují i bez uloženého grafu koordinátoru. Pro `impact` vezmi
`id` odpovídající položky `AS_IS` z `matches` v odpovědi `query --workspace`
a zachovej stejný manifest, rozsah a případný `--context` · [Záznam ověření](changes/281_guideContextSkillEntityLookup.md).

## Údržba a ochrana existujících souborů

Opakovaný běžný `init` zachovává existující obsah i mtime. Po aktualizaci Python
balíčku spusť `kgmaker upgrade`: obnoví nezměněné skilly, reference, agenty i další
inicializační soubory na instalovanou verzi. Místní změny blokují celý plán;
`--dry-run` ho vypíše bez zápisu a explicitní `--force` zahodí změny spravovaných
souborů. Cizí soubory zachované při init upgrade nepřebírá.

`kgmaker uninstall` odstraní projektovou integraci a celý `.kgmaker/` s daty.
Oba příkazy podporují `--root`. Manifest vlastnictví, migraci starších instalací,
rollback i limity popisuje [návod](project-installation.md).
[Záznam T053](changes/170_manageProjectInstallation.md). Úplné hostitelské profily
T049 zůstávají samostatným rozsahem.

## Hranice jednotlivých workflow

Instrukce respektují pravidla cílového projektu a neobsahují povinnosti vytvářet
české KGMaker change notes, používat jeho Task ID či jeho release agenta.
Distribuované Copilot a Junie instrukce používají pravidla cílového projektu.
U běžné lokální úpravy volí ověření podle dopadu. U aktivní profilované úlohy
čtou původní požadavek a platný plán ze stejného task ID. Implementace i review
kontrolují skutečnou potřebu kompatibility. Novou deprecation v aplikačním kódu
odmítnou; výjimka se týká doložených veřejných kontraktů vyvíjené knihovny nebo
frameworku s nutným přechodným obdobím.
Skills samy neudělují oprávnění ke commitu, pushi, publikaci či přístupu ke službám
a nepředstavují technický sandbox hostitelského shellu.
[Rozsah a ověření](changes/258_repairTargetAgentQuality.md).

Semantic patch je vázán na aktuální `update_id`; feature kandidát na packet,
revision a requirement hash; testgen návrh na svůj packet. Zastaralé závěry je
nutné znovu posoudit, nestačí změnit ID. Feature/data audit nesmí měnit AS_IS
graf přes semantic apply. `data-check` vrací obálku: kandidátem pro validate/apply
je její `candidate`, nikoli celá odpověď. Exit 4 znamená validní neúplný výsledek,
nikoli runtime úspěch. Statická vazba ani Flyway replay nejsou důkaz naplněných dat.

Testgen návrh, export a spuštění testů jsou tři různé operace. Exportuj až na
požadavek zápisu testů, potom použij existující projektový runner v povoleném
rozsahu. Výsledek bez skutečného běhu zůstává NOT_RUN; chybějící toolchain je
SKIP/blocked. Přehled CLI je přímo v instalovaných skillech a v `kgmaker --help`.

## Zdroj templates a ověření

Zdroj je `src/kgmaker/skills.py`. Checkout KGMakeru nemá aktivní cílové skilly.
`python -m pytest -q tests/test_skills.py` ověřuje vygenerovaný obsah a relativní
reference v dočasném cílovém projektu. Excel skill instaluje `init` nebo `upgrade`
do cílového projektu. Parita nevyžaduje vlastní instalaci.
Nespouštěj init nad checkoutem KGMakeru. [Změna T049-S08](changes/169_removeRepositorySelfUse.md).
Konkrétní příkazy, výsledky a neprovedené kontroly jsou v [change117](changes/117_addTargetProjectSkills.md).

## Návaznost analýzy, implementace a testů

Skill kgmaker-context a distribuované workflow role odkazují na
[konfigurovatelné projektové workflows](project-workflows.md). `task add --workflow`
volí greenfield/existing-feature/bugfix nebo projektový profil; task context předává
konkrétní instrukce role a povinné validace. Samostatné audity používají dosavadní
feature/data-check a testy existujícího kódu testgen, bez umělých implementačních
fází. Aktualizované templates i spravované kopie: [change118](changes/118_connectProjectWorkflows.md).


## Kotlin concurrency (T059)
Po aktualizaci balíčku použij `kgmaker upgrade`, v novém projektu `kgmaker init`.
Požádej agenta o `$kgmaker-kotlin-concurrency`, nebo otevři
`.agents/skills/kgmaker-kotlin-concurrency/SKILL.md`. Skill vede přes mapu
execution kontextů a sdíleného stavu, invarianty, transakce, coroutines,
Spring executory, Kafka, multi-pod fencing a testy souběhu. Nepředpokládá
automatickou migraci na async nebo reactive. Jde o instrukce hostitele,
nikoli automatický runtime analyzátor či důkaz thread safety.

## FX architektura (T057)
Po aktualizaci balíčku použij `kgmaker upgrade`, nebo v novém projektu `kgmaker init`.
Agent nejprve prověří existující RTDS integraci a doptá se na neznámé parametry.
Navrhne jediný lístek, konfigurovatelné host/port priority, failback z nouzového
hostu na libovolný obnovený primární host, marže, thresholdy, API a HA.
Další zdroje a lístky jsou odložené rozšíření. Skill není runtime RTDS klient.
Při nefunkční discovery otevři `.agents/skills/kgmaker-fx-architecture/SKILL.md`.

## Analýza zadání (T058)
Po aktualizaci balíčku použij `kgmaker upgrade`, v novém projektu `kgmaker init`.
Požádej agenta o `$kgmaker-task-analysis`, nebo otevři
`.agents/skills/kgmaker-task-analysis/SKILL.md`. Výstup je samostatná Markdown
analýza: původní zadání, evidence, všechny otázky a odpovědi, varianty s výhodami
i nevýhodami, podmíněné doporučení a blokující discovery úkoly s acceptance.
Volitelně obsahuje samostatné implementační balíčky a závislosti.
Používá existující feature a task workflow; žádný nový runtime příkaz ani
automatická implementace. Živý hostitel vyžaduje samostatné ověření.

## Adaptivní analýza a Rovo (T060)

Po aktualizaci balíčku spusť `kgmaker upgrade` v cílovém projektu. Pro nový projekt
použij `kgmaker init`. Rovo může používat samostatné soubory v
[examples/rovo/skills](../examples/rovo/skills/), zejména
[adaptivní analýzu](../examples/rovo/skills/kgmaker-preimplementation-analysis/SKILL.md)
a [formát předávky](../examples/rovo/skills/kgmaker-rovo-handoff/SKILL.md).
Dostupnost importu a nástrojů závisí na konfiguraci hostitele.

Požádej Rovo o jediný JSON snapshot v1 a ulož jej lokálně jako běžný soubor
UTF-8. Použij `python -m kgmaker.rovo_handoff analysis.json --item P1` se
skutečným ID, případně bez `--item` pro celý snapshot. Výstup zachovává položky
a jejich závislosti i evidenční odkazy a přidává blokery a kanonický digest.
Limit vstupu je 8 MiB a 50 000 explicitních referencí v obou polích odkazů.
Projekce zpracuje nejvýše 100 000 přenosů ID blokérů, včetně opakovaného šíření
přes různé závislosti, a zapíše nejvýše 16 MiB UTF-8 na standardní výstup.
Nadlimitní projekce skončí kódem 2 bez částečného JSON. Pro příliš velký výřez
vyber konkrétní menší položku. Celý vstup se strukturálně kontroluje i při `--item`.

Výstup označuje externí evidenci jako neověřenou a oprávnění k implementaci
jako neudělené. Modulu stačí lokální snapshot a jeho čtení nemění graf ani task
store. Pro technickou analýzu použij `kgmaker-task-analysis` a dodrž stávající
kontrakty pro případnou integraci feature/trace. Uchovej původní snapshoty a
jejich revize. [Výsledky místních zkoušek a stav pilotu](changes/256_addAdaptiveAnalysisSkills.md).
