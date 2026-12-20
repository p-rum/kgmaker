# T020 — Render interface Markdown

- Task ID: `T020`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Baseline: explicitní schválený draft stack nad T019 `abad2e30c1a1e422392585e6073995568b82a564`; ready/merge čeká na T019 a jeho prerequisites.
- Depends on: [T013](T-013_attach-interface-contracts.md); [T019](T-019_add-architecture-json-cli.md).
- Branch: `feat/t020-render-interface-markdown`
- PR title: `feat(t020): render interface markdown`
- Primary modules: `architecture_render.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T020-S01:** Render provided and consumed interfaces, contracts, owners and unresolved items from ViewDocument.
2. **T020-S02:** Include stable IDs and evidence links in each row. Keep diagnostics for empty results.
3. **T020-S03:** Escape Markdown pipes, backticks and newlines. Sort by service, direction, protocol and ID.
4. **T020-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T020-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T020-AC01:** Every JSON interface ID remains traceable in Markdown with unchanged status.
- **T020-AC02:** Unusual labels cannot corrupt tables or inject Markdown blocks.
- **T020-AC03:** Empty catalogs explain scope and coverage without asserting there are no integrations.
- **T020-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T020-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T020-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Golden catalog, adversarial labels, unresolved items and empty scope.**

- Suggested test file: `tests/test_t020_render_interface_markdown.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T020-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t020-render-interface-markdown` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T020, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T020 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revize2 — schválený konkrétní renderer/CLI kontrakt

Tato revize zaznamenává Root APPROVE architektonického briefu a explicitního stacku,
neprohlašuje implementaci nebo finální upstream validation. Veřejná čistá funkce
`architecture_render.render_interface_markdown(document)` přijímá jediný přesný
`interfaces` ViewDocument nebo jeho schema1 JSON mapping a vrací celý Markdown
řetězec. Nečte zdroje ani soubory, nevolá provider/projector/scan/model/network/DB,
nevytváří nové identity nebo autoritativní store. Bounded shape/occurrence/depth/
scalar checks předcházejí modelové normalizaci, deepcopy a serializaci.

CLI přidává `--format markdown` pouze k T019 `architecture interfaces`. JSON je
nadále default; topology/explain/flow se nemění. Zpracuje tentýž upstream validated
snapshot a původní fingerprint, nikoli další capture nebo selection. T019 explicit
capture hranice, safe errors, strict/exit/cancel/BrokenPipe a nulová store mutace
platí beze změny. Render string je připraven před prvním stdout zápisem; export
nebo output file není součástí T020. Nesoulad expected fingerprint zůstává exit3,
validní partial0, strict incomplete4; invalid/schema/unsupported format2.

Fixní headings/tabulky obsahují scope/context/baseline/rules/coverage, poskytovaná
rozhraní, použitá rozhraní, povinnou generated/unclassified sekci se všemi ID,
contract bindings, unresolved, evidence/origins a diagnostics/limits. Řazení je
service/direction/protocol/ID s explicitním UNKNOWN, deterministicky i při různém
pořadí vstupů. Owner se neodhaduje z názvu ani neparsuje z ID. Logical interface ID,
contract revision fingerprint, release/context a Kafka realm/group zůstávají
odlišné. Cold HTTP definition není execution; regex topic není exact topic; stale
contract nezmizí, DTO jméno není compatibility. Evidence kind, polarity buckets,
resolution/freshness/coverage a runtime/data/deployment stav se nepovyšují.

Každý řádek uvádí původní ID a odkazuje na vygenerovaný interní SHA256 anchor
v evidence sekci. Chybějící evidence má explicitní UNKNOWN sekci. Cizí paths/URLs
nejsou automatické odkazy; T018 topology explain není interface resolver. Žádný
raw attribute/schema/prose dump: pouze bounded známá public scalar/ref pole,
případná opaque pole zůstávají explicitně mimo display kontrakt. Diagnostics a
coverage důvody včetně prázdného katalogu se neztratí. Render limit odmítne vstup
před outputem, nevrací potichu zkrácenou COMPLETE tabulku.

Použije se existující T019 public privacy guard; unsafe identity se odmítá fixní
bezpečnou chybou, nikdy nepřejmenuje. Escaped text v cells nesmí tvořit další
řádky/bloky/HTML/linky/images/fences; pipes/backticks/backslashes/HTML a Unicode
line separators mají konkrétní bezpečné inline kódování. Původní ID se ověřuje
z dekódovaného skutečného Markdown AST, nikoli jen substringem escapovaného textu.

Povinná testovací závislost je dev-only `markdown-it-py==3.0.0` a `mdurl==0.1.2`,
published wheel SHA256 v `tests/requirements-markdown.txt`. Parser má výslovně
enabled table rule. Příprava je explicitní mimo renderer/shared frozen inputs;
žádná runtime dependency/installace. T020 testy ověřují AST table/heading/link
strukturu i hand-labelled expected ID/status/refs. Real upstream source/contract
captures jsou oddělené od jasně označených model/protocol fixtures.

Veřejné RED před rendererem: golden provided/consumer+generated IDs/statusy,
adversarial label parsed AST, empty diagnostics/coverage a nepodporovaný formát
na actual CLI snapshot cestě. Následují unresolved/stale/buckets, realm/group/
context/revision identity, malformed/huge/cyclic/shared inputs, fixed privacy errors
na valid/invalid cestě a byte-identical input/store sentinel. Relevant pure upstream
regressions a CLI JSON default zůstávají zachovány. Před stagingem vyžadováno
nezávislé exact-source review; native/build/heavy/full zde zatím NOT_RUN a není
kvůli samotnému rendereru autorizováno.
