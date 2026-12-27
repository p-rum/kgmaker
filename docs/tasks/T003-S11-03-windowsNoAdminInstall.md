# T003-S11-W03 — Windows no admin install

- Work package ID: `T003-S11-W03`
- Milestone: `T003-S11`
- Revision: 2
- Latest amendment: [2026-12-21](#revision-2--windows-11-pilot-with-prepared-workers) against `ab176ebd`.
- Date: 2026-10-16
- Historical status on 2026-10-26: VERIFIED_IN_SCOPE / REVIEW_PENDING. This record alone does not establish a merge of PR #24.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S11-W01 and T003-S11-W02; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC11`.

## Goal

Document and verify Windows installation and prerequisites without administrator privileges.

## Scope and contracts

- Primary files: `packaging/CI/docs`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. Windows CI smoke tests with user paths containing spaces.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: Windows CI smoke tests with user paths containing spaces.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S11-W03-AC01:** Core and declared workers pass smoke checks. Identify unsupported prerequisites explicitly.
- **T003-S11-W03-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S11-W03-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S11-W03-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s11-03-windows-no-admin-install`.
- Open a separate PR against the verified target. Link this file, `T003-S11`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.


## Verification on 2026-10-26

Runtime/harness `d311231ed4e199ee0c19d9d5037ccfcdcdce199b`, base
`eff0d3d5d7620b017fe42a65a54f672af8068667`.
[Windows run40351407076/job121672139333](https://github.com/p-rum/kgmaker/actions/runs/40351407076/job/121672139333)
recorded **43 PASS / 2 scoped SKIP** in 50.23 seconds. All seven CI jobs succeeded.
The installed wheel smoke covered core, Java, Kotlin K1 and TypeScript on paths
with spaces under a verified non-admin token, including cleanup and no mutation
on failure. AC01–AC04 were VERIFIED_IN_SCOPE. The POSIX setup and unprepared
K2 artifact were skipped. This result excludes K2 and BUILD_EXECUTE on Windows.
Review and metadata checks were outstanding at this checkpoint. T003-S11 was
PARTIAL. See [change 40](../changes/40_supportWindowsUserInstall.md) and
[later Windows evidence](../windows-install.md).

## Revision 2 — Windows 11 pilot with prepared workers

2026-12-21 · SPECIFICATION · `ab176ebd186b88c44b57438ac61431f4f8370f20`.
Apply the [shared handoff](48_completeImplementationHandoff.md#real-project-audit-handoff)
under this package's existing dependencies and branch.

Extend the existing wheel smoke in `tests/windows/no_admin_smoke.ps1` and
`tests/test_windows_install.py`. Coordinate with T053 installation management
and T003-S03-W01 toolchain selection. Keep the historical Windows results scoped.

**T003-S11-W03-AC05.** On real Windows 11 under a standard user, start from
Python 3.14 and pip, no admin grant, uv, global PATH change or network at
installation time. Assemble a versioned offline wheelhouse and worker bundle
on a preparation host. Include a manifest with expected digests, prerequisites
and supported combinations. Check the bundle before use. Document a user-local
install, upgrade, rollback and removal in a path containing spaces and Unicode.

Exercise source-only scan without adding team files, then explicit team setup
in a separate fixture with an edited managed file. Preserve user edits. Print
detected and required JDK, Kotlin K1/K2, Node and TypeScript versions and a
next step for an absent or incompatible worker. Run prepared Java, Kotlin,
K2 and TypeScript probes separately. Test a corrupted artifact, unavailable
JDK, unsupported compiler, no network and an unwritable destination. Compare
file and environment snapshots on error. Keep unsupported Windows build execution
explicit and never substitute an imported report for an executed test.

Attach the sanitized command transcript, OS and tool versions, package hashes
and outcomes per worker. Linux tests alone cannot close this criterion.
Missing mandatory worker coverage leaves the pilot partial.

The offline implementation and current review checks are recorded in
[Change335](../changes/335_recordOfflinePilotReview.md). Native Windows 11
AC05 verification remains NOT_RUN; the open implementation is PARTIAL.
