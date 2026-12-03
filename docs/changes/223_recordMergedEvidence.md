# Záznam sloučených dokladů pohledů, procesů, runtime a Flyway

[T048-S01 / T048-AC01 a AC09](../tasks/48_completeImplementationHandoff.md) ·
[T038-S05 / T038-AC06](../tasks/T-038_publish-view-artifacts-atomically.md) ·
[T003-S13-W03-AC04](../tasks/T003-S13-03-runtimeValueFlow.md) ·
[T003-S10-W02-AC01](../tasks/T003-S10-02-reverseDependencyIndexes.md) ·
[T043-AC06](../tasks/T-043_bound-view-performance.md) ·
[T008-AC05 a AC08](../tasks/T-008_project-service-inventory.md) ·
[T039-AC06](../tasks/T-039_diff-architecture-and-processes.md) ·
[T034-AC06](../tasks/T-034_add-process-cli.md) ·
[Stav dodání](../production-analysis-progress.md).

Výchozí stav je potvrzené `main` po #206, `7f56be802cb28ad56898c87c9a15c3595f0d62f2`,
strom `d05e1555e3b318450a5259269f2ebf3a6d75395d`. Stavová a acceptance matice uváděly přípravné výsledky
bez následných sloučení #199 až #206. U každé doplněné kontroly je
uvedena přesná ověřená revize.
Formát CLI, schémata a příklady mají stejný kontrakt. Aktuální návody
popisují [export topologie](../architecture-json-cli.md#atomic-topology-export-t038),
[čtecí dopad změn](../stage-content-cache.md#selektivní-dopad-změn),
[živou kontrolu hodnoty](207_allowRuntimeValueCallCompanions.md)
[HTTP přílohu pohledů](../unified-flow-views.md) a [vlastnictví služeb v monorepu](../architecture.md#service-ownership-and-coverage).

## T039 — procesní porovnání

[#199](https://github.com/p-rum/kgmaker/pull/199) bylo sloučeno
27. listopadu 2026 v 17:01:10 UTC jako `e7391ea58bb4d6e519a1886c309710752d8472e4`.
Rodiče jsou `e63a82176623af8f6cd768868c282ac272749a6d` a `e065c8317ad4cc693a18245924e1e8e6fd029173`.
Výsledný strom `31a22963555e154b642f5030b85e2a98ab6bf663` je shodný se schváleným headem.
Výřez porovnává dva dodané ProcessView se shodným zachyceným kontextem.
Zachovává přesné identity a původní evidence a rozlišuje celkové i místní
vynechání při zkrácení. [Implementace](215_compareCapturedProcessViews.md) ·
[Posudek T045](https://github.com/p-rum/kgmaker/pull/199#issuecomment-7223918800)

Na merge prošlo 102 cílených testů bez přeskočení, raw exit 0.
SHA-256 JUnit je `3dd25bcc2c744b4c5d525b8a78f2d3713061c854765b85c97b3459b8c5a3dd1f`.
Původní nezávislé sondy pořadí vlastníků, výběru a zkrácení a samostatný
běh se skutečným Javacem mají na merge raw exit 0. Sémantická validace
a plánovač na merge prošly. SHA-256 souhrnného dokladu je
`fd301f0eed0254e321c02d0608c1ca98f8c4442420545e19d968fc112bf72b56`.
Úplný běh schváleného headu `e065c83` měl 2 776 PASS / 1 409 SKIP /
1 očekávaný XFAIL, raw 0. SHA-256 JUnit je
`f7c19e2054b40ee42d17febe2c46a6b4a3af640fae0c8ab92e36e794ec8072bc`.
Úplný standardní běh přímo na merge má stav `NOT_RUN`.

T039 zůstává `IN_PROGRESS / PARTIAL`. Architektonické kontrakty,
kompatibilita release, CLI a účinná T032 rozhodnutí zůstávají otevřené.
T044 nadále blokuje neúplné dodání T039.

## T038 — dva sloučené exporty

[#194](https://github.com/p-rum/kgmaker/pull/194) dodalo technický ProcessView na
`2e393c049aa42bc1c0684f566d345345405a2dcd` s 39 PASS / 0 SKIP přímo na merge.
[#200](https://github.com/p-rum/kgmaker/pull/200) přidalo explicitní zachycenou
topologii T016. Bylo sloučeno 27. listopadu 2026 v 17:22:06 UTC jako
`eaf6dce8f0914fb0da8ac4d727c1e67672fe8ac5`. Rodiče jsou
`e7391ea58bb4d6e519a1886c309710752d8472e4` a
`6d45a6a8d56e99d9b5e7576a0c3fe8cfcf7c4656`. Výsledný strom
`39430e0aa583b3445b2435512e2e00e075e61b53` je shodný se schváleným
headem. T045 ověřil přesnou dvojici. T052 dokončil dodaný výřez
`done` v iteraci 1. Oba příkazy publikují JSON, Markdown a Mermaid
v jediné generaci přepnutím manifestu.
[Sloučení ProcessView](212_recordProcessExportMerge.md) ·
[Doklady implementace topologie](216_publishArchitectureTopology.md)

| Revize a kontrola #200 | Výsledek | SHA-256 JUnit |
| --- | --- | --- |
| Přímý cílený nativní běh na merge `eaf6dce` | 127 PASS / 0 SKIP, raw 0 | `6c8231929707b5526d0742b691d5370db086f9e711b7bedf1db01d959a267740` |
| Cílený nativní běh na schváleném headu `6d45a6a` | 127 PASS / 0 SKIP, raw 0 | `54bc5de11655c8e9e37892e2acee62d321b5580e0381ced8d17ab6c2cbe187e5` |
| Úplný standardní běh na schváleném headu `6d45a6a` | 2 787 PASS / 1 409 SKIP / 1 očekávaný XFAIL, raw 0 | `3575171b48c7b9e7421112e3fc3c65bb3f8b7533c78af9e87249a1c96c8c2b3c` |

Přímé ověření zachovalo připnuté Markdown, Mermaid 11.4.1, SVG, jsdom a
Javac. Sémantická validace a plánovač na merge mají raw exit 0, přijatý
strojový graf má 522 epizod. Úplná standardní sada přímo na merge má stav
`NOT_RUN`. Doklad merge má SHA-256
`3c9105d407ed4bd8e0be7d9380687f21351e694bd4d060b1d580f9573ca7a51d`.
Doklad schváleného headu má SHA-256
`4e86391f8837f20e24b3a942db8fdb676db9a670d9c39620465bb38ac3935573`.
Navigaci a přesné volby popisuje [návod exportu](../architecture-json-cli.md#atomic-topology-export-t038).
T038-AC06 zůstává `PARTIAL`. Vlastní produkčně věrný průchod s více
repozitáři, extrakcí, katalogem, topologií, explain a exportem v T041
má stav `NOT_RUN`. [Zadání T041](../tasks/T-041_verify-architecture-acceptance.md)

## S13-W03 — skutečná výjimka v nativní fixture

[#191](https://github.com/p-rum/kgmaker/pull/191) zůstává v chronologii jako
`3dc249ec66855671f6b78fd6fc86e02603521553`. Jeho přímý cílený běh
má 3 PASS / 0 SKIP, raw exit 0. [Dřívější doklad #191](207_allowRuntimeValueCallCompanions.md)

[#201](https://github.com/p-rum/kgmaker/pull/201) bylo sloučeno
27. listopadu 2026 v 17:50:06 UTC jako
`8fba8bbd51a85e60eabd378b83439eb95413822b`. Rodiče jsou
`eaf6dce8f0914fb0da8ac4d727c1e67672fe8ac5` a
`99c661000d2f6d32e7bdf09b0389cc41f90c4dbe`. Výsledný strom
`1f4493dc5e8496d2f4740cb85c85060689571b95` je shodný se schváleným headem.
T045 ověřil přesnou dvojici. T052 dokončil výřez v iteraci 0.
Doprovodná výjimka zůstává v exportu. Import ukládá jeden hodnotový doklad
a zachovává ostatní grafové hrany. Čerstvé přesně schválené mapování
dokládá `PARTIAL/UNASSESSED` pro jeden běh. Negativní vstupy data-check zachovávají
`UNKNOWN`. S13-W03 a AC13 zůstávají `PARTIAL`. Předintegrační výsledek
a shodu instrukcí `copy()` popisuje [Change217](217_verifyRuntimeThrewCompanion.md).

| Revize a kontrola #201 | Výsledek | SHA-256 dokladu |
| --- | --- | --- |
| Přímý cílený běh na merge `8fba8bb` | 14 PASS / 0 SKIP, raw 0 | JUnit `c4cf29b8e2e5e92c58242eceb98e43735f4763bf76d0ba4ca3a2e4366bbdf6c9` |
| Samostatný Javac/Java průchod na merge `8fba8bb` | Stejný i následující řádek, obě kompilace i spuštění Java raw 0. `THREW → PRESENT → RETURNED`, delty řádků 0 a 1. | JSON `0293bfa9080d16c51a0152719534967fee3e1b1648915ac2989b294f1688d4ba` |
| Cílený nativní běh na schváleném headu `99c6610` | 17 PASS / 0 SKIP, raw 0. Obě umístění hooku, neplatný doprovod, v2 a plánovač. | JUnit `b6ad65b29cc93e7a07522849300369529507346d527802eaf6a86576c13c11d2` |
| Úplný standardní běh na schváleném headu `99c6610` | 2 787 PASS / 1 409 SKIP / 1 očekávaný XFAIL, raw 0 | JUnit `9f8261ce32deb59187dfa4c8f4b929a874798a0783a1f3673e2749b2259efd88` |

Přímé ověření merge zahrnuje obě skutečná umístění hooku, odmítnutí
neplatného doprovodu a čtení v2. V samostatné sondě zůstaly původní symboly
i bajty sledovaných vstupů. Sémantická validace a plošný plán mají raw exit 0.
Přijatý graf po #201 má 523 epizod. Úplná standardní sada přímo na merge
má stav `NOT_RUN`. Souhrnný přijatý doklad #201 má SHA-256
`3485313d2fd59d0e2843653191a4ce0325275295e6399306ead271383d155bf8`,
doklad schváleného headu
`f90d7d46ada38e38e1d1a62e484115deaf8d72fe67eea4c6019fd2ff7ba852db`.

## T003-S10-W02 — čtecí dopad původního CREATE na omezení Flyway

[#202](https://github.com/p-rum/kgmaker/pull/202) bylo sloučeno
27. listopadu 2026 v 18:24:51 UTC jako
`b9ad22ed558412c017eb35000ac6b6b4a04f7eb1`. Rodiče jsou
`8fba8bbd51a85e60eabd378b83439eb95413822b` a
`acb1d3f4a1c7f07e2339432c1cea7cde3d4d68a9`. Výsledný strom
`2ae272a66516e8c6a22d1ec5cc3c0802b1d316ac` je shodný se schváleným headem.
T045 schválil přesnou dvojici a T052 dokončil výřez v iteraci 1.
`kgmaker impact --evidence-only` čte uložené důkazy a vybere samostatně
deklarované omezení, pokud prokazují vlastnící tabulku, její původní
`CREATE TABLE` a konkrétní deklaraci omezení ve stejné generaci.
Navazující selektivní zápis do grafu a revizí má vlastní kroky.
[Implementace a hranice](218_recheckOwnedFlywayConstraints.md) ·
[Posudek T045](https://github.com/p-rum/kgmaker/pull/202#issuecomment-7225448966)

| Revize a kontrola #202 | Výsledek | SHA-256 JUnit |
| --- | --- | --- |
| Přímý nativní běh na merge `b9ad22e` | 73 PASS / 0 SKIP, raw 0 | `c63028db2db320b763228513fd08b37f9cbc2d0facaa3809001dbd3cea73d5f7` |
| Cílený nativní běh na schváleném headu `acb1d3f` | 73 PASS / 0 SKIP, raw 0 | `0c8cf9f7d0aaf645fec195fbd09ad6f65cf6c418d5777a391885edc4b2a1ca5d` |
| První úplný běh na schváleném headu `acb1d3f` | Šest chyb sdílené fixture `ensurepip`, raw 1 | `856598a647e09524631f468c73eb0097804f8ff01dde03ac681c9e226050aa03` |
| Opakovaný úplný běh stejného headu `acb1d3f` | 2 799 PASS / 1 409 SKIP / 1 očekávaný XFAIL, raw 0 | `4c721ac6c7af47ba0679fad5f7ee2ae67aa865324a2390f53e2cce0cda800c22` |

Na merge prošly tři samostatné sondy a sémantická validace s plánovačem.
Přijatý graf po #202 má 524 epizod. Úplná standardní sada přímo na merge
má stav `NOT_RUN`. SHA-256 souhrnného dokladu merge a přímého ověření je
`759ee23dc71bb9e2714f23583de8c49910d9b6b6fabe6e95ee6925be064af3b7`.
W02-AC01 zůstává `PARTIAL`. W03 nadále vyžaduje `VERIFIED_IN_SCOPE` u W02.

## T043 — omezení HTTP přílohy ve vztahových pohledech

[#203](https://github.com/p-rum/kgmaker/pull/203) bylo sloučeno 2. prosince 2026 v 07:32:51 UTC jako
`ec7e9a9c6ad8d8a0405fb54b73a5eeb44ec7a8cb` s ověřeným stromem
`4a5b1fe559b07c496ff15d4114e86c697629415e`. Rodiče jsou
`b9ad22ed558412c017eb35000ac6b6b4a04f7eb1` a
`fc14eb15455fa43413cd2dafbe557a5d3f7f1948`.
Přímo na merge: 141 PASS / 0 SKIP a dvě skutečná SVG s bajty shodnými se schváleným headem, raw exit 0.
SHA-256 přímého JUnit je `758bd14e9137c789dbb27c06534b1f1ca5910f21d3063fc1e4037c12b416a2cf`.
Doklad přímého ověření má SHA-256 `aef93e3a7ca4ad62c04ab1e6ef308d43feae15aadc9468d2bc55f2ed35a477b9`.
Obslužný monitor skončil kódem 1 po zapsání kódu 0 samotného běhu.
Samostatná kontrola načetla výsledný JUnit, obě skutečná SVG, otisky
vstupů a nástrojů i uložené návratové kódy. Sémantická validace a
plánovač na merge vrátily raw exit 0. T045 schválil přesnou dvojici a
T052 uzavřel dílčí krok v iteraci 0. Přijatý graf po #203 má 525 epizod.
Úplná standardní sada přímo na merge má stav `NOT_RUN`.

Na schváleném headu prošlo 141 nativních testů bez přeskočení s Javacem,
TypeScriptem, Mermaid a skutečným SVG obou pohledů, raw 0.
SHA-256 JUnit je `587cbf9063dd69581de4477d14aec6f9ef5f6ccba6da7d88e0b55a72c03f2a8d`.
Úplný běh stejného headu měl 2 808 PASS / 1 409 SKIP / 1 očekávaný XFAIL,
raw 0. SHA-256 JUnit je `393a99baf71244814d8c347e3a17dc6b23504d1dae54b9decf28fa6f1342ca13`.

`integrations` a `data-flow` uchovávají nejvýše 256 řádků HTTP přílohy
a při překročení zveřejní počet a otisk vynechaných ID ve všech třech
formátech. T043 zůstává `MERGED / PARTIAL`. Zbývají meze vazeb návratové
hodnoty, další strukturální mezery a celkový bajtový rozpočet.
[Implementace](219_boundFlowHttpAnnex.md)

## T008 — oddělené vlastnictví v monorepu

[#204](https://github.com/p-rum/kgmaker/pull/204) bylo sloučeno 2. prosince
2026 v 07:58:28 UTC jako `a09ff98c408ecf499fe36ff00b98814ffa45425a`.
Rodiče jsou `ec7e9a9c6ad8d8a0405fb54b73a5eeb44ec7a8cb` a `59f92e0fced8dc6ad8b3b5c25d39ffc62c1e9607`.
Výsledný strom `b9b1ef20d70364b11c2719230559cd0a3224b2c8` je shodný se schváleným headem.
T045 schválil přesnou dvojici a T052 uzavřel dílčí krok v iteraci 0.
Repozitářové `SOURCE_ONLY` pokrytí bez modulu rozlišuje vlastníky
oddělených cest a zachovává `AMBIGUOUS` při překryvu stejného souboru.
Pokrytí modulu zůstává `UNKNOWN`. Nativní scénář se dvěma checkouty
ověřil přesnou statickou OpenAPI v1 vazbu, odmítnutí v2, izolaci scope,
vysvětlení a publikaci JSON, Markdownu a Mermaid. `NOT_OBSERVED` a
`UNKNOWN` zůstaly zachované.
[Implementace a přípravné výsledky](220_retainDisjointSourceOwners.md)

| Revize a kontrola #204 | Výsledek | SHA-256 JUnit |
| --- | --- | --- |
| Cílená sada přímo na merge `a09ff98` | 121 PASS / 0 SKIP, raw 0 | `f750b8192c7c2b5ce96f8165118140d00143f7699926337dc962da25e025d5a7` |
| Nativní HTTP scénář přímo na merge `a09ff98` | 1 PASS / 0 SKIP, raw 0 | `541d12351e9642a2c62b6c791ffc8cb21bc99e28c818258c633490e7b5707708` |
| Cílená sada na schváleném headu `59f92e0` | 121 PASS / 0 SKIP, raw 0 | `88b9bf1e58cbd216ddafb09e4bd44345ce0c80e665c5aa097728a7e38f65b023` |
| Nativní HTTP scénář na schváleném headu `59f92e0` | 1 PASS / 0 SKIP, raw 0 | `57e41d615e75ba3f322cad43bba19c2b2e5a9a66d067d03260ff5500eec804c1` |
| Kontroly rolí na schváleném headu `59f92e0` | 23 PASS / 0 SKIP, raw 0 | `cf1dd86224216f700e04646c9ef913bf78efc31f9f2f55886de6db9707f08e7a` |
| Úplný standardní běh na schváleném headu `59f92e0` | 2 812 PASS / 1 409 SKIP / 1 očekávaný XFAIL, raw 0 | `712cd828c0c2240430ec6eaedbd513e07f53d53f4233c5586df5f5ff1624e5ba` |

Obslužný monitor přímého ověření oznámil kód 1 po zapsání kódu 0 samotného
běhu. Samostatná kontrola načetla oba JUnit, otisky vstupů a nástrojů
i uložené návratové kódy. Sémantická validace a plánovač na merge
vrátily raw exit 0. Přijatý graf po #204 má 526 epizod. Souhrnný doklad
merge má SHA-256 `47d7dad27e00a3035b0fe25e21cb60813744977e8831c27f06ab9bee3ad6a582`.
Úplný standardní běh přímo na merge má stav `NOT_RUN`.
T008 zůstává `MERGED / PARTIAL`. Úplná přejímka T041 zahrnující Kafka realms,
DB, externí systém i chybějící checkout zůstává `PLANNED / NOT_RUN`.

## T034 — příprava a validace z dodaných souborů

[#205](https://github.com/p-rum/kgmaker/pull/205) bylo sloučeno
2. prosince 2026 v 08:27:51 UTC jako `59a1f5bb7e380ef9bdf623330aa13d5bc639d93c`.
Rodiče jsou `a09ff98c408ecf499fe36ff00b98814ffa45425a` a `9e6056a767b24f7fac40aa1b49bb186df7f21c46`.
Výsledný strom `11998c727fd9dfe4bf01bd6649da7ca291fbda23` je shodný se schváleným headem.
Čtecí příkazy `process prepare` a `process validate` používají původní
T030/T031 nad výslovnými soubory v koordinátoru. Při chybě zůstane
poslední platný artefakt i vstup zachovaný. Návrh má stav `PROPOSED` a
vyžaduje review. T052 uzavřel vymezený krok v iteraci 1 poté, co dva
zastaralé údaje nahradily odkazy na ověření. Kód a testy byly shodné
s první revizí. T045 schválil přesnou dvojici.
[Implementace a přípravné výsledky](221_prepareValidateProcessFiles.md) ·
[Použití příkazů](../process-paths.md#prepare-and-validate-supplied-process-files-t034)

| Revize a kontrola #205 | Výsledek | SHA-256 JUnit |
| --- | --- | --- |
| Přímý nativní běh na merge `59a1f5b` | 180 PASS / 0 SKIP, raw 0 | `3658cce1862dbaf711711fca9ff4a361492941e28916617d2e9c701519c24cdc` |
| Nativní běh schváleného headu `9e6056a` | 180 PASS / 0 SKIP, raw 0 | `a4ab554932af14e81926d981acdd4ccc4d11b612125b90c2582f3c8c7d0ef83d` |
| Úplný standardní běh schváleného headu `9e6056a` | 2 826 PASS / 1 409 SKIP / 1 očekávaný XFAIL, raw 0 | `8d751c40350b0f549045f941cb13ed86654f25e69ebf4c47f86763299a1999e1` |

Přímé veřejné příkazy mají raw kódy 0, 0 a 2 při
`CANDIDATE_PACKET_MISMATCH`. Zamítnutí nevydalo stdout. Bajty i časové
údaje zdrojových souborů a posledního artefaktu zůstaly shodné.
Obslužný monitor oznámil kód 1 po zapsání kódu 0 samotného běhu.
Samostatná kontrola načetla JUnit, přesné příkazy, návratové kódy,
otisky vstupů a nástrojů. Sémantická validace a plánovač na skutečném
merge mají raw exit 0. Přijatý graf po #205 má 527 epizod.
SHA-256 souhrnného dokladu merge je `d741e60fcb23826b44200bdf1e3426c3664499f2e7f31e14806b1d6154e4e033`.
Úplný standardní běh přímo na merge má stav `NOT_RUN`.

T034 zůstává `MERGED / PARTIAL`. Dohledání review revize, výstupní
adresář packetu, další formáty, `apply` a `review` zůstávají otevřené.
Úplné T040 zůstává `PLANNED / NOT_RUN`.

Následné čtení uživatelských návodů našlo zastaralé zmínky o plánované
přípravě a validaci. [README](../../README.md), [návod k procesu](../process-paths.md#prepare-and-validate-supplied-process-files-t034),
[příprava packetu](../process-label-packets.md) a
[validace anotací](../process-annotations.md) odkazují na dodaný čtecí
postup T034. Starší technické popisy T030/T031 a chybějící kroky životního
cyklu si zachovávají původní rozsah. Plán je po úpravě těchto čtyř dokumentů
bajtově shodný s návrhem stavových matic.

## T003-S10-W02 — čtecí dopad posledního přejmenování vlastní tabulky

[#206](https://github.com/p-rum/kgmaker/pull/206) bylo sloučeno
2. prosince 2026 v 08:54:47 UTC jako `7f56be802cb28ad56898c87c9a15c3595f0d62f2`.
Rodiče jsou `59a1f5bb7e380ef9bdf623330aa13d5bc639d93c` a `55f348814ab1e24b52ba4955f7f20e94e35caf46`. Strom `d05e1555e3b318450a5259269f2ebf3a6d75395d`
je shodný se schváleným headem. T045 schválil přesnou dvojici a
T052 uzavřel vymezený krok v iteraci 1.
[Implementace a první reprodukce](222_recheckOwnedFlywayTableRename.md)

Read-only report přidává důvod revalidace pro doložené verzované
přejmenování vlastní tabulky Flyway. Vyžaduje samostatný důkaz poslední
operace tabulky i omezení. Replay ověří načtené bajty před využitím
checkpointu. Nestabilní čtení zachová ověřený prefix. Veřejný formát
`schema inspect` a dřívější důvod #202 zachovávají stávající kontrakt.

| Revize a kontrola #206 | Výsledek | SHA-256 JUnit |
| --- | --- | --- |
| Přímý nativní běh na merge `7f56be8` | 96 PASS / 0 SKIP, raw 0 | `b3f86e5264e5a68c44e56967804dd92c1bc6421bec39146ef99dd8f201dbb778` |
| Nativní běh schváleného headu `55f3488` | 96 PASS / 0 SKIP, raw 0 | `5a1e8433b4f77870a3d43f7d3acd8cccab21d45c70c134d8f6ca7a08bbd55af1` |
| Úplný standardní běh schváleného headu `55f3488` | 2 845 PASS / 1 409 SKIP / 1 očekávaný XFAIL, raw 0 | `3f157b1eee2691f960f1f9b21302113bb4258e99d089ba6cb09ada4ea080413e` |

Na obou nativních bězích prošly tři historické sondy. Obslužný monitor
přímého běhu oznámil kód 1 po zapsání kódu 0 samotného běhu. Samostatná
kontrola načetla JUnit, výsledky sond, vstupní otisky a návratové kódy.
Přímo na merge prošla sémantická validace a plánovač. Přijatý graf po
#206 má 528 epizod. SHA-256 souhrnného dokladu je `240ea33044386fa96be6d1bf30dfef8a05647cdbeb4a3e0d24831f21cece38f4`.
Úplný standardní běh přímo na merge má stav `NOT_RUN`.

W02 zůstává `MERGED / PARTIAL` a W03 vyžaduje `VERIFIED_IN_SCOPE` u W02.
Souborový report dokládá čtecí vymezený případ. Širší selektivní zápis do
grafu a revizí má vlastní kroky. [#116](https://github.com/p-rum/kgmaker/issues/116)
zůstává otevřené pro compiler evidence cache.

## Hostované workflow

Test a PR Review Agent u #199 až #203 měly stav `completed/success`.
Přímé Cloud výsledky výše mají vlastní rozsah a vlastní doklady.

- [#199 Test](https://github.com/p-rum/kgmaker/actions/runs/46037168243) · [#199 PR Review Agent](https://github.com/p-rum/kgmaker/actions/runs/46037168203)
- [#200 Test](https://github.com/p-rum/kgmaker/actions/runs/46040003737) · [#200 PR Review Agent](https://github.com/p-rum/kgmaker/actions/runs/46040003615)
- [#201 Test](https://github.com/p-rum/kgmaker/actions/runs/46043012025) · [#201 PR Review Agent](https://github.com/p-rum/kgmaker/actions/runs/46043011980)
- [#202 Test](https://github.com/p-rum/kgmaker/actions/runs/46046739071) · [#202 PR Review Agent](https://github.com/p-rum/kgmaker/actions/runs/46046738983)
- [#203 Test](https://github.com/p-rum/kgmaker/actions/runs/46050589078) · [#203 PR Review Agent](https://github.com/p-rum/kgmaker/actions/runs/46050589044)

U #204 skončil první compiler job před zkouškami při stahování Maven
3.9.9 s HTTP 429 a kódem curl 22. Opakování stejného páru revizí dokončilo
všech devět úloh úspěšně. Samotný compiler job zaznamenal 1 457 PASS / 1 SKIP.
PR Review Agent prošel.
[První compiler job #204](https://github.com/p-rum/kgmaker/actions/runs/46835439276/job/143302593028) ·
[Opakování #204](https://github.com/p-rum/kgmaker/actions/runs/46835439276/job/143305644162) ·
[#204 PR Review Agent](https://github.com/p-rum/kgmaker/actions/runs/46835439223)

U #205 prošlo všech devět úloh Test a PR Review Agent.
[#205 Test](https://github.com/p-rum/kgmaker/actions/runs/46839937113) ·
[#205 PR Review Agent](https://github.com/p-rum/kgmaker/actions/runs/46839937187)

Pro #206 osm hostovaných úloh a PR Review Agent skončily úspěchem při pozorování 2. prosince 2026.
[#206 Test](https://github.com/p-rum/kgmaker/actions/runs/46843395795) ·
[#206 PR Review Agent](https://github.com/p-rum/kgmaker/actions/runs/46843395660)

## T048-S01 — omezená kontrola plánovače

Příkaz `kgmaker completion plan --jobs 32 --root <overlay>` nad výchozí
stavovou maticí i externím návrhem skončil kódem 0. Výchozí plán má SHA-256
`52a45b656c4de536a6b3b4a2db721da3b3a6a37bd67020f8c938b340dae8ea43` a je bajtově shodný s přijatým plánem po #206.
Plán přípravného návrhu má SHA-256 `a350502c207260377834efcfe2c1929ede54ef5dd6e33375684ce610a4b7b666`.

| Předmět | Stav | PR po doplnění |
| --- | --- | --- |
| T039 | IN_PROGRESS / PARTIAL | 199 |
| T038 | MERGED / PARTIAL | 194, 200 |
| T003-S13-W03 | IN_PROGRESS / PARTIAL | 171, 181, 191, 201 |
| T003-S10-W02 | MERGED / PARTIAL | 130, 175, 178, 184, 189, 202, 206 |
| T043 | MERGED / PARTIAL | 173, 203 |
| T008 | MERGED / PARTIAL | 29, 204 |
| T034 | MERGED / PARTIAL | 177, 198, 205 |

Mění se důkazy a PR těchto sedmi řádků. Plán má stejných 135 položek
a stejné pořadí 32 vybraných akcí. T040 a T041 zůstávají `PLANNED / NOT_RUN`.
T044 zachovává blokující T039 a T003-S10-W03 zachovává povinně ověřenou
závislost na T003-S10-W02. Registr specifikací ponechává stávající identity
a závislosti. Při přípravě externího návrhu `<overlay>` měly integrační
ověření, zachycení sémantického grafu a formální review stav `NOT_RUN`.
Doklady pro konkrétní revizi a stav review eviduje [#207](https://github.com/p-rum/kgmaker/pull/207).
