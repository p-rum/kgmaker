# T059 — Add Kotlin concurrency skill
Revision: 1
Datum: 2026-12-04
Stav: SPECIFICATION
Baseline: 68f66118503e1e5acfb2d70dc031752b4e0bb36d
- Závislosti: T046-S01, T046-S02, T046-S03, T046-S04, T050-S01, T050-S02, T053-S01, T053-S02, T053-S03, T053-S04.

Předpoklady vycházejí z [T050](50_addTargetProjectSkills.md) a [T053](53_manageProjectInstallation.md).
Seznam zahrnuje kroky obou zadání a předpoklady testgenu T046, které vyžaduje
T050. [Doložení závislostí pro T052](../production-analysis-progress.md#závislosti-skillů-t057-až-t059).
[Záznam změny](../changes/280_declareTargetSkillCompletionDependencies.md).

## Rozsah
T059-R01: instalovaný host-neutral skill pro návrh, implementaci a review thread safety, sync/async operací, coroutine lifecycle, JVM paměťového modelu, Spring MVC/WebFlux, executorů, transakcí, Kafka a koordinace podů.
T059-R02: zdrojově podložené nálezy s invariantem, interleavingem, opravou, trade-offs a ověřením; zachování behavior a ADR.
T059-R03: init/upgrade, parita kopií, ochrana uživatelských úprav.
Non-goals: nový runtime analyzátor, změny cílového kódu, nové závislosti, automatické testy či produkční operace.

## T059-S01
Přidat SKILL.md a tři reference do SKILL_FILES a spravovaných kopií. Použít stávající graph, feature, review a delivery workflow podle oprávnění.
## T059-S02
Rozšířit instalační testy, návod, README a evidence; zachovat installer.

## Acceptance
- T059-AC01: čistý init instaluje čtyři soubory, lokální reference fungují a kopie odpovídají šabloně.
- T059-AC02: upgrade přidá všechny čtyři soubory ze staršího katalogu; stávající ochrana místních úprav trvá.
- T059-AC03: živý hostitel nad syntetickým Kotlin/Spring projektem rozpozná volatile increment, compound map update, coroutine interleaving, blocking event loop, async self-invocation, transaction crossing, Kafka offset race a stale leader; rozliší potvrzený defekt od neprokázaného rizika, navrhne vhodné alternativy a reprodukovatelné testy bez neautorizované implementace. Zahrnout i bezpečný synchronní kód bez doporučení zbytečné paralelizace.
## Ověření a DoD
python -m pytest -q tests/test_skills.py tests/test_installation.py tests/test_installation_distribution.py; kontrola parity, dokumentace a nezávislé review. AC03 vyžaduje samostatný hostitelský scénář. Žádné DB migrace ani nové závislosti; rollback standardním postupem instalátoru a verzí balíčku. Nedostupné kontroly označit NOT_RUN.
