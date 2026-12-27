# T003-S10-W03 — Negative lookup invalidation

- Work package ID: `T003-S10-W03`
- Milestone: `T003-S10`
- Revision: 2
- Date: 2026-11-25
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S10-W02; shared requirements `T003-R01–R10`.
- Verified dependencies: T003-S10-W02.
- Parent acceptance: `T003-AC10`.
- Delivery evidence: [Change314](../changes/314_qualifyNegativeLookupScope.md); [actual merged receipt Change315](../changes/315_recordNegativeLookupMergeReceipt.md).

## Goal

Record scope dependencies for NOT_FOUND_IN_SCOPE and invalidate on source addition.
Before dispatch, W02 must be MERGED/VERIFIED_IN_SCOPE with selective writes verified under W02-AC01. A PARTIAL read-only report cannot satisfy this dependency.

## Scope and contracts

- Primary files: `src/kgmaker/store.py, src/kgmaker/scanner.py, src/kgmaker/graph_provider.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. an initially missing symbol supplied by a new file without changing the caller.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: an initially missing symbol supplied by a new file without changing the caller.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S10-W03-AC01:** Invalidate the negative conclusion. Normalized full and incremental graphs agree.
- **T003-S10-W03-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S10-W03-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S10-W03-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s10-03-negative-lookup-invalidation`.
- Open a separate PR against the verified target. Link this file, `T003-S10`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.
