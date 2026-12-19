# Ověření architektury při chybějícím checkoutu

19. prosince 2026. Dílčí T041-S03 až S05 a T041-AC02, AC04 a AC05. Výchozí commit PR je `d47ee30fdfb58d4358150c2dd9c1a8bdf2998fab`. Nativní příprava vychází z přijatého `86e214bc2266cb5f7ac88793d9218856b2312d77` po [#269](https://github.com/p-rum/kgmaker/pull/269) a používá fixture z [#229](https://github.com/p-rum/kgmaker/pull/229). [Zadání T041](../tasks/T-041_verify-architecture-acceptance.md#acceptance-criteria).

## Kroky 3 a 4 — chybějící checkout po nativním exportu

`tests/test_t041_kafka_architecture_pipeline.py` rozšiřuje stávající nativní zkoušku o přechod po zapsání topologie. Zkouška dočasně přemístí checkout odděleného konzumenta. `architecture topology --capture-local` s požadavkem na nový cache výstup vrátí `ORIGINAL_INDEX_REQUIRED`, kód 2. Kontrola nepřistoupí k novému zachycení a nevytvoří cache. Stávající čtení výslovného zachycení vrátí kód 0 a stejné bajty topologie.

Výslovná kontrola zdrojů pro hranu konzumenta zachová původní otisk a autoritu zachyceného grafu. Vrátí kód 0 a `MIXED_SOURCE_STATUS`. Chybějící zdroj konzumenta dostane `SOURCE_MISSING`, dostupný přesný zdroj zapisovače `CONTENT_MATCH`. Doručení zůstává `NOT_OBSERVED`, dostupnost `UNKNOWN`. Po kontrole se původní cesta checkoutu obnoví. Zkouška porovná bajty i časy zápisu všech explicitních vstupů včetně `topology.json`, uložených indexů a publikovaných artefaktů. Doloží také stejné Git revize a čisté oba checkouty. V negativní a čtecí fázi zkouška zakazuje implicitní procesy, síťové a databázové volání a nové zachycení.

```sh
kgmaker architecture topology --capture-local --workspace positive-workspace.json \
  --scope production --context-selection production-pins.json --view-cache missing-checkout-cache.json
kgmaker architecture topology --capture-snapshot positive.json --scope production
kgmaker architecture explain --snapshot topology.json --capture-snapshot positive.json \
  --element "$edge_id" --graph-snapshot graph.json --workspace positive-workspace.json --check-source
```

Příkazy používají soubory připravené oddělenou testovací fixture. Proměnná `edge_id` obsahuje zachycené ID hrany konzumenta. [Veřejný kontrakt](../architecture-json-cli.md) · [Dílčí acceptance](../acceptance-inventory.md#t041--chybějící-checkout-ve-statickém-kafka-scénáři).

## Krok 5 — provedené ověření a hranice

Příprava nad přijatým zdrojem ověřila nativní Kafka scénář a stávající workspace případ `missing checkout` v jasně oddělených projektech. Výběr zaznamenal 2 průchody bez přeskočení s raw kódem 0. Sedm souvisejících kontrol katalogu, rendererů a exportu T020, T021, T022 a T038 prošlo bez přeskočení s raw kódem 0.

```sh
python -B -m pytest -q -p no:cacheprovider \
  tests/test_t041_kafka_architecture_pipeline.py::test_pinned_kafka_architecture_pipeline
```

Tentýž nativní test na výchozím zdroji i na izolovaném výběru prošel po jednom případu bez přeskočení s raw kódem 0. Použil skutečný Javac 21/K1 a Mermaid 11.4.1/jsdom 26.0.0. Nový výběr doložil chybějící checkout a zachoval přesné množiny hran pozitivní i chybné varianty realm, původní diagnostiku scope a výsledek rendereru.

T041 jako celek zůstává `PLANNED / NOT_RUN`. Úplná kombinovaná matice, plné ověření pro zveřejněnou revizi, GitHub Actions a běžící broker mají v této izolované přípravě stav `NOT_RUN`. [Nativní test](../../tests/test_t041_kafka_architecture_pipeline.py) · [Stav analýzy](../production-analysis-progress.md).
