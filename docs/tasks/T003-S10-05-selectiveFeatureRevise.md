# T003-S10-W05 — Selective feature revise

- Work package ID: `T003-S10-W05`
- Milestone: `T003-S10`
- Revision: 2
- Latest amendment: [2026-12-21](#revision-2--selective-re-evaluation-after-a-decision) against `ab176ebd`.
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S10-W02 and T003-S10-W04; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC10`.

## Goal

Recompute dependent feature conclusions while preserving independent conclusions and audit history.

## Scope and contracts

- Primary files: `src/kgmaker/feature.py, src/kgmaker/analysis_validation.py, src/kgmaker/store.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. two independent conclusions, a relevant change and stale approval.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: two independent conclusions, a relevant change and stale approval.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S10-W05-AC01:** Change only the dependent conclusion and revision. Never transfer approval to a new hash.
- **T003-S10-W05-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S10-W05-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S10-W05-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s10-05-selective-feature-revise`.
- Open a separate PR against the verified target. Link this file, `T003-S10`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.

## Revision 2 — Selective re-evaluation after a decision

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Apply the [shared handoff](48_completeImplementationHandoff.md#real-project-audit-handoff)
under this package's existing dependencies and branch.

Extend `feature.revise` and `analysis_validation` using existing support links.
T051-S04 owns request history. This package consumes old and new requirement
bindings and owns the affected feature conclusions. First test against fixed
input snapshots. Integrate with T051-S05 when available.

**T003-S10-W05-AC05.** Create two independent criteria and one conclusion
depending on both. Change only the permitted quote age. Preserve the supported
formatting decision with its original source, reopen age validation and the
joint conclusion, and show each reason. Keep the prior packet, revision and
receipt inspectable. Reject a patch bound to the old packet. An unknown
dependency broadens invalidation and cannot silently preserve a conclusion.

In `tests/test_feature.py` and `tests/test_feature_fixture.py` cover a
rewording with unchanged evidence, a changed decision, revoked support, two
simultaneous revisions, missing lineage and rollback. Validate retained claims
against a fresh analysis oracle. Count retained and recomputed IDs. Check no
automatic model call, no automatic approval and no write on a rejected patch.

Current scoped implementation and actual product evidence: [Change330](../changes/330_implementSelectiveFeatureRevision.md), [AC05 verification row](../acceptance-inventory.md#real-project-audit-criteria). Delivery and scoped verification remain distinct. Actual merged receipt: [Change331](../changes/331_recordSelectiveFeatureRevisionMergeReceipt.md).
