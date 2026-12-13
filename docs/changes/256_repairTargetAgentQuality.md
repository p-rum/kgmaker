# Oprava cílových agentů (T049/T050/T051)

2026-12-13. Dílčí oprava izolace cílových pravidel, kvality a workspace diagnostiky.

- T049: agent_rules.py již nevnucuje externím projektům interní Task ID ani dokumentační strukturu. Interní runtime ID zůstává.
- T050: agents.py vyžaduje navigaci grafem, kontrolu zdrojů, reuse, idiomatický kód a self-review úplnosti a smysluplnosti. Dokumentace podle cílového projektu. Jde o instrukce, nikoli deterministický důkaz kvality.
- Workspace: load_workspace odmítá adresář se srozumitelným vysvětlením a rozlišuje chybu čtení manifestu. CLI instrukce odlišují --root a --workspace.
- T051: lokální dokončení nesmí vyžadovat commit/push/PR/merge. Generické enforce_handoff již nekontroluje merge, ale vyžaduje aktuální artefakty, úspěšné validace a review. Zatím nebyla změněna stavová mašina. Nutno reprodukovat konkrétní blokaci, prověřit vazbu na HEAD a oddělení T052; zachovat optional approval a skutečné chyby jako blokující.

Kontroly: inspekce zdrojů; přidány regresní testy izolace a diagnostiky. Testy NOT_RUN, Windows NOT_RUN. Zbývá ověřit čistou instalaci i upgrade, paritu všech host instrukcí, lokální done bez Git a s dirty worktree, konkrétní diagnostiku blokace a kvalitu na reálném Kotlin fixture. Změny nejsou důkazem splnění všech acceptance T049/T050/T051. Bez změny formátu manifestu či workflow ID.
