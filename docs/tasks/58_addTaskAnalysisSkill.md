# T058 — Add task analysis skill
Revision: 1
Datum: 2026-12-04
Stav: SPECIFICATION
Baseline: 68f66118503e1e5acfb2d70dc031752b4e0bb36d
Depends on: T050, T051, T053.

## Rozsah
T058-R01: instalovaný host-neutral skill pro převod zadání do zdrojově podložené analýzy s původním požadavkem, variantami, výhodami/nevýhodami, doporučením, evidencí všech otázek a odpovědí a blocking discovery úkoly při neznámé odpovědi.
T058-R02: volitelný rozpad na samostatně dodavatelné balíčky s vazbami, readiness, acceptance, testy a dokumentací; zachování stávajících workflow a feature kontraktů.
T058-R03: init/upgrade, parita kopií, ochrana uživatelských úprav.
Non-goals: nový runtime scheduler, schéma feature kandidáta, automatická implementace, automatické publikování či vynucení modelového chování runtime validátorem.

## T058-S01
Přidat SKILL.md, workflow.md a document-contract.md do existujícího SKILL_FILES a spravovaných kopií. Použít stávající feature/data audit/context a task role kontrakty; unknown odpovědi nesmí být falešně uzavřené.
## T058-S02
Rozšířit instalační testy, návod, README, workflow docs a evidence. Zachovat stávající installer.

## Acceptance
- T058-AC01: čistý init instaluje tři soubory, lokální reference fungují a kopie odpovídají šabloně.
- T058-AC02: upgrade přidá všechny tři soubory ze staršího katalogu; stávající ochrana místních úprav trvá.
- T058-AC03: živý hostitel na syntetickém zadání zachová původní text, potvrzené i neznámé odpovědi a jejich revize, vytvoří konkrétní discovery blokery, porovná dvě skutečné varianty s výhodami i nevýhodami nebo doloží jedinou možnost, doporučí podmíněně při blockeru, připraví nezávislé balíčky s acceptance a správnými závislostmi, bez neautorizované implementace. Zahrnout také jednoduché zadání bez rozpadu, greenfield a konflikt odpovědí.
## Ověření a DoD
python -m pytest -q tests/test_skills.py tests/test_installation.py tests/test_installation_distribution.py; kontrola parity, dokumentace a nezávislé review. AC03 vyžaduje samostatný hostitelský scénář. Žádné DB migrace ani nové závislosti; rollback standardním postupem instalátoru a verzí balíčku. Nedostupné kontroly označit NOT_RUN.
