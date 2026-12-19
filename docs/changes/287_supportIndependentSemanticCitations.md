# Nezávislé sémantické citace jedné relace

[T047-S03 a AC03](../tasks/47_addReliableIncrementalContext.md) ·
[T003-S10-W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) ·
[Vlastnictví podle T048-S04](../tasks/48_completeImplementationHandoff.md).
Příprava proběhla nad skutečným main
`86e214bc2266cb5f7ac88793d9218856b2312d77` se stromem
`c466985e3f13aa220b6141c1115704ba921b09a5`.

## Deklarace a čerstvost

Dva soubory v cílovém projektu mohou nezávisle doložit stejnou sémantickou
relaci. Původní formát přijímal jednu citaci a odmítal dva řádky se stejnou
relací. Sémantický artefakt v3 nyní přijímá na jednom řádku pole
`supports`. Každá položka je nezávislá alternativa a potřebuje
`source_file`, `source_line`, `evidence` a přesný `sha256` zdroje.
Historické primární údaje musí souhlasit s prvním členem. Soubor lze
použít jednou v téže relaci. Všechny položky patří ke stejnému typu,
konfidenčnímu štítku a váze relace. Dva samostatné řádky se
stejnou logickou relací zůstávají neplatné.

Projekce vytvoří jedinou hranu s existujícími `evidence_ids`. Každý
aktuální člen má samostatný důkaz `SYNTAX_CANDIDATE` a vlastní otisk,
řádek a text. Ztráta citace odvolá právě její důkaz. První zbývající člen
poskytne primární citaci, identita relace a identifikátory ostatních
důkazů se zachovají. Změna LF na CRLF odvolá citaci vázanou na původní
bajty. Po ztrátě poslední citace relace zmizí. Formáty grafu v1–v3 a
stávající sémantické artefakty i patche s jedinou citací zůstávají čitelné.

## Příprava změny a uložení

Po změně souboru připravte `semantic update` před obyčejným `update`.
Paket váže dotčené zdroje na jejich přesné otisky. `update` ihned
zobrazuje pouze aktuální důkazy. Ověřený `semantic apply` trvale
odstraní neaktuální podporu ze sémantického artefaktu. Před tímto
uložením se bitově shodný zdroj může znovu uplatnit. Po uložení je
pro návrat potřeba nová autorská citace. Opakování shodného patche
nevytváří další relaci ani důkazy. Výslovný `remove_edges` znamená
odvolání celé relace a vyžaduje aktuální dříve zachycený záznam.

```sh
kgmaker semantic update --root ./service --base HEAD
kgmaker semantic apply --root ./service
kgmaker semantic validate --root ./service
kgmaker update --root ./service
kgmaker status --root ./service
```

Příprava paketu odvozuje cestu smazaného souboru z předchozího grafu.
První příkaz proto patří před obyčejný `update`. Samostatná sonda tohoto opačného pořadí
vrátila u obou verzí kódy `[0,2,0]` a paket nevytvořila. Nová projekce
v opačném pořadí přesto zachovala hranu s druhou citací.

## Rozsah kontrol

Nové testy na původním produktu daly 7 FAIL a 2 PASS s kódem 1.
JUnit SHA-256 `c1fa88c0a745d567073da47ec8558786b1f3eeeb6742d64e77c145c0f436a873`.
Na připravené opravě prošlo všech 200 vybraných testů bez přeskočení s kódem
0, z toho 9 nových případů podpory. JUnit SHA-256
`90cd53798e950bb573dc1cb24901b9bebea122ea3a61c5d749804c07ccfef288`.
Následné review odhalilo dvě mezery v připravené opravě. První změna
mimo dokládaný vztah mohla při pozdním přepisu LF na CRLF odebrat
nepříslušnou uloženou citaci. Druhý případ umožnil staršímu pokynu
odstranit novější jednocitační zápis stejné relace. Patch nyní ověřuje
otisky všech typovaných podpor, které při zápisu vyhodnocuje. Výslovné
odvolání ověřuje předaný záznam, pokud je typovaný zachycený nebo aktuální
tvar. Obě nové regrese na první implementaci selhaly s kódem 1
a JUnit SHA-256 `4b5491f70e2e042154824b1b03133b69eb39d2fa2345420e45b68477aabb9f3d`.
Na opraveném zdroji prošlo 68 cílených testů bez přeskočení s kódem 0.
JUnit SHA-256 `dbab5a03b5734cc283815dce1454d0082598da71e25357c489aab66925a3d56e`.
Obě veřejné nezávislé sondy nyní zachovají starý artefakt a vrátí kód 2.
SHA-256 dokladu `69d73fcc96f41152f3e3c9fa9f9c75d78057d960a271100236667b75c64c2162`.

Další review ověřilo souběžné autorské změny. Starší paket nyní
zachovává novější platnou skupinu mimo svůj rozsah. Citaci mimo svou
zdrojovou evidenci nesmí trvale odvolat. Při zápisu téže relace porovnává
předaný a aktuální záznam, včetně případu, kdy novější uživatel relaci
odvolal. Opakování shodného patche zůstává bezpečné. Prázdný patch po
úpravě komentáře u stabilního endpointu zachová obě platné citace.
Při nahrazení endpointu jinou identitou se stará relace odvolá.

Pro tyto případy měla předchozí příprava 4 FAIL a 2 PASS s kódem 1
a JUnit SHA-256 `e6a19c85c8daa04efe2e97c2e7cac4f548324a2decc87ecdc7810a430a97d0e3`.
Tato mezilehlá příprava měla 74 průchodů bez přeskočení s kódem 0 a
JUnit SHA-256 `9bbb193138ebca5ddc9db235a767f88dc4aaed56abfe531d28469a36bc6c7985`.
Původní tři sondy correctness mají na stejném zdroji tři průchody s
kódem 0 a JUnit SHA-256 `c478fabc966a26fba3a05248a091f0cc33bbebb5630676071bec94383ffffba6`.
SHA-256 nezávislého vstupu Steelman a jeho opakovaných výstupů
`a4c31e97e2e23d8c433f2c994c1562266534fd7cf48aaf89eefca0e548e47406`.

Poslední oprava při `semantic apply` bere v úvahu i výslovně znovu
předložený koncept. Platná aktualizace konceptu se stejným ID zachová
hranu i oba identifikátory důkazů. Stažení konceptu odvolá hranu.
Neplatný koncept přeruší zápis a zachová starý artefakt i výstupy.
Při prvním přidání typované hrany vrátil starší návrh při konfliktu
kód 2 a zachoval novější platný zápis s jedinou citací. Opakování
shodného patche zachovalo výsledek.

Na předchozí přípravě měly čtyři aktuální případy 2 FAIL a 2 PASS s kódem 1
(JUnit SHA-256 `82a007b79801c6f4a63aa399804dab44abac239db767a4218720342f66af36d1`).
Přesná oprava nad uvedeným základem má 78 cílených průchodů bez přeskočení
s kódem 0 (JUnit SHA-256 `1207c7c840f174f1cf1d5f391a2771cf680e496f6ee1c0fe980e2a62caf1b815`).
Opakovaná nezávislá veřejná sonda obnoveného konceptu má jeden vztah a
stejné dva důkazy. Sonda skutečného stažení má nulový stav vztahu i důkazů.
SHA-256 výstupu je `c290ce675a3bb94cd069b52b885a49a1b2c91dff4455f34d38cc1519251282df`.
Nezávislá sonda pozdního prvního přidání před opravou přepsala novější
záznam s kódem 0. Po opravě vrátila kód 2 a zachovala bajty novějšího
záznamu i všechny tři existující výstupy. JUnit SHA-256 opraveného běhu je
`a37c16811fdfdb7e36e000f3bb3ae14faa58582c134330cf4fc8f241a859abd5`.

Soukromá zkouška přenosu stejných dvou upravených cest na následný main
`d47ee30fdfb58d4358150c2dd9c1a8bdf2998fab` prošla 26 cílenými případy
s kódem 0 bez přeskočení včetně kontroly blokování W03 a opakování čtyř
nezávislých scénářů. JUnit SHA-256
`73c5b2e93e887a380444c16d4a7a208426885344adb09d852791b9cf94e930d5`.
Další tři nezávislé scénáře ověřily zachování novější skupiny, přesný
konflikt se zápisem jediné citace i odmítnutí pozdní změny bajtů.
SHA-256 výstupu `409cdb605879a11f6227072d6e95c1d1f6d06119fc9a3ba184f1ffdcc147e6db`.

## Přidání citace a souběžné odvolání

Paket vedle seznamu dotčených relací zachycuje kompaktní úplný stav
klíčů sémantických relací. `semantic_edge_state` obsahuje pro každý klíč
otisk původního řádku a počet jeho citací. Stav je součástí ověření
`update_id`. `semantic apply` jej porovnává u dotčených nebo požadovaných
typovaných relací. Zbytek artefaktu může obsahovat jiné novější změny.
Pakety starého formátu pro jednocitační údaje zůstávají použitelné.
Před změnou typované podpory pomocí starého paketu je nutné znovu
spustit `semantic update`. Nastavení rozpočtu pro textové diffy se nemění.

Je-li dříve zachycená relace aktuální, patch může přidat další nezávislou
citaci z nového zdroje, který je v jeho rozsahu. Uložené citace si
zachovají pořadí a identitu. Opakované podání pozná původní část seznamu
podle otisku a počtu citací. Pozdě uplatněný návrh nemůže obnovit nověji
výslovně odvolanou relaci, ani když jeho seznam dotčených relací zůstal
prázdný a podklady se nezměnily. Stejná ochrana brání přepsání novějšího
zápisu s jedinou citací.

Návrh před touto opravou prošel dílčí kontrolou přidání po jedné a dvou
citacích, ale v další nezávislé sondě obnovil relaci odstraněnou po
přípravě paketu. Poslední dva regresní případy na předchozím zdroji
vrátily 2 FAIL s kódem 1. JUnit SHA-256
`a1f2a30de3f3b9f699a741e337785260b15fa34f387facab883caeafeb02b4c0`.
Po opravě soukromá zkouška nad main
`04b016a15519a38f26ea3a97f9b1cb60f4eb1f74` prošla 88 cílenými případy
bez přeskočení s kódem 0. JUnit SHA-256
`155f02b4e5c4fa1caa579f6597f8f9ae079cbd8c3b71329bec7ede6463ddd00e`.
Nezávislá veřejná sonda přidala citaci v obou případech a opakování
vrátilo kód 0. SHA-256 výstupu
`2e1080318459c2276203d7b277866415e84e98133be7486771e59f4b2fce2cc1`.
Sonda odvolané relace nyní vrací kód 2 a potvrdila shodné bajty i časy
uloženého artefaktu a tří výstupů, bez následného obnovení hrany.
SHA-256 výstupu `22cffaa0c9c72105aa7808e5bbb489ab8e6f2d0c1b04be488f320d0e262221ad`.

## Pozdní změna při zápisu sémantického patche

Na zveřejněné revizi `b186c8815ecc4fef3fba1fb7c10ae4c9691e4d85`
nezávislá sonda změnila LF na CRLF po zachycení zdrojů, při převzetí
skutečného zámku zápisu. Volání `semantic apply` původně vrátilo 0 a
uložilo artefakt, který bezprostřední `semantic validate` odmítl s kódem 2.
Změna provedená před zachycením už byla správně odmítána. Opakování
původní sondy má shodný výsledek se SHA-256
`85c9543cf53d93f992fa4ff66a5146a76e8739bb051083f844db6d6327d91a18`.

`semantic apply` znovu kontroluje použité typované citace a zachycené
absence po `fsync` dočasného souboru, ještě před atomickou výměnou
artefaktu a pod dosavadním zámkem. Změna relevantního souboru, nedostupný
vstup nebo návrat odstraněného souboru vrátí 2 a zachovají artefakt i
pohledy. Běžné nesouvisející vstupy se znovu nečtou. Starší jednocitační
patch nad jednocitačním artefaktem používá stávající cestu.

Na původní revizi tři nové regrese selhaly a jedna kontrola nesouvisejícího
souboru prošla. Kód 1, JUnit SHA-256
`b6198b221dab0713ac6b731dc4d885a91287eb8835fc80d9ceb14f7f933ba48a`.
Po opravě prošlo 92 cílených případů bez přeskočení s kódem 0.
Zkoušky zahrnují změnu při převzetí zámku i po `fsync`, návrat smazaného
souboru, zachování bajtů a časů výstupů, opakování po ustálení zdrojů i
předchozí scénáře W02. JUnit SHA-256
`c4b7e4ba0f0aa54ad46ad051f8a56bad47fea46d464049effa959b6a6f328f98`.
Stejná nezávislá sonda na opraveném zdroji odmítla oba případy kódem 2,
bez zápisu sémantického artefaktu a beze změny grafu nebo pohledů.
SHA-256 výstupu `b2f8802426a87b3b4bdb22aa6c02f6ca3b7fe06b4088dd5d1c775f4195084f77`.

## Dříve citovaný soubor mimo index

Předchozí kontrola zaměňovala fyzicky přítomný neindexovatelný soubor
za smazaný soubor. Příprava u dříve citovaných cest s nulovým raw údajem
ověřuje stav cesty. V `semantic_source_omissions` rozlišuje nepřítomnost,
adresář a běžný soubor mimo index. Údaj je součástí výpočtu `update_id`.
Platí i pro cestu změněnou v dřívějším commitu bez řádku v aktuálním
rozdílu Gitu. Starší paket může použít svůj řádek pro změněný neindexovatelný
soubor. Pro adresář nahrazující původní soubor je třeba připravit nový paket.

Při atomickém zápisu se opakuje omezená kontrola cesty a způsobilosti
k indexaci. Soubor s neplatným UTF-8, nad existujícím limitem skeneru nebo
s rozpoznaným markerem generované zprávy může zůstat mimo index a trvale
pozbýt původní citace. Zbývající důkaz si zachová ID. Po obnovení indexovatelnosti
nebo návratu skutečně smazané cesty `semantic apply` odložený zápis odmítne.
Odmítnutí zachová bajty a časy artefaktu i pohledů. Celý repozitář se znovu
neprochází a výhradně původní jednocitační vstupy zůstávají kompatibilní.

Na předchozí přípravě selhaly právě tři případy neindexovatelného zdroje
bez řádku v Git diffu a dalších deset kontrol prošlo. Kód 1, JUnit SHA-256
`d2117984951c32d77241a43b38e2726d30b52d487547e3727a4698c6270733ab`.
Na opraveném zdroji nad `198c6715f91a46316bf21ad2b7b244730370fed7`
prošlo 101 cílených testů bez přeskočení s kódem 0. JUnit SHA-256
`5e3158349a581288b65d4e62d76256a36e8d11955044fbf2ec06e8d7d487aaa4`.
Opakovaná nezávislá sonda ukázala pro všechny tři druhy dříve commitnutých
neindexovatelných souborů i pro skutečné smazání kódy `0, 0, 0, 0`
pro `semantic apply`, `semantic validate`, `update` a `status`. Původní
identifikátor důkazu z druhé platné citace zůstal shodný.

## Adresář na místě dříve citovaného souboru

`semantic apply` odvolá starou citaci, pokud na její cestě zůstává adresář
zachycený při přípravě. Ověření sleduje pouze metadata položky adresáře.
Soubory uvnitř mají vlastní pravidla indexace. Pokud se
mezitím na zachycené chybějící cestě objeví adresář nebo se zachycený
adresář změní na soubor, zápis vrátí kód 2 a zachová artefakt i pohledy.

Předchozí příprava odmítla oba stabilní případy nahrazení souboru
adresářem, se samostatnou změnou v Gitu i po commitu mimo rozdíl.
Kontroly vykázaly 2 FAIL a 8 PASS s kódem 1. JUnit SHA-256
`604504488f7f90ec623fb8b1b5aa61baa0d855ef5e2ddacbeba1aae7def35c11`.
Na opraveném zdroji nad `198c6715f91a46316bf21ad2b7b244730370fed7`
prošlo 105 cílených testů bez přeskočení s kódem 0. JUnit SHA-256
`8046d6c2839c2e03724a29ae7cf5559af7a904e4452cdbda3775d41476ac6793`.
Opakovaná nezávislá sonda v obou případech zachovala druhý důkaz se
shodným ID a vrátila `0, 0, 0, 0` pro `semantic apply`,
`semantic validate`, `update` a `status`.

Stavová matice obnovuje strojově čitelný zápis vlastníka T047-S03.
Vlastníkem zůstává T003-S10-W02 a stav je `IN_PROGRESS/PARTIAL`.

Samostatná kontrola závislosti W03 prošla s kódem 0.
JUnit SHA-256 `1998a5264e0c1c0ff98581bdd7d03c0946ced6163bd9b75145ec633354523181`.
Kontroly používají dočasné cílové repozitáře, veřejné příkazy, skutečné Git
pakety, formát uloženého grafu a oba generované pohledy. Úplná sada
zveřejněné revize, konečné nezávislé review a ověření merge mají v této
přípravné fázi stav `NOT_RUN`.

Tento krok ověřuje pouze alternativy tvořené jednou lokální sémantickou
citací. W02-AC01 a T047-S03 zůstávají dílčí. Složené AND skupiny a W03
mají vlastní ověření.
