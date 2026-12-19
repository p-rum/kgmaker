# Stav workspace a přesné ID v návodu kgmaker-context

19. prosince 2026. T050-S02, T050-R02, T050-AC04 a T050-AC05.
Základ PR je `2fda5080d2d9b5a18bbd16cb8e0075a9f11003b7`. Příprava proběhla na
`31edd5f63c35b1eff62c2f32d429fcabdc73f818`.
[Zadání T050](../tasks/50_addTargetProjectSkills.md).

Místní `query` vypisuje druh, cestu, řádek, název a podle dostupnosti
signaturu. Instalovaný návod dříve odkazoval také na ID entity ve
výpisu. Nyní vede k přesnému `id` odpovídajícího uzlu `nodes` v aktuálním
uloženém `.kgmaker/graph.json`. Pomocí umístění a zvoleného compiler
kontextu lze vybrat správnou deklaraci. Příklady `query` a `impact` mají
stejný výslovný rozsah, protože jejich výchozí rozsahy se liší.

U workspace se stav ověřuje z koordinátoru pomocí `kgmaker status
--workspace "$WORKSPACE"` pro vybraný manifest. Obyčejné `status` použije
místní kořen a může zobrazit všechny cesty workspace jako odstraněné.
Dotaz i dopad fungují nad stejným manifestem i před uložením grafu
koordinátoru. `impact` používá přesné ID položky `AS_IS` z `matches`
a zachovává manifest, rozsah i případný kontext.

Změna upravuje dodávanou šablonu v `src/kgmaker/skills.py` a její
návod, zadání a záznamy ověření. Příkazy, formáty grafu i pravidla
pro ochranu úprav při existujícím `upgrade` zůstávají kompatibilní.
[Postup](../agent-skills.md#id-entity-pro-impact).

```bash
kgmaker query --scope production "calculator"
kgmaker impact --scope production --entity "$ENTITY_ID" --include-data-flow --format json
```

Dosaď do `ENTITY_ID` přesné ID odpovídajícího uzlu z aktuálního grafu.

## Ověření

Na základní revizi `kgmaker query --scope production double` skončilo
kódem 0 a vypsalo dvě stejnojmenné deklarace s různými umístěními.
Výpis neobsahoval potvrzené ID z uloženého grafu, na které odkazoval
instalovaný návod. `impact --entity` s ID vybraným podle cesty, řádku
a signatury vrátil kód 0.

V Cloud Environment prošlo sestavení a instalace offline wheel mimo
checkout. Běžný `upgrade` změnil z instalovaných skillů jen
`kgmaker-context` a zachoval obsah i mtime uloženého grafu. Nový balíček
měl stejný výstup místních příkazů `query` a `impact`. Po přejmenování
deklarace vrátily `status` a pokus použít staré ID očekávaný kód 2.

Ve workspace měly dvě stejnojmenné deklarace v různých repozitářích
odlišná ID. Bez uloženého grafu mělo prosté `status` kód 1 a `status`
s manifestem kód 2 s příznakem `source_graph_current=false`. `query`
a `impact` nad stejným manifestem už fungovaly s kódem 0. Po výslovném
`scan --workspace` měl stav nad manifestem kód 0 a aktuální graf. Z jiného
adresáře poskytl stejný výsledek při zadání koordinátoru jako `--root`.
Prosté `status` vrátilo kód 2 a označilo cesty workspace jako odstraněné.
Po skutečné změně zdroje vrátil stav nad manifestem kód 2 s neaktuálním
zdrojovým grafem. Tato Python fixture neměla uložené compiler kontexty.
Samostatné ověření skutečným Javacem potvrdilo správné označení
zastaralého kontextu a zachování druhého. Čtecí volání zachovala
obsah i mtime vstupů a uložených artefaktů.

V cílené sadě `python -B -m pytest -q -p no:cacheprovider
tests/test_skills.py tests/test_installation.py tests/test_init.py`
prošlo 108 testů bez přeskočení s raw kódem 0. Úplná sada, Actions
a živá detekce hostitelů mají v přípravě stav `NOT_RUN`.
T050-S02 zůstává `PARTIAL`.
