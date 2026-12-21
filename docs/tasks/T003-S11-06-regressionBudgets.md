# T003-S11-W06 — Regression budgets

- Work package ID: `T003-S11-W06`
- Milestone: `T003-S11`
- Revision: 2
- Latest amendment: [2026-12-21](#revision-2--end-to-end-read-latency-and-context-quality) against `ab176ebd`.
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S11-W05; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC11`.

## Goal

Derive regression budgets from measured benchmarks and add a stable gate.

## Scope and contracts

- Primary files: `benchmarks, CI`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. variance calibration and a controlled slow or oversized negative case.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: variance calibration and a controlled slow or oversized negative case.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S11-W06-AC01:** Document the baseline and tolerance and detect real regressions without a brittle absolute threshold.
- **T003-S11-W06-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S11-W06-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S11-W06-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s11-06-regression-budgets`.
- Open a separate PR against the verified target. Link this file, `T003-S11`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.

## Revision 2 — End-to-end read latency and context quality

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Apply the [shared handoff](48_completeImplementationHandoff.md#real-project-audit-handoff)
under this package's existing dependencies and branch.

Instrument the existing benchmark harness. Keep T043's relative 25% view
budget independent from the following pilot target. T047-S18 owns read
behavior and T047-S17 owns payload size.

**T003-S11-W06-AC05.** On a declared reference host using the pinned Spring
Kafka tree, publish CPU, memory, filesystem, interpreter, tool versions,
scope, worker state, index size and competing load. Separate cold scan, warm
query, no-op update, one-file update, fresh scan of that mutation, and feature
preparation. Run three warm-ups then at least 30 separate CLI invocations of
`kgmaker query KafkaTemplate --limit 6` with freshness enabled, measuring
process start to exit. Report raw samples, p50, nearest-rank p95, peak memory,
stages and fallbacks. Target warm p95 at most 2 s on that host. A result from
loading an unchecked saved graph is a diagnostic only.

Record precision@5 and required caller/test coverage for both code queries,
actual payload estimates and omitted evidence. Fail the pilot on stale success,
parity loss, a missed mandatory hit or a breached calibrated target. Test the
scorer with a slow tail, a fast wrong answer, a changed host, one failed run,
a missing sample and an exact threshold. Report other hosts separately.
Never discard outliers or silently update a baseline after a regression.
