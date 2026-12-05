# Čtecí porovnání dvou katalogů HTTP providerů

5. prosince 2026. [T039](../tasks/T-039_diff-architecture-and-processes.md),
kroky S01–S05, AC01–AC06. Příprava a testy použily skutečný merge
[#232](https://github.com/p-rum/kgmaker/pull/232)
`5a45aa6ca824aaea6e86bd9378167cae5703aae7`. První dokumentační předání
vycházelo z přijatého [#233](https://github.com/p-rum/kgmaker/pull/233)
`5708988fa89db590bf3ca8d5f8e0c994cce32be1`. První staging použil
přijatý [#235](https://github.com/p-rum/kgmaker/pull/235)
`7e6bd8f062f179d4e6a64cc12f888b5ef3a5be9d` se stromem
`94c532ac28e4380419041251d26e39258d344b2a`. Původní revize větve vycházela z přijatého
[#236](https://github.com/p-rum/kgmaker/pull/236)
`4ce01988c3cd8cc30af13cd0c3a0331c6b9d9337` se stromem
`45bcf1598449089597a430bba0d03d4f52d13d5f`. Tři výchozí bloby zdrojů a testu
souhlasí na všech čtyřech revizích. První běhy níže patří přípravě
nad #232 a opakované běhy přípravě nad #235. Vratná aplikace nad #236
ověřila totožné zdrojové a testovací bloby a zachování Change251.

Aktuální základna je přijatý [#237](https://github.com/p-rum/kgmaker/pull/237)
`90a76a241a112ea9cec12b1fd7a1f96f3f6afddb` se stromem
`ae0a658d961fa2b3ec550506a3055693f67008d3`. Začlenění této základny zachovává
publikovanou historii [#238](https://github.com/p-rum/kgmaker/pull/238) a přijaté Change251 a Change252.

## S01 — výslovný katalog a logické ID (AC01, AC04, AC05)

[#232](https://github.com/p-rum/kgmaker/pull/232) zpřístupnilo stávající
čisté porovnání dvou `ProcessView`. Stejné CLI vracelo platným katalogům
HTTP providerů `INVALID_INPUT`, kód 2 a prázdný stdout. Skutečné zachycení
ukázalo, že změna stejného logického rozhraní může změnit ID varianty.
Porovnání jen podle ID varianty by z takové změny udělalo zdánlivé odebrání a přidání rozhraní.

`src/kgmaker/architecture_cli.py` přijímá dva výslovně zadané katalogy
`architecture interfaces --catalog http-providers --format json` se
stávajícím schématem 1 a pravidly
`http-providers-2-ambiguous-variants+interface-contracts-1`.
`src/kgmaker/view_diff.py` porovnává výslovně vybrané varianty podle
jednoznačného logického ID. Výsledek drží původní ID z obou stran,
kontext, coverage i nejisté nebo zkrácené hranice. Při více vybraných variantách
pro totéž ID tuto dvojici neporovná. Chybějící ověřený výskyt zapíše jako
`not_observed_before` nebo `not_observed_after`.

## S02 — otisk deklarovaného kontraktu (AC02, AC05)

`changes.interfaces.changed` odděluje `presentation: ["label"]` od
`contract: ["raw_sha256"]`. Srovnávaný kontrakt zachovává repozitář a
cestu, revizi, operaci, otisk a odkaz na dodaný doklad.
`payload_compatibility` zůstává `UNKNOWN`. Změna otisku vypovídá o
zachycených bajtech deklarace. Zachycená deklarace zůstává `SOURCE_ONLY`.
Aktuální soubory kontraktů, běžící služby ani doručení zpráv se při
porovnání neověřují.

## S03 — hranice kompatibility a opravy po review (AC03–AC05)

Katalogy potřebují stejný identifikátor pohledu, podporovaný rozsah a
shodný zachycený výběr aktuálních kompilátorových kontextů. U porovnaného
provideru musejí souhlasit služba, jeho vybraný kontext, HTTP metoda a
normalizovaná trasa. Neověřený kontext nebo odlišná deklarovaná revize,
zdroj či operace vracejí `INCOMPARABLE` s prázdným `changes`.

Při nezávislé kontrole se v přípravě reprodukovaly tři rozpory ve
vstupu. Zpřesnění v `view_diff.py` ověřuje kvalifikovaný lokátor
kontraktu vůči jeho vlastnímu dokladu. Dekóduje přesný OpenAPI ukazatel a
kontroluje jeho HTTP metodu a trasu po dosavadní normalizaci. Přebírá
existující podporované hodnoty scope. Nesouhlas lokátoru nebo operace
vrací `INCOMPARABLE` s `UNPROVEN_CONTRACT_BINDING`. Při kontrole
publikovaného #238 se obdobně reprodukoval otisk revize, který byl
v rozporu s vlastním odkazem na doklad. Zpřesnění kontroluje, že
odkaz odpovídá tvaru `ev:interface-contract:<revision_fingerprint>`
ze stávajícího T013. Rozpor se stejnou diagnostikou nehlásí změnu
kontraktu. Nepodporovaný scope
vrací `INVALID_INPUT`, kód 2 a prázdný stdout. Platný `INCOMPARABLE` má
kód 0. Také stávající mez vstupu a výstupu, odmítnutí duplicitního klíče
JSON a kód 3 při změně souboru během čtení mají stejný význam.

```sh
kgmaker architecture diff --before before-http-providers.json --after after-http-providers.json --format json
```

Příkaz čte pouze dva dodané soubory a zapisuje na stdout. Oba vstupy
zachovávají existující formát katalogu. Porovnání `ProcessView` má stejný
dosavadní formát reportu i CLI. Není potřeba migrace grafu, indexů ani
exportu.

## S04 — veřejné a regresní ověření (AC01–AC05)

Prvních 12 nových případů nad #232 reprodukovalo chybějící podporu
katalogů s 12 očekávanými selháními, kód 1. První přípravná implementace
měla 119 průchodů bez přeskočení, kód 0. Samostatná kontrola nad přesnou
první implementací a rozšířenými testy měla 4 očekávaná selhání a 12
průchodů, kód 1. Zachytila cizí doklad kontraktu, stejný chybný ukazatel
na obou stranách, neplatný escape v ukazateli a nepodporovaný scope.
Na opravené přípravě prošlo 124 testů bez přeskočení, kód 0.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_t039_diff_architecture_and_processes.py \
  tests/test_t019_add_architecture_json_cli.py \
  tests/test_t013_attach_interface_contracts.py
```

`test_public_diff_compares_explicit_http_provider_catalogues` pokrývá
přeuspořádání, oddělený popisek a otisk, nepozorovaný výskyt, více
variant, neshodu kontextu, rozsahu a revize i nová odmítnutí. Kladná
kontrola zachovává parametrizovanou trasu s platným escapem.
`test_http_provider_catalogue_diff_is_pure_and_preserves_input` ověřuje
nulové otevírání souborů, procesů a socketů v Python komparátoru i
oddělení vrácených struktur od obou vstupů.

Veřejný `architecture interfaces --catalog http-providers --capture-local`
získal v připraveném T041 scénáři pomocí skutečného Javac 21 a K1 tři
katalogy s výslovnými piny. Všechny tři příkazy měly kód 0. U `POST /orders`
se změnily bajty souboru deklarace mimo kořeny kompilátorových vstupů.
Původní varianta, logické ID, deklarovaná revize `v1` a celý výběr
kontextu zůstaly shodné. Oba indexy zachovaly bajty i mtime. Samostatný
edit uvnitř kompilátorových vstupů naopak zneplatnil zachycený kontext.
Opravené CLI vrátilo jeden rozdíl otisku u zachovaného kontextu,
prázdný rozdíl pro shodné snímky a `INCOMPARABLE` pro rozdílný scope,
zastaralý kontext, snímky bez zvoleného kompilátorového kontextu i pro
rozporné doklady. Celkem deset volání CLI odpovídalo očekávaným kódům a
zachovalo bajty i mtime vstupů. Kontrola se všemi deseti voláními
měla kód 0. Nezávislá přípravná kontrola opakovala 11 vlastních veřejných
volání s očekávanými kódy a zachováním vstupů. Ověřila také stávající
procesní snímek, duplicitní klíč JSON a nepodporovanou verzi pravidel.

Po úpravě zápisu kontrol v Pythonu kvůli přesnosti grafu prošlo nad
#235 znovu stejných 124 případů bez přeskočení, kód 0. Třináct volání
veřejného CLI nad připnutými vstupy zopakovalo shodné kódy a bajty
obou výstupů, včetně zachování bajtů a mtime vstupů. Použila už
zachycené katalogy ze skutečných kompilátorů.

Na původním publikovaném zdroji #238 nový cílený případ potvrdil
jedno očekávané selhání a kladná kontrola prošla, kód 1. Na opravě
prošlo všech 125 cílených testů bez přeskočení, kód 0. Třináct
stávajících volání CLI zopakovalo shodné kódy a bajty výstupů.
Čtrnácté volání s rozporem otisku ve skutečně zachyceném vstupu
vrátilo `INCOMPARABLE`, `UNPROVEN_CONTRACT_BINDING`, kód 0
a prázdné `changes`.

| Přípravný doklad | SHA-256 |
| --- | --- |
| První JUnit RED | `2fc8e55d874a4e34cc7c0991bbe6705cd5180e2e8212397e7acdfc0610fa22cf` |
| První JUnit GREEN | `52f98b158c047e9e7927d0c6906b003490a0d0eb9daba1027a7df2f24584a707` |
| JUnit RED po nálezech | `fe1cc1ca3803f5b5c4e08dab7f8d89075a634c06557d16545cc027b252953297` |
| Opravený JUnit GREEN | `808b7d43045e8cc71a4dd27e336c30a047aa60ec211685d50ed5a3146641c921` |
| Nativně zachycená dvojice a test scope | `2d0d55ff695e0b0db393af1d04e0afb5f9f40321d2dd58ac05932f2d4fb7153b` |
| Opravená veřejná kontrola | `2d35663ec737c7570eed7de4b3b766c37a07cfa04e4f805735073399c58a030c` |
| Nezávislá opakovaná zdrojová kontrola | `7f0623924bcdecbb5ecfaca8ed3ab2d2d58103353f9d328c61afd7229d7fb23c` |
| Opakovaný JUnit nad #235 | `84cb59427babdda8926fd2bfcc99e53759368aebfcf9cbbc407e40cdbdd41980` |
| Třináct veřejných kontrol nad #235 | `bcc1e59b6deeebbd53079ac4935d4c958ef40e90bd726c90fb72721caef7c2bf` |
| Nový případ nad publikovaným zdrojem #238 | `f65fa9ee1766df7a3426ae2135641b4878b2f6f70d6e516f2c2401b544064c9e` |
| JUnit po opravě | `05a262901bdbe07aeaa93d4c7501b754acb47195739edc644dd55a9b1319b53a` |
| Čtrnáct veřejných kontrol po opravě | `10f903348338fe98c64f8245d559f33745986e41822718bfa29213971233fce4` |

## S05 — návody a zbývající rozsah (AC06)

[README](../../README.md), [návod CLI](../architecture-json-cli.md#compare-supplied-http-provider-catalogues-t039),
[acceptance](../acceptance-inventory.md#t039--porovnání-dodaných-processview) a
[stav](../production-analysis-progress.md) doplňují tento výřez. Dosavadní
[procesní postup](../process-paths.md#compare-supplied-process-views-t039)
platí dál pro `ProcessView`. Identita a závislosti T039 se nemění. K této
přípravě mají úplná sada na publikované revizi, formální review a ověření
merge tohoto výřezu stav `NOT_RUN`. T039 zůstává `PARTIAL`. Porovnání
architektonické topologie, odlišných release a účinných rozhodnutí T032
má vlastní rozsah. T044 dál vyžaduje dokončení T039.
