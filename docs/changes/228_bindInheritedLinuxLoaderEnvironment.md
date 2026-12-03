# Otisk zděděných hodnot `LD_PRELOAD` a `LD_AUDIT`

3. prosince 2026. [T003-S10-W01](../tasks/T003-S10-01-stageContentCache.md),
kroky 1–5, W01-AC01, W01-AC03, W01-AC04 a T003-AC10. Výchozí `main`
`6700a655571e6a79c005f92b6f219be647468ee1`, strom
`51e1372b5a737f3f721f6d38813cb7eb6c178cc0`. Integrační přenos je připraven
nad `main` `a80591254ba50a3aeb413f4c0c909130458a8f8b`,
stromem `2e16abfb1d6e8a4f1b11d079f28d60e6596a2406` po sloučení
předchozího [PR #211](https://github.com/p-rum/kgmaker/pull/211).

## Krok 1 — výchozí chování

Explicitní worker dědí prostředí launcheru. Před opravou odpovídal otisk
pro chybějící, prázdnou a dvě různé ne-UTF-8 hodnoty `LD_PRELOAD` nebo
`LD_AUDIT` ve všech případech stejnému vstupu. Změnu po analýze i během
publikace stávající ochrana přehlédla. Cílené regrese nad původním produkčním
zdrojem skončily **8 FAIL, 5 PASS, 82 nezvolených, raw exit 1**.
Pět kontrol zahrnovalo dosavadní `LD_LIBRARY_PATH` a simulovanou nelinuxovou
platformu. SHA-256 JUnit `625769235a2f20660e706bc5b306f2c056c0928c49d6a4aedb2e97b1b19202f2`.

## Kroky 2 a 3 — otisk a ochrana publikace

`src/kgmaker/extraction_cache.py` zahrnuje přesné zděděné bajty `LD_PRELOAD`
a `LD_AUDIT` do společného `environment_sha256` pro JVM i Node na Linuxu.
Stávající postup odděluje nepřítomnou proměnnou od prázdné hodnoty. Uložený
klíč obsahuje souhrnný digest. Neshoda při opakovaném zachycení vyvolá
`STALE` přes stávající ochranu publikace. Autoritativní graf si zachová
revizi, bajty i čas změny. Jestliže už byla vyměněna Mermaid vizualizace,
rollback obnoví její původní bajty a obnovený soubor může mít jiný čas změny.

Graph/store v1/v2/v3 a interní envelope v1 jsou kompatibilní. Dříve uložené
klíče mohou nést jiný linuxový digest. Explicitní inspekce používá živý
`BYPASS` a nadále přepočítává compiler evidence. Tento krok sleduje hodnoty
proměnných. Skutečný výběr knihoven a úplnost běhových vstupů vyžadují vlastní
doklad.

## Krok 4 — přípravné ověření

Cílená sada na CPythonu 3.13.18 v Cloud Environment má **13 PASS / 0 SKIP**,
82 nezvolených a raw exit 0. Širší offline výběr má **107 PASS / 0 SKIP**
a raw exit 0. `tests/test_stage_content_cache.py` pokrývá přesné bajty u JVM
i Node, ochranu posledního grafu v obou okamžicích a simulovanou nelinuxovou
kontrolu. Případy s loader drift používají náhradní transport a zakazují
spuštění dítěte. Stejná sada ověřuje živý `BYPASS/UNVERIFIED_REPLAY` při
opakované inspekci a znovuspuštění všech stupňů. Nezávislá inertní sonda
potvrdila **18** různých vstupních přechodů se změnou otisku a `STALE`.
Sonda používá nespustitelné soubory a auditní zákaz `subprocess.Popen`.

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  python -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_stage_content_cache.py \
  -k 'exact_loader_environment or loader_environment_drift or test_non_linux_java_launch_needs_no_linux_native_libraries'
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  python -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_stage_content_cache.py tests/test_graph_provider.py tests/test_inspection_contract.py
git diff --cached --check
```

SHA-256 cíleného JUnit `a44f27179593db051b799b5b7e41f1e6d333f0fb5a6de55f867f9adc11db9bac`.
SHA-256 širšího JUnit `5ea64f634008210e344c9aa0a7f3f3e3e5f0680fc20229e6a5c97e0fcf26d98f`.
SHA-256 inertní sondy `f06cd640ebe94d5baf0f83fad76853ad1d134fb86f180e5586339e9cb8711f68`.
Kontrola diffu přípravného zdroje a kontrola aplikovatelnosti dokumentace
skončily kódem 0.

Se skutečným JVM a TypeScript workerem v Cloud Environment dala nativní
sonda na výchozím `main` `6700a655571e6a79c005f92b6f219be647468ee1`
**4 očekávaná FAIL / 0 SKIP**, raw exit 1. Na přesném soukromém zdrojovém
stromu `489da2b01393586c5c67f6fc1368a4eb4c0f787d`, ověřovacím commitu
`3a58c436e0001f47d0789ec67b0352f73984f45d`, stejná sonda a pět
souvisejících nativních testů daly **9 PASS / 0 SKIP**, raw exit 0.
Použitý toolchain byl Temurin 21.0.6+7 a Node v24.22.3. SHA-256 dokladu
výchozího běhu `b7819f3f8a9ef3bb69bfb670e50f583246cce687767753d23a6ea9a6ea4c4cc7`,
opraveného běhu `90574cf269b7863401d7d9b6336ed132764e04cffbfb08ac0317cd5edf7073b0`.

## Krok 5 — použití a zbývající ověření

Na Linuxu použijte `kgmaker inspect code --root ./service` nebo
`kgmaker inspect frontend --root ./ui --tsconfig tsconfig.json` se
stávajícím prostředím procesu. Změna zachyceného prostředí během příkazu
vrátí `STALE`. Oba příkazy používají stávající volby a instalované instrukce.
[README](../../README.md#obsahová-cache-explicitní-inspekce-t003-s10-w01) ·
[CLI příklady](../stage-content-cache.md#použití) ·
[Inspekce](../compiler-inspection.md#obsahová-cache-inspekčních-stupňů-t003-s10-w01) ·
[Acceptance](../acceptance-inventory.md#t003-s10-w01--obsahová-cache-explicitních-inspekčních-stupňů) ·
[Stavová matice](../production-analysis-progress.md).

Na aktuálním integračním stromu čekají obnova grafu, přesná nativní
a úplná sada, nezávislé review a hostované kontroly. Při tomto přenosu
mají stav `NOT_RUN`. W01-AC01 zůstává
`PARTIAL`. Přetrvávající ověřený warm HIT vede [#116](https://github.com/p-rum/kgmaker/issues/116).
