# Přidání Kotlin concurrency skillu
Baseline: 68f66118503e1e5acfb2d70dc031752b4e0bb36d

## T059-S01 / AC01, AC03
Problém: chybí specializovaný postup pro audit thread safety, synchronní/asynchronní hranice, coroutine cancellation, Spring transakce a multi-pod invarianty.
Přidány čtyři soubory v .agents/skills/kgmaker-kotlin-concurrency a jejich šablony v src/kgmaker/skills.py. Existující installer a runtime kontrakty zůstávají. Oficiální Kotlin/Spring dokumentace použita pro základní pravidla; verze cílového projektu se musí ověřit. Živý hostitel NOT_RUN.

## T059-S02 / AC02
Rozšířen tests/test_skills.py o upgrade bez skillu a počet entrypoints; aktualizovány README, docs/agent-skills.md, registr, progress a acceptance. Žádný nový CLI parametr, API nebo DB změna. `python -m pytest -q tests/test_skills.py tests/test_installation.py tests/test_installation_distribution.py` NOT_RUN; zahrnuje offline sestavení wheelu, instalaci do čistého virtuálního prostředí, ověření `init`/`upgrade`/uninstall mimo checkout a kontrolu odstranění instalace. Nezávislé review NOT_RUN. Příklad: Use $kgmaker-kotlin-concurrency to audit concurrent updates and transaction boundaries. Zbývá instalační a hostitelské ověření. PR #214 a #215 mění stejný katalog; při integraci zachovat všechny skilly a aktualizovat počet entrypoints podle skutečného katalogu.
