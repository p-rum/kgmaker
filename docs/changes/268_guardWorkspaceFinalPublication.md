# Závěrečná kontrola zápisu grafu workspace

19. prosince 2026. Dílčí kroky 3 a 4 zadání T003-S10-W02, doplnění dokladů
pro krok 5. Rozsah odpovídá T003-S10-W02-AC02, AC03 a AC04. Podkladem je
sloučený commit `9179c14577ba77aa323994edae1db965ac814494`, strom
`45624ced3ac892e5cc5e1e13dd561675f060f915`. Tento strom je shodný s headem
#249 `9a7ea67ba72ff440bd8374c2c224c41231277a8b`, na němž proběhla i
reprodukce. [Sloučení #249](https://github.com/p-rum/kgmaker/pull/249)
Výchozí revize tohoto PR je `fca989ee8a890a7b85beafd93ed9e3f55719523f`,
strom `fda6d15396bb947083a346b1cc7a7ca42540dd00` po [sloučení #252](https://github.com/p-rum/kgmaker/pull/252). Přípravný společný výběr nad shodným stromem #252
měl 18 průchodů bez přeskočení s kódem 0.

## Změna a kompatibilita

Dvourepozitářová fixture s aktivní migrací v repozitáři `alpha` doložila změnu
běžného zdroje při závěrečné kontrole Flyway. Oba pohledy už byly nahrazené,
autoritativní graf ještě držel předchozí revizi. Výchozí `update` uložil graf
se starším obsahem `alpha` a vrátil kód 0. `status` potom vrátil kód 2.
Obdobné chování měla změna cesty k migracím ve workspace manifestu a výměna
checkoutu během stejné kontroly. Kontrolní změnu migrace při dřívějším čtení
zdrojů výchozí verze už odmítala. Nezávislý `beta` zůstal shodný.

- `src/kgmaker/workspace_cli.py` připojí ke stávajícímu zápisu grafu zvláštní
  závěrečnou kontrolu. Dřívější výměny pohledů používají původní kontroly.
- `src/kgmaker/workspace.py` v závěrečné kontrole jednou ověří obsah Flyway a
  potom jednou inventáře zdrojů. Lehkým porovnáním metadat znovu ověří manifest,
  identitu checkoutů a sledované vstupy Flyway během tohoto čtení. Pozorovaná
  změna vrátí kód 3. Zápis zachová předchozí graf, jeho CAS revizi a bajty obou
  pohledů. Po ustálení vstupů lze příkaz zopakovat. Zámek chrání koordinační výstupy. Externí editace checkoutů
  mohou probíhat souběžně se samotnými pozorováními.
- `src/kgmaker/flyway.py` pro tento účel používá stejnou kontrolu metadat jako
  místní zápis, doplněnou o deklarované workspace plány, profil konfigurace
  a případný aktivní počáteční snapshot. Pomocná kontrola identity v
  `src/kgmaker/analysis_model.py` obslouží také workspace manifest. Obsah
  zdrojů ani migrací se v této závěrečné kontrole nečte podruhé. Změnu
  adresářových metadat ověří stejným zařazením souborů jako plánovač
  migrací v dotčených umístěních. Během výpisu si zapamatuje symbolické
  odkazy. Při závěrečné kontrole ověří typ jejich cíle stejným dotazem
  na metadata jako plánovač, pokud cesta stále označuje odkaz. Běžnou
  náhradu původního odkazu posoudí stejný výběr souborů jako při vnoření.
  Běžný soubor mimo plán může přibýt i v novém podadresáři při úspěšném
  zápisu. Obsah vynechaných odkazovaných adresářů se neprochází.
- `tests/test_graph_publication_concurrency.py` ověřuje obě pořadí změn,
  změnu manifestu a výměnu checkoutu, zachování předchozí revize a shodu
  úspěšného opakování s nezávislým studeným zápisem. Přidání odpovídající
  migrace ve vnořeném adresáři, nahrazení neplatného odkazu skutečnou
  migrací i zpřístupnění souboru za neaktivním či vynechaným adresářovým
  odkazem se odmítne. Platí to i pro cíl, který byl při výpisu dostupný,
  během čtení Flyway zmizel a znovu se objevil během čtení zdrojů. Přidání
  běžného textového souboru mimo plán v existujícím či novém adresáři i
  výměna neaktivního odkazu za takový soubor mají stejný výsledek jako
  studený běh.

Rozhraní CLI, formát grafu a formát obsahově klíčované cache zůstávají
kompatibilní. Dřívější zápis jednotlivých výsledků do obsahově klíčované
pomocné cache zůstává oddělený od výměny publikované generace. Oprava
nevyžaduje migraci. T003-S10-W02-AC01 zůstává `PARTIAL`. Samostatným
případem zůstává běžná změna v dříve zkontrolovaném checkoutu během
finálního čtení zdrojů dalšího checkoutu.

## Ověření v Cloud Environment

| Přesný výběr | Raw kód | Výsledek |
| --- | ---: | --- |
| Čtyři nové případy na #249 `9a7ea67b` | 1 | 3 očekávaná selhání a 1 průchod s opačným pořadím změny migrace |
| Rozšířený výběr na prvním přípravném stromu `63bb688b` | 1 | 1 očekávané chybné odmítnutí obyčejného souboru, 5 kontrol prošlo |
| Osm kompatibilitních případů na sloučeném #251 `a10e7e3f` | 0 | 8 průchodů |
| Osm případů na druhém přípravném stromu `15bf30c0` | 1 | 2 očekávaná selhání: chybné odmítnutí běžného podadresáře a chybný zápis po výměně odkazu, 6 kontrol prošlo |
| Devět případů na třetím přípravném stromu `dc56ed97` | 1 | 1 očekávaný chybný zápis po obnovení cíle odkazu, 8 kontrol prošlo |
| Dvanáct případů na čtvrtém přípravném stromu `a496d004` | 1 | 1 očekávaný chybný zápis po změně cíle odkazu z adresáře na soubor, 11 kontrol prošlo |
| Třináct případů na pátém přípravném stromu `574b4a6a` | 1 | 1 očekávaný chybný zápis po dočasném zpřístupnění cíle odkazu, 12 kontrol prošlo |
| Náhrada neaktivního odkazu běžným souborem na šestém přípravném stromu `dc70f4cd` | 1 | 1 očekávané chybné odmítnutí |
| Rozšířený výběr na upraveném stromu `7a2f6c40d352edc377b9eb0ce26fe0e7b28583b3` nad `9179c145` | 0 | 14 průchodů bez přeskočení |
| Výběr na přeneseném zdrojovém stromu `9be230bb` nad sloučeným #251 | 0 | 14 průchodů bez přeskočení |
| Celé soubory testů souběhu publikace, workspace a Flyway | 0 | 154 průchodů bez přeskočení |
| Javac Temurin 21.0.6+7 a TypeScript 5.7.3 s Node 24.22.3 | 0 | 2 nativní průchody bez přeskočení |
| Sonda explicitních vstupů při závěrečném čtení zdrojů | 0 | 3 odmítnutí s kódem 3, zachované bajty a revize, opakování s kódem 0 |
| Sonda položek migračních adresářů | 0 | 19 případů, z toho 10 bez vlivu na plán a 9 pozorovaných změn |

Sonda explicitních vstupů použila upravený počáteční snapshot mimo inventář
zdrojů, vznik vybrané profilové konfigurace a přidání migrace ve vnořeném
adresáři. Výsledky po opakování odpovídaly samostatnému studenému zápisu.
Sonda položek pokryla překrývající se umístění s různými příponami, odebrání
migrace, nový souborový odkaz, programovou migraci, nový běžný podadresář
a nahrazení neplatného odkazu skutečnou migrací. U souborového odkazu
rozpoznala vznik dosud chybějícího cíle a u vynechaného adresářového
odkazu zachovala stávající chování při běžné editaci cíle i při přechodu mezi
neexistujícím cílem, adresářem a nesouborovým cílem. Přechod k souboru
odmítla i po dočasném zpřístupnění cíle. Nahrazení neaktivního
odkazu obyčejným souborem mimo plán přijala. Při shodných metadatech
neprovedla žádný další výpis adresáře. Testy a sondy běžely v oddělených
cílových projektech.

`git diff --cached --check` skončil kódem 0. Úplná sada, GitHub Actions
publikované revize a ověření merge mají na tomto přípravném stromu stav
`NOT_RUN`. SHA-256 JUnit pro výchozí reprodukci je
`389f3ac5e33e6a622dd91f188cbc91d3bdf35b99a863bde2a687a663b105f7b1`.
Reprodukce chybného odmítnutí má SHA-256
`89d630f48f581cb168093c7aed9f61a049f3ccc59ab398a81418083050b97d76`. Reprodukce druhé dvojice případů má SHA-256
`f82474c1793df909d2d2031a7063ec8d81bbdfe64080fe74bc34e18172ea4130`. Reprodukce obnoveného cíle souborového odkazu má SHA-256
`53be507ea4ae7c4234bcfcda822d7860443c76f32d7b81a413861f225f908b22`. Reprodukce výměny adresáře na konci odkazu za soubor má
SHA-256 `ee31774bae830876ec419013a97ba58486e32489dff502288bfc9c071676dc25`. Reprodukce dočasného zpřístupnění cíle má
SHA-256 `f379c656e5472427b941b0a2b7c87f1ec70ee8bfa3c6dae23fc3c8aec04832ba`. Reprodukce chybného odmítnutí běžné náhrady
odkazu má SHA-256 `bb5c872ba6e65449910093ee539665b63329780750732b3c622bb6904c61b6b0`, kompatibilitní kontroly na #251
`d77345b4fb0d3394d5329b656ac66ee7bb92b33ec9d8edd23f1907fa49de3075`, cílený JUnit
`784cc57fb4bcf50ac4cabafe6734522d0a44fb99864266a2ad47c06670e9ab7b`, cílený JUnit nad #251
`e0f3d4e70af3efebc36cde68a6f40824927640337fa7b3a196ea054dfe98f3c4`, širší JUnit
`2a53d240bef4328dd243d3300ac3789417d0f212894f2936ff424f0995ce800d` a nativní JUnit
`bd5e8c1d61bcc97355a40d1c0847be0ed4493a9aaf45eea78ac22b0926bc35c8`.

```bash
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_graph_publication_concurrency.py tests/test_workspace.py tests/test_flyway.py
KGMAKER_REQUIRE_WORKERS=1 PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider \
  tests/test_reverse_dependency_index.py::test_actual_javac_publication_retains_flyway_fk_and_deleted_owner_witnesses \
  tests/test_reverse_dependency_index.py::test_actual_frontend_publication_retains_javac_flyway_and_index_owner
```

## Příklad

Po ustálení manifestu a checkoutů příkaz zopakujte a ověřte stav grafu.

```bash
kgmaker update --root ./coordinator --workspace ./workspace.json
kgmaker status --root ./coordinator --workspace ./workspace.json
```

[Chování workspace](../flyway-workspace-proofs.md#workspace-manifest) ·
[Závěrečná kontrola](../stage-content-cache.md#závěrečná-kontrola-zápisu-workspace) ·
[Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md)
