# Oprava dokumentace volby cílové verze Javy

5. prosince 2026. [T003-S10-W01](../tasks/T003-S10-01-stageContentCache.md),
kroky 1, 4 a 5, W01-AC04. Připraveno nad `main`
`dbc522dad289d9b4fe3241d6b901b2abcd9702ce` po #223. Výsledky níže
patří přesně uvedeným dřívějším přijatým revizím.

## Krok 1 — nesoulad příkladu s veřejným CLI

Aktivní příklad pro `LC_ALL=C` i příklad se samostatnou volbou JDK
v change180 předávaly `--java-release 17` veřejnému `inspect code`. Původní
příkaz na `d5a720b4674477d7079aa082506f9adf37a68fa9` skončil v izolované
fixture kódem 2 a odmítl neznámý přepínač ještě před vytvořením indexu.

## Krok 4 — přesné cílené ověření

Na `d5a720b4674477d7079aa082506f9adf37a68fa9` skončil příkaz
`LC_ALL=C kgmaker inspect code --root ./service` s Temurinem JDK 21.0.6+7
a připnutým JVM workerem na Linuxu kódem 0.
Zachytilo release 21 a jedno volání s `JAVAC_ATTRIBUTED_SYMBOL`.
`inspect_jvm(root, java_release=17, publish=False)` skončilo kódem 0,
zachytilo release 17 a zachovalo bajty uloženého grafu.

Na `c9692ed817202028e7ccd28ff4a26d2e12be8712` proběhl v samostatné fixture
`javac --release 17` s exit kódem 0. Uložený
classfile měl verzi 61. Manifest uvedl dvě varianty se stejnou scope a
obsahově vázanými vstupy. Zvolený `core:release17` měl cílový release 17,
druhá varianta měla release 21. Tři příkazy měly exit kód 0:

```sh
kgmaker inspect code --root ./service --manifest ./build-manifest.json --context core:release17
kgmaker project build-import --root ./service --manifest ./build-manifest.json
kgmaker inspect code --root ./service --build-id w01-native-release17 --context core:release17
```

Obě inspekce použily release 17, ponechaly důvěru dodaného sestavení
`SUPPLIED_EXPORT_UNVERIFIED` a doložily jedno rozřešené volání ve zvoleném
kontextu. Bytecode zůstal `PARTIAL` kvůli nepřiřazeným lokátorům ve zdroji.
Všechny inspekce zachovaly `BYPASS / UNVERIFIED_REPLAY` ve třech stupních.
V této přípravě prošly kontroly rozsahu diffu a odkazů. Ke konci přípravy měly nativní inspekce,
úplná standardní sada i nezávislé review přesné revize určené ke zveřejnění stav `NOT_RUN`.

## Krok 5 — aktualizace návodů a stavu

[README](../../README.md#obsahová-cache-explicitní-inspekce-t003-s10-w01),
[kontrakt CLI](../stage-content-cache.md#použití) a
[compiler capability](../compiler-inspection.md#obsahová-cache-inspekčních-stupňů-t003-s10-w01)
uvádějí použitelný příklad a stávající volbu release přes Python API nebo
`compiler_options.release` v build manifestu. [Change180](180_bindLinuxJdkNativeInputs.md#krok-5--použití-a-hranice)
má opravený příklad a upřesnění, že původní fixture použila Python API
s `java_release=17`. Na historickém `ec95f1e` vrátila jedno rozřešené volání
s důkazem `JAVAC_ATTRIBUTED_SYMBOL`, tři stupně `BYPASS` a kód 0. Původní
kontrolní hashe a hranice tohoto běhu zůstávají zachované. Konkrétní ověření
uvádí [acceptance](../acceptance-inventory.md#t003-s10-w01--obsahová-cache-explicitních-inspekčních-stupňů)
a [implementační stav](../production-analysis-progress.md).

Specifikace a registr zachovávají existující úkol a závislosti. Instalované
instrukce a šablony tento příklad neobsahují. Dokumentace nemění compiler,
cache, formáty grafu ani výstupní schémata. W01-AC01 a W01 zůstávají
`PARTIAL`. Ověřený persistentní warm `HIT` dále sleduje
[#116](https://github.com/p-rum/kgmaker/issues/116).
