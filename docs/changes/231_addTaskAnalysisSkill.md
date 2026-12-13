# Přidání task analysis skillu
Baseline: 68f66118503e1e5acfb2d70dc031752b4e0bb36d

## T058-S01 / AC01, AC03
Problém: dosavadní feature workflow neposkytuje jednotný samostatný dokument pro neformální zadání, explicitní trade-offs a úplný discovery journal s blokujícími vyšetřovacími úkoly.
Přidány tři soubory v .agents/skills/kgmaker-task-analysis a jejich šablony v src/kgmaker/skills.py. Používají existující kontrakty, bez nového runtime schématu. Staticky ověřeny existující feature revise a role handoff kontrakty proti zdroji a dokumentaci. Živý hostitel NOT_RUN.

## T058-S02 / AC02
Rozšířen tests/test_skills.py o upgrade bez skillu a počet entrypoints; aktualizovány README, docs/agent-skills.md, docs/project-workflows.md, registr, progress a acceptance. Žádný nový CLI parametr, API ani změna datové vrstvy. pytest, wheel a nezávislé review NOT_RUN. Příklad: Use $kgmaker-task-analysis to analyze this requirement, record answers and propose independently deliverable tasks. Zbývá ověřit hostitelské chování, instalační testy a review. PR #214 je samostatná souběžná změna skill katalogu; při integraci zachovat oba skilly a upravit počet entrypoints na aktuální skutečný počet.
