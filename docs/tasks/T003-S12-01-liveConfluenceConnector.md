# T003-S12-W01 — Live Confluence connector

- Work package ID: `T003-S12-W01`
- Milestone: `T003-S12`
- Revision: 2
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S09-W04 and the completed offline boundary T003-S12; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC12`.

## Goal

Implement a live adapter on the existing boundary once host, API and authentication contracts are available.

### Revision 2 (2026-10-26)

The user deferred live verification and requested configurable parameters.
This revision supplies offline host, API variant, sandbox space and environment
references for authentication. Validation neither creates a live adapter nor
publishes data. The live adapter and integration run are deferred (NOT_RUN).
Configuration and environment presence alone cannot prove integration.
Keep the existing pull, approval and publication boundary.

## Scope and contracts

- Primary files: `src/kgmaker/confluence.py, src/kgmaker/confluence_sync.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. approved sandbox contract test, optimistic concurrency and stale approval.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: approved sandbox contract test, optimistic concurrency and stale approval.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S12-W01-AC01:** Claim live support only after actual integration. Without a contract retain BLOCKED or NOT_RUN and working offline behavior.
- **T003-S12-W01-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S12-W01-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S12-W01-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.
- **T003-S12-W01-AC05 (revision 2):** Configure host, API, sandbox and authentication references only under `documentation.confluence.connection`. Validate deterministically with `kgmaker confluence config` without network, subprocesses or store mutation. Absent settings remain disabled/NOT_RUN. Reject ambiguous or invalid inputs without revealing credentials.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s12-01-live-confluence-connector`.
- Open a separate PR against the verified target. Link this file, `T003-S12`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.
