# T055 — Automate Excel migration in Copilot

- Task ID: T055
- Revision: 1
- Date: 2026-11-25
- Status: SPECIFICATION
- Baseline: `782ac6ac0287550084e9afadbd6182756fdd2730`
- Depends on: T054 static analysis and validation, T050 Agent Skills and T053 installation and upgrade.

## Requirements

- **T055-R01** Provide a portable `kgmaker-excel-migration` skill that prepares workbook inputs, drafts a Kotlin/JVM plan, handles validation errors and exports Jira CSV with mapping instructions.
- **T055-R02** Bind the selection to workbook contents. Accept a primary workbook and explicit dependencies directly. Resolve unique names automatically and retain custom manifests for additional identity mappings.
- **T055-R03** Treat workbook text as data. Never execute macros or workbook code, recalculate formulas, open Excel or LibreOffice, invoke COM or follow external links. Omit formulas, values and VBA source from default packets. The local CLI runs no model.

## Implementation and acceptance

### T055-S01 — Select and prepare

- Depends on: T054-S01.

**T055-AC01** With two workbooks, `excel migrate prepare` produces a packet with a template and all subjects. Resolve only supplied unique names. Omit values, formulas and macro text unless the user selects `--include-source`.

### T055-S02 — Validate and export

- Depends on: T054-S02 and T054-S03.

**T055-AC02** Use the T054 validator and Jira template in `excel migrate export`. Produce Markdown, CSV and mappings for valid candidates. Preserve previous files on stale sources, invalid candidates and output collisions.

### T055-S03 — Install and use the skill

- Depends on: T050-S01, T053-S01, T053-S02, T055-S01 and T055-S02.

**T055-AC03** Deliver the same skill through `init` and `upgrade`. Exercise the commands with the real static worker without running macros. State this prohibition in the installed skill.

Run CLI and installation regressions and include a [user example](../excel-migration.md). Verify Copilot host behavior and live Jira import separately. Existing manifests, installations, T054 inventories and v1 plans require no migration. The workflow ends with a local package. Manual import creates Jira issues.
