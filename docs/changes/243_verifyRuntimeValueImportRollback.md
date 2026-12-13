# Ověření obnovy výstupů při importu hodnotového dokladu v4

5. prosince 2026. Dílčí ověření [T003-S13-W03](../tasks/T003-S13-03-runtimeValueFlow.md)
v rámci T003-AC13. Tento krok pokrývá T003-S13-W03-AC03 a evidenci
pro AC04. Výchozí integrační `main` `07be42b5941399f52d424be0930de7dd2ff51b72`.

## Důvod a provedená změna

Stávající testy formátu v4 prověřovaly zastaralý zdroj před importem
a pozdní změnu při zápisu exportu. Nový test
`test_actual_java_value_import_rolls_back_after_first_view` prověřuje
pozdní změnu v samotném offline importu. Používá skutečný Javac a Java 21,
uložený compiler kontext a stávající ValuePresenceApplication.
Lokální alias zachovává volání pomocné metody pro dočasnou úpravu
testu a odstraňuje chybnou odvozenou vazbu na nesouvisející benchmark.
[Test a fixture](../../tests/test_runtime_value_presence.py#L405).

Při prvním skutečném nahrazení Mermaid výstupu test změní výchozí Java
soubor. Import vrátí kód 3 a diagnostiku `STALE_RUNTIME: source changed`.
Obnoví se původní bajty Mermaid. Autoritativní graf má stejnou revizi,
bajty a čas změny. Bajty a čas změny Markdownu i čteného manifestu se zachovají. Test ověří úklid zámku i dočasných souborů. Po obnově zdroje
vrátí dva úspěšné importy stejné ID jediného uloženého dokladu
`runtime_value_presence` se stavem `PRESENT`. Všechny pokusy o import
proběhnou bez spuštění podprocesu.

Příklad pracuje s připraveným projektem a existujícím exportem v4.

```bash
kgmaker runtime import --root PROJECT --manifest PROJECT/.kgmaker/runtime/presence.json
```

## Přípravné doklady a kontroly finální revize

Příprava proběhla v Cloud Environment nad `8720a8e71488532a419352c158a8555735131692`
s CPythonem 3.13.18, Java a Javac 21.0.6 a stávajícím JVM workerem.
Samostatný test měl 1 PASS, 0 SKIP a kód 0. SHA-256 souboru JUnit je
`665fceca7c4c0717ffb618d9f8a686dcf166b89dd2527b1b424ff40f88c3c630`.

Kontrola citlivosti odpojila předání pozdního ověření vstupů do `save_graph`
pouze v oddělené testovací kopii. Import tam při skutečné změně zdroje
vrátil úspěch a ID dokladu. Regresní test toto chování zachytil. Běh měl
jeden očekávaný neúspěch a kód 1. Tento zásah se používá pouze pro ověření
citlivosti. SHA-256 souboru JUnit je
`4a27b2362284f50a7c82e48035211730f6d193dc3247b322b5deba0cc7f8d332`.

Úplný JUnit širšího přípravného výběru zaznamenal 17 průchodů bez chyb
a přeskočení, z toho 13 případů v4 a čtyři kontroly v2/v3. Pomocný skript
po vytvoření JUnit skončil kódem 127 kvůli své souběžné úpravě.
Původní návratový kód procesu pytest se nedochoval. SHA-256 souboru JUnit
je `92c2cdf32c7dbfeb678aca3b078fbb6f19592a1453a6fdf3ff1be5f3da71709a`.
Po zavedení lokálního aliasu měl samostatný přípravný test znovu
1 PASS, 0 SKIP a kód 0 na přesném testovém souboru nad stejným základem.
SHA-256 tohoto JUnit je `bda052c100d0ed3ba170b94b69fef2e477f24f78ff4975f8c2d5e8f069b20736`.
Nativní opakování na finální revizi, úplná standardní sada, kontroly grafu,
nezávislé recenze a ověření po sloučení mají v přípravě stav `NOT_RUN`.

## Kompatibilita a zbývající ověření

Změna přidává regresní kontrolu pro stávající příkaz, formát a fixture.
README popisuje kontrolu a obnovu výstupů při importu a návod formátu v4
uvádí opakované použití stejného exportu. Veřejný návod a příklady se dál
použijí podle těchto pokynů. Registry a migrační postup zachovávají stávající
kontrakty. Doklad pokrývá uvedený offline scénář s Java fixture. T003-S13-W03
má stav `PARTIAL`.
[Provozní návod](../runtime-trace.md#přítomnost-hodnoty-po-přímém-přiřazení-v-javě) ·
[Inventář](../acceptance-inventory.md#t003-s13-w03--přítomnost-hodnoty-po-přímém-přiřazení) ·
[Stav implementace](../production-analysis-progress.md).
