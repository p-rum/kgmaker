# Zpřesnění stavů dodání a ověření T045 a T060

19. prosince 2026. Výchozí `main` byl
`9179c14577ba77aa323994edae1db965ac814494`, strom
`45624ced3ac892e5cc5e1e13dd561675f060f915`. Změna aktualizuje acceptance
inventář a stavovou matici podle ověřené historie dodání. Změnu tvoří
`docs/acceptance-inventory.md`, `docs/production-analysis-progress.md` a
tento záznam. Kompatibilitu zachovává dokumentační rozsah.

## T045-S04 a T045-AC05

Zápis ve stavové matici a inventáři odráží skutečný merge
`67540f7a4f2e8ec7e1bd214b514db4cea59442ee` a stav přesně ověřených částí.
Na merge prošlo v Cloud Environment 87 testů instalace, aktualizace a správy
instrukcí bez přeskočení s kódem 0. Parsování 101 profilů TOML potvrdilo
jedinečný projektový profil `code_review`. CLI `init` i `upgrade` v oddělených
cílových projektech skončily kódem 0 a instalovaný reviewer odpovídal Python
šabloně. Opakovaná aktualizace skončila kódem 0 a zachovala bajty a metadata.
Po místní úpravě reviewer souboru vrátila aktualizace očekávaný kód 2 a
zachovala uživatelskou úpravu. Souhrnný doklad tohoto běhu má SHA-256
`315d4ecedf3677a2418f79cc95a6c92a5a9fccc035f708b75c48b01609ae0560`.

Dodání má stav `MERGED` a jeho ověření `PARTIAL`. Samostatná sada živých scénářů T045-AC05 měla při ověření merge stav
`NOT_RUN`. Pokus o `codex debug prompt-input` skončil kódem 1
při zápisu do prostředí pouze pro čtení před voláním modelu.
[#240](https://github.com/p-rum/kgmaker/pull/240) ·
[Zadání](../tasks/45_addCodeReviewAgent.md) ·
[Záznam při původním předání](255_requirePragmaticReview.md).

## T060-S03 a T060-AC01 až AC03

Stavová matice uvádí merge
`c83c1b533d2e29c5d9ce4f646e36b971757900af`, přesný schválený head
`4a681b8ae6f8d8be2d7f16d637add8e4e7da2fdc` a 276 cílených průchodů bez
přeskočení. T060-AC03 má stav `PARTIAL`. Místní pilot ručním načtením skillů
v Codexu doplnil pět ověřených CLI výřezů. Živý Atlassian Rovo a automatické
objevení skillů mají stav `NOT_RUN`.
[#241](https://github.com/p-rum/kgmaker/pull/241) ·
[Zadání](../tasks/60_addAdaptiveAnalysisSkills.md) ·
[Doklady ověření](256_addAdaptiveAnalysisSkills.md).

## Kontroly dokumentace

- V izolovaném checkoutu prošel `git apply --index --check` i `git diff --cached --check`.
- GitHub potvrdil sloučení obou PR. `git merge-base --is-ancestor` potvrdil
  přítomnost obou merge commitů ve výchozí revizi. Kontrola odkazů a součtů
  dochovaných dokladů prošla.
- Nový produktový běh má pro tuto dokumentační změnu stav `NOT_RUN`.

Při vyhodnocení inventáře se pro T045 i T060 používá kombinace
`MERGED / PARTIAL`. Zbývá ověřit samostatné živé scénáře T045-AC05
a spustit T060-AC03 v Atlassian Rovo s ověřením automatického objevení.
