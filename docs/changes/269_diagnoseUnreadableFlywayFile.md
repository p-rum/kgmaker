# Diagnostika nečitelného migračního souboru Flyway

19. prosince 2026. Dílčí kroky 3 a 4 zadání T003-S10-W02, ověření pro krok 5.
Rozsah odpovídá T003-S10-W02-AC02, AC03 a AC04. Výchozí reprodukce běžela
na `a10e7e3fb53a19ff6f832b05a35f4540ba50a425`. Příprava dále ověřuje
head `86b5c01c57142083e70b5cf2a4574baa89459f5c` se změnou místní čtecí
projekce. Příprava patche na aktuálním headu `ca1ec2ba5dc16f1087ed83071aaaa91520bafe86`
používá totožný zdrojový a testový diff. Pět mezilehlých změn jsou
dokumentační soubory čtecí opravy. [Čtecí oprava #252](https://github.com/p-rum/kgmaker/pull/252).

Příprava nad headem `7c9f0cc3a7597f462e8f80b3d52435f090d11673` ověřila
složení s workspace r7. Na shodném zdrojovém a testovém stromu r7 prošlo
26 cílených testů a čtyři skutečné CLI sondy. Publikovaný head se od
ověřeného přípravného r7 liší obsahem záznamu Change268. Patch zůstal
bajtově shodný. [Oprava zápisu workspace #253](https://github.com/p-rum/kgmaker/pull/253).
Výchozí revize tohoto PR je `0f7a3324aea35a67188d13add2d40cfcb6b9fe9a`,
strom `ad91201493ab7f2b6f7affd1a1acb7dd126b4dbf`, který odpovídá
otestovanému headu #253. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md).

## Problém a změna

Při skutečném POSIX režimu `000` zůstal vybraný migrační soubor viditelný
ve výčtu adresáře. Čtení pro kontrolní součet vyvolalo `PermissionError`.
Místní `status`, `check` a `query` končily s tracebackem a kódem 1.
`schema inspect` a `feature prepare` vracely obecnou chybu kódu 1.

`src/kgmaker/flyway.py` při zamítnutém čtení v počátečním migračním
inventáři vrátí `AnalysisError` s kódem 3 a relativní cestou konkrétního
souboru. Výčet, filtrování, čtení bajtů a jejich pořadí při replayi používají
existující cestu. Testy ověřují také ignorovaný nečitelný běžný textový
soubor a zachování dosavadních kontrol pozdější změny bajtů.

`schema inspect` uvádí relativní cestu a kód 3. Místní `check`, entitní
`impact` a `feature prepare` používají stejnou diagnostiku s kódem 2.
Totéž platí pro místní `status` a `query`, které načetly uložený graf.
Lokální `update` vrátí kód 3, hook přeskočí obnovu s `{}` a kódem 0.
Odmítnutí zachová poslední platnou generaci.

Výslovný a implicitní Flyway ve workspace vrátí při detekci chyby v migračním
inventáři kód 3 s relativní cestou. Sonda to ověřila pro `target/migrations`
mimo strukturální inventář. Konvenční `src/main/resources/db/migration`
ověřila nezávislá sonda. Workspace `status` a `update` v této konfiguraci
zaznamenají chybu čtení už ve strukturálním inventáři a vrátí kód 1.
Přímá inspekce schématu používá diagnostiku Flyway i v konvenčním umístění.

## Ověření v Cloud Environment

| Výběr | Raw kód | Výsledek |
| --- | ---: | --- |
| Nové případy na a10 se zdrojem čtecí opravy | 1 | Dvě očekávaná selhání |
| Cílené ověření na opraveném připraveném stromu a10 | 0 | 12 průchodů bez přeskočení |
| Flyway, feature, workspace, publikace grafu, reverse dependency a scanner | 0 | 341 průchodů, 36 přeskočení kvůli JDK 21 |
| Cílené ověření nad headem #252 `86b5c01` | 0 | 12 průchodů bez přeskočení |
| Skutečný Javac a TypeScript nad `86b5c01` | 0 | 2 nativní průchody s JDK 21.0.6, Node 24.22.3 a TypeScript 5.7.3 |
| Veřejné sondy místního CLI a workspace | 0 | Reprodukce na a10, připravené čtecí revizi a #252 i ověření opravy |

Lokální a obě workspace sondy porovnaly revizi, bajty i časy zápisu grafu,
pohledů a v případě workspace také souboru cache. Odmítnutá příprava
feature packetu žádný packet nevytvořila. Po obnovení přístupu prošel
update s kódem 0 a v nové generaci zachytil upravené schéma. Regrese
dokládají diagnostiku a návratový kód při sestavení plánu a zachování studeného
i teplého průchodu při změně obsahu zachycené migrace.

```bash
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_flyway.py tests/test_feature.py tests/test_workspace.py \
  tests/test_graph_publication_concurrency.py tests/test_reverse_dependency_index.py tests/test_scanner.py
```

Úplná sada po publikaci a ověření integračního commitu mají v této přípravě
stav `NOT_RUN`. W02-AC01 zůstává `PARTIAL`.

## Příklad

Po obnovení přístupu ověřte schéma a obnovte lokální graf.

```bash
kgmaker schema inspect --root ./service --format json
kgmaker update --root ./service
```
