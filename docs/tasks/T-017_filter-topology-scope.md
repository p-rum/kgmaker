# T017 — Filter topology scope

- Task ID: `T017`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T016](T-016_aggregate-service-topology.md).
- Branch: `feat/t017-filter-topology-scope`
- PR title: `feat(t017): filter topology scope`
- Primary modules: `views.py`, `architecture.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Revize 2 upřesňuje čistý kontrakt nad explicitní pracovní závislostí T016
`f05b13b87b2b3255c4a67fde7e5279223cef4144`. Source review T016 není dokončením
jeho dependency/full gate. T017 zůstává samostatná větev a PR; před ready musí
převzít finální schválené dependency a aktuální main. Implementační místo je nový
`src/kgmaker/topology_filter.py`, který reuseuje `ViewDocument` a T016; nevytváří
další store, resolver ani katalog.

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T017-S01:** Filter the existing topology by focus service, direction (incoming, outgoing or both), max-hops and max-nodes.
2. **T017-S02:** Select neighbors deterministically. Record omitted IDs and counts in boundary objects.
3. **T017-S03:** Distinguish empty filters, missing services and exhausted node budgets. Never bridge omitted nodes with fabricated edges.
4. **T017-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T017-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T017-AC01:** Identical focus and budget give the same selection regardless of input order.
- **T017-AC02:** Truncation remains visible in data and coverage and cannot claim completeness.
- **T017-AC03:** Removing an intermediate node never creates a direct edge between neighbors.
- **T017-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T017-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T017-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Star topology, cycle, zero or invalid budget and unknown focus.**

- Suggested test file: `tests/test_t017_filter_topology_scope.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T017-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t017-filter-topology-scope` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T017, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T017 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.

## Přesný kontrakt revize 2 před implementací

`filter_topology(topology, *, focus_service=None, direction='both', max_hops=None,
max_nodes=200, relations=None, scope=None, context_ids=None)` přijímá již sestavený
T016 `ViewDocument` nebo jeho JSON dokument. Vrací `{schema_version, rules_version,
document, filtering}`. Funkce nečte soubory ani zdroje, nespouští capture, projektory,
procesy, model, síť ani store. Jde o důvěryhodný lokální snapshot; hash neověřuje
autenticitu libovolně nahrazeného vstupu ani fyzickou freshness checkoutu.

Focus je přesné ID existujícího uzlu `service`; `None` znamená bez focus omezení,
prázdný řetězec je chyba, neznámé platné ID vrací prázdný `UNKNOWN_FOCUS` výsledek.
Směr je incoming/outgoing/both. Hops počítají skutečné hrany, tedy Kafka
service→channel→service jsou dva hops. Nula hops je platná; node budget musí být
celé číslo alespoň 1, bool/float/záporná hodnota jsou chyby. Nezaměňuj neznámý focus,
prázdnou množinu relations a kapacitní ořez.

`relations=None` zachová všechny zachycené relation; explicitní prázdný seznam
nezachová žádnou. Scope může pouze potvrdit scope snapshotu; jiný je řízená chyba.
Kontextový filtr pouze omezuje původní celé context tuples; nikdy je nezkracuje
ani nepředstírá nový T006 výběr. Neprokázaný prázdný tuple není wildcard.
Původní `context_selection` a baseline zůstanou zachované, filtr se zapíše odděleně.

Deterministický BFS volí uzly podle vzdálenosti a ID, nikoli pořadí vstupu nebo
centrality. Bez focus se použije kanonické pořadí ID. Zachovají se jen původní
způsobilé hrany s oběma ponechanými endpointy; nevznikne shortcut přes vynechaný uzel.
Resolution, freshness, evidence a jejich polarity se nezlepší odebráním alternativ.

`max_nodes` počítá všechny skutečně vrácené uzly včetně existujících boundaries.
Nové cutoff boundaries jsou pouze `filtering.frontier` metadata a nezvětšují graph.
Metadata obsahují přesná vynechaná node/edge IDs, důvody, referenční original
interface/mapping/release IDs a oddělené unikátní počty. Zachované summary edges
ponechají celý původní expansion inventory. Detached exclusions se nespojí s focus.
Žádné vynechání nehlásí COMPLETE; upstream truncation a nejistota se zachovají.

Před normalizací se kontrolují cykly, hloubka a per-occurrence počet/velikost vstupu;
sdílené acyklické hodnoty se započítají opakovaně. Samostatný hard limit úplného
výstupního metadata inventáře při překročení odmítne výsledek, nikdy nezamlčí IDs.
Chyby mají pevné kódy bez vstupních tajných hodnot. Unicode a mezery v platných
immutable IDs se zachovají; rozpoznané credential/userinfo identity se odmítnou.
Technický vstup, zdrojový checkout i poslední artefakt zůstanou beze změny.

Po public RED následuje star/cycle/channel fixture, shuffled-input determinismus,
incoming/outgoing/both, budget=1/0/bool, hops=0, unknown focus, prázdné relations,
foreign scope/context tuples, žádné shortcut, ambiguity po ořezu, přesné omissions,
provenance/polarity a upstream truncation, privacy/bounds a zákaz I/O. Required full
může dodat jen doložený descendant s úplným parent collected-ID supersetem a přesnou
source/native/test closure; collection či pure sada nejsou full PASS. GH CI je
doplňující podle uživatelské merge politiky v AGENTS, nikoli náhrada lokálních gate.
