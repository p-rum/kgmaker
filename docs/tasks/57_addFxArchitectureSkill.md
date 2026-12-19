# T057 — Add FX architecture skill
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
T057-R01: instalovaný host-neutral skill pro zdrojově podložený audit RTDS, discovery a návrh jednoho FX lístku; reference obsahují prioritu hostů a portů, failback, kvalitu dat, multi-pod, pricing, API a rozšiřitelnost.
T057-R02: integrace do existujícího katalogu, init/upgrade, shoda spravovaných kopií, bez přepisování uživatelských úprav.
Non-goals: runtime RTDS klient, změna bankovního kódu, nové CLI, automatické připojení k produkci, implementace ČNB.

## T057-S01
Přidat SKILL.md a čtyři reference do SKILL_FILES a spravovaných kopií. Zachovat stávající installer a pravidla cílového projektu.
## T057-S02
Rozšířit instalační testy, návod, README a evidence. Ověřit init, upgrade, parity a ochranu lokálních změn.
## Acceptance
- T057-AC01: čistý init instaluje všech pět souborů a odkazy jsou lokální.
- T057-AC02: upgrade přidá všech pět souborů ze staršího katalogu; existující ochrana uživatelských změn zůstává.
- T057-AC03: agent v autorizovaném cílovém prostředí doloží audit, doptá se na neznámé vlastnosti endpointů, navrhne jeden lístek a testy A/B/C failover/failback bez předčasné generalizace.
## Ověření a DoD
python -m pytest -q tests/test_skills.py tests/test_installation.py tests/test_installation_distribution.py; kontrola parity, dokumentace a nezávislé review. AC03 vyžaduje samostatný hostitelský scénář. Žádné DB migrace ani nové závislosti; rollback standardním postupem instalátoru a verzí balíčku. Nedostupné kontroly označit NOT_RUN.
