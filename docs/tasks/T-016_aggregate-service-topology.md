# T016 — Aggregate service topology

- Task ID: `T016`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T014](T-014_bind-remote-interfaces.md); [T015](T-015_project-data-resources.md).
- Branch: `feat/t016-aggregate-service-topology`
- PR title: `feat(t016): aggregate service topology`
- Primary modules: `architecture.py`, `views.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T016-S01:** Aggregate interface bindings to services, resources and channels by relation and realm.
2. **T016-S02:** Summarize multiple HTTP calls with their original interface IDs. Keep protocols and directions separate.
3. **T016-S03:** Model Kafka through channels to preserve multiple consumers and exclude DTO and enum centrality.
4. **T016-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T016-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T016-AC01:** Expand each summary edge to the exact original interface set.
- **T016-AC02:** Publish and consume operations remain distinct from synchronous service calls.
- **T016-AC03:** A widely used enum leaves topology unchanged.
- **T016-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T016-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T016-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Fan-out, parallel HTTP and Kafka, multiple endpoints and enum noise.**

- Suggested test file: `tests/test_t016_aggregate_service_topology.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T016-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t016-aggregate-service-topology` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T016, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T016 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revize 2 — jeden explicitní capture a pure aggregate

Root schválil brief `/workspace/t016-architecture-brief.md` včetně nezávislého
architect návrhu B. Explicitní stack T01409d1a93/W075b39 a ověřený main3bef
(T015/W08) je integrován před capture. Dependency actual/full/final review nejsou
nahrazeny source approval. Produktové upstream API se kvůli T016 nemění.

`capture_topology_inputs(manifest, *, scope='production', selected_contexts=None)`
je jediná I/O fáze. load_workspace + snapshot_workspace(persist_cache=False)
zachytí jeden workspace/graph/source_coverage closure. T015, W07 capture a T014
obdrží přesně stejné objekty a výběr. W07 canonical_interfaces a captured object
jdou přímo do T014. Poté load/snapshot closure znovu ověří manifest/source/schema/
graph/coverage; nestabilní čtení selže, neopravuji původní hash. Žádný inspect/build,
DB/model ani publikace souboru. Existující migration replay není runtime proof.

Versioned handoff váže workspace ID/raw manifest SHA, společný input binding
(declarativní workspace, graph, complete coverage, requested selectors/scope),
actual inventory context_selection, W07 capture ID/selection a oddělené původní
T014/T015 baseline/content fingerprints plus canonical dokumenty. T014 selection
musí přesně odpovídat W07.capture.selection; všechny tři W07 canonical interfaces
musí mít stejné actual inventory selection a T015 musí odpovídat právě jemu.
Nesrovnávají se neekvivalentní baseline/selection formáty. Envelope digest je
consistency handoff, nikoli autentizace libovolného koherentního replacementJSON.

`aggregate_service_topology(captured) -> ViewDocument` je pure, bez load/projector/
snapshot/private proof/FS/network/process/model. Bounds před kopiemi/JSON/modely;
strict version/schema, safe IDs, exact complete input document fingerprints a
scope/selection/baseline bindings. Optional očekávaný input ID není live freshness.
Malformed input má fixed nonsecret diagnostics, všechny inputs zůstávají stejné.

ViewDocument topology agreguje jen existující services/resources a typedremote
claims, ne DTO/enum/type centralitu. HTTP summary key zahrnuje service pair,
relation/direction, scope/context a contract/release boundary; expansion zachová
přesné origin interface/mapping/release/input-edge IDs. Kafka channel ID váže
workspace+explicit broker realm+exact topic, publish a consume jsou oddělené,
consumer groups a origin inventories zůstávají oddělené. Unknownrealm/pattern se
neslévá s reálným channel. Missing/ambiguous ownership či mapping zůstává boundary,
ne name/URL fallback; AMBIGUOUS/incomplete/truncated se nesmí stát unikátníRESOLVED.

Původní evidence/buckets/scope/context jsou oddělené od mappingdeclarations;
SOURCE_ONLY nevytváří SYMBOL_RESOLVED/runtime proof. Remote UNKNOWNfreshness a
CAPTURE_TIME_ONLY zůstávají; runtime/deployment/payload/delivery UNKNOWN či
NOT_OBSERVED. Celková coverage nepřesáhne upstream. Safe typed summaries/refs,
žádné raw SQL/schema/config/proof prose. Credential/userinfo requiredID se odmítne,
nenahradí; Unicode/pathspaces zůstávají. Hard bound selže před vrácením view,
než aby skryl kandidáty nebo prohlásil neúplný výběr za unikátní.

Public RED a pure matrix: reversible HTTP expansion, Kafka fanout/groups/realms,
paralleltransport, enum noise bez identity/expansiondelta (inputhash se smí změnit),
missing/ambiguous/contradicting/stale boundaries; crossworkspace/selection/baseline/
viewtamper, unknownversion/unsafeIDs/depth/cycle/shared, noI/O pureaggregate a
input/storeimmutatibility. Capture actualpublicnegative zahrne manifest/source/
schema změnu mezi fázemi, rozdílnévalidníupstreambaselines positive. Actual W07
savedcaptures se jenreprojektují po vlastnísource review a jejich dokončení;
nejde o novýnative run. Heavy/full až po Root source closure. Naturaldescendantfull
potřebuje ALLparenttestIDs a exactruntime/test/global/native/receipts closure.

Shared input_binding.coverage_fingerprint musí být přesně stejný jako
W07 remote_selection.source_coverage_fingerprint: oba jsou digest téhož objektu,
nejde o porovnání různých baseline formátů. Capture odmítá rozdíl před T014
projekcí a pure consumer před agregací, i po recomputed outer/shared hash.

Endpoint owner není univerzálně catalog ID: canonical T012 Kafka má plain
service_id, HTTP catalog form. Pro obě formy použij pouze explicitní selected
release.service_id -> přesný catalog service ID a exact endpoint.interface_id/
owner equality; cizí owner se neparsuje ani nehádá podle jména.
