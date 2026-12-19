# Deklarace závislostí kroků T046 pro plán T052

19. prosince 2026. T046-S01 až T046-S06 a T052-S01 / T052-AC01. Ověřená výchozí revize
`729bc35952a6cdfea60ca2da8fe179f19b1a4342`.

Společný zápis pořadí T046 se v plánu zobrazoval jako šest položek bez známé
deklarace. Plánovač odkládal ověření T046-S03 do posouzení deklarace,
přestože oba předpoklady byly dodané a ověřené. Zadání uvádí původních osm vazeb přímo
u příslušných kroků. Registr, stavová matice a acceptance odkazují na
stejné zadání. Regrese porovnává všech šest seznamů v kopii skutečného
inventáře. Oprava používá stávající formát zadání i příkaz `completion plan`.
[Zadání T046](../tasks/46_addTemplatesTestsAndTraceability.md) ·
[Kontrakt T052](../completion-orchestrator.md) ·
[Regrese inventáře](../../tests/test_completion.py).

Cloud porovnal všech 138 položek oddělených kopií skutečného inventáře.
Přibylo osm deklarovaných vazeb a T046-S03 má připravenou akci `verify`.
Ověření T046-S03 má nadále stav `PARTIAL`. Konkrétní výběr při 1, 4 a 32
slotech je shodný podle stávajících priorit. Malý příklad se třemi kroky
vybere S03 k ověření. Po simulovaném `MERGED/FAIL` S01 vybere jeho opravu
a u S03 vypíše přímou blokaci. Ve skutečné kopii inventáře se stejnou
simulací se blokace promítne také do T050-S02 a T056-S03.

- Na revizi `645d95d4` s doplněnou regresí selhal jeden test s raw kódem 1.
  Původní CLI vrátilo `null` u všech šesti dotčených kroků. Na tamním
  kandidátovi prošlo 59 cílených testů bez přeskočení s raw kódem 0.
- Na pracovních sestavách nad `c1cf74d3` a publikovaným headem `581cb7af`
  prošel cílený test `python -m pytest -q tests/test_completion.py -k real_inventory`
  bez přeskočení s raw kódem 0. Příkaz
  `kgmaker completion plan --root /tmp/completion-fixture --jobs 32`
  a menší varianty běžely v oddělených kopiích v Cloud Environment s raw kódem 0.
  Kontrola ověřila neměnnost bajtů a mtime všech Markdownových vstupů a
  odmítnutí případného síťového spojení a DNS.
- Nezávislé Correctness ověřilo 71 testů bez přeskočení a šest CLI sond.
  Nezávislé Steelman ověřilo 59 testů bez přeskočení a skutečný plán
  v oddělené kopii 138 položek. Obě předběžné revize schválily deklarace.
- `git diff --check` prošlo. Úplná projektová sada a GitHub Actions mají
  v tomto přípravném záznamu stav `NOT_RUN`.

T057–T059 vyžadují odpovídající kanonické řádky pro nadřazené závislosti a
zůstávají samostatně blokované.
