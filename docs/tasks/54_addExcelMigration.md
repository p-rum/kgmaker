# T054 — Excel analysis and Kotlin/JVM migration

- Task ID: T054
- Revision: 2
- Date: 2026-11-25
- Status: SPECIFICATION
- Baseline: `1e782a119e5ae54d22bfc8d7c22c565ed651815a`
- Depends on: T003-S09-W01 and T003-S09-W02 for formula references and legacy XLS diagnostics. The target project administrator handles Jira import.

## Requirements and acceptance

### T054-S01 — Static analysis

- Depends on: T003-S09-W01 and T003-S09-W02.

**T054-R01** Provide standalone `kgmaker excel` analysis for XLSX and VBA in XLSM and BIFF8 XLS. Support an explicit multi-workbook manifest, source fingerprints, evidence locations and diagnostics for unsupported constructs.

**AC01** Use real files across all three formats to demonstrate structure, VBA events, calls, writes, formulas and external reads. Link VML buttons with both `<br></br>` and `<br/>` to VBA procedures.

**AC02** Diagnose encrypted, invalid, renamed and oversized files. Hash the original workbook with SHA-256, preserve its bytes and avoid macros and network access.

### T054-S02 — Kotlin/JVM plan

- Depends on: T054-S01.

**T054-R02** Prepare Copilot inputs and a verifiable Kotlin/JVM plan with ordered tasks, acceptance criteria, tests, traceability and coverage.

**AC03** Require evidence for each step and demonstrate coverage. Reject cycles, unknown citations, uncovered subjects and changed files before publication.

### T054-S03 — Jira Cloud CSV

- Depends on: T054-S02.

**T054-R03** Use a declarative `jira-task` template for manual CSV import into an existing Jira Cloud project. Include standard and custom fields, parent links and dependencies.

**AC04** Test UTF-8, descriptions, hierarchy, dependency direction and custom fields. Manually verify the same issue types, relationships and values in a designated Jira Cloud test project.

### T054-S04 — Worker distribution

- Depends on: T054-S01 – T054-S03.

**T054-R04** Isolate the optional Java worker and pin its dependencies. Retain the graph and workbook parser used by existing commands.

**AC05** Test the installed wheel with Java 17 on Linux and Windows. Check missing Java, scan and feature regressions, the full suite and diff hygiene.

## Limits and completion

See the [CLI guide](../excel-migration.md) for the v1 manifest, inventory, packet, plan, CSV fields and limits. Downstream implementation tasks establish Kotlin parity. Static coverage is limited to subsets of VBA, BIFF8 and OOXML. Broader formula support, XLM, binary XLSB, encrypted files, COM and form designers require further work. KGMAKER uses standalone versioned documents without connecting to Jira or migrating the graph store.

Link the guide, status matrix, test evidence and English change note for each step. Submit the PR for review and record actual Jira Cloud and Windows verification results.
