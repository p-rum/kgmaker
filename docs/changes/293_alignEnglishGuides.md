# Align the English guides with the implementation

2026-12-20 · Baseline `84e4afd7d1da2bf8dcdd37f0e6c17719629c146e` · Documentation only

## User and developer guides

The README treated available architecture views as future work. Two compiler
examples used the nonexistent `inspect jvm` path. Use `kgmaker inspect code --help`.
The [guide index](../README.md) separates target workflows, static analysis,
runtime observations and historical delivery evidence. The [CLI reference](../cli-reference.md)
lists public parser paths. The shorter guides link to the original revision for
additional historical examples and test details.

Related specifications include T003-S11-W08, T044, T046, T049-S08, T050,
T051, T052, T053 and T060. No new product behavior or acceptance status is claimed.
The [delivery](../production-analysis-progress.md) and [acceptance](../acceptance-inventory.md)
introductions identify the historical scope. Existing rows remain unchanged.

## Agent instructions and task records

AGENTS.md, Copilot instructions, the development profiles and affected specifications
now require English change notes. Keep the existing task identifiers, filenames,
agent names, models, effort settings and branch assignments. The [registry](../tasks/README.md)
and [change index](README.md) distinguish specifications from delivery records.
The shared requirements, main acceptance criteria and later scope revisions in
the 60 T003 packages and 40 T004 subtasks have been translated. The English
principal specifications include T045, T046 and T050 through T060.
Translated task text changes content fingerprints. Refresh plans that used
older snapshots. No runtime, installed target templates or schemas changed.

## Verification

- PASS — `PYTHONPATH=src python -m pytest -q tests/test_{init,workflow,production_scope,installation,workflow_profiles,rovo_handoff,skills,completion,completion_handoff}.py`
  on Python 3.12.16 with pytest 9.2.0. 254 tests and 43 subtests passed.
  One third-party pytest plugin deprecation warning. Earlier attempts lacked
  pytest, a workbook fixture and an example profile. These prerequisites were
  restored before the successful run.
- PASS — Parsed 284 direct kgmaker examples in shell blocks with
  `kgmaker.cli.build_parser().parse_args`. Generated usage from 100 public
  leaf paths excluding the internal hook. This verifies syntax only.
- PASS — Compared `kgmaker.completion.plan` with jobs set to 32 on isolated
  copies of both task inventories. All 141 entries, dependencies, blockers,
  actions and dispatch order matched after excluding content fingerprints.
- PASS — Parsed 101 development profiles with tomllib and compared identity,
  model, reasoning effort, task paths and branch names with the baseline.
- PASS — Checked guide links against the repository tree, local headings,
  code fences and `git diff --check`.
- NOT_RUN — Full suite, external workers, live hosts, rendered diagrams,
  fresh-install walkthrough across all platforms and GitHub CI.
  T044-AC01 through AC03 remain outside this verification.

## Remaining translation work

Tasks T001–T004 and T047–T049, historical change
records, detailed acceptance and progress evidence and generated reports still
contain Czech. Preserve task IDs, dependencies, historical results, example
quotes and original revision references during further translation.
