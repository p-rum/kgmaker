# Oprava cílových agentů (T049/T050/T051)

2026-12-13. Dílčí oprava izolace cílových pravidel, kvality a workspace diagnostiky.

- T049: agent_rules.py již nevnucuje externím projektům interní Task ID ani dokumentační strukturu. Interní runtime ID zůstává.
- T050: agents.py vyžaduje navigaci grafem, kontrolu zdrojů, reuse, idiomatický kód a self-review úplnosti a smysluplnosti. Dokumentace podle cílového projektu. Jde o instrukce, nikoli deterministický důkaz kvality.
- Workspace: load_workspace odmítá adresář se srozumitelným vysvětlením a rozlišuje chybu čtení manifestu. CLI instrukce odlišují --root a --workspace.
- T051: lokální dokončení nesmí vyžadovat commit/push/PR/merge. Generické enforce_handoff již nekontroluje merge, ale vyžaduje aktuální artefakty, úspěšné validace a review. Zatím nebyla změněna stavová mašina. Nutno reprodukovat konkrétní blokaci, prověřit vazbu na HEAD a oddělení T052; zachovat optional approval a skutečné chyby jako blokující.

Kontroly: inspekce zdrojů; přidány regresní testy izolace a diagnostiky. Testy NOT_RUN, Windows NOT_RUN. Zbývá ověřit čistou instalaci i upgrade, paritu všech host instrukcí, lokální done bez Git a s dirty worktree, konkrétní diagnostiku blokace a kvalitu na reálném Kotlin fixture. Změny nejsou důkazem splnění všech acceptance T049/T050/T051. Bez změny formátu manifestu či workflow ID.

## Adaptivní refaktoring a kontinuita (T049/T051)

Sdílená pravidla nyní rozlišují běžné lokální úpravy od explicitně vybraného durable workflow. Architekt pouze při materiální nejistotě, kontroly podle dopadu v uceleném checkpointu, žádné automatické testgen/trace/Git operace. Follow-up a CR připomínky jsou změny aktivního zadání; zachovat původní požadavky mimo explicitní konflikty. Instrukce požadují kompaktní pracovní kontext a obnovu po kompakci.

Zbývající implementace: skutečný perzistentní checkpoint s revizemi požadavků, invalidace pouze dotčených důkazů, adaptivní přechody pro již aktivní durable task bez obcházení explicitních policy gates, jednotná parita všech host profilů. Regresní scénáře: postupné CR připomínky a změna zadání, zachování nedotčených požadavků po obnovení kontextu, lokální cleanup bez architekta/testgen/Git, behavior-sensitive refactor s cíleným ověřením, explicitní povinné validace zachovány. Kontroly NOT_RUN. Změny instrukcí samy o sobě nezaručují chování modelu.

## Cílový stav místo historie pokusů (T049/T050)

Sdílená pravidla a review nyní vyžadují doložený důvod kompatibility a rozlišují existující podporované kontrakty od provizorního kódu vzniklého v aktuálním úkolu. Pro dosud bezpečně editovatelné migrace požadují konsolidaci podle výsledného schématu, nikoli řetězení oprav vlastních pokusů. Aplikované/publikované migrace, potřebné datové transformace a deployment pořadí zůstávají chráněné. Kontrola je součástí existujícího self-review, bez další povinné fáze. Regresní scénáře k ověření: interní metoda nahrazená bez deprecated wrapperu; skutečný externí kontrakt zachován; provisional create/alter/drop odstraněn; již aplikovaná migrace nezměněna; nutná datová migrace zachována. Kontroly NOT_RUN; jde o instrukce, nikoli automatický SQL validator.

### Zákaz deprecation v aplikačním kódu

Uživatelská revize: žádná nová deprecation v aplikačním kódu, včetně veřejných API aplikace. Výjimka pouze při vývoji knihovny nebo frameworku s doloženým veřejným kontraktem a potřebou přechodného období. Existující externí konzumenty řešit přímo nebo eskalovat konflikt; nepoužívat deprecated wrapper jako obcházení zákazu. Reviewer odmítne novou deprecation v aplikačním kódu. Bez plošného odstraňování historické deprecation mimo rozsah. Testy NOT_RUN.
