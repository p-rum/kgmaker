# Cache explicitních inspekčních stupňů

T003-S10-W01 přidává obsahově vázané replay candidates do stávajícího graph
indexu. [Přesné změny a provedené kontroly](changes/133_stageContentCache.md).
Cache nesvědčí o runtime execution, dostupnosti dat ani správnosti business pravidel.

## Použití

Opakujte stejnou výslovnou inspekci se stejným modulem, source-setem a podporovaným
captured build contextem. Nový příkaz ani automatický build není potřeba:

```bash
kgmaker inspect code --root ./service --repo-id service --module core --source-set main --scope production
kgmaker inspect code --root ./service --repo-id service --module core --source-set main --scope production
kgmaker inspect frontend --root ./ui --repo-id ui --module app --source-set main --scope production --tsconfig tsconfig.json
# Node je dostupný přes ./tools/node v adresáři, odkud spouštíte KGMAKER.
PATH="./tools:$PATH" kgmaker inspect frontend --root ./ui --tsconfig tsconfig.json
# Příklad s ASCII cestami a Javacem 21 na POSIX.
LC_ALL=C kgmaker inspect code --root ./service
```

Starší cílovou verzi Javy vyberte v [Python API nebo build manifestu](compiler-inspection.md#obsahová-cache-inspekčních-stupňů-t003-s10-w01).
[Záznam opravy](changes/239_correctJavaReleaseInspectionDocs.md).

Připravené workery a jejich toolchain musí být dostupné podle
[compiler inspection](compiler-inspection.md). Každý explicitní příkaz ověří
handshake a provede skutečný worker analyze a compiler projekci. Frontend
provede project preflight, JVM framework augmentation. Příkazy scan, hook,
feature a data-check zachovávají dosavadní offline chování. Při změně
zachyceného prostředí zavaděče během explicitní inspekce na Linuxu vrátí
příkaz `STALE` a poslední uložený graf zůstane čitelný.

Výsledek JSON obsahuje `cache.version = extraction-stages-1`
a `cache.stages`. Každá fáze hlásí `BYPASS` s důvodem
`UNVERIFIED_REPLAY`, `INCOMPLETE_INPUT_CLOSURE`
nebo `CACHE_SIZE_LIMIT`. Coverage, diagnostics a exit code
zachovávají svůj význam. Při `INCOMPLETE_INPUT_CLOSURE` stupeň provede
živý výpočet, validaci výsledku, kontrolu čerstvosti a ověření kanonického
UTF-8 JSON. Klíč a otisky vznikají po splnění podmínek pro uložení kandidáta.
[Ověření rozsahu a nákladů](changes/262_skipDiscardedCacheWork.md).

## Klíč a kontrola odvozených údajů

Klíč obsahuje actual confined root, repo/module/source-set/variant/scope a celý
captured selected context. Tím se váže source/JPA XML/TS config a discovery closure,
classification/config, options/build/project/manifest/dependency model, skutečný
worker handshake/distribution a classpath/bytecode obsah. Přidává se konkrétní
launcher a JDK platform bytes, verze/obsah lokálních extractorů, stage, normalized
base graph a konkrétní upstream response. Stejná zobrazovaná jména nenahrazují
identity varianty. Z base graph se vynechávají pouze cache a generation timestamp.

Klíč aktuální JVM inspekce obsahuje identitu výběru compiler vstupů, přesné
bajty v `source_files` a normalizovaný otisk odlišných souborů z
`normalized_source_files`. Offline kontrola compiler kontextu zjistí změnu
samotných konců řádků i změnu uloženého výběru bez odpovídající nové inspekce.
[JVM source byte fingerprints](compiler-inspection.md#jvm-source-byte-fingerprints).

Java otisk zahrnuje `lib/ct.sym` a na POSIX přesné bajty `LANG`, `LC_ALL`
a `LC_CTYPE` včetně hodnot mimo UTF-8 a rozdílu mezi nepřítomnou a prázdnou hodnotou. V uloženém
klíči je jen SHA-256 prostředí. Na Linuxu se do otisku přidává obsah
`lib/jvm.cfg`, `lib/libjli.so`, `lib/server/libjvm.so`, `lib/libjava.so`,
`lib/libjimage.so`, `lib/libzip.so` a `lib/libverify.so` ve standardním rozložení JDK.
`lib/jvm.cfg` určuje konfiguraci launcheru. Při změně jeho zachycených
bajtů nebo zmizení mezi analýzou a zápisem končí `inspect code` stavem
`STALE` a kódem 3. Předchozí výstupy jsou při odmítnutí před první výměnou
beze změny. [Ověření s Temurinem 21](changes/252_bindJvmLaunchConfiguration.md).
[Ověření prvních dvou nativních vstupů](changes/180_bindLinuxJdkNativeInputs.md) ·
[Ověření dalších tří knihoven](changes/213_bindObservedJdkLibraries.md).
Na zkoušeném Javacu 21 mapoval analyze také `lib/libverify.so`.
Pokud soubor po živé inspekci zmizí, příkaz vrátí `STALE` s kódem 3
a obnoví předchozí bajty výstupů, pokud už některý nahradil.
[Nativní ověření verifikační knihovny](changes/257_bindLinuxJdkVerifyLibrary.md).
Otisk prostředí JVM i TypeScriptu na Linuxu zahrnuje přesné zděděné bajty
`LD_LIBRARY_PATH`, `LD_PRELOAD` a `LD_AUDIT`. U každé proměnné rozlišuje
nepřítomnou a prázdnou hodnotu. Uložený klíč obsahuje pouze souhrnný
SHA-256 prostředí. Kontrola sleduje hodnoty od zachycení po publikaci.
Doklad skutečného výběru knihoven a uzavření běhových vstupů vyžaduje
samostatné ověření. [Ověření `LD_LIBRARY_PATH`](changes/198_bindLinuxLauncherEnvironment.md) ·
[Ověření `LD_PRELOAD` a `LD_AUDIT`](acceptance-inventory.md#t003-s10-w01--obsahová-cache-explicitních-inspekčních-stupňů).
Chybějící či nečitelný vstup otisku nebo nepodporovaná běhová volba
znamená `INCOMPLETE_INPUT_CLOSURE`, pokud živá inspekce proběhne úspěšně.
Kontroly čerstvosti i v tomto případě porovnávají dostupné bajty launcheru
a platformních souborů i zachycené hodnoty prostředí. Pokud se některý
z těchto vstupů během inspekce změní, příkaz vrátí `STALE` a zachová
předchozí generaci grafu.
[Ověření neúplného otisku](changes/261_guardIncompleteLaunchInputs.md).
Při výběru přes symbolický odkaz `java` tvoří otisk bajty cílové binárky
a její JDK vstupy, i když má cílová binárka jiné jméno. Spustitelná binárka
bez práva čtení může provést živou inspekci s `BYPASS/INCOMPLETE_INPUT_CLOSURE`.
Výběr `java` i `node` z relativního `PATH` se ukotví v pracovním adresáři
KGMAKERu. Stejná absolutní cesta včetně symbolického odkazu vstupuje do
spuštění workeru i do otisku, takže změnu cíle lze zjistit.
[Ověření relativní cesty k Node](changes/188_anchorTypeScriptNodeLauncher.md).
Prostředí předávané workerům a compiler volby se řídí stávajícím launcherem.

Worker a graph validátory kontrolují čerstvé výsledky vůči vybranému
kontextu, scope, upstream odpovědi a workeru. Digest uložený vedle cache je
kontrola integrity formátu. Autoritu konkrétní hrany nebo coverage určuje
aktuální worker a projekce. Zaznamenané vstupy se ověří znovu před commit.
Otisk launcheru a platformních souborů čte při každé kontrole všechny jejich
bajty průběžně. Grafová fáze při živém běhu použije objekt z jediné kontroly
svého výstupu. [Měření a ověření](changes/178_reduceLiveInspectionOverhead.md).
Změna zdroje, konfigurace, workeru, classpath nebo zachyceného otisku
launcheru během inspekce vrací `STALE`.
Cyklický odkaz při další kontrole launcheru zneplatní dříve dostupný otisk.
Pokud už publikace nahradila některý odvozený výstup, store obnoví jeho
předchozí bajty.

Předchozí uložené kontexty vyžadují pro obnovu evidence explicitní inspekci
konkrétního kontextu. Při jejím sloučení má čerstvý důkaz stejné identity
přednost před uloženým. Replay uložených kandidátů zůstává vypnutý.
Persistentní warm HIT vyžaduje nezávislý doklad vydavatele a úplně vymezené
běhové vstupy. [Ověřený rozsah tohoto dílčího kroku](changes/164_bindJavaLaunchInputs.md).

## Store, kompatibilita a limity

Index `graph.json` má aditivní `extraction_cache` envelope v1; nejsou to graph facts.
V1/v2/v3 bez cache zůstávají čitelné. Unknown/corrupt envelope se ignoruje a graph facts se čtou samostatně. Public `KnowledgeGraph.to_dict()`
a scoped graph outputs metadata neobsahují. Store používá explicitní
`to_dict(include_cache=True)` a cache se publikuje spolu s graph JSON.

Limit je 24 entries a 16 MiB pro celý envelope. Starší eligible entries se mohou
odložit; graph facts ostatních module/source-set/variant contexts se zachovají.
Podporované selected contexty nemají nové entity IDs ani runtime evidence.
Při sloučení kontextů se po deduplikaci uplatní početní limit před
kontrolou obalu. Pokud výsledek překročí velikostní limit, validace
ověří kratší sadu po odebrání posledního kandidáta. Sloučení již vybraný
obal ověří bez kopírování. Dekódování při načtení indexu a výběru
kontextů nadále vytváří oddělené kopie.
[Důkaz opakované validace](changes/266_avoidRepeatedCachePrefixValidation.md).
[Ověření čtení bez kopie při sloučení](changes/274_validateMergedCacheWithoutCopy.md).

Store nejdřív validuje/serializuje graph a oba generated render výstupy. Po
přípravě všech temp souborů je autoritativní graph JSON vyměněn poslední. Při
běžné výjimce se obnoví jen vlastní dosud nezměněné generated soubory a odstraní
vlastní prázdné adresáře; souběžně změněný obsah se nepřepisuje. Poslední validní
graph/cache generace zůstává čitelná. `publish=False`, strict PARTIAL, invalidní
payload, STALE, timeout či cancellation nic nepublikují. Změny uživatelských
zdrojů způsobující abort se samy nevracejí.

## Souběžná publikace grafu a build snapshotu

T003-S10-W06 vyhrazuje publikaci grafu atomickým vytvořením
`.kgmaker/workflow/graph-publication.lock`. Souběžný zapisovač končí kódem 3
a jeho graf se neuloží. `scan`, `inspect code` / `inspect frontend`, runtime
import, `graph migrate` a zapisující workspace příkazy odmítnou výsledek,
pokud se během práce změnila generace `graph.json`. Explicitní inspekce
hlásí `STALE`. Session hook při konfliktu vrátí bezpečný prázdný kontext.
Zastaralý `scan` nezmění Confluence index ani report. `scan --confluence-dir export
--confluence-report /path/to/report.md` připraví oba výstupy se stejnou publikací
grafu. Při chybě výměny grafu se vrátí jejich předchozí obsah nebo stav bez souboru.
Report lze zadat relativně k repozitáři i absolutně. Temp a rollback kopie leží
v adresáři cíle. Přímé i zanořené kolize s indexem, reporty grafu nebo značkou
zapisovače se odmítají. Explicitní schema 3 objekt pro runtime import musí
odpovídat čitelné uložené generaci, pokud store existuje. Při prvním importu
bez store funguje jako seed. Workspace může zapsat
samostatné cache záznamy podle jejich obsahového klíče i při odmítnutém grafu.
Čtení a offline analýzy workery nespouštějí.

Autoritativní `graph.json` se nadále vyměňuje jako poslední a při běžné
výjimce se odvoditelné pohledy a výstupy Confluence z `scan` vrátí pouze tehdy,
pokud je stále vlastní tento zapisovač. Značka ponechaná po tvrdém přerušení zápis bezpečně
zablokuje. Po ověření, že žádný zapisovač neběží, lze značku odstranit a
zopakovat příkaz. Běžný souběh spolupracujících zapisovačů nespoléhá na
ruční úklid. Obnova po pádu mezi zápisy lidských pohledů má samostatný
rozsah. Build runner obsadí adresář konkrétního plánu atomicky před
vytvořením jeho snapshotu. Druhý pokus se stejným `build_id` dostane
diagnostiku jako při opakovaném spuštění.

[Změna a kontroly W06](changes/144_serializeGraphPublication.md).
W01 a W06 nadále zachovávají existující provider omezení: nový rule selector
nelze publikovat vedle zachovaného stale selectoru bez jeho vyřešení.
Reverse dependencies, negative lookup invalidace a selective revise mají
samostatná zadání.

Historický scope před konzervativní opravou: Java+Kotlin přes připravené JDK21/K1/K2 workery a TypeScript
5.7.3; explicitní classpath/config mutace a warm callcounts. Konkrétní běhy a
NOT_RUN kontroly jsou v [change133](changes/133_stageContentCache.md). Celý T003-S10
zůstává PARTIAL; cache není inkrementální build compileru ani production latency slib.

Aktuální ověřený scope opravy a zbývající práce jsou v [change135](changes/135_bindCachedCompilerEvidence.md).

### Lokální zápis grafu

Před výměnou `graph.json` lokální `scan`, `build` a `update` jednou znovu
načtou textové zdroje, které vybírá strukturální scanner. Porovnají jejich
cesty a původní bajtové otisky, včetně změn LF a CRLF. Po načtení všech běžných
zdrojů zkontrolují metadata právě načtených souborů a identitu jejich cest.
Při doložené změně výběr jednou zopakují a u nezměněných cest použijí
původní výsledek kontroly značky reportu. Zápis odmítne změnu už
načteného zdroje, nový podporovaný soubor i původně vynechaný
soubor, který se stal podporovaným.
[Kontrola běžných zdrojů](changes/284_guardLateOrdinarySourceSelection.md).
Výsledný Confluence
report se posuzuje jako součást zapisovaných výstupů. Závěrečný odečet jej
vynechá i z počtu zdrojů posuzovaného vůči limitu scanneru. Před závěrečným
ověřením Flyway zaznamenají metadata konfiguračních cest, výchozího
umístění, aktivních migračních adresářů a zachycených migračních souborů.
Ověří obsah Flyway, znovu načtou textové zdroje a porovnají metadata
Flyway před kontrolou vlastnictví výstupů. Tím lze zaznamenat také
úpravu, výměnu, odstranění a přidání migrace mimo strukturální scan
během čtení zdrojů. Úplné otisky zůstávají součástí ověření.
Závěrečný odečet zachovává výběr strukturálního scanneru u nepřístupných
adresářů. Pokud se dříve zachycený soubor stane nečitelným, porovnání
zápis zastaví. Kontrola metadat Flyway sleduje identitu odmítnuté cesty
bez čtení metadat za odmítnutým symbolickým odkazem.
Zámek koordinuje zapisovače grafu. Jiné procesy mohou měnit vstupy
i po jejich posledním odečtu.
Při zjištěné změně příkaz vrátí kód 3 a obnoví bajty dříve vyměněných pohledů.
Po stabilizaci zdrojů zopakujte `kgmaker update --root ./service`.
`kgmaker hook-context --root ./service` obnovu ve stejném případě přeskočí
a vrátí `{}` s kódem 0 a diagnostikou na stderr.

Kontrola se vztahuje na UTF-8 zdroje v rozsahu a velikostním limitu
strukturálního scanu. [Zápis workspace](#selektivní-dopad-změn) má vlastní
kontrolu inventáře. [Ověření lokálního zápisu](changes/263_guardLocalSourcePublication.md).

### Historická změna JVM zdrojů

Po lokálním `kgmaker scan --root ./service` a `kgmaker update --root ./service`
uchová `.kgmaker/graph.json` v diagnostice `STALE_COMPILER_CONTEXT` původní
`context_id`. Pokud offline validace doložila změnu bajtů vybraných zdrojů
nebo jejich skutečné odstranění, obsahuje `historical_jvm_source_drift`
seřazené relativní cesty `changed_paths` a `deleted_paths`. Pole zachycují
potvrzenou zdrojovou část důvodu. Při současné změně JAR a zdroje dokládají
jen zdroj. Samotná změna JAR či konfigurace, nedostupný vstup bez doložené
absence a dříve uložený obecný důvod mají dosavadní diagnostiku. Aktivní
symboly, volání a jejich doklady zůstávají pouze u platných kontextů.
Zápis používá stávající offline ověření vstupů a nevyžaduje nový běh
compileru. [Doklad a omezení](acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) ·
[Záznam změny](changes/276_preserveHistoricalJvmSourceDrift.md).

### Historické důvody volání JVM

Po lokálním `scan`, `update` nebo `build` může `STALE_COMPILER_CONTEXT`
v `.kgmaker/graph.json` obsahovat také `historical_jvm_caller_rechecks`.
Počáteční soubor musí mít potvrzenou bajtovou změnu nebo fyzicky chybět.
Záznam vychází z jednoho dříve zachyceného raw JVM kontextu, platného
lokátoru cíle a souhlasných dokladů o deklaraci a rozlišení volání.
Tranzitivní průchod používá přesná ID symbolů. Jiná metoda ve stejném
souboru sama o sobě do průchodu nevstoupí.

Položka `COMPILER_CALLER` má stav `RECHECK`. Její důvody uvádějí původní
`context_id`, závislou cestu a symbol, call-site ID, ID historických dokladů
a raw otisk cílového zdroje v `dependency_raw_sha256`. Cesty a otisky dokládají
změnu zachyceného vstupu. Starý záznam je podklad ke kontrole při další
inspekci. Aktivní compiler důkazy mají vlastní validaci. Nepodporovaný typ
hrany, chybějící lokátor nebo nesouhlasící doklad nemohou založit důvod
volání. Potvrzená historická cesta zůstane dostupná i bez těchto vazeb.
`status`, `check` a živý `hook-context` nové důvody při čtení či obnově
hooku neodvozují.

```bash
kgmaker update --root ./service
```

[Ověření rozsahu](acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) ·
[Záznam změny](changes/279_preserveHistoricalJvmCallerRechecks.md).

### Historické důvody vlastněných omezení Flyway

Místní `scan`, `update` a `build` při úplném verzovaném Flyway replayi
mohou uložit do `.kgmaker/graph.json` diagnostiku
`HISTORICAL_FLYWAY_OWNER_RECHECK`. Dříve vybraná migrace musí stále
vytvářet stejnou tabulku a mít potvrzenou bajtovou změnu. Oddělená
verzovaná deklarace omezení musí mít stejné bajty. Aktuální úplný replay
musí doložit tutéž operaci vytvoření omezení, shodné pořadí příkazu
i totéž vlastnictví v nezměněné místní konfiguraci. Posun řádku
příkazu `CREATE TABLE` v téže migraci je možný.

`affected` obsahuje položku `SCHEMA_DEPENDENT` se stavem `RECHECK`,
cestou a ID omezení. Důvod uvádí původní `dependency_path`, ID tabulky
v `dependency_id` a původní ID příkazu vytvoření v `operation_id`. `source_line`
je původní řádek samostatné deklarace omezení a `operation_line` je
původní řádek příkazu vytvoření tabulky. `before_sha256` a `after_sha256`
jsou otisky bajtů stejné migrace před změnou a po ní.
`after_operation_id` váže nový otisk k doloženému příkazu `CREATE TABLE`
ve výsledném replayi, i když se v migraci změnilo pořadí příkazů.
Při dalším zápisu
může předchozí diagnostika doplnit původní raw otisk, pokud přísluší
ke stejnému starému Flyway snapshotu, vazbě a operaci a její
`after_sha256` a výsledné ID souhlasí s uloženým vznikem tabulky. Při
studeném záchytu CRLF, u něhož je k dispozici pouze normalizovaný
otisk scanneru a tento doklad chybí, důvod nevznikne.

Navazující lokální `scan`, `update` a `build` při stejném
`schema_snapshot_fingerprint` uchovají již uložený záznam. Mezilehlý
zápis jiným příkazem, například `hook-context`, může záznam vyřadit.
Další spuštění potřebuje nově doloženou změnu, aby jej uložilo znovu.
Studený běh sestaví aktivní schéma a pohledy z právě dostupných vstupů.
`impact --evidence-only` dál porovnává právě uloženou generaci.
Smazaný vstup, jiný původ tabulky nebo omezení, neúplný replay,
změněná konfigurace nebo starší operace bez
podporovaného ID historický důvod nezaloží.

```bash
kgmaker update --root ./service
```

[Ověření rozsahu](acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) ·
[Záznam změny](changes/282_preserveHistoricalFlywayOwnerRechecks.md).

### Nedostupný migrační adresář Flyway

Chyba při výčtu aktivního lokálního adresáře Flyway nebo jeho podadresáře
zastaví rekonstrukci schématu. `scan`, `build` a `update` vrátí kód 3.
`hook-context` přeskočí obnovu s `{}`, kódem 0 a diagnostikou na stderr.
Předchozí generace grafu a pohledů zůstane dostupná. `schema inspect`
a zápis explicitního i implicitního workspace vrátí kód 3 s cestou
k nedostupnému adresáři relativní k repozitáři.

Čitelný prázdný adresář je platný prázdný vstup. Chybějící cesta nebo
běžný soubor na místě adresáře vyvolá diagnostiku `Missing migration location`.
Po obnovení přístupu k adresáři zopakujte `kgmaker update --root ./service`.

[Příklady workspace a inspekce schématu](flyway-workspace-proofs.md#flyway-schema-reconstruction) ·
[Záznam ověření](changes/264_guardActiveFlywayInventory.md).

### Místní čtení s volitelnou konfigurací Flyway

`status`, `check`, lokální `query`, entitní `impact` a `feature prepare`
používají místní Flyway plán. Při neaktivním Flyway převezmou strukturální
graf i tehdy, když cesta k volitelné konfiguraci vede přes odmítnutý
symbolický odkaz, pokud uložený graf chybí nebo jeho čitelný stav nedokládá
dřívější místní replay. Při nečitelném nebo nepodporovaném uloženém grafu
a odmítnuté konfigurační cestě se příprava nového packetu zastaví.
Při odmítnuté cestě k volitelné konfiguraci aktivního nebo dříve doloženého
Flyway, případně při odmítnutém či nečitelném aktivním migračním adresáři,
`check` a `status` s čitelným uloženým grafem vypíší diagnostiku na stderr
a vrátí kód 2. Příprava nového feature packetu se v těchto případech zastaví.
Při skutečném odstranění volitelné konfigurace lze po ukončení Flyway replaye
dál číst strukturální graf.

`status` a lokální `query` nejprve potřebují čitelný uložený graf. Při jeho
absenci nebo nečitelnosti vracejí kód 1. Příkaz `check` potřebuje pro potvrzení
aktuálnosti vygenerované pohledy. Pokud chybějí, vrátí kód 2.

```bash
kgmaker status --root ./service
kgmaker check --root ./service
```

Souborový `impact` s `--evidence-only` čte uloženou generaci.
[Kontrakt inspekce schématu a workspace](flyway-workspace-proofs.md#flyway-schema-reconstruction) ·
[Záznam změny](changes/267_alignLocalFlywayReaders.md).

### Závěrečná kontrola zápisu workspace

Při [`update --workspace`](flyway-workspace-proofs.md#workspace-manifest)
se v závěrečné kontrole jednou ověří obsah Flyway a inventáře zdrojů. Znovu
se porovná také identita checkoutů a metadata manifestu i sledovaných
Flyway vstupů během čtení. Změnu položek adresáře ověří v rozsahu
deklarovaných migrací. Běžný soubor mimo tento rozsah může přibýt i ve
vnořeném adresáři nebo nahradit dříve neaktivní odkaz. Při zjištěné změně vstupů se vrátí kód 3 a předchozí graf,
jeho revize i bajty pohledů zůstanou dostupné. Zápis nezamyká cílové
repozitáře. Po ustálení vstupů zopakujte `kgmaker update --root ./coordinator --workspace ./workspace.json`.
[Záznam ověření](changes/268_guardWorkspaceFinalPublication.md).

### Nečitelný migrační soubor Flyway

Když přístupová práva zabrání přečtení vybrané SQL migrace při zachycení
inventáře, `schema inspect` oznámí relativní cestu souboru a vrátí kód 3.
Lokální `check`, entitní `impact` a `feature prepare` vrátí s touto
diagnostikou kód 2. Totéž platí pro `status` a `query` s čitelným uloženým
grafem. Příprava nového packetu se zastaví.
Lokální `update` vrátí kód 3 a hook zachová poslední generaci s odpovědí
`{}` a kódem 0. `status` a `update` ve workspace vrátí kód 3, pokud
nedostupný soubor zjistí Flyway inventář. Ověřený příklad pro výslovný i
implicitní Flyway používá `target/migrations` mimo strukturální inventář.
Pokud čtení nedostupného souboru selže už ve strukturálním inventáři
workspace, příkaz vrátí kód 1 s diagnostikou čtení zdroje.

Po obnovení přístupu zopakujte `kgmaker update --root ./service`.
[Inspekce schématu a příkazy workspace](flyway-workspace-proofs.md#flyway-schema-reconstruction) ·
[Záznam změny](changes/269_diagnoseUnreadableFlywayFile.md).

Při více checkoutech se po společné kontrole obsahu znovu porovnají
metadata běžných adresářů a možných souborových vstupů. Při změně metadat
KGMAKER zopakuje výběr v dotčeném checkoutu a znovu přečte změněné či nové
kandidáty podle stávajících pravidel inventáře. Pokud změna nastane i
během tohoto čtení, povolí ještě jedno podmíněné ověření. Závěrečný
výčet při změně metadat adresáře ověří známé názvy bez čtení bajtů.
Skryté vstupy a vnořené generované adresáře může výčet vynechat. Teprve
po všech těchto výčtech přijde společné porovnání metadat checkoutů.
Vynechané soubory mohou přibýt během zápisu, pokud lze shodný inventář
doložit. Při zjištěné změně nebo potřebě dalšího čtení vrátí kód 3.
[Záznam ověření](changes/271_guardWorkspaceCheckoutSourceSweep.md).

## Selektivní dopad změn

Uložte výchozí graf pomocí `kgmaker scan` nebo explicitní inspekce, proveďte
změnu a spusťte report ještě před obnovením indexu.

```bash
kgmaker impact --root ./service --evidence-only --format json \
  src/main/java/Api.java src/main/resources/db/migration/V1__schema.sql openapi.json
```

Režim pokrývá všechny uložené kontexty lokálního repozitáře. Vstupy jsou relativní
cesty k souborům. Podporuje odstranění zachycených souborů. `--scope` přijímá
`all`. Kombinace s `--workspace`, `--context`, `--entity` nebo
`--include-data-flow` vrátí chybu použití s kódem 2. Kontrola `--workspace`
proběhne před načtením jeho manifestu.

Po reportu lze samostatně obnovit vybraný modul explicitní JVM inspekcí.
Pokud nezávislý modul přišel o dříve zachycený vstup se stále deklarovaným
jediným vlastníkem, inspekce může jeho starou compiler vrstvu vyřadit i při
současné úpravě jiného zachyceného vstupu téhož modulu. Pro čtecí report
zadejte obě cesty, například `kgmaker impact --evidence-only --format json
edited/src/main/kotlin/Example.kt edited/src/main/kotlin/Caller.kt`.
Při obnově jednoho produkčního modulu a vyřazení dříve zachyceného kontextu
dalšího produkčního modulu může `inspect_jvm` zachovat i ověřený kontext
ve scope `test` s vlastním modulem a oddělenými vstupy a compiler důkazy.
Při obnově a vyřazení dvou testovacích kontextů může zachovat odpovídající
nezávislý produkční kontext. Před explicitní publikací přes Python API
lze otestovat dopad na jedné uložené generaci příkazem
`kgmaker impact --evidence-only --format json edited/src/test/java/Api.java`.
[Nativní ověření](changes/209_retainFreshProductionContext.md).
[Rozsah Python API a příklad](compiler-inspection.md#obnova-izolovaného-jvm-kontextu).

JSON v1 uvádí SHA-256 jedné uložené generace `graph_sha256`, pole `changed_sources`
s předchozím a zjištěným hashem (při odstranění `after_sha256: null`), pole
`affected` a `diagnostics`. Každý dotčený záznam má stávající identitu `id`, druh,
cestu (u závěru feature `null`), stav a seznam `reasons`:

| Druh | Stav | Důvod |
|---|---|---|
| `COMPILER_CALLER` | `RECHECK` | Přímý lokální `declared_target` s dvojicí compiler důkazů ze stejného obsahově ověřeného kontextu. Report uvádí identitu kontextu, call site a obou důkazů. Přenos dopadu sleduje přesnou identitu zasaženého symbolu přes volání uvnitř souboru i mezi soubory. |
| `SCHEMA_DEPENDENT` | `RECHECK` | Cizí klíč k tabulce, explicitní projekce view k jeho zdrojovému sloupci nebo omezení z jiné migrace k původnímu `CREATE TABLE` jeho vlastní tabulky ve stejném deterministicky přehrávaném Flyway streamu. Uložená vazba `foreign_key_references_column` označí celý cizí klíč včetně důvodu pro každý doložený pojmenovaný sloupec. Report uvádí grafovou vazbu a identitu objektu. Pro uloženou vazbu `operation_targets` uvádí i identitu a řádek migrační operace, včetně zachycených operací před poslední změnou objektu. |
| `CONTRACT_DECLARATION` | `RECHECK` | Doložená deklarace endpointu v zachycené OpenAPI JSON/YAML se zdrojovou grafovou vazbou, použitelnou variantou a jejím fingerprintem. Porovnává se hash původních bajtů z registrace. |
| `FEATURE_CONCLUSION` | `STALE` | Přímá platná citace souboru z požadavku na vstup, capability match, impact path nebo test plan v použité lokální revizi. Report uvádí identitu citace, revizi a starý i aktuální hash původních bajtů. Použitá revize vyžaduje souhlas kandidáta, receipt a původního packetu. Lidské rozhodnutí odkazuje na odpověď v packetu. U vstupů se dopad šíří přes explicitní `dependency_ids` stejné aplikované revize. |

Po změně kontraktu spusťte `kgmaker impact --evidence-only --format json
openapi.json`. Přenesený důvod uvádí volitelná pole `dependency_id`
pro bezprostřední závislost a `source_conclusion_id` pro vstup s původní
citací. Původní `evidence_id`, revize a oba otisky zůstávají v důvodu.
Přímé důvody mají dosavadní pole. Vyhodnocení použije jedno pozorování
bajtového otisku zadané cesty a začne až při potvrzené změně či odstranění.
Pro stejnou cestu a původní otisk zůstává nejvýše jeden přenesený důvod na
dosaženého bezprostředního předchůdce. Přímé citace se zachovají.

Při zjištěné změně a neplatné vazbě, cizím či duplicitním odkazu nebo cyklu
report zachová ověřené přímé citace a přidá `FEATURE_INPUT_DEPENDENCIES_UNAVAILABLE`
pro dotčenou revizi. Nesouhlas aplikovaného obsahu s receipt nebo packetem
vynechá všechny citace dané analýzy s `FEATURE_REVISION_UNAVAILABLE`.
Nově připravený packet ponechá vazby svázané s dosavadní aplikovanou
revizí. [Příklad a kontroly](changes/211_followAppliedInputDependencies.md).

Při úplném lokálním přehrání verzovaných migrací ukládá `kgmaker scan` vazby
`REFERENCES parent(col)` i pro složené klíče se všemi přesně rozlišenými sloupci.
Pro důvod ve výstupu se musí shodovat uložená tabulka, sloupec, cizí klíč a
migrační operace v jednom otisku replaye a databázovém streamu. Uložený
záznam operace musí uvádět přesný sloupec mezi svými cíli a doložit svou
identitu, zdrojovou cestu a řádek. Starší grafy mohou uvádět důvody pro
tabulky a view. Nové doklady pro sloupce vytvoří `scan`. Například po
změně dříve uložené operace `ALTER COLUMN` spusťte
`kgmaker impact --evidence-only --format json src/main/resources/db/migration/V3__alter.sql`.
Neúplné přehrání, dodaný snapshot nebo implicitní `REFERENCES parent`
mohou používat původní vazbu na tabulku. [Ověření](changes/191_indexNamedForeignKeyColumns.md).

#### Místní sloupce složeného cizího klíče

Úplný lokální verzovaný replay může doložit místní i odkazované členy
`FOREIGN KEY(x,y) REFERENCES parent(b,a)`. Pokud deklarace vynechá název
omezení, použije se jeho identita přidělená replayem pro původní pořadí
operací. Čtecí report používá celý uložený seznam v pořadí deklarace
a přesné ID vlastnící tabulky.
Důvod `foreign_key_uses_local_column` označí k ověření původní cizí klíč
při změně migrace, která vytvořila jeden nutný místní sloupec. Uvádí ID
sloupce, cestu a řádek jeho operace a řádek deklarace cizího klíče.
Odkazovaná strana používá dosavadní `foreign_key_references_column`.

```sh
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V2__second_local.sql
```

Tento důvod vyžaduje všechny dříve uložené členy téhož úplného lokálního
snapshotu, nezměněné místní identity a přesné samostatné operace vytvoření
ve starších verzovaných migracích. Běžné `scan` důkaz zachytí, čtecí report
jej použije před další obnovou grafu. Starší, neúplný nebo dodaný snapshot
má dosavadní důvody podle své uložené evidence. Prostá shoda názvu sloupce
v jiné tabulce důvod nevytvoří. Místní důvod vyžaduje shodu dřívějšího
raw otisku operace s otiskem uloženým ve strukturálním grafu. Při neshodě,
například u původního CRLF záchytu, report místní důvod vynechá i po
obsahové změně migrace. Když se původní otisky shodují, následná změna
LF→CRLF může vyvolat `RECHECK` i při shodě normalizovaného textu.
[Přesné kontroly a hranice](changes/291_indexLocalForeignKeyMembers.md).

Po změně uloženého `CREATE TABLE` předejte cestu původní migrace ještě
před dalším scanem.

```bash
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V1__customer.sql
```

Omezení deklarované v jiném souboru úplného lokálního replaye má ve
výstupu `SCHEMA_DEPENDENT / RECHECK`, když report ověří uložené vlastnictví
`contains_constraint` a přesnou první operaci pro každý objekt v jeho
migračním souboru. Původní bajtový otisk replaye a grafový otisk se musí
shodovat u obou souborů. Výstup nese identitu tabulky a původní CREATE
operace, její řádek a dřívější hash. Rozsah příkladu pokrývá
`CREATE TABLE` a samostatné `ALTER TABLE ... ADD CONSTRAINT`.
Report používá uloženou generaci a migrace nespouští. [Příkazy a kontroly](changes/218_recheckOwnedFlywayConstraints.md).

Změna souboru se zachyceným versioned `ALTER TABLE … RENAME TO …` může
označit současné vlastněné omezení se stejnou stabilní identitou. Při
úplném lokálním replayi se ukládá typovaný doklad přesného příkazu a jeho
posledních změn obou objektů. Report ho porovná s původním `CREATE TABLE`,
samostatnou deklarací omezení, aktuální vazbou `contains_constraint`,
realm/konfigurací/cílem a snapshotem. Shoda identity, cesty, řádku, pořadí
a historického bajtového otisku je povinná. Důvod uvádí uloženou operaci,
řádek a předchozí otisk změněného souboru. Vynechá chybějící či porušený
doklad, nejednoznačnou poslední změnu, jiné `ALTER`, repeatable migraci
a rozdílný raw a normalizovaný otisk. Starší generace dál podporuje
dříve uložené důvody. Příkaz nad právě uloženou generací:

```bash
kgmaker impact --evidence-only --format json src/main/resources/db/migration/V4__customer.sql
```

Změní-li se v původní migraci pouze LF na CRLF a uložený raw otisk
ověřeného `CREATE TABLE` nebo přesného posledního `ALTER TABLE …
RENAME TO …` se shoduje s původním strukturálním otiskem, `affected`
vrátí `RECHECK` a důvod `contains_constraint`. Výsledek zahrnuje
dříve doložené vazby téže cesty a identity tabulky. `changed_sources`
při stejné normalizované podobě zůstává prázdné. Při rozdílných
historických otiscích nebo cestě mimo strukturální inventář report
použije stávající ochrany. [Meze Flyway replaye](flyway-workspace-proofs.md#flyway-schema-reconstruction) · [Záznam změny](changes/237_recheckRawFlywayOwnerChanges.md).

Po `impact --evidence-only` je možné uložit aktuální generaci příkazem
`kgmaker update --root ./service`. Při přechodné změně migračního vstupu
vrátí kód 3 a zachová poslední platný index. Stejně postupuje po
syntaktické chybě nebo hodnotě `flyway`, která v `flyway.toml` netvoří
tabulku, pokud by implicitní výchozí plán vynechal dříve doloženou
vlastní migraci. Opakování po ustálení znovu ověří
migrační plán. Čtecí `impact` graf neupravuje.
[Záznam změny](changes/241_guardLocalFlywayScanPublication.md).

Stejnou kontrolu před zápisem používá `kgmaker hook-context --root ./service`.
Při přeskočené obnově zachová poslední platnou generaci, vrátí `{}`
s kódem 0 a vypíše důvod na stderr. [Doklad a omezení](changes/245_guardFlywayHookPublication.md).

[Lokální zápis grafu](#lokální-zápis-grafu) ověřuje i běžné textové zdroje.

Pro explicitní manifest workspace použijte `status --workspace` a
`update --workspace`. Cache jednotlivého repozitáře zahrnuje otisk
zachyceného plánu Flyway a případného aktivního počátečního snapshotu
i pro vstupy mimo běžný strukturální inventář.
[Příkazy](flyway-workspace-proofs.md#workspace-manifest) ·
[Záznam změny](changes/248_bindExplicitWorkspaceFlywayInputs.md).

Klíč workspace cache zahrnuje i účinný místní plán Flyway z výchozí cesty
nebo čitelné lokální konfigurace. Platí také vedle nezávislého výslovného
streamu. Změna plánu zjištěná při přípravě snapshotu vrátí kód 3 před
uložením cache.
Starší disková položka bez dokladu v kontrolním součtu se přepočítá.
`status --workspace` ji ponechá beze změny. Úspěšný zápis ji nahradí pod
aktuálním klíčem. Klíč repozitáře bez aktivního replaye zůstává stejný.
[Rozsah a výsledky](changes/249_bindImplicitWorkspaceFlywayInputs.md).

Příprava ověřila, že zapisující příkaz při pozdní změně migrace, výslovného
výběru v manifestu nebo diagnostiky po smazání prázdného umístění vrátí
kód 3 se zachováním posledního grafu. Cache obsahuje diagnostiku v identitě
aktivního plánu. Starší aktivní klíče jednou vyžádají přepočet i při prázdné
diagnostice. Už uložené položky mohou zůstat pod původními klíči a
repozitáře bez aktivního replaye využívají dosavadní klíč.
[Meze a doklady](changes/251_guardWorkspaceFlywayPublication.md).

Workspace před autoritativní výměnou `graph.json` znovu ověří zachycený
běžný inventář i přítomnost a identitu kořenového adresáře. Při úspěšném
zápisu projde každý přítomný checkout jednou pod existujícím zámkem.
Před průchodem i po něm ověří, že deklarovaná cesta označuje zachycený
kořenový adresář. Finální průchod hlásí chyby čtení adresářů a při čtení
již rozpoznaných běžných souborů dodrží stávající limity jejich velikosti.
Potom se ověří Flyway, cíle a manifest. Parsování a otisk manifestu používají
stejné bajty. Závěrečná kontrola sleduje cíl deklarované cesty i fyzickou
identitu souboru během výpočtu otisku. Při zjištěné změně nebo chybě čtení vrátí kód 3,
zachová předchozí JSON a obnoví bajty dříve nahrazených pohledů, které
zápis ještě vlastní. Platná
cache položka z dřívějšího snímku může zůstat pod vlastním klíčem. Čtecí
`status --workspace` výstupy ani diskovou cache nemění.
[Ověření běžných zdrojů](changes/254_guardWorkspaceSourcePublication.md).

Při novém offline replayi se index s doloženým členstvím ve vyřazeném
sloupci objeví v historii `schema inspect` jako `DROPPED`. Výsledek stále
odpovídá deklaracím migrací. `impact --evidence-only` dál čte doložené
vazby už uložené generace. [Rekonstrukce, vstupy a meze](flyway-workspace-proofs.md#flyway-schema-reconstruction).

Po smazání uložené verzované migrace s `CREATE TABLE` předejte její původní
cestu. Podkladem je úplná lokální Flyway projekce uložená před smazáním
příkazem `kgmaker scan` nebo zapisující lokální JVM či frontend
inspekcí bez manifestu. Inspekce přepočítá offline projekci a ověří
migrační plán, konfiguraci a původní bajty před výměnou generace.
Při změně vstupů vrátí `STALE`.
[JVM příklad](compiler-inspection.md#flyway-důkaz-při-lokální-jvm-publikaci) ·
[Frontend příklad](compiler-inspection.md#flyway-důkaz-při-lokální-frontend-publikaci) · [Změna 235](changes/235_preserveFlywayFrontendPublication.md).

```bash
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V1__customer.sql
```

Výstup označí historický index z jiné verzované migrace jako
`SCHEMA_DEPENDENT / RECHECK`, když uložený graf doloží jedinou vazbu
`contains_index` i přesné operace vytvoření tabulky a indexu ve stejném
schématu, konfiguraci a snapshotu. Důvod uvádí původní hash a operaci
tabulky a řádek indexu. Zadaná cesta musí prokazatelně chybět. Editace
existujícího souboru, nedostupná cesta, repeatable deklarace a starší
graf bez dokladu indexový důvod nepřidají. Report čte uložený graf.

`changed_sources` porovnává soubory stejným způsobem jako uložený graf.
U textových zdrojů scanneru je to hash textu s normalizovanými konci řádků.
Při samotné změně LF↔CRLF může report označit v `affected` přímé i tranzitivní
callery. Uložený lokátor cíle musí uvádět přesnou cestu a hash
původních bajtů. V raw JVM kontextu report ověří identitu capture a zvlášť
porovná normalizovaný grafový otisk a bajtový otisk obou compiler důkazů callera.
Při shodném normalizovaném textu porovná aktuální bajty s uloženým bajtovým
otiskem cíle. Běžná změna textu dál použije dříve doložené vazby také při
chybějícím nebo neshodném lokátoru cíle. Report načítá bajty jen zadaných cest.
Cesta požadavku se pro porovnání normalizuje a původní packet drží svou identitu.
[Ověřená regrese po #145](changes/145_buildReverseDependencyIndexes.md).

Výstup má `coverage: PARTIAL`. Obsahuje pozitivní historické vazby a může uvést
diagnostiku pro chybějící nebo nečitelný zdroj, starší graph, neověřenou compiler
vrstvu či nedostupnou revizi feature. Záznamy revizí se čtou pouze z běžných souborů.
Každá hodnota raw i normalizované mapy JVM capture musí být 64 malých
hexadecimálních znaků SHA-256. Při neplatném otisku report vynechá compiler
důkazy poškozeného kontextu a zachová doložené výsledky z ostatních kontextů.
Při nečitelném nebo nesprávně strukturovaném uloženém grafu příkaz skončí kódem
1 a bez výstupu JSON. Nečitelný změněný zdroj vrací `DEPENDENCY_PATH_UNAVAILABLE`.
Nové soubory mimo zachycený rozsah, negativní
lookupy, dynamický dispatch, cross-workspace vazby, aktuální platnost starého
compiler rozlišení a nasazení nebo dostupnost dat vyžadují vlastní důkaz.
Report je vodítko k revalidaci. Uložený graf, stav feature a pravidla jejího
`apply` ani `revise` se příkazem nemění. Příkaz nespouští workery, buildy, instalaci,
migrace ani aplikaci. Graph/store nadále čte v1/v2/v3 bez migrace. Dosavadní
formáty příkazu `impact` se používají stejně. [Ověření a limity](changes/145_buildReverseDependencyIndexes.md).
