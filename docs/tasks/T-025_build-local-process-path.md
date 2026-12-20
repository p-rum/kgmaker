# T025 — Build local process path

- Task ID: `T025`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-03
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T023](T-023_define-business-process-model.md); [T024](T-024_discover-process-triggers.md); `T003-S04` (verify upstream contract and acceptance before starting).
- Branch: `feat/t025-build-local-process-path`
- PR title: `feat(t025): build local process path`
- Primary modules: `flow.py`, `control_flow.py`, `business_process.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T025-S01:** Adapt flow.process to ProcessView using the existing CFG builder.
2. **T025-S02:** Preserve call site identity, returns, exceptional exits, dispatch ambiguity, recursion and depth boundaries.
3. **T025-S03:** Apply the node budget to the root CFG as well. Retain an explicit boundary when expansion is unsafe.
4. **T025-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T025-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T025-AC01:** Opposing if branches cannot form a B → C path.
- **T025-AC02:** Ambiguous dispatch and recursion remain boundaries with the original call site.
- **T025-AC03:** Oversized root CFGs respect the budget and report truncation.
- **T025-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T025-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T025-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Reuse test_control_flow.py for nested calls, recursion and root budget overflow.**

- Suggested test file: `tests/test_t025_build_local_process_path.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T025-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t025-build-local-process-path` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T025, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T025 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.


## Revize2 — skutečné compiler důkazy lokálních operací před T026

Původní T025 revize1 je dodaná v PR60, merge `c6950e9`. Tato revize vymezuje
samostatný navazující PR na větvi `feat/t025-certify-local-operations` z main
`ef3ab4050289aafd557caa5414c594698da006ea`; nejde o skrytou implementaci T026.

- **T025-S06:** Optional versioned Javac IR witness pro literal evaluation a
  literal assignment do compiler LOCAL_VARIABLE s primitive nebo canonical
  java.lang.String typem. Jen named non-error method bodies. Legacy, Kotlin,
  bytecode, initializer/lambda, boxed/field/array/call/cast/arithmetic případy
  zůstávají bez certifikované assignment operace.
- **T025-S07:** Validuj source/context/caller/hash, typed IR cestu/digest a přesnou
  vazbu na CFG block včetně samostatných finally klonů. Reuse jediného CFG builderu.
  Vlastní SYMBOL_RESOLVED operation proof dovolí RESOLVED pouze tomuto operation
  uzlu; původní SYNTAX_CANDIDATE CFG evidence zůstává odděleně zachovaná a všechny
  control transitions zůstávají původně UNRESOLVED. Tím se neprokazuje pořadí
  runtime execution, feasibility, business význam ani dostupnost dat.
- **T025-AC07:** Skutečný Javac local-literal chain má samostatné ověřitelné
  operation proofs v obou podporovaných JVM backendech; neprokázané operace
  nemají silnější status, než dovoluje jejich původní kontrakt.
- **T025-AC08:** Chybějící/foreign/stale/pozměněný source/context/IR/CFG proof,
  půjčený finally block či unsupported target nesmí vytvořit RESOLVED operaci.
  Vstupy a poslední validní store zůstávají beze změny při chybě.
- **T025-AC09:** Zachovej čtení starých worker/graph/process vstupů, Arg/HTTP
  metadata, původní CFG/topology/provenance a nulové implicitní worker/app/network
  spuštění v čisté projekci. Optional witness absent znamená UNKNOWN, nikoli PASS.

Povinné testy: actual typed local/string/primitive positives; field/boxed/call/
cast/error/legacy/Kotlin negatives; exact IR/body/source/context proof mutations;
finally klony; workspace qualification; process roundtrip a syntactic transitions
bez evidence promotion. Nový vlastní K1/K2 build, cílené regressions a jediný
strict full následují po nezávislém source review. Výsledky patří do change79.
