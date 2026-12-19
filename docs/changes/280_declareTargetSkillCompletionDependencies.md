# Přímé dodací předpoklady skillů T057 až T059

19. prosince 2026. Výchozí commit PR je `31edd5f63c35b1eff62c2f32d429fcabdc73f818`.

Příprava nad zveřejněným headem #263
`12914d744c0977bd97f0385f6741efb53d196890`, strom
`3749b18566de3395aee5d936c1ed28a5d47def1e`. Dílčí doklad T052-S01 a
T052-AC01 pro deklaraci známých dodacích závislostí.

## Změna zadání

- **T057-S02 a T059-S02.** [Zadání T057](../tasks/57_addFxArchitectureSkill.md)
  a [zadání T059](../tasks/59_addKotlinConcurrencySkill.md) uvádějí všech
  šest kroků T050/T053 a čtyři kroky T046-S01 až S04. T050 výslovně
  potřebuje testgen a syntetická data. Kroky T046-S01 a S02 patří do
  jejich předpokladů. Živé scénáře T057-AC03 a T059-AC03 mají stav
  `NOT_RUN`.
- **T058-S02.** [Zadání T058](../tasks/58_addTaskAnalysisSkill.md) uvádí
  tytéž kroky T050 a T053, všechny tři kroky T051 a všech šest kroků
  T046. T051 deklaruje celou dodávku T046. Živý scénář T058-AC03 má
  stav `NOT_RUN`.

Původní neodrážkované řádky plánovač nezpracoval. Nové deklarace
obsahují každé ID přímo, aby chybějící, nedodaný nebo neúspěšně
ověřený krok měl vlastní blocker. Původní rodičovské předpoklady
jsou uvedené v textu zadání. T053 dál odkazuje na migrační návrh
T049-S06. Dodání tohoto samostatného kroku má stav `PLANNED`
a ověření `NOT_RUN`.

Změna se týká zadání, registru, přehledu, inventáře ověření, návodu
k plánovači, README a cílené regrese `tests/test_completion.py`.
Kanonické položky dál mají stav `MERGED/PARTIAL`, jejich stávající
plánovací akce je `verify` bez blokace dodacích závislostí. Formát
příkazů, plánovač, cílové skilly a instalační příklady používají
dosavadní kontrakty. [Předpoklady a stav](../production-analysis-progress.md#závislosti-skillů-t057-až-t059)
· [Návod](../completion-orchestrator.md) · [Inventář](../acceptance-inventory.md#t058--task-analysis-skill).

## Ověření v Cloud Environment

- Nad základem s doplněnou regresní asercí nastal jeden očekávaný FAIL
  s raw kódem 1. Plán vrátil `dependencies: null` namísto deklarovaných ID.
- Nad připravenou změnou prošlo 13 testů plánovače bez přeskočení s raw
  kódem 0. Ověření zahrnuje dosavadní priority, cyklus, závislost s povinným
  ověřením a pohled nad izolovaným inventářem.
- Devět veřejných běhů `completion plan` nad oddělenými cílovými daty
  skončilo kódem 0 a zachovalo obsah i časy cíle. Přechod z 138 položek
  po #262 na 141 položek s T051 zachoval všech 138 společných řádků a
  dosavadní dispatch. Příprava T057 až T059 ponechala 141 položek, z
  nichž 138 se shoduje s headem #263. Cílené negativní scénáře ověřily
  chybějící T053-S04, nedodaný T046-S02 a T051-S02 i selhání
  T051-S02 a T046-S05. Nedodaný T046-S06 blokoval pouze T058.
  W03 dál požaduje `MERGED/VERIFIED_IN_SCOPE` od W02.
- Úplná sada publikovaného headu, GitHub Actions a živé hostitelské
  scénáře mají v tomto přípravném záznamu stav `NOT_RUN`.

```bash
python -B -m pytest -q -p no:cacheprovider --tb=short tests/test_completion.py
kgmaker completion plan --root /path/to/isolated-target --jobs 32
```
