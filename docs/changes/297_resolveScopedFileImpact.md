# Resolve scoped file impact — T047-S15

- Requirement: T047-R15; criterion: T047-AC15.
- Base: `3c496f26dcf68c7adcdd225c0c16ec785c4f9ed1` (PR #279 merged),
  initial implementation against `157f3bd98f4690ec8a0da33e7bfa601cc163012c`.
- Candidate product commits: `ad5f3aec985812a8f09385e920986ba6d204be0b`
  and `c8466fd06f544621c814816b4b91253c14b15a92`.
  Published candidate review base: `6ea6d014d67acd80074d7b2f392dd5debe0b540e` (#282).
- Delivery: IN_PROGRESS until independent T045 review and merge. The S01/S02
  prerequisites have merged partial evidence ([delivery inventory](../production-analysis-progress.md));
  their wider acceptance and S04/S09 remain their own owners.

## Problem and change

The structural scanner used `Path(...).as_posix()` on joined relative paths.
This preserves `..`, so the eight real Angular importers of `owner.service.ts`
were undetected. The local file impact CLI also ignored `--scope`/`--context`,
rejected JSON reports, and inspected only the saved graph's file/import and
name-based call edges. Bare TS/JS names could be misidentified by basename.

- `scanner.py` resolves lexical POSIX dot segments within indexed paths, rejects
  root escapes, selects unique extension/index matches in the importing scope,
  retains import occurrence line/provenance, and reports unresolved/ambiguous
  relative matches. Bare TS/JS module names without a matching compiler fact
  cannot create guessed links. Every bare module occurrence is an explicit
  SOURCE_ONLY compiler-required diagnostic, with path, line and redacted
  specifier; a coincidental filename is not needed to report the gap.
  Workspace cache keys include the updated import resolver version so an
  older structural capture cannot supply obsolete paths.
- Review correction: the previously broadened side-effect import regex could
  create false import dependents from comments and quoted examples. A bounded
  JS/TS lexical token scan now ignores comments, ordinary string contents,
  template literals and their nested interpolation, and regex literals in
  expression-start contexts. Only supported literal module forms produce
  import candidates, retaining the original specifier location. Member methods
  named `import` or `require` and computed arguments cannot supply a literal
  dependency. This is still not a full JS/TS parser; contextual syntax and
  interpolated code require compiler evidence. The scanner remains offline
  and dependency-free.
- `file_impact.py` receives the current snapshot, selects scope and compiler
  context, and traverses the incoming file relations in breadth-first order.
  Each result retains distinct import, alias and call support; location and
  evidence references identify the original graph fact. Current TS compiler
  captures include dependency and configuration inputs not in the structural
  graph. The provider verifies those captured inputs offline; compiler support
  checks exact symbol/call-site edges and proof hashes before including links.
  Only actual selected indexed file endpoints enter traversal, not dependencies
  such as `node_modules`. Unresolved calls and unbound JS name matches cannot
  create incoming edges. Existing non-JS name-based candidates remain labelled.
- `cli.py` reuses a current structural scan and `retain_compiler_layer`, without
  replaying Flyway or invoking workers. File JSON and scope/context selectors
  now work. `workspace_cli.py` accepts the same file projection with exact
  `@repo/path` keys and retains its prior entity mode. The shared workspace
  snapshot continues to validate its input closure. `inspection.py` keeps tagged
  source-pattern import gaps in graph diagnostics without treating them as actual
  unresolved compiler facts or downgrading compiler coverage solely for a bare
  specifier already resolved by the selected compiler configuration.

No new graph/store schema, runtime assertion, worker invocation on read, or
replacement for evidence-only dependency planning. Legacy local text, default
scope `all`, and the entity/evidence-only modes are preserved. Multiple active
compiler variants require explicit selection; explicit stale/unknown variants
fail closed. Relative module resolution is bounded to source patterns with
exact path candidates, not a general compiler resolver. Compiler alias facts
can refer to declarations through re-exports, not necessarily direct module
imports. The complete compiler input authority and actual selected source file
membership are separate. See [usage and limitations](../production-scope.md#scoped-file-impact).

## Verification

Environment: Linux, Python 3.12.16, Node v24.24.0, npm 11.21.3; pinned TS worker
5.7.3 installed explicitly with `npm ci --ignore-scripts --no-audit --no-fund`.
All KGMAKER commands ran against disposable external target copies, not this
checkout. No target build, test, database, or runtime application was executed.

### Reproduce and accept T047-AC15 on the audit fixture

Use [Spring Petclinic Angular `6e7439f6e2b8969f7535d7ac86a2b4ba811e731b`](https://github.com/spring-petclinic/spring-petclinic-angular/tree/6e7439f6e2b8969f7535d7ac86a2b4ba811e731b).
Install the fixture's lockfile dependencies explicitly; no install scripts were
run. A hand-written oracle (not generated from KGMAKER output) follows.

```bash
kgmaker scan --root "$TARGET" --no-docs
kgmaker impact --root "$TARGET" --scope production --format json \
  src/app/owners/owner.service.ts > source-impact.json
kgmaker inspect frontend --root "$TARGET" --tsconfig src/tsconfig.app.json --ui-framework angular
kgmaker impact --root "$TARGET" --scope production --format json \
  src/app/owners/owner.service.ts > compiler-impact.json
# Select the exact line-48 compiler support's target_id from compiler-impact.json.
kgmaker callgraph callers --root "$TARGET" --scope production --symbol "$SYMBOL_ID" > callers.json
```

Before the fix, the pinned `scan` indexed 233 files; text `impact` returned no
dependent files. Source-only corrected impact lists these eight direct importers:

- `src/app/owners/owner-add/owner-add.component.ts`
- `src/app/owners/owner-detail/owner-detail.component.ts`
- `src/app/owners/owner-edit/owner-edit.component.ts`
- `src/app/owners/owner-list/owner-list.component.ts`
- `src/app/pets/pet-add/pet-add.component.ts`
- `src/app/pets/pet-edit/pet-edit.component.ts`
- `src/app/visits/visit-add/visit-add.component.ts`
- `src/app/visits/visit-edit/visit-edit.component.ts`

Count exact direct importers from `impacted[*].supports[*]` where `relation`
is `import` and `target_path` is `src/app/owners/owner.service.ts`; compare
`source_path` as a set to the list above. There are also six transitive files
(14 total) in the source report. The source report explicitly identifies
`COMPILER_CONTEXT_UNAVAILABLE`. With current compiler evidence, the source
list remains intact, and `searchOwners` is linked to the owner list component
at line 48 with `SYMBOL_RESOLVED` call-site proof. Compare `target_id` to
`callers.json.symbol` and the support's `source_id`, `call_site` and set of
`evidence_ids` to the corresponding caller entry.

### Acceptance-to-test mapping

| Scope | Checks |
|---|---|
| T047-R15/AC15 resolver | `test_scoped_relative_import_resolution_and_gap_locations`: dots, extension, index, conflicting index/extension, unbound alias, missing module, case, root escape and occurrence locators. |
| T047-R15/AC15 CLI | `test_file_impact_scope_cycles_rename_and_render_parity`: deterministic direct/transitive results, cycles, test scope, rename before/after refresh, text/JSON parity, no fictitious HTTP receiver and unchanged graph bytes. |
| T047-R15/AC15 workspace | `test_file_impact_workspace_repository_identity`: identical basenames independently qualified. |
| T047-R15/AC15 compiler | `test_file_impact_configured_alias_and_compiler_caller`: actual TS inspection with conflicting configuration variants, exact selected alias, callgraph parity, unresolved HTTP receiver, stale context. |
| T047-R15/AC15 review regression | `test_javascript_imports_require_code_tokens_and_keep_specifier_lines` and the extended public impact case: true side-effect and multiline/from/re-export/dynamic/require imports, comment/string/template decoys, nested templates, member/computed non-imports, and per-specifier bare-module boundaries. |
| Existing contracts | `test_scanner.py`, `test_production_scope.py`, `test_graph_publication_concurrency.py`, `test_workspace.py`, `test_graph_provider.py`, `test_reverse_dependency_index.py` cover legacy text, unchanged entity/evidence modes, current/invalid compiler contexts and non-mutating reads. |

Initial local focused checks: `PYTHONPATH=src python -m pytest -q
 tests/test_scanner.py tests/test_production_scope.py`: 56 PASS, exit 0.
Broader selection `PYTHONPATH=src python -m pytest -q tests/test_scanner.py
 tests/test_production_scope.py tests/test_graph_publication_concurrency.py
 tests/test_workspace.py tests/test_graph_provider.py tests/test_reverse_dependency_index.py`:
405 PASS, 39 SKIP (optional native toolchains), exit 0 in 84.84s, before the final
resolver/cache and inspection-status refinements. The first broad attempt caught
an actual file-navigation regression caused by unnecessary Flyway projection;
the corrected reader uses the structural scanner plus existing compiler retention,
and the focused Flyway regressions then passed.

The full-suite attempt before the final status correction also exposed a valid
configured alias wrongly downgrading compiler coverage. On product commit
`c8466fd`, `PYTHONPATH=src python -m pytest -q
 tests/test_tsconfig_freshness.py::test_unrelated_config_change_between_requests_does_not_abort_selected_inspection
 tests/test_production_scope.py::test_file_impact_configured_alias_and_compiler_caller`
returned 2 PASS, exit 0 in 23.53s. Source-only gap records remain visible.

On `ad5f3ae`, `python -m pip wheel --no-deps --no-build-isolation .`, installation
into a fresh venv, and the pinned fixture steps above against a clean copy all
passed. Both source and compiler reports had exactly the eight direct importers
(14 impacted each), no test files, the source context gap, and exact line-48
symbol/caller/call-site/evidence agreement. Compiler inspection returned exit 0
and PARTIAL (322 diagnostics). No runtime or general Angular completeness claim.
The PR #282 review regression cases failed against its original source tree:
`test_javascript_imports_require_code_tokens_and_keep_specifier_lines` and the
extended public `test_file_impact_scope_cycles_rename_and_render_parity` both
reported fabricated dependents (2 FAIL). The first correction passed these
cases, the actual alternate compiler alias case and unrelated-config
inspection status regression (4 PASS, 21.01s). Final candidate full suite and
fresh pinned-wheel evidence are recorded below after the exact source checks.
Independent review of the corrected head and server CI remain pending.

## Limits and remaining work

Native TS worker compiler coverage on the Angular fixture is PARTIAL (322 reported
diagnostics in the initial source-checkout inspection, including unsupported or
unresolved facts). The line-48 caller's exact resolved proof is scoped positive
acceptance, not certification of every component or Angular template. Source
imports are bounded path patterns and do not establish execution. This step does
not optimize large-repository read latency (T047-S18), negative-lookup refresh or
cross-contract propagation (T047-S04/S09). Integrated pilot and optional JVM,
Windows and deployment combinations require their owning steps. No missing
worker/toolchain check is presented as a PASS.
