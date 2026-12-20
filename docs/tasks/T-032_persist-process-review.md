# T032 — Persist process review

- Task ID: `T032`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T031](T-031_validate-process-annotations.md).
- Branch: `feat/t032-persist-process-review`
- PR title: `feat(t032): persist process review`
- Primary modules: `process_store.py`, `process_semantics.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Revize 2 — závazný bounded kontrakt

Implementační baseline je explicitně schválený stack T031
`a3590aaca15a8caa53fb73671ce57f6970e2c6af` / T030 `3ae82b4` / main `c193748`.
Upstream full je samostatný probíhající důkaz, nikoli hotová závislost.
Architektura: `/workspace/t032-architecture-brief.md`, přijata koordinátorem.

Veřejné API nového `kgmaker.process_store`:

- `prepare_process_review(process, packet, candidate, *, documents=(), conflicts=())`
  je čisté. Znovu volá T031 nad aktuálními explicitními vstupy; invalidní návrh
  vyvolá `ProcessReviewError` s pevným kódem bez hodnot/cest vstupu. Vrací verzi1,
  normalizované návrhy (seřazené podle ID), payload hash, úplný baseline binding,
  baseline hash, oddělené dokumentové bindings, technické nejistoty a review status.
- `persist_process_review(root, process, packet, candidate, *, action, reviewer,
  operation_id, expected_head, expected_payload_hash, expected_baseline_hash,
  documents=(), conflicts=(), cancelled=None)` explicitně zapíše rozhodnutí
  `APPROVE` nebo `REJECT`. `expected_head=None` znamená prázdnou historii.
  Tokeny musí přesně souhlasit s novou lokální rederivací; operace není automaticky
  rebased. Identifikátory zachovává přesně, známé credential formy odmítá genericky.
  Reviewer je lokální deklarace, nikoli autentizovaná nebo technická evidence.
- `read_process_reviews(root, process, *, documents=(), conflicts=())` vrací historii,
  head a oddělené aktivní schválené návrhy; aktuální baseline přepočítá s uloženými
  validovanými budgets. Při změně je effective status `NEEDS_REVALIDATION`, historie
  původního APPROVE se nemění a aktivní návrhy se nepřenášejí do nové baseline.
  Neexistující store vrací explicitní EMPTY. Poškozený/neschválený formát hard fail.

APPROVE blokuje jak T031 field CONFLICT, tak captured doc/code CONFLICT; není
acknowledgement bypass. REJECT smí zaznamenat strukturálně validní konfliktní návrh,
ale nepublikuje nové aktivní labels a nevymaže starší schválenou revizi. Prázdný
návrh je odmítnut (`EMPTY_PROPOSAL`). Každé nové rozhodnutí vytvoří monotónní
semantic revision; `ProcessDefinition.revision`, technický ProcessView a graph
zůstávají beze změny. Dokumentové citace jsou vlastní namespace bindings, nikdy
falešná technical provenance nebo nové `known_sources`.

Jeden verzovaný JSON envelope pod `.kgmaker/process-reviews/<hash>.json` obsahuje
úplnou immutable historii, hash chain a head; hash názvu váže exact process ID+scope.
Žádný samostatně publikovaný receipt/head/history. Limity formátu1: nejvýše128
rozhodnutí a 2MiB serializovaného envelope; před čtením/copy/serializací bounded
vstupy, překročení hard fail bez pruning. Uložený JSON odmítá duplicate keys,
nonfinite čísla, neznámá pole, neplatné typy/hash chain a symlinky.

Podpora zápisu je POSIX stdlib `fcntl.flock` plus společný thread lock pro všechny
spolupracující volající. Windows vrací řízené UNSUPPORTED, dokud není skutečně
ověřen. Lock pokrývá read/CAS/write/fsync/replace. Persistent lock inode se nemaže;
inicializace lock infrastruktury není semantic publication. Podpora není obranou
proti hostile same-privilege změnám adresářů/symlinků během operace. Předem známé
symlinky/confinement chyby jsou odmítnuty. Nepoužívá subprocess/network/model/Git.

Linearizační bod je jediný atomic replace sibling temp. Před replace cancellation
nebo chyba zachová poslední JSON a uklidí temp. Po replace je výsledek COMMITTED
nebo INDETERMINATE (např. directory fsync selže); nikdy nepravdivý rollback.
Operation ID umožní recovery. Stejný operation ID + přesné akční/payload/baseline/
reviewer/predecessor binding vrací původní receipt bez zápisu/změny mtime; po novějším
head explicitně `is_current=false`. Jiný obsah stejného operation ID je konflikt.
Atomic visibility a CAS nejsou slib power-loss durability libovolného filesystemu.

Explicitní snapshots nejsou důkaz fyzické freshness nezávisle mutujícího checkoutu.
Bounded immutable historie nenahrazuje graph catalog, autentizaci ani archivaci.
T034 CLI, export/apply do technického modelu a implicitní discovery jsou non-goals.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T032-S01:** Store immutable semantic revisions and explicit approval or rejection decisions bound to payload hash and baseline.
2. **T032-S02:** Publish atomically with compare-and-swap and reject writes based on stale revisions.
3. **T032-S03:** Treat approval as a local user or host decision without claiming authenticated identity or technical proof.
4. **T032-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T032-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T032-AC01:** Repeated application of the same payload is idempotent.
- **T032-AC02:** Concurrent writes preserve newer revisions and valid JSON.
- **T032-AC03:** Changed inputs require revalidation while keeping history readable.
- **T032-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T032-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T032-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Approval, rejection, CAS conflict, cancellation, idempotence and changed baseline.**

- Suggested test file: `tests/test_t032_persist_process_review.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T032-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t032-persist-process-review` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T032, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T032 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.
