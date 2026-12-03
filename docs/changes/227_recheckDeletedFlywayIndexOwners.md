# Čtecí dopad smazané migrace vlastní tabulky na index

## Rozsah T003-S10-W02

Krok pokrývá W02-AC01 až AC04 nad `6700a655571e6a79c005f92b6f219be647468ee1`.
Po smazání uložené migrace vlastní tabulky čtecí report dříve vynechal
`public.ix_id`, přestože předchozí lokální graf zachytil tabulku, index,
vlastnictví i obě operace vytvoření. Stejnojmenný `other.ix_id` patří jiné
tabulce v jiném schématu. [Zadání W02](../tasks/T003-S10-02-reverseDependencyIndexes.md)

Úplný lokální `scan` z verzovaného čistého replaye přidá k indexu volitelný
strukturovaný doklad. Váže právě aktivní index a jeho vlastní tabulku ke
dvěma úspěšným operacím vytvoření v různých verzovaných migracích, ve
stejném schématu a scope. Při čtení se ověřuje jediné uložené vlastnictví,
stabilní identity, přesné pořadí příkazů, bajtové otisky, cíle operací i oba
migrační rodiče. Report přidá indexu existující `SCHEMA_DEPENDENT / RECHECK`,
pokud přímo zadanou cestu původního `CREATE TABLE` zjistí jako chybějící.
Důvod nese původní hash a operaci tabulky a řádek indexu.

## Příklad

Nejprve ve fixture s `V1__customer.sql` a `V3__customer_index.sql` zachyťte
lokální graf. Po smazání první migrace spusťte čtecí report nad její dřívější
cestou.

```bash
kgmaker scan --root ./service --no-docs
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V1__customer.sql
```

Report používá uloženou generaci. Upravený existující soubor, nedostupná
či pouze tranzitivní cesta, repeatable deklarace, počáteční snapshot a
neúplný replay nový indexový důvod nedoloží. Starší generace jsou čitelné a
jejich dříve doložené důvody dál platí. `schema inspect` zachovává veřejný
výstup a workspace projekce používá dosavadní doklady. [Flyway](../flyway-workspace-proofs.md#flyway-schema-reconstruction) · [Čtecí dopad](../stage-content-cache.md#selektivní-dopad-změn)

## Ověření a stav

Původní veřejná regrese na `6700a655` prošla kontrolami grafu, uloženého
omezení a pohledu a poté selhala na chybějícím `public.ix_id` s raw kódem
1. Opravený přípravný strom `6290d3f980271da0d7c703f2e0a3a01691babedc`
má v Cloud Environment na CPythonu 3.13 šestnáct cílených a 152 širších
offline testů bez přeskočení, oba výběry s raw kódem 0. Širší výběr vyřadil
38 případů podle níže uvedeného filtru. Původní samostatná sonda na
opraveném stromu dosáhla raw 0. Ověřila přesný nový důvod a shodné bajty i
časy grafu a zbývající fixture při zakázaném implicitním scanu, replayi a
spuštění procesu.

```bash
python3 -m pytest --assert=plain -p no:cacheprovider tests/test_reverse_dependency_index.py \
  -k 'test_public_impact_requires_versioned_index_of_confirmed_deleted_owner or test_index_owner_binding_is_only_projected_in_complete_local_versioned_graph'
python3 -m pytest --assert=plain -p no:cacheprovider tests/test_flyway.py \
  tests/test_schema_compatibility.py tests/test_reverse_dependency_index.py \
  tests/test_graph_provider.py tests/test_completion.py \
  -k 'not test_actual and not test_malformed_stored_compiler_graph_keys_fail_closed_in_public_cli'
git diff --cached --check
```

Nativní JVM matice, úplná sada, nezávislé review a integrace mají v tomto
přípravném kroku stav `NOT_RUN`. W02 je `MERGED / PARTIAL`. Zahájení W03
dále vyžaduje `VERIFIED_IN_SCOPE` W02. [Acceptance](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) · [Stav projektu](../production-analysis-progress.md)
