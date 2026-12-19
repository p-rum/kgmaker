# Vynechání vygenerovaných reportů Confluence ze zdrojů

19. prosince 2026. Dílčí oprava T001-S03 a T001-FA-20. Výchozí commit PR je `645d95d403bec703187bea4666eb47a59e56b7be`. Izolovaná příprava vycházela z commitu `9eed59a18d22f2901b9a6c4d8b7f47423ef930a7`. [Zadání T001](../tasks/1_featureAnalysis.md#15-autorita-kódu-požadavků-a-dokumentace).

## Problém a změna

Po zápisu reportu uvnitř cílového projektu jej skener mohl započítat jako obyčejný zdroj. `status` a `check` pak označily právě uložený graf za zastaralý. Další `scan` nebo `update` mohl soubor zahrnout do grafu a započítat do limitu zdrojů. Týkalo se to výchozí cesty, vlastních cest i reportu bez exportu.

`confluence.py` zapisuje do reportu přesný verzovaný komentář na prvním řádku, včetně výstupu bez zadaného exportu. `scanner.py` ověří začátek kandidáta před započtením do limitu. `workbooks.py` používá stejnou kontrolu pro vlastní výstup s příponou sešitu. `feature.py` používá už načtené bajty v běžném inventáři a stejný prefix pro soubor nad limitem velikosti. `analysis_model.py` použije stávající ochranu čtení regulárního souboru s nebufferovaným prefixem do 39 bajtů. `tests/test_scanner.py` a `tests/test_graph_publication_concurrency.py` dokládají vlastnictví reportu, stav workspace a chování na hranici limitu.

Běžný neoznačený soubor zůstává zdrojem také na výchozí cestě reportu. Starší report získá označení při výslovném přegenerování. Následující `scan` odstraní jeho dříve zachycenou zdrojovou stopu. Cestu výstupu zvol odděleně od vstupů s nakonfigurovanou rolí, například od offline exportu. Kontrola generace a koordinovaný rollback používají stávající pravidla. Veřejné parametry a formát uloženého grafu se nemění.

```bash
kgmaker scan --root ./service --confluence-dir ../export --confluence-report docs/generated/confluence.rst
kgmaker status --root ./service
kgmaker check --root ./service
```

[Návod pro offline export](../architecture.md#captured-confluence-views) · [Ověření rozsahu](../acceptance-inventory.md#offline-confluence-capture-t001-s03).

## Ověření a zbývající rozsah

Na původním commitu skončila cílená regresní sada kódem 1. Sedm případů reprodukovalo vlastní indexaci a dvě kontroly publikace prošly. Na připravené opravě prošlo všech devět případů bez přeskočení s kódem 0. Širší sada se shodnými zdrojovými změnami prošla se 254 testy bez přeskočení s kódem 0. Samostatné skutečné offline příkazy ověřily výchozí cestu, vlastní přípony `.rst`, `.txt` a `.xlsx` a report bez exportu. Po vytvoření reportu na opraveném zdroji zůstaly `status` i `check` ve všech ověřených případech na kódu 0. Sondy také ověřily shodu souborů, uzlů a hran po opakovaném a čistém snímání a zachování limitu skutečných zdrojů.

Předběžná nezávislá review provedla 65 a 71 cílených testů bez přeskočení. Oba přechody mezi reportem a běžným zdrojem během závěrečné kontroly skončily v samostatných sondách kódem 3, obnovily původní bajty výstupů a zachovaly revizi grafu. Opakování po ustálení skončila kódem 0. V devíti párech měření na Cloud tmpfs přidal prefix při jediném průchodu otisků 2 500 malých souborů medián 29 ms. Sonda měří jen tento průchod.

Ve fázi přípravy byly úplná sada publikovaného headu a GitHub Actions `NOT_RUN`. Online konektor a jeho acceptance nejsou součástí tohoto offline ověření. T001-FA-20 zůstává `PARTIAL`.
