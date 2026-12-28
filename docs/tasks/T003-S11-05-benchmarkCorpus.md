# T003-S11-W05 — Benchmark corpus

- Work package ID: `T003-S11-W05`
- Milestone: `T003-S11`
- Revision: 2
- Latest amendment: [2026-12-21](#revision-2--independent-fixtures-and-ground-truth) against `ab176ebd`.
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S03-W01 – T003-S10-W06; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC11`.

## Goal

Build a representative annotated corpus and measure cold and warm time, memory, index size and coverage.

## Scope and contracts

- Primary files: `benchmarks, tests/fixtures, docs`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. repeated runs recording hardware and toolchain metadata.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: repeated runs recording hardware and toolchain metadata.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S11-W05-AC01:** Produce reproducible resolution and unsupported-case inventories with claims limited to the corpus.
- **T003-S11-W05-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S11-W05-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S11-W05-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s11-05-benchmark-corpus`.
- Open a separate PR against the verified target. Link this file, `T003-S11`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.

## Revision 2 — Independent fixtures and ground truth

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Apply the [shared handoff](48_completeImplementationHandoff.md#real-project-audit-handoff)
under this package's existing dependencies and branch.

Use the four exact [audit pins](48_completeImplementationHandoff.md#real-project-audit-handoff).
Store a small manifest, setup instructions, hashes, expected file/symbol sets,
scope, mutation scripts and reset checks. Use minimal locally authored fixtures
for routine offline runs. External checkouts and dependencies are explicitly
prepared separately. Keep the Angular/REST pair separate from Kotlin MVC.

**T003-S11-W05-AC05.** Two resets yield identical source hashes and expected
sets. Label the owner declaration, controller, JUnit test, eight Angular
importers, compiler caller and KafkaTemplate code hits manually before tuning.
Record both relevant and distractor paths, evidence type, query, expected
absence and severity of an omission. Test missing and mismatched pins, changed
test data, reordered results and a deliberately removed required importer.

Record compiler coverage separately from source-only results. Include absent
dependencies, Kotlin 2.5.0 versus worker 2.1.10, TypeScript 6.0.3 versus
5.7.3, TS5103 and unsupported Angular UI. The REST fixture's 38 observed
providers do not prove any client binding. Keep `HTTP_CONSUMER_FACTS_UNAVAILABLE`
or an equivalent precise boundary until a supported consumer is actually found.
For supported bindings add a changed required-field case under T047-S09.
Use T041/T042 for existing service and process checks. Do not create a second
benchmark runner or infer runtime coverage from static counts.

The [scoped corpus acceptance record](../changes/378_verifyPinnedAngularCompilerCaller.md)
links the supported Angular caller, the recorded unsupported boundaries,
and the executable reset and mutation controls.
