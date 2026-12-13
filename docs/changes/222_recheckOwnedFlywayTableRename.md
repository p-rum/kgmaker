# Uložený dopad přejmenování vlastní tabulky Flyway

[T003-S10-W02](../tasks/T003-S10-02-reverseDependencyIndexes.md), AC01–AC04.
Výchozí hlavní větev `ec7e9a9c6ad8d8a0405fb54b73a5eeb44ec7a8cb`, strom `4a5b1fe559b07c496ff15d4114e86c697629415e`.

## Krok 1 — reprodukce W02-AC01

Uložená Flyway V1 vytvoří tabulku, V2 v samostatném souboru pojmenované `UNIQUE` a V4 přejmenuje vlastní tabulku. Čtecí report po úpravě V4 reprodukoval chybějící omezení ve dvou případech. Druhý případ přejmenovává dvakrát na stejném řádku. Původní běh 2. prosince 2026 v Cloud Environment zaznamenal 2 FAIL a 8 PASS, kód 1. Obě selhání jsou chybějící stabilní identita omezení. SHA-256 JUnit `22859dcb88b53bef6a8a5f3ab007c5b7ca46cba9735a6eae5374f9daec94ebdc`. Po doplnění kontroly nestabilního čtení měl připnutý výchozí zdroj 3 FAIL, 2 PASS, kód 1. Výchozí replay chybně použil upravený soubor s jiným jménem tabulky. SHA-256 JUnit `66187bdb9d490996920ad34e38747e75bad7120fc85a9868b7b1fdb86844ccdd`.

## Krok 2 — uložený příkaz a lokální report W02-AC01 až AC03

[`schema_replay.py`](../../src/kgmaker/schema_replay.py) označí úspěšně provedený přesný versioned `ALTER TABLE … RENAME TO …` stabilní identitou tabulky. Při úplné čisté rekonstrukci z tohoto příkazu uloží metadata pro společné poslední změny vlastní tabulky a jejího omezení. Doklad váže tutéž operaci, původní bajty a pořadí příkazu, scope replaye a snapshot. Má vlastní verzi, existující graf a report zachovávají formát. Privátní operaci může použít pouze vznik grafu z [`feature.py`](../../src/kgmaker/feature.py). Veřejné `schema inspect` i výchozí replay zachovávají existující pole operace, včetně načtení z cache. Před použitím každého checkpointu se současné bajty porovnají s otiskem z inventáře. Pokud se bajty změní mezi inventářem a načtením, replay se zastaví před nestabilní migrací i při opakovaném běhu. Uchová dříve ověřený prefix, vrátí `PARTIAL` a neuloží nestabilní ani následný checkpoint. Po stabilizaci ověřuje dosud nezachycený zbytek znovu.

[`graph_provider.py`](../../src/kgmaker/graph_provider.py) ověří hash dokladu, snapshot, realm, cíl, konfiguraci, mapu souborů a přesnou uloženou operaci i její vazbu na migraci. Samostatně zkontroluje vlastnictví, původní CREATE tabulky, jiný soubor s původní deklarací omezení a přítomnost obou cílů téže operace. U obou objektů musí odpovídat samostatně uložený poslední příkaz, identita, cesta, řádek, ordinal, scope, snapshot a vazba na původní deklaraci. Samotná absence pozdější hrany nemůže potvrdit starší příkaz. Důvod `SCHEMA_DEPENDENT / RECHECK` uvádí uloženou identitu operace a řádek, stabilní identitu tabulky a původní otisk dotčeného souboru. Cesta výsledku je cesta uloženého posledního příkazu. Při přeskočení nového důvodu zůstávají dříve důvěryhodné pohledy, FK a CREATE důvody dostupné. Čtení používá existující generaci a při kontrole nespouští scan, replay, build ani databázi.

## Krok 3 — ověření a hranice W02-AC01 až AC04

První kandidát prošel 122 cílenými testy, čtyři samostatné nativní případy bez vybraného JDK 21 byly přeskočeny a 34 případů bylo odfiltrováno. Kód pytestu 0, SHA-256 JUnit `33f4e92ae1e183de6d786a225296a177f74502f5d6aa73a107831f0ad65fb9fb`. Nezávislá sonda potom doložila dvě chyby a skončila kódem 1. Při shodném plánovaném otisku mohl warm checkpoint přežít skutečnou změnu bajtů a při chybějící pozdější hraně prošel starší nesouhlasný ordinal. SHA-256 dokladu `c733df6dc7aa39c7b17bbd0731872866b1369811d68a75e07424efc7e82ca2b9`. T052 předal opravu v iteraci 1. Dvě nově přidané trvalé kontroly selhaly na předchozím zdroji, studený kontrolní případ prošel. SHA-256 výchozího JUnit `ac506b8f8ab9958da6773da4a71800fc0969f1c1a79d3a244e8ba9bd0050ca4e`. Stejná nezměněná nezávislá sonda po opravě má kód 0 a SHA-256 `42e2b832c438804dbf7df6e69fd75bca9e12b6489cd744ebcd7d29b0eec2c737`.

Na přípravném zdroji 2. prosince 2026 v Cloud Environment s CPythonem 3.13 prošlo 124 testů, čtyři samostatné případy JDK 21 byly přeskočeny a 34 případů bylo odfiltrováno. Kód pytestu 0, SHA-256 JUnit `fecd1756fb2125c8ebaeb6e627ae289c28d72dc5158e6ca0b920a7d95a27a022`. Samostatná regrese zahrnuje běžný `ALTER`, `ALTER SCHEMA`, repeatable a neúplný replay, změnu obsahu při čtení, neplatný hash, snapshot, ordinal a chybějící hrany. Původní `CREATE` i kontrolní view v tomto běhu prošly. `git diff --check` prošlo. Při tomto přípravném běhu měly úplná sada, ověření výsledné integrace, skutečný nativní toolchain a formální nezávislé schválení stav `NOT_RUN`.

```bash
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V4__customer.sql
```

[README](../../README.md#selektivní-dopad-změněných-souborů-t003-s10-w02) ·
[CLI rozsah](../stage-content-cache.md#selektivní-dopad-změn) ·
[Akceptace](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) ·
[Stav](../production-analysis-progress.md).
W02-AC01 zůstává `PARTIAL`. W03 vyžaduje ověřený selektivní zápis, který tento čtecí krok nedodává. Identita, požadavky a závislosti registru se nemění.

## Krok 4 — přenos na skutečný integrační základ W02-AC02 a AC04

Dne 2. prosince 2026 byl přenos proveden nad sloučeným [#205](https://github.com/p-rum/kgmaker/pull/205) na `59a1f5bb7e380ef9bdf623330aa13d5bc639d93c`. Strom `11998c727fd9dfe4bf01bd6649da7ca291fbda23` má v pořadí rodiče `a09ff98c408ecf499fe36ff00b98814ffa45425a` a `9e6056a767b24f7fac40aa1b49bb186df7f21c46`. Přenos zachoval zdrojové a testové bloby přípravné iterace 1 a oba nové odkazy T034 ve stavových dokumentech. Doklady přípravného běhu výše patří k ověření těchto zdrojových blobů.
