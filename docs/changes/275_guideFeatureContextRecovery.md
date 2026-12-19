# Výslovný výběr po zmizení compiler kontextu feature packetu

19. prosince 2026. Dílčí oprava T001-S03 pro T001-FA-13 a T001-FA-25. Výchozí commit PR je `c1cf74d33b7a88559485fd2785d48a208648119b`. Izolovaná příprava vycházela z commitu `645d95d403bec703187bea4666eb47a59e56b7be`. [Zadání T001](../tasks/1_featureAnalysis.md).

## Problém a změna

Nová inspekce může nahradit uložený identifikátor compiler kontextu. Předchozí pokyn k obnově volal `feature prepare` bez konkrétního ID. Příprava poté dědila už nedostupný kontext a končila kódem 2. `feature status` a `feature validate` nyní při zániku uloženého ID vrátí postup se stejným rozsahem a výslovným `--context`. Výběr aktuálních ID vychází ze stejného čtení grafu. Při prázdném výběru postup nejprve požádá o publikaci kontextu v původním rozsahu. Uživatel volí variantu podle svých compiler vstupů. `--requirement=…` předává cestu jako jeden argument a funguje pro cesty s počáteční pomlčkou i bílými znaky.

Příprava nad vybraným ID uloží novou revizi packetu a vytvoří prázdnou šablonu kandidáta. Předchozí aplikovaný výsledek, archivovaný packet a jeho receipt zůstávají dostupné. Formát packetů, uložený graf a význam výslovné volby zůstávají kompatibilní. Dotčené místo je výběr v `views.py` a čtecí diagnostika v `feature.py`. Regrese se skutečným Javacem je v `tests/test_reverse_dependency_index.py`.

```bash
kgmaker feature status --root . --analysis contracts
kgmaker feature prepare --root . --requirement=-legacy.md --id contracts --scope production --context CONTEXT_ID
```

Nahraď `CONTEXT_ID` skutečným ID uvedeným pro zvolený rozsah. [Postup obnovy](../feature-analysis.md#preparation-after-a-context-disappears) · [Ověření rozsahu](../acceptance-inventory.md#obnova-výběru-compiler-kontextu-v-packetu).

## Ověření a zbývající rozsah

Přípravná revize měla 41 cílených průchodů bez přeskočení s kódem 0. Před opravou předávání argumentu selhal jeden nativní regresní test s kódem 1, protože parser nerozeznal cestu začínající pomlčkou jako hodnotu. Na opravě prošel s kódem 0. Samostatná sonda skutečného Javacu ověřila dvě odlišné varianty classpath a volání s různou signaturou. Obnova bez výslovné volby i volba už neplatného ID obě vrátily kód 2. Výslovný výběr aktuální varianty vrátil kód 0 a vytvořil revizi 2 s bajtově shodným archivem první revize.

Nezávislé Correctness znovu ověřilo skutečný veřejný příkaz pro cestu s pomlčkou a tabulátorem i pro cestu s pomlčkou, apostrofem a mezerou. Steelman zopakovalo samostatný skutečný případ `-legacy.md`. Tyto CLI sondy pokrývají Linux a příkaz pro POSIX shell.

Při review první publikované revize `581cb7af` rozdělily doslovné zpětné apostrofy v názvu souboru vykreslený příkaz. Skutečná regrese s Javacem nad touto revizí skončila kódem 1. Upravené zobrazení používá dostatečně dlouhý oddělovač. Je-li cesta víceřádková, příkaz se zobrazí jako blok s původním zalomením. Po opravě prošlo 42 cílených testů bez přeskočení s kódem 0. Samostatná sonda převzala víceřádkový příkaz z vykresleného Markdownu a spustila jej v POSIX shellu. Se skutečným Javacem obnovila packet a skončila kódem 0. Pro cestu obsahující CR použij příkaz z dekódované hodnoty JSON `next_step`, protože Markdown CR normalizuje.

Ve fázi přípravy mají úplná sada pro finální publikovaný head a GitHub Actions stav `NOT_RUN`. Selektivní audit uložených JVM důvodů má vlastní rozsah a W02-AC01 zůstává `PARTIAL`.
