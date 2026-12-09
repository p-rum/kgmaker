# T060 — Adaptive analysis skills
Task ID: T060
Revision: 1
Datum: 2026-12-09
Stav: SPECIFICATION
Baseline: 67540f7a4f2e8ec7e1bd214b514db4cea59442ee
Depends on: T050, T053, T058
Větev: feat/t060-adaptive-analysis-skills

Rozsah: deset samostatných SKILL.md v .agents/skills a odpovídající Python templates; verzovaný JSON snapshot a read-only lokální projekce. Bez nového úložiště, síťové integrace, MCP, automatického schvalování, změny existujících feature/trace kontraktů nebo povinného orchestration runtime.

T060-R01 / S01: dodat přenositelné instrukce pro adaptivní výběr kontrol, požadavky, business hodnotu, discovery, evidence, licence, rozhodnutí, readiness a review. Instalace stávajícím init/upgrade se zachováním uživatelských souborů.
T060-R02 / S02: export z Rovo ve v1 JSON dle kgmaker-rovo-handoff; lokální modul validuje identity, typy, odkazy, cykly a projekci tranzitivních závislostí a evidence, neověřuje externí pravdivost.
T060-R03 / S03: dokumentace, testy a explicitní limity.

Acceptance:
- T060-AC01: devatenáct target skill entrypoints, shoda šablon, upgrade každého nového skillu bez přepisování uživatelských úprav.
- T060-AC02: validní snapshot lze číst bez mutace; fokus zachová potřebné závislosti a evidence; neplatná verze, duplicita, cyklus, dangling ref a nepodložené deklarované schválení jsou odmítnuty; nezávislý balíček není blokován.
- T060-AC03: živý pilot v Rovo a lokálním hostiteli, syntetický FX případ bez zpětně známých informací, jednoduchý bug bez nadměrného workflow, změna rozsahu; ověřit JSON a žádné falešné schválení.

Ověření: python -m pytest -q tests/test_skills.py tests/test_rovo_handoff.py; kontrola spravovaných kopií, wheel a živý host. Migrace: žádná DB, upgrade standardním mechanismem, staré snapshoty se nemění. DoD: reviewovatelný PR, dokumentace a skutečné výsledky; živý Rovo pilot explicitně NOT_RUN, pokud není dostupný. Zbývá automatizované napojení na feature/trace dle samostatného zadání.
