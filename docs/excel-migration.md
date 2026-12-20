# Plan an Excel migration to Kotlin/JVM

Analyze explicitly supplied XLSM, BIFF8 XLS and XLSX files without Git or a
graph. This is static analysis. Macros never run. Treat workbook text as data.
Review unsupported formulas, external dependencies and uncertain paths before
using a plan.

## Prepare the worker

Use Java 17+ and a distribution containing the Excel worker. To build it from
the package checkout, use JDK 17+ and Maven with access to Maven Central.

```sh
mvn -B -ntp -C -f workers/excel/pom.xml package
python workers/excel/verify_distribution.py
python -m pip install --no-deps -e .
```

Build the wheel after preparing the worker. Packet generation, plan validation
and export can run without Java.

## Copilot workflow

Install or upgrade in a target project. Ask `$kgmaker-excel-migration` to plan
the migration of Invoices.xlsm with Rates.xlsx. Use redacted packets by default.
An expanded packet can disclose VBA, formulas, direct and cached values and
external identities. Obtain explicit consent for all of that content first.

For manual use, run prepare, have the host write `migration/candidate.json`,
then run export. Repeat `--dependency` for additional workbooks. Use a manifest
for ambiguous filenames or qualified links.

```sh
kgmaker excel migrate prepare --workbook Invoices.xlsm --dependency Rates.xlsx --out-dir migration

kgmaker excel migrate export --workbook Invoices.xlsm --dependency Rates.xlsx --out-dir migration
```

Inspect `behavior.md` and the result directory containing migration.md,
migration.csv and jira-mapping.json. Filter the behavior report to a sheet
that exists in the selected book.

```sh
kgmaker excel behavior --inventory migration/inventory.json --book main --sheet Results
```

<a id="funkce-a-tok-dat-v-sešitu"></a>

## Workbook behavior

XLSM and BIFF8 XLS can supply readable VBA source. XLSX supports static sheet and
formula analysis. The inventory includes supported A1 references, defined names,
OOXML tables, selected VBA calls, dates and control bindings. VML line-break
normalization occurs during reading and leaves the original byte hash intact.

Dynamic addresses, constructed Run arguments, Range aliases, LET or LAMBDA locals,
conditional compilation, XLM, ActiveX and external components can leave gaps.
The worker neither evaluates formulas nor follows workbook links to open files.
Unreadable dependencies produce PARTIAL. A malformed primary workbook or missing
worker prevents inventory creation.

<a id="podporovaný-rozsah"></a>

## Supported limits

Use at most 16 books per manifest, 32 MiB per book and 128 MiB total declared
sources. Per-book bounds include 2,000 ZIP entries, 64 MiB uncompressed content,
8 MiB per XML part, 100,000 cells and 4 MiB VBA text. The Java worker has a
512 MiB heap, 30 seconds and a 16 MiB response limit per book.

## Manifest and candidate

Adjust this app.json example to the actual files.

```json
{
  "schema_version": 1,
  "main": "invoice",
  "workbooks": [
    {"id": "invoice", "path": "invoice.xlsm"},
    {"id": "rates", "path": "rates/Rates.xlsx"}
  ],
  "links": [
    {"from": "invoice", "reference": "Rates.xlsx", "to": "rates"}
  ]
}
```

Use real book and entity IDs. The source-inclusive example requires approval.
Have the host author candidate.json before validation.

```sh
kgmaker excel analyze --manifest app.json --out inventory.json
kgmaker excel packet --inventory inventory.json > packet.json
kgmaker excel packet --inventory inventory.json --book invoice
kgmaker excel packet --inventory inventory.json --entity vba-procedure-ID --include-source
kgmaker excel plan validate --manifest app.json --inventory inventory.json --candidate candidate.json
kgmaker excel plan export --manifest app.json --inventory inventory.json --candidate candidate.json --out migration.md
```

## Jira Cloud

Review field mappings and the generated CSV before manual import. The CLI
does not submit issues to Jira.

```sh
kgmaker excel jira-template > jira-task.json
kgmaker excel plan export --manifest app.json --inventory inventory.json --candidate candidate.json --format jira-csv --jira-template jira-task.json --out migration.csv
```

Example template settings

```json
{
  "field": "Delivery team",
  "header": "Migration team",
  "type": "select",
  "source": "jira_fields.team",
  "required": true,
  "allowed_values": ["Migration", "Integration"]
}
```

See [behavior extraction](changes/177_extractExcelBehavior.md) and
[scope and condition corrections](changes/184_preserveScopedExcelBehavior.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/excel-migration.md)
