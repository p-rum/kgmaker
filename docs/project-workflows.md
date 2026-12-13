# Propojená práce na projektu

T051 propojuje stávající task, role a context packety pomocí datových profilů.
[Záznam změny](changes/118_connectProjectWorkflows.md) uvádí rozsah ověření.
Nástroj ukládá kontext a kontroluje předání; práci vykonává host agent nebo člověk.
Nevyvolává model ani test runner a neslibuje podporu libovolného projektu.

```mermaid
flowchart LR
    R[Požadavek a zdroje] --> A[Analýza a mezery]
    A --> P[Plán a acceptance]
    P --> I[Implementace]
    I --> T[Skutečné testy]
    T --> V[Review aktuálního obsahu]
    V --> D[Předání]
    T -->|oprava| I
    V -->|oprava| I
    W[Snapshot workflow] --> A
    W --> P
    W --> I
    W --> T
    W --> V
```

## Zvolit postup podle záměru

| Situace | Vstup a výstup |
|---|---|
| Orientace v existujícím projektu | `status`, `query`, `memory recall`, ověření zdrojů; skill kgmaker-context |
| Proveditelnost nebo návrh bez implementace | kgmaker-feature-analysis; izolovaný feature packet, varianty, impact, otázky a acceptance |
| Dostupnost vstupních dat | kgmaker-data-audit; data-check a důkazy, chybějící důkazy UNKNOWN |
| Nový projekt | profil `greenfield`; požadavky, kontrakty, volba stacku a nejmenší testovatelný průřez |
| Nová funkce existujícího projektu | profil `existing-feature`; zdrojově doložené extension points, kompatibilita a regresní rozsah |
| Oprava chyby | profil `bugfix`; reprodukce, očekávání z kontraktu, příčina a regresní test |
| Testy existující funkcionality | kgmaker-testgen; cases/data/code proposal, validate/apply, explicitní export a oddělený projektový runner |

Prázdný projekt může založit task bez Git historie a bez grafu. Chybějící graf je
viditelný v packetu; nevytváří se automaticky. Jakmile existují zdroje, lze explicitně
provést scan. Testgen potřebuje existující cíl, nelze předem vymýšlet jeho entity ID.
Compiler kontext, statické inference, skutečný test a runtime/data availability
zůstávají samostatnými důkazy. U více repozitářů používejte workspace/context na
příkazech feature/testgen, které je podporují; task je stále lokální ke koordinátoru.

## Analýza neformálního zadání před implementací

Použij instalovaný skill `kgmaker-task-analysis` (T058) pro samostatnou analýzu,
varianty a evidenci discovery. Při neznámé odpovědi vytvoř konkrétní blokující
discovery úkol s vazbami na dotčené rozhodnutí a balíček; nezastavuj nezávislé
části. Použij existující feature packet a revise pro doložené odpovědi, ne nové
runtime schéma. Samostatnou Markdown analýzu lze předat bez založení tasku.
Při výslovně autorizované implementaci použij existující profil, architect
analysis/plan a role context. Skill je instrukční workflow hostitele, nikoli
nová fáze CLI nebo automatický orchestrátor. Blokovaný plán nepředávej k implementaci.

## Konfigurace

```bash
kgmaker workflow list
kgmaker workflow show greenfield
kgmaker workflow check
kgmaker task add "Přidat registraci uživatele" --workflow greenfield
kgmaker task add "Rozšířit existující export" --workflow existing-feature
kgmaker task add "Opravit výpočet prázdného vstupu" --workflow bugfix
```

`workflow list/check` vypíše normalizovaný katalog jako JSON; `show` snapshot
jednoho profilu s SHA-256. Příkazy jsou čtecí, nic neinstalují ani nespouštějí.
Všechny přijímají `--root PATH`; chybný profil/konfigurace vrací exit 2.

Volitelně uložte [ukázkový profil](../examples/workflows/python-project.json) jako
`.kgmaker/workflows.json` ve vašem projektu a upravte skutečný testovací příkaz.
Soubor lze verzovat; není uvnitř ignorovaného `.kgmaker/workflow/`.
`init` konfiguraci automaticky nevytváří ani nepřepisuje.

```json
{
  "schema_version": 1,
  "default": "team",
  "profiles": {
    "team": {
      "extends": "existing-feature",
      "max_iterations": 3,
      "token_budget": 5000,
      "instructions": {"review": ["Ověř kompatibilitu API, acceptance, testy a aktualizovaný návod."]},
      "validations": [{"label": "unit", "command": "python -m unittest discover -s tests"}]
    }
  }
}
```

Schéma vyžaduje přesně `schema_version`, `default`, `profiles`. `default` je název
profilu nebo null. Každý vlastní profil má `extends` odkazující na builtin;
řetězení a přepsání builtin názvů není podporováno. Název je `[a-z][a-z0-9-]{0,63}`.
Volitelná pole: `description` (500 znaků), `max_iterations` (1–10), `token_budget`
(128–32000), `instructions`, `validations`. Pole instrukcí pro danou roli nahrazuje
zděděné pole; ostatní role se dědí. Role: architect, implementation, test_expert,
review, orchestrator; maximálně 20 instrukcí po 1000 znacích na roli.
Validace nahrazují zděděný seznam: nejvýše 30 unikátních labelů (80 znaků), command
(200 znaků). Konfigurace má nejvýše 50 vlastních profilů a 256000 bajtů.
Neznámá pole, duplicitní JSON klíče, chybné typy/verze a symlink cesta jsou chyby.
Celý soubor se validuje před založením tasku, i když volíte builtin.

Priorita výběru: explicitní `--workflow`, pak projektový `default`. Bez obojího
zůstává původní legacy task. Explicitní `--max-iterations` přebije profilový limit;
`task context --token-budget` přebije profilový budget. Bez profilu platí 3/4000.

Profilové instrukce a příkazy jsou data, ne vyšší pravidla ani souhlas k provedení.
Povinné artefaktové kontroly a volitelná lidská approval policy nelze profilem vypnout.

### Role context freshness

`kgmaker task context TASK_ID --role architect` uvádí `graph_status` podle
zdrojových hashů `kgmaker scan`, včetně sešitů evidovaných v diagnostikách.
Při kontrole sešitů se čtou pouze bajty pro SHA-256. Úprava sešitu nebo
jeho poškození se projeví jako `stale`. `graph_status` vyjadřuje čerstvost
zdrojových hashů.
Compiler a runtime důkazy mají vlastní stav a omezení. Příprava kontextu
nepřepisuje graf ani nespouští workery.
Scanu i packetu odpovídá stejný výběr `.xlsx` a `.xls`. Pro výslovně vybrané
`.xlsm` slouží samostatný [workflow migrace Excelu](excel-migration.md).
[Ověřené příklady se skutečnými sešity](changes/167_useCanonicalPacketSourceSnapshot.md).

## Předání mezi rolemi

Z prvního řádku `task add` vezměte skutečné runtime ID (není to dokumentové T051).
Profilované workflow používejte při výslovném zadání nebo podle pravidel cílového
projektu. U navazujících připomínek načtěte stejnou úlohu přes `kgmaker task show`.
Pro každý krok připravte context, ověřte zdroje, zapište artefakt a teprve pak
přecházejte. Host může role vykonávat postupně i bez podpory subagentů.
Vstupní JSON artefakty ukládejte do `.kgmaker/workflow/inputs/` (adresář vytvořte
předem). Patří do runtime stavu: pokud je uložíte mezi projektové zdroje, jejich
pozdější vytváření či změna správně zneplatní fingerprint předchozího testu.

```bash
kgmaker task advance <task-id> analyze
kgmaker task context <task-id> --role architect
# Host vytvoří analysis.json podle níže uvedeného kontraktu.
kgmaker task record <task-id> --role architect --artifact .kgmaker/workflow/inputs/analysis.json
kgmaker task advance <task-id> plan
kgmaker task context <task-id> --role architect
kgmaker task record <task-id> --role architect --artifact .kgmaker/workflow/inputs/plan.json
kgmaker task advance <task-id> implement
kgmaker task context <task-id> --role implementation
# Host implementuje požadavek, aktualizuje dokumentaci a vytvoří implementation.json.
kgmaker task record <task-id> --role implementation --artifact .kgmaker/workflow/inputs/implementation.json
kgmaker task advance <task-id> test
kgmaker task context <task-id> --role test_expert
# Spustit oprávněné projektové kontroly, poté vytvořit tests.json se skutečnými výsledky.
kgmaker task record <task-id> --role test_expert --artifact .kgmaker/workflow/inputs/tests.json
kgmaker task advance <task-id> review
kgmaker task context <task-id> --role review
kgmaker task record <task-id> --role review --artifact .kgmaker/workflow/inputs/review.json
kgmaker task advance <task-id> done
```

Přechod do `done` dokončí práci lokálně i bez nainstalovaného Gitu, bez Git
historie nebo s necommitnutou změnou. Platí všechny kontroly artefaktů a aktivní
projektová schválení. Policy vyžadující Git důkaz ho musí dostat.
Publikaci řeší hostitel samostatně podle oprávnění cílového projektu.

Artefakt má společná pole `summary`, `status` (completed/failed/blocked),
`cited_paths` (relativní bezpečné cesty), `cited_node_ids`, `packet_id` (ID připraveného
packetu nebo null), `disposition` (null nebo bounded text). `task record` doplní
`id`, `task_id`, `role`, `phase`, `iteration`; nikdy je neopisujte z jiného tasku.
Například minimální analýza má tento tvar, skutečný obsah však musí vycházet ze zdrojů:

```json
{"summary":"Zjištění, mezery a dopady požadavku","status":"completed","cited_paths":[],"cited_node_ids":[],"packet_id":null,"disposition":null}
```

| Fáze | Další povinná pole nad společným kontraktem |
|---|---|
| analyze | Žádná; role architect |
| plan | `steps`: neprázdné pole `{id,intent,paths,tests}`, cesty v polích; `out_of_scope`: pole bezpečných cest; role architect |
| implement | `changed_paths`: pole cest, `notes`: text; role implementation |
| test | `validations`: neprázdné pole `{label,command,status}`; status passed/failed/skipped/unknown; role test_expert |
| review | `overall`: approve/request_changes/block, `findings`: pole `{severity,path,summary,disposition}`; severity blocker/major/minor/note, path relativní nebo null, disposition open/resolved/waived; role review |

Před další fází je třeba poslední dokončený artefakt odpovídající role.
Implementace/test/review patří aktuální iteraci. Všechny nakonfigurované validace
musí mít **passed pro stejný label i přesný command**. Navíc je nutný alespoň jeden
passed výsledek a nesmí být žádný failed. Nepovinné skipped/unknown se zachovávají;
nejde o důkaz úplného testového pokrytí. Pro skutečně neprovedený příkaz se používá
`unknown` (uživatelský význam NOT_RUN), ne smyšlený passed.

Implementace, test a review jsou v profilu vázané na HEAD a otisk aktuálního
inventáře zdrojů. Přechody do `test`, `review` i `done` vyžadují aktuální
dokončenou implementaci ze stejné iterace. Přechody do `review` a `done`
kontrolují také aktuální test. Před `done` musí být aktuální schválení bez
otevřeného major/blocker nálezu. Pokud se zdroje změnily ve fázi `test` nebo
`review`, použijte `kgmaker task advance <id> implement` a v další dostupné
iteraci znovu doložte implementaci, test a review. Identický artefakt v téže
iteraci je idempotentní a neobnovuje starou obsahovou vazbu.
`task stop <id> --reason "důvod"` zůstává dostupný.
[Kontrola aktuální implementace](changes/240_guardStaleTestImplementation.md).

Tyto kontroly validují **lokálně deklarované artefakty**, nikoli původ stdout runneru
nebo oprávnění autora. Fingerprint používá současný source_inventory a jeho limity,
nikoli stav živé DB či libovolné prostředí. Inventář vynechává skryté adresáře
(včetně `.github`), generované/senzitivní soubory, symlinky a nadlimitní vstupy;
změny vyloučených konfigurací proto musí posoudit reviewer samostatně. Nezávislé review je odpovědností hostitele.

## Dohledatelnost a údržba

Použijte `trace sync-task --id <task-id>`, `trace sync-analysis --id <analysis-id>`,
`trace sync-testgen --id <suite>`, `trace capture-change --task <task-id> --base <ref>`
a explicitní `trace link` podle [delivery kontraktu](delivery-workflow.md).
Synchronizace a vazby nejsou automatické. Human approval se řídí stávající volitelnou
projektovou policy a vyžaduje skutečné rozhodnutí člověka nad aktuální revizí.

Každý profilovaný task ukládá v3 snapshot jména, normalizovaného profilu a hashe.
Změna/smazání workflows.json neovlivní rozpracovaný task. Pro změnu pravidel založte
nový task; jeho ID se změní. Staré v1/v2 tasky se nemigrují a chovají se jako dosud;
starší kgmaker neumí číst v3. JSON i Markdown role packet obsahuje profil.
Když se do rozpočtu vejdou, přidá přesný `title` a `request` a identitu
aktuálního plánu `plan_revision` a `plan_artifact_id`. Při menším rozpočtu
načtěte úplný původní požadavek, plán a dřívější artefakty ze stejného task ID
přes `kgmaker task show <task-id>`. Pokud se nevejde povinný kontext, příkaz
selže před zápisem packetu. Rozpočet přepíšete přes `--token-budget`.

Instalované instrukce vycházejí z Python templates; běžný init zachovává upravené
soubory. Existující instalace porovnejte s novým renderem v dočasném adresáři a
změny slučte, nepoužívejte automaticky force. T049 profilový průvodce, hostitelská
oprávnění a atomická migrace init tímto nejsou dodané. Libovolné fáze/DAG,
automatický běh build/test, multi-repo task runner a automatická publikace nejsou
součástí tohoto kontraktu.

## T060 — adaptivní preimplementační analýza

Vyber jen kontroly, které vyžaduje konkrétní požadavek a dostupná evidence.
Pro technickou část využij `kgmaker-task-analysis` a stávající handoff mezi rolemi.
Rovo snapshot je samostatný lokální vstup. Přehled závislostí a blockerů pro
konkrétní balíček získáš pomocí `python -m kgmaker.rovo_handoff analysis.json --item P1`.
Výstup je možné citovat jako podklad pro další analýzu. Schválení pro přesnou
revizi a případný zápis do task nebo feature workflow řeší jejich vlastní kontrakty.
[Návod, limity a přenositelné skilly](agent-skills.md#adaptivní-analýza-a-rovo-t060).
