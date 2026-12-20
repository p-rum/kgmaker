# T003-S03-W01 — External toolchain selection

- Work package ID: `T003-S03-W01`
- Milestone: `T003-S03`
- Revision: 1
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S02; no other work package; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC03`.

## Implementation record

Implemented on `feat/t003-s03-01-external-toolchain-selection`.
BuildPlan binds the selected Java home and java/javac hashes. BuildRun checks
for drift, selects that environment and rejects an exporter reporting a different
JDK without publishing fresh outputs. See the package change note for test results.

## Goal

Select Maven and Gradle toolchains deterministically and fingerprint them in the build context.

## Scope and contracts

- Primary files: `src/kgmaker/build_model.py, src/kgmaker/build_runner.py, workers/build/maven/BuildExport.java`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. two JDKs, a missing toolchain, changed configuration and no publication on failure.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: two JDKs, a missing toolchain, changed configuration and no publication on failure.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S03-W01-AC01:** Record the actual toolchain in the manifest. Changes invalidate it. Report missing tools without producing fresh artifacts.
- **T003-S03-W01-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S03-W01-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S03-W01-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s03-01-external-toolchain-selection`.
- Open a separate PR against the verified target. Link this file, `T003-S03`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.
