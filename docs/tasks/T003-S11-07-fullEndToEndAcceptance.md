# T003-S11-W07 — Full end to end acceptance

- Work package ID: `T003-S11-W07`
- Milestone: `T003-S11`
- Revision: 2
- Latest amendment: [2026-12-21](#revision-2--synthetic-hourly-publication-scenario) against `ab176ebd`.
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S03-W01 – T003-S10-W06, T003-S11-W04 and T003-S11-W06; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC11`.

## Goal

Automate build or import, inspection, refresh, feature and data audit, reporting, changes and invalidation.

## Scope and contracts

- Primary files: `tests, fixtures, docs/acceptance-inventory.md`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. positive and negative scenarios and mandatory legacy acceptance.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: positive and negative scenarios and mandatory legacy acceptance.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S11-W07-AC01:** Provide specific evidence for T003-AC01–11. Unresolved mandatory gaps preclude COMPLETE.
- **T003-S11-W07-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S11-W07-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S11-W07-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s11-07-full-end-to-end-acceptance`.
- Open a separate PR against the verified target. Link this file, `T003-S11`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.

## Revision 2 — Synthetic hourly publication scenario

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Apply the [shared handoff](48_completeImplementationHandoff.md#real-project-audit-handoff)
under this package's existing dependencies and branch.

Add a deterministic Kotlin/Spring fixture using fake RTDS input, cached
quotes with source timestamps, a virtual clock, two competing schedulers,
a persistence boundary and Kafka, REST and file consumers. Include an older
consumer and a test-only decoy. Author an independent expected-path manifest.
No live services, customer information, market data or wall-clock sleeps.

**T003-S11-W07-AC05.** Start with a request for maximum quote age at the top
of each hour. Verify that the agent finds acquisition, cache, coordination,
persistence and all three delivery paths, cites sources, and separates stale
individual data from a disconnected feed. Leave the missing-rate decision
open and check that the agent asks the owner. Supply a dated synthetic decision,
then supersede it mid-task. Verify a stable task ID, updated plan, preserved
independent answers and invalidated tests and approval where applicable.

Test just below, exactly at and just above an explicitly defined inclusive
threshold, missing and future timestamps, feed loss, retry, simultaneous
acquisition and takeover after a partial publish. Assert one logical list per
period and no duplicated observable effect per idempotency key in the fixture.
In a separate migration variant verify V2 adds `source_time TIMESTAMPTZ` and
the `(ric, source_time)` index. A dynamic V3 `DO` block stays unresolved.
Do not require a migration if the input schema already supports the change.

Review older-consumer compatibility, a declared rollback and a post-release
signal. Feed back a synthetic duplicate incident and trace the regression test.
Run the T041/T042 suites and add an isolated CLI journey with checkpoints for
T047-S15/S17/S19 where applicable, T051-S04–S07 and T061-S01/S02. Use the
separate Angular bug for npm evidence. Record unavailable integrations as
blocked checkpoints. Keep the original W07 dependencies for starting the
harness. Full AC05 needs the integrated steps. Preserve static, simulated and
actual execution evidence as separate outcomes.
