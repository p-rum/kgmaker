# T003-S10-W01 — Stage content cache

- Work package ID: `T003-S10-W01`
- Milestone: `T003-S10`
- Revision: 1
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S03-W04, T003-S04-W01, T003-S05-W03, T003-S06-W04, T003-S07-W07, T003-S08-W02 and T003-S09-W05; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC10`.

## Goal

Cache per module, source set, variant and extraction stage with all freshness inputs.

## Scope and contracts

- Primary files: `src/kgmaker/graph_provider.py, src/kgmaker/store.py, src/kgmaker/inspection.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. cold and warm runs with worker, rule, configuration and classpath changes.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: cold and warm runs with worker, rule, configuration and classpath changes.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S10-W01-AC01:** Require identical complete keys for hits. Misses preserve the last valid generation.
- **T003-S10-W01-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S10-W01-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S10-W01-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Dílčí ověření Linux JDK

Stávající otisk explicitní JVM inspekce váže také obsah
`lib/libjava.so`, `lib/libjimage.so` a `lib/libzip.so` standardního
Linux JDK. Testy pokrývají nedostupnost souborů a změnu otisku
s uchováním poslední platné generace. AC01 zůstává `PARTIAL`.
[Kontroly a omezení](../changes/213_bindObservedJdkLibraries.md) ·
[#116](https://github.com/p-rum/kgmaker/issues/116)

## Dílčí kontrola neúplného otisku launcheru

Explicitní inspekce hlídá během živého běhu a publikace dostupné otisky
launcheru a zachycené hodnoty prostředí i při
`BYPASS / INCOMPLETE_INPUT_CLOSURE`. Nativní zkouška s Javacem 21 ověřuje
změnu locale po skutečné analýze a po výměně výstupu Mermaid. Oba případy
vrátí `STALE` a zachovají předchozí JSON, Markdown a Mermaid. W01-AC01
zůstává `PARTIAL`. [Rozsah a kontroly](../changes/261_guardIncompleteLaunchInputs.md) ·
[#116](https://github.com/p-rum/kgmaker/issues/116)

## Dílčí omezení nákladů neúplných vstupů

Při `BYPASS / INCOMPLETE_INPUT_CLOSURE` živý stupeň zachovává validaci
výsledku včetně kanonického UTF-8 JSON a kontrol čerstvosti. Vynechá tvorbu
klíče a otisků kandidáta. Při úplných vstupech má záznam původní formát
a velikostní limity. W01-AC01 zůstává `PARTIAL`.
[Cílené ověření a měření](../changes/262_skipDiscardedCacheWork.md).

Při ověření limitů sloučení pokryj souběh početního a velikostního limitu.
Kontrola sleduje pořadí přijatých kandidátů, zachování kontextů a jednu
kontrolu každé skutečně zkrácené sady. [Cílené ověření](../changes/266_avoidRepeatedCachePrefixValidation.md).

Při zachování compiler kontextu ověří `status` a `check` platný obal
cache bez nadbytečné kopie uvnitř sloučení. Oba příkazy pracují offline.
Test porovnává uložené bajty a časy souborů před čtením a po něm.
[Formát a limity](../stage-content-cache.md#store-kompatibilita-a-limity).
[Ověření s Javacem](../changes/274_validateMergedCacheWithoutCopy.md).

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s10-01-stage-content-cache`.
- Open a separate PR against the verified target. Link this file, `T003-S10`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Hotovo znamená implementovaný omezený kontrakt, zelené požadované kontroly, aktualizované docs, ověření v odděleném cílovém projektu podle aktuálního AGENTS.md a zdokumentované zbývající hranice.
