# T003-S07-W05 — Kafka retry DLT

- Work package ID: `T003-S07-W05`
- Milestone: `T003-S07`
- Revision: 2
- Date: 2026-11-03
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S07-W04; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC07`.

## Goal

Model retry, DLT and subscription boundaries for verified framework versions.

## Scope and contracts

- Primary files: `src/kgmaker/framework.py, src/kgmaker/flow.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. Spring Kafka versions with retryable topics and a custom error handler.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: Spring Kafka versions with retryable topics and a custom error handler.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S07-W05-AC01:** Label asynchronous and retry edges. Unsupported configuration cannot establish a definite execution path.
- **T003-S07-W05-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S07-W05-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S07-W05-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s07-05-kafka-retry-dlt`.
- Open a separate PR against the verified target. Link this file, `T003-S07`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.


## Revision 2 — explicit framework policy declarations

The original draft used Kafka revision 2 parent `19b0594795ac1f9167916178907b77bb0f070f51`.
Verify W04 approval and current main integration before readiness or merge.

Use actual Java and K1 listeners with an official Spring Kafka 3.3.2 annotation
resource and hash, literal RetryableTopic attempts, retryTopicSuffix and
dltTopicSuffix and one DltHandler sharing compiler owner, context and scope.
Inspect the actual capture before relying on nested annotations or defaults.
Use real 3.2.0 API resources as negative controls. K2 annotation capture remains UNKNOWN.

Mark declared policy FRAMEWORK_DERIVED with an asynchronous boundary. Execution
and delivery are NOT_OBSERVED. Activation and runtime or data availability are
UNKNOWN. A name cannot establish a synchronous call or runtime retry destination.
Custom errorHandler, containerFactory or template, SpEL, dynamic values, ambiguous
handlers and shadowed or unknown APIs remain UNKNOWN. Preserve listener IDs and W04
facts. Version rules and caches additively. Reuse kafka_code proof guards, model,
evidence, workspace and flow. No new store or resolver, build, application or broker.

AC01 requires real Java and K1 positives, a custom handler negative and both API
versions. AC02 preserves legacy inputs without policy and rejects unknown versions.
AC03 covers mutation of source, context, scope, owner, annotation, proof and API
hash, two groups and unsupported values. Do not promote evidence or mutate the
checkout or store. Offline paths perform no subprocess or network access.
AC04 records backend, API, rule and remaining uncertainty. Capture a failing case,
freeze source, run focused checks and one queued full suite with before/after
input receipts and independent review.
