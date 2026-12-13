# T060 — Adaptive analysis skills
Task ID: T060
Revision: 2
Datum: 2026-12-13
Stav: SPECIFICATION
Baseline: 7d0beefc40315b9042c47e5b8ed418428907994c (revize 1 vycházela z 67540f7a4f2e8ec7e1bd214b514db4cea59442ee)
Větev: feat/t060-adaptive-analysis-skills

Závislosti tvoří dodané části [T050](50_addTargetProjectSkills.md) pro katalog a
instalaci skillů ([#98](https://github.com/p-rum/kgmaker/pull/98)),
[T053](53_manageProjectInstallation.md) pro lokální upgrade a ochranu uživatelských
souborů ([#154](https://github.com/p-rum/kgmaker/pull/154)) a
[T058](58_addTaskAnalysisSkill.md) pro šablonu technické analýzy a předání práce
([#218](https://github.com/p-rum/kgmaker/pull/218)). Rozsah T060 používá tyto lokální
kontrakty. Závislosti nepředpokládají již ověřený živý reload nebo discovery hostitele.

Rozsah zahrnuje deset samostatných SKILL.md v `examples/rovo/skills`, jejich
Python šablony pro `.agents/skills` cílového projektu a lokální read-only
projekci verzovaného JSON snapshotu. Mimo rozsah je nové úložiště, síťová integrace,
MCP, automatické schvalování, změna feature/trace kontraktů a orchestration runtime.

T060-R01 / S01: dodat přenositelné instrukce pro adaptivní výběr kontrol, požadavky, business hodnotu, discovery, evidence, licence, rozhodnutí, readiness a review. Instalace stávajícím init/upgrade se zachováním uživatelských souborů.
T060-R02 / S02: export z Rovo ve v1 JSON dle kgmaker-rovo-handoff; lokální modul validuje identity, typy, odkazy, cykly a projekci tranzitivních závislostí a evidence, neověřuje externí pravdivost.
T060-R03 / S03: dokumentace, testy a explicitní limity.

Acceptance:
- T060-AC01: devatenáct target skill entrypoints, shoda šablon, upgrade každého nového skillu bez přepisování uživatelských úprav.
- T060-AC02: validní snapshot lze číst bez mutace; fokus zachová potřebné závislosti a evidence; neplatná verze, duplicita, cyklus, dangling ref a deklarované schválení bez provenance jsou odmítnuty; nezávislý balíček není blokován. CLI přijímá běžný soubor UTF-8 do 8 MiB a validuje nejvýše 50 000 explicitních referencí v celém snapshotu. Projekce povoluje nejvýše 100 000 přenosů ID blokérů a výstup do 16 MiB UTF-8. Překročení limitu má kód 2 bez částečného výsledku.
- T060-AC03: živý pilot v Rovo a lokálním hostiteli, syntetický FX případ bez zpětně známých informací, jednoduchý bug bez nadměrného workflow, změna rozsahu; ověřit JSON a žádné falešné schválení.

Ověření probíhá přes `python -m pytest -q tests/test_skills.py tests/test_rovo_handoff.py tests/test_installation.py tests/test_installation_distribution.py`, včetně shody přenosných kopií a skutečného volání CLI z čistého wheelu. Pilot hostitele má samostatnou evidenci. Upgrade využívá stávající mechanismus, existující snapshoty nepotřebují migraci. DoD požaduje reviewovatelný PR, dokumentaci a skutečné výsledky. Pokud Rovo host není dostupný, jeho pilot má stav NOT_RUN. Zbývá automatizované napojení na feature/trace dle samostatného zadání.
