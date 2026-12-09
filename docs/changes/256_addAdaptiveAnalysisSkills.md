# Přidání adaptivních analytických skillů a Rovo handoff
Baseline: 67540f7a4f2e8ec7e1bd214b514db4cea59442ee

## T060-S01 / AC01
Problém: task analysis neobsahuje samostatné přenositelné business a organizační kontroly. Přidáno deset SKILL.md a jejich explicitní šablony v src/kgmaker/skills.py. Zachován existující init/upgrade, bez nového workflow. Rozšířen roster a parametrizované upgrade testy. Statická kontrola sestavení šablon v tomto PR; pytest, wheel a host NOT_RUN.

## T060-S02 / AC02
Přidán src/kgmaker/rovo_handoff.py a tests/test_rovo_handoff.py. Verze 1, plný snapshot a read-only projekce závislostí/evidence, strukturální validace, digest a lokální blokery. Externí evidence zůstává neověřená, oprávnění false. Příklad: python -m kgmaker.rovo_handoff analysis.json --item P1. Žádný přímý import do feature grafu, databáze nebo task store. Test execution NOT_RUN.

## T060-S03 / AC03
Aktualizovány README, docs/agent-skills.md, docs/project-workflows.md, registr zadání, progress a acceptance. Nový modul má vlastní CLI help; hlavní CLI, API a DB kontrakty beze změny. Bez migrace. Rovo host, instalace a nezávislé review NOT_RUN. Zbývá ověřit v reálném hostiteli a případně doplnit napojení na existující feature/trace kontrakty. Žádné skutečné bankovní informace nejsou součástí příkladů.
