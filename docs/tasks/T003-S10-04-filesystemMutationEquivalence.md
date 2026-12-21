# T003-S10-W04 — Filesystem mutation equivalence

- Work package ID: `T003-S10-W04`
- Milestone: `T003-S10`
- Revision: 2
- Latest amendment: [2026-12-21](#revision-2--mutation-parity-on-audited-code-paths) against `ab176ebd`.
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S10-W01 – T003-S10-W03; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC10`.

## Goal

Match canonical incremental and full results across filesystem changes and ID collisions.

## Scope and contracts

- Primary files: `src/kgmaker/scanner.py, src/kgmaker/semantic.py, src/kgmaker/store.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. addition, change, deletion, rename, case variation and collision.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: addition, change, deletion, rename, case variation and collision.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S10-W04-AC01:** Normalized graphs match full scans without dangling old nodes or edges.
- **T003-S10-W04-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S10-W04-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S10-W04-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s10-04-filesystem-mutation-equivalence`.
- Open a separate PR against the verified target. Link this file, `T003-S10`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.

## Revision 2 — Mutation parity on audited code paths

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Apply the [shared handoff](48_completeImplementationHandoff.md#real-project-audit-handoff)
under this package's existing dependencies and branch.

Build on W02 reverse dependencies and W03 negative lookups. W03 still requires
verified selective writes under W02. Preserve that gate. Use T047-S14 ordering
to compare outputs when available. Do not repair parity by deleting provenance.

**T003-S10-W04-AC05.** In `tests/test_incremental_equivalence.py` and
`tests/test_reverse_dependency_index.py` prepare twin isolated projects.
In one apply the production update path after each mutation, in the other
perform a clean scan of exactly the same tree. Edit one caller, move a target,
introduce a previously missing import, remove a shared provider, change a
compiler option and restore a file with its prior timestamp. Repeat with
shuffled enumeration. Compare normalized facts, evidence counts, inbound and
outbound impact, omitted boundaries, stale reasons and affected packet IDs.
Keep definition and consumer in different files.

Record selected stages, recomputation counts and wall time. An unrelated stage
must survive a supported local edit. An unprovable closure must explain a safe
fallback. Inject cancellation and stale metadata, assert no half-published
generation and no silently reused stale result. Repeat the one-file case on
Spring Kafka or explicitly report the missing external run.

Current scoped implementation and actual product evidence: [Change322](../changes/322_verifyFilesystemMutationEquivalence.md), [AC05 verification row](../acceptance-inventory.md#real-project-audit-criteria). Delivery and scoped verification remain distinct. Actual merged receipt: [Change323](../changes/323_recordFilesystemMutationMergeReceipt.md).
