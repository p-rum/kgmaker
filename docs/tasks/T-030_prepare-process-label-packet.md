# T030 — Prepare process label packet

- Task ID: `T030`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T024](T-024_discover-process-triggers.md); [T026](T-026_collapse-business-steps.md).
- Branch: `feat/t030-prepare-process-label-packet`
- PR title: `feat(t030): prepare process label packet`
- Primary modules: `process_semantics.py`, `analysis_model.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T030-S01:** Prepare a bounded packet with existing process and step IDs, evidence summary, baseline hash and allowed annotation schema.
2. **T030-S02:** Generate a candidate template without model API calls. Report token or character budget and omissions.
3. **T030-S03:** Cite documentation for meaning while grounding technical edges in source evidence.
4. **T030-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T030-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T030-AC01:** The same snapshot produces a stable packet hash and only existing target IDs.
- **T030-AC02:** Report exhausted budgets without dropping identities required for validation.
- **T030-AC03:** Preparation never invokes a model, build or semantic apply or exposes secrets and raw credentials.
- **T030-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T030-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T030-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Bounded packet, documentation conflict, unsupported language, token budget and secret sentinel.**

- Suggested test file: `tests/test_t030_prepare_process_label_packet.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T030-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t030-prepare-process-label-packet` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T030, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T030 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revize 2 — čistý veřejný kontrakt a bezpečné rozpočty

`prepare_process_label_packet(process, *, documents=(), conflicts=(),
token_budget=8000, char_budget=32000)` vrací pouze `{packet, candidate_template}`.
Vstup je existující ProcessView nebo jeho JSON document; nic se nenačítá ani
neukládá. ProcessView je ověřen až po kontrole cyklů, hloubky, počtu položek a
celkové velikosti, před kopií/JSON. Invalidní vstup vrací řízenou výjimku bez
obsahu vstupu. Native/compiler, feature.prepare, apply a CLI jsou mimo T030.

Mandatory envelope zachovává process/revision, definici/technical/content
fingerprints, původní baseline, přesný scope/context selection, úplné sorted
allowed target IDs (process + kroky + transitions) a source/evidence refs,
entry/exit/outcomes, minimální typed topology a původní evidence/status/coverage.
Content hash se váže na skutečný canonical ProcessView bez generation timestamp,
nikoli jen supplied baseline. Ordered collapse expansion se neřadí a neexportuje;
je součástí původního content fingerprintu. Existující význam/approval se nepřebírá.

Žádné raw labels, descriptions, conditions, source/config/annotation/proof prose
ani dokumentový text se neexportují. Omitted records nesou existující bezpečné
ref, pevný důvod a hash původního obsahu; cizí klíče/prose nejsou chybové zprávy.
Required identity/context selection zachovává bounded Unicode IDs i mezery a
punctuation ve skutečných source-path/code IDs. Odmítá řídicí/formatovací znaky,
rozpoznatelné credential či URI payloady a credential config keys ve selection. Nevyhovující mandatory ID se odmítne, nikdy nepřejmenuje.
Tato syntax není autentizace neprůhledného producentova ID; systém neklasifikuje
libovolný alfanumerický token jako secret. Prose/payload se proto neexportuje vůbec.

Explicit captured document má `ref`, `format` (HTML/MARKDOWN/TEXT/STRUCTURED),
`content_hash` (SHA256), `scope`, `context_ids`, `selection_provenance` (bezpečné
ref struktury) a optional `content`. Dodaný content musí mít přesný hash; bez
content je hash výslovně SUPPLIED_NOT_REVERIFIED. Žádný discovery/Confluence I/O.
Document refs/hash/scope/context bindings jsou mandatory; safe format/provenance
summary je optional a vstupuje v deterministickém pořadí celý nebo se vynechá.
Conflicts jsou pouze explicitní `{document_ref,target_id,source_refs,status}`,
status CONFLICT/UNKNOWN; refs musí patřit témuž výběru. Zůstávají review items,
nikoli NLP/technical authority. Bez těchto tvrzení comparison=NOT_EVALUATED.

Estimator je `ceil(UTF8_bytes(canonical({packet,candidate_template}))/4)` a
char cost počet Unicode znaků stejné finální serializace. Zahrnuje schema,
fixed-size packet hash, candidate template, omissions i samotné cost fields;
číselné délky se dopočítají konečným stabilním fixed pointem. Výslovné započítané
status_padding drží stejnou serializovanou šířku false/null i true/reason, takže
samotný overflow flag nemůže oscilovat na přesné hranici. Mandatory a actual
cost jsou odlišné. Bool/non-int/out-of-range budget je chyba. Soft overflow
mandatory identity/coverage je explicitní a nic z identity nezmizí. Optional doc
summaries jsou celé přijaty nebo mají úplný BUDGET omission. Hard input/packet
limit se nepřekračuje ani kvůli mandatory datům: řízená chyba, žádný artefakt.

Candidate template má prázdné annotations, packet hash a allowed schema odvozené
z process_model.ANNOTATION_FIELDS; proposed fields jsou pouze existující target,
label/description/source_refs/grouping_proposal, fixed PROPOSED, žádný technický
edge, condition, availability, nový outcome ani approval authority. Template není
aplikovaný ProcessView ani implementace validátoru T031. Pozitivní/negativní
matice zahrne collapsed input, pořadí/timestamp, hash změny, maličký i exact
budget, UTF8, cykly/shared/depth/huge input, secret sentinels, mixed scope,
unsupported/truncated input a zero-I/O/immutability/error cases.


Context selection podporuje existující service→context ID list, explicitní
service-selection row a inventory `{services:{service:{scope,status,contexts}}}`.
Identity fields a pořadí zůstávají, kompletní původní selection má vlastní hash;
coverage/diagnostics payload v selection se nahradí binding hashem a omission
záznamem, nikoli raw prose. Neznámý selection shape je řízená chyba.
Document selection_provenance má pouze povinné capture_id/source_ref a optional
context_ids; source_ref patří známému technickému ref nebo tomuto captured doc,
context_ids odpovídají doc výběru. Unknown note/config fields se neexportují.
Original compiler evidence refs se zachovají odděleně od annotation source-ref
allowlistu podle ProcessView; samotná existence odkazu není nový annotation target.
