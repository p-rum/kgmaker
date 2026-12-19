# Přímé závislosti plánovače T052

19. prosince 2026. Dílčí oprava T052-R01 a ověření T052-AC01 na výchozím commitu `a2459616b8a175f6f396dc6e2db75ef125ea9e12`. Připravený zdrojový a testový strom `5c0b8c4ed87931db59e811fafa2ff7eebfc336f4`.
Přenesení na head `3d31ae8b3bbdafb0dc2252d89495af84ec200935` se stromem
`bc3a6790425b223a2210e2dfd8a1818b7725e840` použilo stejné bajty patche pro
obě specifikace a test. [Příprava nad #256](https://github.com/p-rum/kgmaker/pull/256).
Výchozí revize tohoto PR je `9eed59a18d22f2901b9a6c4d8b7f47423ef930a7`.
Strom skutečného merge #256 odpovídá ověřenému přípravnému základu.

## Změna

- `T003-S07-W04` deklaruje přímé závislosti `T003-S05-W03` a `T003-S07-W01`. Při ověření Kafka vazeb používá sdílenou fixture s připnutým Spring Kafka 3.3.2. Odkaz na fixture T024 patří k podkladům revize.
- `T003-S11-W01` deklaruje podporovaný worker protocol a artefakty ve výchozím stavu. Úplná release acceptance `T003-S11` vyžaduje `T003-S04-W05` a `T003-S08-W03`. Požadavky celé release jsou uvedené samostatně v zadání.
- `tests/test_completion.py` ověřuje oba kroky i dvojici skutečných závislostí povinného worker CI. Používá kopii inventáře a zadání v oddělené fixture.
- [Registr zadání](../tasks/README.md) uvádí přímé závislosti Kafka vazeb a odkazuje na předpoklady celé release u distribuce workerů. Oprava deklarací nemění evidované stavy ani acceptance kritéria.

[Zadání plánovače](../tasks/52_addCompletionOrchestrator.md) · [Kafka binding](../tasks/T003-S07-04-kafkaBindingIdentity.md) · [Distribuce workerů](../tasks/T003-S11-01-workerCleanInstall.md).

## Ověření v Cloud Environment

Samostatný `kgmaker completion plan --jobs 32` běžel nad deseti syntetickými cíli s přesnými poli původních a upravených zadání. Původní milníková formulace blokovala ověření distribuce položkami `T003-S11-W05` až `T003-S11-W08`. Po úpravě se distribuce dostala do výběru. Skutečné selhání `T003-S11-W01` dál blokovalo závislý krok povinného CI. Před úpravou blokoval neúspěšný stav T024 ověření Kafka vazeb. V samostatné cílové fixture vedlo přehodnocování aktivních položek obou řetězců k falešnému cyklu. Po úpravě mohl plán vybrat opravu příslušného kroku. Skutečný cyklus, ověřená přímá závislost, dvě přímé závislosti oddělené středníkem a podmíněná varianta T047 se chovaly podle dosavadního kontraktu. Všechny sondy skončily souhrnným kódem 0. Pozorované chyby jednotlivých plánů měly očekávaný kód 2. Cíle zůstaly při čtení beze změny.

Regresní test se změněnými očekáváními nad původními zadáními skončil kódem 1. Ukázal chybně zachycený identifikátor T024. Se změněnými zadáními prošlo 71 testů plánování, předávání úloh a workflow bez přeskočení s raw kódem 0. Stejná sada na přeneseném stromu znovu prošla se 71 průchody a kódem 0. Všech deset přímých CLI případů mělo shodný výsledek na obou připravených stromech. `git diff --cached --check` skončil kódem 0. Pro zaznamenání stavu slouží existující inventář a acceptance.

Úplná sada zveřejněného headu a GitHub Actions měly v přípravném záznamu
stav `NOT_RUN`. Ověření nekanonických deklarací T046 a T057–T059 má
samostatný rozsah.

```bash
python -B -m pytest -q -p no:cacheprovider tests/test_completion.py \
  tests/test_completion_handoff.py tests/test_workflow.py
```
