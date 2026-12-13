# T034 — uložení explicitního procesního návrhu

Základ `875eeabd9c40a77c091663909581ff3ea7f3be47` obsahuje sloučené
souborové review z #210. Před změnou vracelo `process apply` kód 2 a
`INVALID_ARGUMENTS`. Samostatný aktivní stav T034 zůstává `PARTIAL`.
[Zadání T034](../tasks/T-034_add-process-cli.md).

## T034-S01/S02 a AC02/AC04/AC05 — explicitní zápis a revize návrhu

`process apply` bere ProcessView, paket a kandidáta ze tří souborů, oba
obsahové tokeny, ID operace a očekávané číslo předchozího návrhu.
`src/kgmaker/process_cli.py` sdílí výdej kanonického UTF-8 dokladu s
`process review`. `src/kgmaker/process_store.py` znovu ověří T031,
originální vazby a tokeny. Historie návrhů má vlastní revize, hash řetězec
a strop 128 položek a 2 MiB. Stav návrhu je `PENDING` nebo `CONFLICT`.
Artefakt využívá stávající T032 jmenný prostor, koordinační soubor zámku
a atomickou výměnu na POSIX. Čtení odmítá symbolické odkazy, neregulární
soubor, poškozenou historii a překročení limitu.

Původní rozhodnutí zůstávají ve formátu v1. Test přečte schválené
rozhodnutí, uloží návrh a pak úspěšně zapíše další review. Během apply
zachovává data i mtime uloženého rozhodnutí, zdrojových souborů a grafu.
Zdrojové otisky ani druh důkazu nezískají novou autoritu. Pro první návrh
je očekávaná revize 0.

```bash
kgmaker process apply --root . --process-view process.json \
  --packet packet.json --candidate candidate.json \
  --expected-revision 0 --operation-id 'proposal:první' \
  --payload-hash "$PAYLOAD_HASH" --expected-baseline-hash "$BASELINE_HASH"
```

Při `APPLY_OUTCOME_UNKNOWN` nebo `INDETERMINATE` zopakujte přesně stejnou
operaci. Pokud už byla uložena, vrátí původní revizi i doklad bez dalšího
zápisu. [Odvození tokenů a použití](../process-paths.md#apply-supplied-process-files-t034).

## T034-S04 — zdrojová regrese a kontroly

Cloud Environment, CPython 3.13.18 na POSIX, `PYTHONPATH=src`. `pytest -q
-p no:cacheprovider` se samostatným `--basetemp` a JUnit výstupem.

- Původní RED nad nemodifikovaným zdrojem měl 2 selhání a raw exit 1.
  Testy `test_explicit_process_apply_records_pending_without_review_or_execution`
  a `test_explicit_process_apply_preserves_approved_v1_and_later_review`
  dosáhly chybějícího veřejného příkazu v prázdném a ve skutečně schváleném
  úložišti.
- Výběr `tests/test_t034_add_process_cli.py -k process_apply` měl 22
  PASS, 0 SKIP, raw exit 0. Ověřil neplatný vstup, stale CAS, cizí scope,
  dvě skutečné souběžné CLI operace, poškozenou a nadlimitní historii,
  neatomický výstup, atomický zápis a bezpečné opakování.
- Související offline výběr T030–T035 a projekce legacy flow měl 261 PASS,
  0 SKIP a jednu cíleně vynechanou Javac workspace položku, raw exit 0.
  Kontrola `git diff --check` prošla.
- Samostatný nativní běh zmrazeného zdroje měl 259 PASS, 0 SKIP a raw exit 0.
  Všechny případy odpovídaly očekávanému výběru pro soukromou revizi
  `ed6aa96af53bfd44f5d88681437d7c201bc2e892` a zdrojový strom
  `b98b5b904e37382f8d2046a034dfecddf4eec737`.
- Přímá sonda zdrojového běhu použila ASCII stdout a skutečnou operaci
  `proposal:první`. První zápis i opakování měly raw exit 0. Výstup
  `COMMITTED` nesl návrh `PENDING` v revizi 1 a aktivní rozhodnutí
  zůstalo `EMPTY`. Opakování bylo idempotentní a zachovalo bajty i mtime
  vstupů a uloženého návrhu. SHA-256 nativního a CLI dokladu
  `b6df69cadd9a17e8f6967091e0bbafaf52a76235a4836fc692d37d434b59248d`.
- Na předchozím headu PR #213 `5a0dc6a14a63c08992d8ead5f46e29d874b3d057` měl nativní výběr 259 PASS a 0 SKIP, raw exit 0.
  Úplná standardní sada na témž headu měla 2 920 PASS, 1 409 SKIP a 1 očekávaný XFAIL, raw exit 0. Graf této revize prošel lokálními kontrolami.
  Nativní a úplná sada a nezávislé review nové integrační revize vyžadují vlastní doklady.

## T034-S05 a AC06 — návod a zbývající přejímka

README, příručka procesních cest, příručka T032, příklad T004, produkční
matice a akceptační matice popisují příkaz i význam jednotlivých revizí.
Uložené návrhy se v tomto rozsahu zapisují z explicitních souborů.
Vyhledání uložené revize a celé T040 vyžadují další ověření.
