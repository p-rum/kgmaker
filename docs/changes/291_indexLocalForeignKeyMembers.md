# Historický dopad místních členů složeného cizího klíče

T003-S10-W02-AC01 až AC04 a T047-S03 / T047-AC03 pokrývají zde doloženou
část složené podpory. Výchozí commit PR je `ecc4f5fe072b17958eebcce8aae0b0fbe056b7b4`.
Soukromá příprava a níže uvedené první běhy proběhly nad `main`
`f8819260f227475d8b4a068e61875aa7800cc067` se stromem
`e1c92b22a04c1b6db2e915c4318d461518596711`.
[W02](../tasks/T003-S10-02-reverseDependencyIndexes.md) ·
[T047-S03](../tasks/47_addReliableIncrementalContext.md#t047-s03--odvolání-podpory-a-zachování-sdílených-entit).

Úplný lokální replay vyžaduje místní sloupce i sloupce uvedené v `REFERENCES`.
Čtecí report dříve zachytil změnu migrace pro odkazovaný sloupec, ale při
stejném zásahu do migrace vytvářející jeden nutný místní sloupec vrátil
prázdný dopad. V následném studeném replayi celý cizí klíč chyběl.

`schema_replay.py` uloží u složeného klíče s výslovnými seznamy sloupců
na obou stranách vlastnící tabulku, místní sloupce v pořadí deklarace
a operace, které je vytvořily. Platí i pro omezení s identitou přidělenou
Flyway replayem, když deklarace neuvádí název omezení. Při shodném
pořadí operací replay přidělí stejnou identitu.
Vazba náleží stejnému konfiguračnímu otisku, cíli a streamu jako uložený
odkaz na druhou stranu klíče. Tento rozsah pokrývá úplný lokální verzovaný
replay s nezměněnými identitami a doloženými dřívějšími operacemi v jiných
migračních souborech. `graph_provider.py` vyžaduje úplnou zachycenou
skupinu, vlastnící tabulku, přesný původ v operaci a shodu její cesty a
řádku. Změnu doloženého člena označí důvodem `foreign_key_uses_local_column`
v dosavadním řádku `SCHEMA_DEPENDENT/RECHECK`.

```sh
kgmaker scan --root ./service
# Po změně dříve zachycené migrace spusťte čtecí dopad před dalším scanem.
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V2__second_local.sql
```

Report používá uloženou generaci. Dosavadní čtení odkazovaných sloupců,
tabulek a view je dostupné i pro starší grafy. Při neúplném lokálním
členství zůstávají dostupné dříve doložené důvody. Místní důvod vyžaduje shodu uloženého raw otisku operace s dříve
zachyceným otiskem strukturálního grafu. Při neshodě, například při
počátečním záchytu CRLF, report místní důvod vynechá i po pozdější
obsahové změně souboru. Zkouška s počátečním LF a následným CRLF
přidá `RECHECK` při shodě normalizovaného textu.

## Ověření

Cílená sada nad oddělenými cílovými projekty v Cloud Environment používá
veřejný `impact`, lokální příkazy a původní uložené bajty a mtime grafu,
Markdownu a Mermaid. Při čtecím reportu test zakazuje replay i spuštění
procesu. Pokrytí zahrnuje oba místní členy, odkazovaný člen, stejně
pojmenovaný sloupec v sourozenecké tabulce, neúplnou skupinu, cizí otisk
snapshotu, neplatný řádek a operaci, chybějící vlastnící vazbu, dvojí
cílovou hranu a starší graf. Studený replay odvolá dříve doložený klíč,
pokud jeden nutný sloupec skutečně zmizí.

Na výchozím zdroji měla matice 3 FAIL, 2 PASS, 0 SKIP a kód 1. Selhaly dva
místní členy a místní čistě bajtová změna LF→CRLF. JUnit SHA-256
`0623ed268f66865239ca254292324c93eaea07feec09511a91286c3e07574240`.
Přesná soukromá oprava má 23 cílených SQL a kompatibilitních PASS bez
přeskočení s kódem 0. JUnit SHA-256
`12fa9f311b4efb3a70ad5bd96e77a8bb081e46ad15d4c8a4d4b98b97bbc2f408`.
Zvlášť prošla kontrola přísné závislosti W03 a skutečný caller test
s Temurin/Javac 21.0.6 a připraveným JVM workerem, oba s kódem 0
bez přeskočení. JUnit SHA-256 `ff17be9dfa164be48c99885ee0911d91e8b021ce63358fe8ecf05b88484e5f9b`
a `c4c284bb908bc6f0a93f04027ce502db61da5179f9430662a6fffc9d1beb0b29`.
Opakovaná veřejná sonda nalezla přesně jeden nový místní důvod a zachovala
odkazovaný důvod i nulový dopad sourozence. SHA-256 výstupu
`91791ba63bde402d31d402fef2b47ca8ff3d44a4336daeba2ab2577c4349fced`.

### Doplněné ověření identity z replaye

Zkouška `test_local_composite_fk_replay_assigned_identity_keeps_historical_roles`
používá veřejný čtecí dopad na stejný klíč před i po úpravě jeho členů.
Zachová přesný místní důvod a dosavadní odkazovaný důvod. Změna migrace
stejně pojmenovaného sourozeneckého sloupce se do řádku klíče nepromítne.
Bez produkčních změn proti předchozí přípravě prošlo 24 cílených testů
a zvlášť skutečný Javac i kontrola W03, vše bez přeskočení s kódem 0.
Tentýž výběr regresí na výchozím zdroji vykázal 4 FAIL a 2 PASS s kódem 1.
JUnit SHA-256 pro RED a SQL GREEN jsou
`89d1423d71939de13a5707efe939a0c7d4f0e83fbf3d00132491f2616cf00aa4`
a `6f8a5df022eede09402682ecd5933d253ade3d1d9ccbe0a9161d7e2d42d1ac9d`.
Javac a kontrola W03 mají JUnit SHA-256
`11ebb12e22930239b673eadc7797c96cf7ba5f7cd050476d055495dd5a451b75`
a `d5617635b71df9e67ce90bca60cf9cb9ec91e88efdde3765a698784128682b3a`.
Nezávislá sonda potvrdila, že operace uložená od počátku s CRLF
při rozdílném strukturálním a raw otisku místní důvod nevytvoří.
SHA-256 pozorování `14f8e5ae1008c0d054fdae453a9b82f606761507c66ac3ef953886ca38d0c965`.

W02-AC01 a T047-S03 zůstávají `PARTIAL`. Úplná přejímka složených podpor,
workspace projekce a zápisově vázaná invalidace mají vlastní ověření.
W03 dál vyžaduje `MERGED/VERIFIED_IN_SCOPE` W02 se selektivním zápisem podle
W02-AC01. Úplná sada a nezávislé review zveřejněného headu měly při
předání této soukromé přípravy stav `NOT_RUN`.
