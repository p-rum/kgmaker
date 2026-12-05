# Statický průchod Kafka architekturou ve dvou úložištích

Dílčí testovací změna pro T041-S01 až S04 a části T041-AC01 až AC05.
Výchozí main pro integraci je `a4fa44eae26b1131629877ded91e77ef92182fb4`
po #228. Přípravný nativní běh použil přijatý `8720a8e71488532a419352c158a8555735131692`
po #226 se stejnou fixture a původními názvy pomocných funkcí v testu. Celá T041 zůstává
`PLANNED / NOT_RUN`. [Zadání T041](../tasks/T-041_verify-architecture-acceptance.md)

## Krok 1 — úložiště, zachycení a nezávislé očekávání

T041-S01, S02 a AC01 až AC03. Třináct souborů fixture a jeden nativní
test navazují na existující Kafka katalog a výslovná mapování.
Konkrétní názvy pomocných volání v testu brání falešným vazbám v grafu. Zkouška i fixture zachovávají stejné vstupy, volání a kontroly. Jeden
monorepo checkout má služby writer a orders, druhý checkout má
nezávislého konzumenta replica. Čtyři skutečné kontexty Javac 21/K1
a pět odkazů na konkrétní deklarace pokrývají dvě Kafka broker realm
identity při shodném topicu i skupině. Zkouška čte uložené produkční
piny a samostatný testovací kontext. Pevný očekávaný výstup ověřuje
čtyři pozitivní hrany. Chybné mapování napříč realms nechá dvě hrany
druhé větve a dohledatelný důvod `REMOTE_BROKER_OR_TOPIC_MISMATCH`.
[Fixture a očekávání](../../fixtures/architecture-acceptance-kafka/expected.json) · [Nativní test](../../tests/test_t041_kafka_architecture_pipeline.py)

## Krok 2 — vysvětlení, export a hranice důkazu

T041-S03, S04 a AC02, AC04, AC05. Vysvětlení dvou konzumentů zachovává
Java lokátory, otisky, kontext a mapování. Export T038 publikuje JSON,
Markdown a Mermaid ze stejného zachyceného pohledu. Markdown fence
má stejné bajty jako Mermaid, skutečný renderer ověřil pět uzlů
a čtyři hrany. Neplatný scope vrací `CAPTURED_SCOPE_MISMATCH` a kód 2
bez změny poslední publikace. Čtení zachyceného vstupu zakazuje
subprocess, socket, SQLite a nové zachycení. Test kontroluje shodné
bajty a mtime vstupů a čistá obě fixture Git úložiště.

Kafka doručení a běh mají `NOT_OBSERVED`, nasazení, skutečná
dostupnost a kompatibilita payloadu `UNKNOWN`. Změna přidává testy
a data, používá stávající veřejné formáty a vlastníky. Úplná
kombinovaná matice HTTP/Kafka/DB/external, chybějící checkout a
skutečný broker mají stav `NOT_RUN`.

## Krok 3 — skutečné a plánované ověření

T041-S05, dílčí AC03 a doklad pro AC06. Přesná přípravná kopie po #226
obsahovala 807 Git blobů z přijatého zdroje, připnutý K1/Javac 21 a
nativní Markdown/Mermaid/jsdom. Zachovává dosavadní T014/T016 kontroly
a přebírá případ T052 s parametrem False pro důkaz testu zapsaný před změnou
zdroje. Aktuální implementace a test musí mít stejnou vazbu na zdroj, než se
otevře review. Doplněny jsou dva čisté případy T038 exportu.

| Kontrola | Raw exit | Výsledek | SHA-256 |
| --- | ---: | --- | --- |
| Nativní Kafka scénář na přípravné kopii po #226 | 0 | 1 PASS, 0 SKIP | ec47697050735b102b5fb6355ef2bca864671faf6b40201e5880ae3c70c1abe3 |
| Zachovaný výběr offline kontrol | 0 | 31 PASS, 0 SKIP | 2ea12bc8ad572cc6efe876664d9a846c4f8422703d5fcff06e93f0ad618385f9 |
| Doprovodné exportní případy T038 | 0 | 2 PASS, 0 SKIP | 850d99af9674ce524d1bb78c406960dfd3b1db0353c76fd52a40980b0b8c201c |
| Připravená větev po #227 | 0 | 1 nativní případ nalezen při `--collect-only` | 782b345116dbb9763ebcfe413a8b88d2d5e7ef2a5e06da9468e4c9961be33a2f |

Na schváleném toolchainu se používá následující výběr.

~~~bash
python -B -m pytest --assert=plain -q -p no:cacheprovider --tb=short \
  tests/test_t041_kafka_architecture_pipeline.py::test_pinned_kafka_architecture_pipeline
~~~

Záznam přípravy z 2026-12-05 vede přesnou zveřejněnou revizi, úplnou
sadu, nezávislé integrační review a nativní běh na skutečném merge jako
`NOT_RUN`. [Akceptační inventář](../acceptance-inventory.md#t041--statický-kafka-scénář-architektonické-přejímky) · [Stav analýzy](../production-analysis-progress.md)
