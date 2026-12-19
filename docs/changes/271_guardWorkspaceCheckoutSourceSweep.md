# Závěrečná kontrola zdrojů napříč checkouty workspace

19. prosince 2026. Dílčí kroky 3 a 4 zadání T003-S10-W02. Podklad pro
T003-S10-W02-AC02, AC03 a AC04. W02-AC01 zůstává `PARTIAL`.
Výchozí revize tohoto PR je `7a0380c767c84ad197bd1d834ecd0e92bfc0afa7`,
strom `fb4537a8256d9669d1f29283805cb2a7d58b8334` po [sloučení #255](https://github.com/p-rum/kgmaker/pull/255). Společná přípravná sada pro zápis workspace, Flyway
a čtení Confluence měla na zdrojovém stromu `6cfa940204fa0f56e3d32fb497ee20c2c8729098`
14 průchodů bez přeskočení s kódem 0.

## Problém

Na headu #253 `7c9f0cc3a7597f462e8f80b3d52435f090d11673` i na sloučeném
`main` `0f7a3324aea35a67188d13add2d40cfcb6b9fe9a` vrátil `update --workspace` kód 0,
když se běžný zdroj `alpha` změnil během pozdějšího čtení checkoutu `beta`.
Příkaz už fyzicky vyměnil oba pohledy, posunul CAS a do grafu uložil
starší otisk zdroje. Aktuální `status --workspace` poté vrátil kód 2.
Nezávislý checkout `beta` zůstal shodný.
[Změna #253](https://github.com/p-rum/kgmaker/pull/253)

## Změna a kompatibilita

- `src/kgmaker/feature.py` při stávajícím striktním čtení inventáře pro
  workspace zachytí metadata adresářů před výčtem a metadata možných
  souborových vstupů před čtením. Při shodných metadatech nepotřebuje
  opakovaný výčet ani čtení obsahu. Při změně použije stejná pravidla
  inventáře se zachovanými výsledky pro položky se shodnými metadaty.
  Změněné a nově zjištěné kandidáty posoudí dosavadní čtečka.
- `src/kgmaker/workspace.py` znovu ověří pozorování po přečtení všech
  checkoutů. První podmíněné dočtení může vyvolat ještě jednu podmíněnou
  kontrolu. Pokud i druhá čte obsah, nejprve vyhodnotí změněné adresáře
  podle pravidel výběru názvů a cesty. Po všech výčtech přijde společné
  porovnání metadat checkoutů bez výčtu nebo čtení bajtů. Poté pokračují
  dosavadní kontroly manifestu, identity checkoutů a Flyway.
- `tests/test_graph_publication_concurrency.py` ověřuje změnu, přidání,
  odstranění a vynechané vstupy během čtení nezávislého checkoutu. Pokrývá
  také změnu `alpha` během podmíněného dočtení i během výčtu adresáře
  `beta`, úspěšný zápis se stejným inventářem a shodu stabilního
  opakování se studenou generací.

Při pozorované změně nebo potřebě dalšího čtení příkaz vrátí kód 3 a
zachová dřívější bajty grafu, pohledů i CAS revizi. Formáty grafu a cache i
rozhraní CLI zůstávají kompatibilní. Pozorování se uchovávají v paměti
daného zápisu. Pravidla inventáře dále určují dostupnost souborů
s nepodporovanými příponami, velikostní limity a identitu nadlimitních
sešitů. Závěrečný výčet umí potvrdit změny čistě vynechaných názvů a
vnořených generovaných adresářů. Pozdní nový soubor, u kterého by byl
potřeba otisk nebo ověření obsahu reportu, vyžaduje nové spuštění.
Externí editace mohou nastat po posledním pozorování. Tento krok pokrývá
popsaný souběh při zápisu a W02-AC01 zůstává `PARTIAL`.

## Ověření v Cloud Environment

| Přesný výběr | Raw kód | Výsledek |
| --- | ---: | --- |
| Testy změny, přidání a odstranění nad headem #253 | 1 | 3 očekávaná selhání a 2 stabilní případy |
| Čtyři navazující přípravné reprodukce | 1 každá | 3 chybně odmítnuté vynechané změny a 1 chybný zápis při pozdním výčtu |
| Cílené testy na připraveném stromu `0f50db8406f641a66e68168d121d688744c0dd71` | 0 | 10 průchodů bez přeskočení |
| Testy souběhu publikace, workspace, Flyway, feature a binárních sešitů | 0 | 213 průchodů bez přeskočení |
| Skutečný Javac 21.0.6+7 a TypeScript 5.7.3 s Node 24.22.3 | 0 | 2 nativní průchody bez přeskočení |
| Přímá sonda CLI před opravou a po ní | 0 | chyba 0→2 na headu i merge #253, po opravě kód 3 se zachováním bajtů a revize |
| Sonda pravidel inventáře | 0 | 13 případů, z toho 6 se shodným inventářem a 7 pozorovaných změn, žádné čtení bajtů mimo checkout |
| Sonda závěrečných metadat | 0 | 5 povolených vynechaných případů, 2 odmítnuté obyčejné vstupy, 1 odmítnutý nedoložený report |

Sonda ověřila přesné rozhodnutí o běžných, nadlimitních, generovaných a
odkazovaných vstupech. Při stabilních metadatech proběhla bez nového výčtu.
Při změně běžného kandidáta zachovala otisky ostatních vstupů. Znovu čtený
nadlimitní sešit použil stávající streamovaný otisk. Závěrečná kontrola
metadat v sondě odmítla jakýkoliv pokus o výčet nebo čtení bajtů.
Příkazy i testy běžely proti odděleným cílovým projektům.

`git diff --cached --check` vrátil kód 0. Úplná sada, publikovaný head,
GitHub Actions a ověření merge tohoto přípravného návrhu mají stav
`NOT_RUN`. SHA-256 JUnit pro reprodukci je `5c820741461d0922c216d936c997a2258848de3f02244a20acb81fefec6372f6`, pro cílené
ověření `aa6e3de1706c113c2720ffb781e0134b40f922a544d07af0aa0bd386f540333d`, pro širší testy `a94aac08e372a68a6342fa21ca4406d433ee2d16e05fd81594680d04b43b52cb` a pro
nativní testy `e6463d3a688108c0804f5746108f13376823f82998bcbdcad5f8a1fdac121535`.

```bash
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -p no:cacheprovider --tb=short \
  tests/test_graph_publication_concurrency.py tests/test_workspace.py tests/test_flyway.py \
  tests/test_feature.py tests/test_binary_xls.py
```

Po ustálení zdrojů lze příkaz zopakovat a ověřit uloženou generaci.

```bash
kgmaker update --root ./coordinator --workspace ./workspace.json
kgmaker status --root ./coordinator --workspace ./workspace.json
```

[Závěrečná kontrola zápisu](../stage-content-cache.md#závěrečná-kontrola-zápisu-workspace) ·
[Chování workspace](../flyway-workspace-proofs.md#workspace-manifest) ·
[Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md)
