# Sladění inventáře s přijatými implementačními důkazy

5. prosince 2026. Dílčí aktualizace
[T048-S01 a T048-AC01](../tasks/48_completeImplementationHandoff.md)
podle dokumentační podmínky T048-R01 / AC09. Výchozí `main`
`8720a8e71488532a419352c158a8555735131692`, strom
`36ce3368ae1d1afbee0c69e402df2a5c25638a6e`.

## Důvod a rozsah

V aktivním inventáři chyběly doklady části už sloučených PR.
T040 měl stále starý stav dodání a T057–T059 měly přípravné záznamy
mimo kanonickou tabulku. [Acceptance](../acceptance-inventory.md)
a [stav implementace](../production-analysis-progress.md) teď uvádějí
přesné rozsahy přijatých změn, jejich integrační SHA a stav ověření.
Starší výsledky mají přiřazený zdroj a zůstávají dohledatelné.

- W01, W02 a T034 uvádějí nové dílčí merge a zůstávají `PARTIAL`.
  [#116](https://github.com/p-rum/kgmaker/issues/116) je evidován jako otevřený.
- T040 je `MERGED/PARTIAL` pro nainstalovaný souborový postup na Linuxu
  podle [#223](https://github.com/p-rum/kgmaker/pull/223).
  Automatické nalezení skillu, reload a odpovědi hostitelského modelu
  mají stav `NOT_RUN`.
- T057–T059 mají samostatné kanonické řádky `MERGED/PARTIAL`.
  Testy instalace a upgradu podle [#218](https://github.com/p-rum/kgmaker/pull/218)
  ověřují AC01 a AC02. Živé scénáře AC03 mají stav `NOT_RUN`.
  Zadání uvádějí T050 a T053 a u T058 také T051.
  Pro jejich zápis `Depends on:` vrací plánovač `dependencies: null`
  a blokaci `dependency declaration requires source review`.
- T052 uvádí přijatou opravu zastaralé implementační evidence podle
  [#225](https://github.com/p-rum/kgmaker/pull/225) i první neúspěšný
  úplný běh, opakovaný úspěšný běh a přesné hostované doklady.

## Přijatý dílčí doklad W02

[#226](https://github.com/p-rum/kgmaker/pull/226) je sloučen do `main`
jako `8720a8e71488532a419352c158a8555735131692`. Dvě nezávislé recenze
T052 ověřily přesný head `f8e7982b0cc2ca5ff6d69f298cf01f51dcf6d8be`.
[Posudek T045](https://github.com/p-rum/kgmaker/pull/226#issuecomment-7435318400)
dokládá tehdejší stav merge kontrol a shodu stromů. Na schváleném headu
měla úplná sada 3 016 PASS, 1 411 SKIP a jeden očekávaný XFAIL,
návratový kód 0. Předchozí pokus s dvěma neúspěšnými případy a oprava testu
jsou uvedeny v [Change241](241_guardLocalFlywayScanPublication.md).
Cloud JUnit schváleného headu má SHA-256
`112ad2d4e480bed5be770d42175b993f9198a140d491ba55008a156b88d2ecbc`.

Na skutečném merge prošlo bez přeskočení 50 cílených, 23 doprovodných,
127 vybraných nativních a čtyři testy studeného a teplého průchodu, vše
s návratovým kódem 0. Veřejná disková sonda zachování poslední generace
a čitelných změn konfigurace také skončila kódem 0. První pomocné
zapečetění skončilo kódem 1 kvůli chybné relativní cestě k historickému
JUnit. Opravené zapečetění stejných testovacích souborů skončilo kódem 0.
Příkazy pro sémantiku, graf a plán na merge vrátily kód 0 a úloha T052
přešla do `done` v iteraci 1. SHA-256 přímého dokladu je
`319119d4ebeb1991a557e252dceec70fed3a64d4ef58e9d5ac2bb2881a4e6cab`.

Při sloučení prošlo 17 hostovaných úloh, dvě volitelné úlohy kompilátorů
ještě běžely a žádná úloha neselhala.
Při kontrole 5. prosince 2026 v 09:06 UTC stále běžely oba kompilátory
a Review Agent už skončil úspěšně.
[PR](https://github.com/p-rum/kgmaker/actions/runs/47501118343) ·
[Push](https://github.com/p-rum/kgmaker/actions/runs/47501113518) ·
[Review Agent](https://github.com/p-rum/kgmaker/actions/runs/47501118415).

## Kontroly inventáře a zbývající práce

```bash
kgmaker completion plan --jobs 32 --root .
git diff --check
```

Na výchozím `main` plánovač vrátil 135 položek a 32 úloh k provedení,
v připravené aktualizaci 138 položek a 32 úloh k provedení. Kontrola
porovnala celé pořadí s dříve ověřeným návrhem. T042 je pátý, protože
jeho běžná závislost T040 je doloženě sloučená. Stále platí vlastní
`NOT_RUN` u T042 a podmínky W03, T044 a T057–T059.

V CPythonu 3.13.18 prošlo všech 46 případů z
[testů plánovače](../../tests/test_completion.py) a
[testů profilů workflow](../../tests/test_workflow_profiles.py),
0 SKIP a návratový kód 0. Lokální odkazy nového textu a
`git diff --check` prošly v přípravě.

T044 čeká na T039, T041 a T042. W03 čeká na stav
W02 `MERGED/VERIFIED_IN_SCOPE`, který vyžaduje ověření podle zadání W02.

Aktualizace se týká stavové evidence, proto se soustředí na dva souhrny
a tento záznam. README a veřejné návody popisují provozní příkazy a jejich
vstupy. Identitu zadání, jeho revizi a deklarované závislosti určuje
stávající registr. Jde o Markdown, který lze vrátit běžným revertem
bez migrace dat.
Při přípravě tohoto dokumentačního kroku měly jeho nová úplná sada,
nezávislé recenze a ověření merge stav `NOT_RUN`. Historické běhy
jednotlivých PR zůstávají přiřazené jejich vlastním SHA.
