# T014 — Bind remote interfaces

- Task ID: `T014`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T013](T-013_attach-interface-contracts.md); `T003-S07-W07` (verify upstream contract and acceptance before starting).
- Branch: `feat/t014-bind-remote-interfaces`
- PR title: `feat(t014): bind remote interfaces`
- Primary modules: `workspace.py`, `interfaces.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T014-S01:** Project T003-S07-W07 service, contract and release mappings onto remote edges.
2. **T014-S02:** Distinguish HTTP request/response from asynchronous publish/subscribe. Never type a remote edge as a JVM call.
3. **T014-S03:** Retain all compatible candidates and leave the target unresolved when mapping is absent.
4. **T014-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T014-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T014-AC01:** Identical URLs across unrelated services cannot confirm a connection.
- **T014-AC02:** Mismatched releases or contracts prevent confirmed remote transitions.
- **T014-AC03:** HTTP and Kafka transitions retain their binding evidence and distinct semantics.
- **T014-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T014-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T014-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Duplicate URL, incompatible release, two candidates and a valid mapping.**

- Suggested test file: `tests/test_t014_bind_remote_interfaces.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T014-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t014-bind-remote-interfaces` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T014, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T014 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revize 2 — explicitní W07 stack a čistá projekce

Výslovně schválený stack je W07 `5b39ec4` nad T013 `f43c9e0`.
T013/W07 actual/full a current-main integration zůstávají readiness gates;
source approval ani existence upstream API je nenahrazuje. Root schválil
architecture brief `/workspace/t014-architecture-brief.md` před implementací.

`project_remote_interfaces(workspace, graph, interfaces, *, captured,
scope='production', selected_contexts=None) -> ViewDocument` je pure API.
Volá existující W07 resolve_remote_mappings se stejným explicitním capture,
grafem, interfaces a výběrem. Nepřijímá caller report jako novou autoritu,
nevytváří druhý resolver, nevolá capture/upstream projectors/source I/O,
compiler/model/store/apply. Převádí static declared bindings na topology view.

Původní endpoint variant/service/evidence IDs zůstávají. Nové binding/boundary
IDs jsou namespaced obsahové identity workspace/source-release/rule; candidate
edge rozlišuje mapping, target variant/release, transport a context tuple.
HTTP remote request/response declaration a Kafka async publish/subscribe mají
odlišné relations, nikdy calls/dispatch/CFG. Původní endpoint proofs nezískají
silnější význam: nové remote declaration provenance je SOURCE_ONLY,
polarity UNKNOWN, bez runtime/payload/delivery proof. Ordinary HTTP client má
jen manifest EXPECTATION; provider contract BOUND_DECLARATION zůstává oddělený.

Celá kandidátní množina, unresolved_mapping_ids/reasons a scope/context se
zachová. AMBIGUOUS se nerozhodne, částečná kandidátní množina není unikátní
RESOLVED. Unmapped source i unresolved source selector mají explicitní boundary;
absence endpointu v partial catalog není negativní existence proof.
Capture-time freshness W07 není CURRENT: derived view objekty mají UNKNOWN,
metadata CAPTURE_TIME_ONLY a captured fingerprints. Endpoint freshness zůstává
původní. Overall coverage PARTIAL/UNKNOWN, runtime/delivery NOT_OBSERVED,
payload/deployment/availability UNKNOWN; unsupported KotlinHTTP zůstává UNKNOWN.

Input bounds před kopiemi/model validation; unsafe credential/control/URI IDs,
cykly/depth/shared/fanout a malformed inputs mají fixed nonsecret diagnostics.
Žádné raw source/config/schema/proof prose ani credential exporty. Hard limit
selže před publikací celé view; žádná tichá truncation či zvolený vítěz.
Deep input equality platí pro success i error, API nic neukládá.

Public RED a hand-labelled pure matrix ověří duplicate URL, explicit/missing/
incompatible pair, HTTP/Kafka semantics, ambiguity+incomplete candidates,
foreign/stale/tampered capture, no-I/O, privacy, bounds, immutability a původní
proof polarity. Actual W07 capture lze read-only reprojektovat jen se shodnou
source/native/selection provenance; není to nový compiler run. Nový native build
není potřeba pouze kvůli T014. Heavy actual/full až po nezávislém source review;
full případně na descendantu potřebuje ALL parent collected IDs superset,
byte/AST/global preservation a original native/artifact/broad hash receipts.
README/capability/acceptance/progress a note93 uvedou přesné skutečné důkazy,
nikoli tvrzení full/ready před jejich dokončením. T014 neimplementuje T027 ani
process continuation/živé remote volání.
