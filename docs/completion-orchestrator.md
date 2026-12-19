# Completion Orchestrator

Používání T052 pro vývoj samotného KGMAKERu bylo vypnuto pokynem uživatele
2026-11-24. Vývoj pokračuje přímým čtením zdrojů, testy, Gitem a PR review;
repozitářový completion skill byl odstraněn. [T049-S08](changes/169_removeRepositorySelfUse.md).

Následující text zachovává kontrakt implementovaného příkazu a historického
workflow. Příklady patří do oddělené testovací kopie inventáře, nikoli do tohoto
vývojového checkoutu. Implementace a izolované regresní testy zůstávají zachované.

```bash
kgmaker completion plan --root /tmp/completion-fixture --jobs 3
kgmaker task list --root /path/to/item-worktree
kgmaker task show "$KGMAKER_TASK_ID" --root /path/to/item-worktree
kgmaker completion handoff "$KGMAKER_TASK_ID" --root /path/to/item-worktree
kgmaker completion handoff "$KGMAKER_TASK_ID" --root /path/to/item-worktree --apply
kgmaker completion handoff "$KGMAKER_TASK_ID" --root /path/to/item-worktree --apply --token-budget 12000
kgmaker completion attribute "$KGMAKER_TASK_ID" "$ARTIFACT_ID" --actor "$HOST_AGENT_ID" --root /path/to/item-worktree
```

`--jobs` je 1 až 32 a výchozí hodnota je 1. Výstup JSON obsahuje
`inventory_fingerprint`, položky `items` podle ID a nejvýše zadaný
počet kandidátů `dispatch`. Každá položka obsahuje odkaz a hash zadání,
dodání, ověření, priority, příslušné PR, deklarované závislosti, vlastníka,
navrženou akci a blokery. Oddělené podmíněné závislosti patří k širším variantám, které host vyhodnotí z původního zadání. Historické evidence SHA jsou součást inventáře.
Chybný inventář nebo cyklus aktivní práce končí návratovým kódem 2. Souhrnný milník T003 se rozvine na jeho evidované work packages. Samostatný offline kontrakt vyžaduje ověření zdroje. Neznámé
deklarované závislosti vyžadují posouzení zdroje. Historické výsledky platí pro zdokumentovanou revizi.
Známý FAIL má přednost a blokuje přímé i nepřímé závislé položky.
Položka může v zadání označit část svých přímých závislostí řádkem
`- Povinně ověřené závislosti: T003-S10-W02.` (anglicky
`- Verified dependencies: T003-S10-W02.`). Plán je vypíše v
`verification_dependencies` a vyžaduje u nich `MERGED/VERIFIED_IN_SCOPE`.
Každý krok má nejvýše jeden neprázdný řádek s touto deklarací.
Prázdný nebo opakovaný řádek je chybou zadání a zastaví plánování.
U běžné závislosti stačí dosavadní vydané pokrytí a výslovný FAIL dál blokuje.
Zadání T057 až T059 uvádějí přímo všechny příslušné atomické položky.
[Rozsah dodacích předpokladů](production-analysis-progress.md#závislosti-skillů-t057-až-t059).
[Záznam změny](changes/280_declareTargetSkillCompletionDependencies.md).
Plán je read-only a funguje bez sítě, grafu a Actions.
[Záznam ověřování závislostí](changes/175_requireVerifiedDependencies.md).

`completion handoff` je určený pro profilované úlohy. Bez `--apply` čte stav a
vrací náhled. S `--apply` uloží nejvýše jeden přechod a standardní packet pro
vrácenou roli. Při chybě `token budget cannot fit required workflow context`
použij vyšší `--token-budget` pro přípravu tohoto packetu. Rozpočet profilu
zůstává stejný. Existující platný společný review packet se použije znovu
v původním rozsahu. Po selhání testu nebo `REQUEST_CHANGES` vrátí `feedback` s původními
nálezy do implementace, pokud platí source fingerprint a zbývá další iterace.
Pokud se ve fázi `implement` od dokončeného implementačního artefaktu změnil
HEAD nebo otisk zdrojů, `completion handoff` ponechá stejnou iteraci a
vrátí packet role `implementation`. S `--apply` uloží tento packet pro
`kgmaker task record … --role implementation`. Do testu přejde až po
záznamu pro aktuální revizi. Ve fázích `test` a `review` vyvolá chybějící či
zastaralý implementační artefakt akci `retry` do další iterace `implement`.
Totéž platí, když ve fázi `review` chybí aktuální test. Nálezy z původního
zdrojového snímku se vrátí jako zpětná vazba k opravě. Schválení přísluší
původní revizi. Na hranici počtu iterací vrátí `hold` bez packetu
a beze změny úlohy. Starší artefakty se zachovají. Změnu HEAD a otisku
kontroluje příkaz při zápisu přechodu, před vydáním připraveného testovacího
nebo review packetu a po načtení existujícího společného review packetu.
Po obnovení práce příkaz porovná implementační doklad předchozí iterace
s aktuální vazbou. Vrátí související diagnostiku a dostupný artefakt i bez
testovacího výsledku nebo po testu, který na nové revizi prošel. Původní
neúspěšný test včetně příkazu zůstane součástí zpětné vazby i po úpravě
zdrojů, pokud má stejnou uloženou vazbu jako dokončená implementace téže
iterace.
Zaznamenaný blocker v implementaci nebo testu se zobrazí i při nedostupném
inventáři zdrojů.
[Oprava předání v testu](changes/240_guardStaleTestImplementation.md) a
[v review](changes/258_repairTargetAgentQuality.md).
Při souběžné změně úlohy nebo zdroje je potřeba načíst aktuální stav. Příkaz
nevykonává validační příkazy a schválenou úlohu ponechá pro explicitní T045
rozhodnutí. Při tvrdém ukončení během držení zámku je nutné ověřit jeho vlastníka
před obnovením zápisu.

Před dispatchí ověř aktuální refs, acceptance předchůdců, zdroj, stav PR a
překryv zapisovaných cest. Hostitel použije samostatný worktree a stávající
workflow s omezenou kapacitou skutečných agentů. Test a review patří konkrétní
revizi. Koordinátor připojí skutečná hostitelská ID k implementačním
artefaktům a ke dvěma review artefaktům, které mají packet ID a disposition
`correctness` a `steelman`. Příkaz `completion attribute` používá existující
lineage journal s `LOCAL_DECLARED` identitou. Opakování stejného přiřazení
je idempotentní. Aktuální otevřený major/blocker má přednost před schválením.
Výstup `completion handoff` uvádí `reviews.pending` a `reviews.approved`.
V `reviews.feedback` vrací všechny aktuální blokující nálezy obou tracků i
při obnovení implementace. Znovu otevřené review dostane stejný aktuální společný
packet. Platnost se kontroluje proti hashi, profilu a obsahu zdroje.
Při ztrátě packetu po prvním připsaném rozhodnutí obnov jeho původní soubor
nebo zahaj novou review iteraci. Přechod po review používá i revizi journalu,
aby souběžně připsaný nález vyvolal nové posouzení před zápisem.
Akce `awaiting_pr_review` vyžaduje dvě aktuální nezávislá připsaná schválení.
Skutečné GitHub schválení a merge vykonává role
`code_review` podle [T045](tasks/45_addCodeReviewAgent.md).

Po přerušení vyhledej worktree a v něm existující task ID. Před pokračováním
načti jeho stav, přepočítej plán pro aktuální inventář a ověř zdrojovou revizi.
Po integraci aktualizuj existující stavové dokumenty skutečnými výsledky.
[První běh a neověřené kroky](changes/134_addCompletionOrchestrator.md).
[Obnova dlouhého kontextu](changes/148_resumeCompletionPacketBudget.md).

## Záznam implementační epizody

Před změnou ulož výchozí graf příkazem `kgmaker scan` bez externího exportu
Confluence. Po implementaci a skutečných kontrolách použij
`kgmaker memory capture --base <merge-base> --validation <label>=<status>`.
Výpočet rozdílu používá stejnou lokální projekci jako scan, včetně šablon,
workbooků, uchovaných compiler kontextů a lokálního Flyway replay. Capture
ověří původní artefakt a v paměti promítne sémantiku ve formátu v3. První
zápis po migraci a jeho opakování nad stejnými vstupy tak mají stejný otisk.
Kontrola původních bajtů těsně před výměnou odmítne zjištěnou změnu artefaktu
s kódem 2. Capture a `kgmaker semantic apply` používají stejný publikační
zámek checkoutu. Při obsazeném zámku vrátí kód 3. Po doběhnutí aktivního
příkazu zopakuj odmítnutý příkaz. Pak můžeš explicitním scanem zveřejnit
nový graf. Záznamy existujících epizod se nemění.
Porovnání s grafem uloženým s externím exportem Confluence nebo s odlišnou
projekcí workspace do tohoto ověření nespadá.
[Reprodukce a ověření](changes/202_alignMemoryCaptureProjection.md).
