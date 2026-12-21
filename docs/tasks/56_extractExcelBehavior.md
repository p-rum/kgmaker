# T056 — Describe Excel behavior and data flow

- Task ID: T056
- Revision: 1
- Date: 2026-11-25
- Status: SPECIFICATION
- Baseline: `0c834c8b2c06ca80d76f1aaf09f6f49b968e8aa3`
- Depends on: T054 static inventory and T055 migration preparation. The VML fix in PR #159 also handles previously rejected XLSM files containing paired `<br></br>` tags.

## Scope and requirements

- **T056-R01** Use the inventory to describe data sources, input events, formulas, VBA steps, cross-sheet links and possible displayed outputs. Attach an evidence ID and location to each item. Recognize `WEBSERVICE`, external workbook references, declared connections and common explicit VBA HTTP requests. Analyze formulas and local VBA flow statically.
- **T056-R02** Distinguish workbook facts, inferred flows and unresolved questions. Record alternative definitions and branches. Support large workbooks and preserve upstream paths when selecting a single sheet.
- **T056-R03** Generate `behavior.md` during `prepare` before drafting Jira issues. Also support reports from existing inventories. Require `--include-source` for exact expressions, values, VBA text and link identities. Read statically without external requests, recalculation, spreadsheet applications or macro execution.

## Steps and acceptance

### T056-S01 — Sources and evidence

- Depends on: T054-S01.

**T056-AC01** Trace three sources in a synthetic 15-sheet workbook, including an XLSX query table, across sheets to an output. Trace a supported VBA HTTP request through response reading, calculation and output.

### T056-S02 — Static flow inference

- Depends on: T056-S01.

**T056-AC02** Cite cells, modules and line numbers. Describe `IFERROR` and alternative assignments with conditions and inference limits. Keep ambiguous metadata and runtime outcomes unconfirmed.

### T056-S03 — Report preparation and skill handoff

- Depends on: T056-S02, T055-S01, T055-S02 and T055-S03.

**T056-AC03** Generate reports with local `prepare` and `behavior --sheet`, redacting source details by default. Continue validating inventories, Jira templates and exports. Use the report in the distributed Copilot skill to derive specific tasks and tests.

## Compatibility and completion

Extend existing `kgmaker.excel` inventory items with declared sources and operations. Preserve compatibility with plans, Jira CSV and older inventories. Verify exact results, complete dynamic or interprocedural VBA flow, form designers, Power Query results and live Jira import separately.

Use a synthetic multi-source test with the real worker, CLI and installation regressions, evidence of redaction and an English result record. See [Workbook behavior](../excel-migration.md#workbook-behavior).
