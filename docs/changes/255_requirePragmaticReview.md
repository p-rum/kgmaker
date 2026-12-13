# Povinná kontrola smysluplnosti a konzistence

T045 revize 3, S04 / AC05. Výchozí zdroj main d49de3e7e602885334504d89c3b3a39dc1e4ab05 (referenční SHA z vyhledávání).

PR reviewer `.codex/agents/code-review.toml`, `AGENTS.md`, interní `.github/agents/kgmaker-review.agent.md` a šablona `src/kgmaker/agents.py` vyžadují kontrolu celého toku, účelu, zbytečnosti, reuse, sémantické duplicity a odpovědností. Příklad: duplicitní výpočet marže vyžaduje dohledání kompatibilní existující metody; pouhá podobnost není důkaz.

README, zadání T045, registr, acceptance inventory a progress aktualizovány. Bez změny CLI, schématu artefaktů, oprávnění a instalačního mechanismu. Lokální úpravy zůstávají chráněny. Kontrola instrukcí na úrovni textu; testy instalace, TOML, diff check a praktické scénáře NOT_RUN. Nejde o deterministický důkaz správnosti review. Zbývá nezávislé review a ověření.
