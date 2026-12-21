# Developing KGMAKER

Read this file, [.github/copilot-instructions.md](.github/copilot-instructions.md),
the [task registry](docs/tasks/README.md) and the applicable specification before editing.
Use English for all documentation, including change notes. Source and tests establish
current behavior. Specifications describe goals. A passing fixture does not establish
support for arbitrary production projects. Check the source, callers, tests, task
and Git diff directly with ordinary tools such as `rg` before substantial changes.

## Keep development separate from target projects

Under [T049-S08](docs/tasks/49_separateTargetAgents.md) (2026-11-24), do not use
KGMAKER to index or manage this checkout. This supersedes older instructions in
tasks, notes, profiles and skills. Do not run init, scan, status/check, query,
semantic, memory, feature, testgen, trace, task, workflow or completion here as
development tools. Do not generate a graph, patches or workflow state here.
Ignore historical local state. Never restore self-use hooks, active skills,
target agents or tracked `.kgmaker/` files from old branches. Keep distributed
templates in `src/kgmaker/`. Test the CLI and API in isolated fixtures or temporary
target projects. Use native host agents and T045 review directly. Record work,
checks and review in the task, change note and PR.

## Names and identifiers

1. Register a new specification or explicitly extend an existing one for each
   feature or extension. Use `docs/tasks/<N>_<shortName>.md`, for example
   `4_addSpringResolution.md`. N is positive without leading zeros. Use ASCII
   lowerCamelCase. Preserve the published T005–T044 exception in the registry.
2. Use at least three digits for task IDs (`T004`). Use `T004-S01`, `T004-R01`
   and `T004-AC01` for steps, requirements and acceptance criteria. State
   dependencies explicitly. Do not start parallel A/M/P sequences.
3. Check the registry, target branch and open PRs for the next maximum plus one.
   Repeat before publication. Never recycle numbers, fill gaps, overwrite other
   tasks or renumber published IDs. Revise a task in place.
4. Include ID, revision, date, SPECIFICATION status, baseline, dependencies,
   scope and exclusions, modules and contracts, steps, acceptance, verification,
   migration impact, definition of done and limitations. Update the registry.
5. Every implementation or documentation PR needs an English
   `docs/changes/<N>_<shortPrName>.md` such as `3_unifyImplementationTasks.md`.
   Apply the same collision checks independently of tasks and PR numbers.
6. Preserve historical notes. When moving a specification leave a compatibility
   page, update active links and keep the milestone mapping. Do not rename runtime
   analysis IDs, packets, revisions or user-facing functions to match task IDs.

## Evidence and implementation

Reuse the existing model, store, Flyway, workspace and availability components.
Keep SOURCE_ONLY, compiler resolution, framework inference, build/test and
observed runtime or data availability distinct. Never promote confidence by relabeling.
Scan, hooks, feature analysis and data checks must not run projects, install
packages, migrate schemas or contact databases. Builds require explicit consent
bound to the actual inputs. Preserve content-validated compiler contexts on
scan and hook refresh and mark outdated contexts STALE. Check index and source
before inspection. Do not refresh solely to read compiler data.

Keep installed instructions, Python templates and managed copies consistent.
Protect user edits during init. Never apply `--force` automatically. Verify relevant
existing tests, no mutation on error and a clean diff. Report missing worker
toolchains as SKIP or blocked. Documentation changes need no tests that merely
repeat the prose.

## Document each step before review

Record fixes, refactors, integrations and individual work packages separately,
even in a shared note. Give task/step/acceptance IDs, base SHA, problem, actual
changes and paths, compatibility, example, limitations, exact checks with
PASS/FAIL/SKIP/NOT_RUN results, omitted checks and remaining work. Avoid titles
that imply undelivered features.

Update the README, capability/API/CLI guides, examples, [status](docs/production-analysis-progress.md)
and affected [acceptance rows](docs/acceptance-inventory.md) in the same PR.
Update the registry for identity, revision, dependency or link changes. Link
each relevant surface or explain why it is unaffected. Preserve dated results
with SHAs and correct obsolete delivery claims. Separate delivery
(PLANNED/IN_PROGRESS/PR_OPEN/MERGED/DEFERRED/BLOCKED) from verification
(VERIFIED_IN_SCOPE/PARTIAL/NOT_RUN/FAIL). Before review compare commands,
arguments, schemas, variants and limitations with source and tests. Reject
missing records and documentation that contradicts implementation.

## Review and merge

Submit a reviewable PR linking the task and note. Implementers must not merge.
Only the designated project `code_review` agent has standing authorization under
[T045 revision 2](docs/tasks/45_addCodeReviewAgent.md) after APPROVE on the
current head and completion of all gates. Other merges require explicit instruction.

The 2026-11-03 user revision supersedes older mandatory green GitHub CI rules.
Check acceptance, relevant local tests with real required toolchains, diff
hygiene, independent approval, dependencies, readiness and mergeability on the
current base and head. Report missing, unrun or billing-blocked CI as unverified.
Fix concrete CI failures. Missing mandatory evidence or a valid REQUEST_CHANGES
blocks merging. Keep workflows and tests. Respect server rules without bypass.
Recheck both SHAs, use `expected_head_sha`, then verify merged status, merge
commit and target branch.

Review the whole flow against the task, ADRs, original and current code,
callers, tests and contracts. Search by purpose and symbol. Verify graph leads
against source. Check contract compatibility, domain meaning and lifecycle.
For each significant change explain its purpose, effect, owner, requirement and
what removal would change. Look for ignored results, redundant conditions,
I/O, mappings, synchronization, speculative abstractions and unrelated work.
Consider simpler designs preserving business rules, errors, transactions,
concurrency, security, audit and performance. Do not invent justifications.

Check semantic duplication, reuse of compatible methods and framework facilities,
local conventions, ownership, layering, cohesion, coupling and decomposition.
Avoid mechanical DRY/SOLID, line-count rules, merging coincidental similarities
or repeating antipatterns. Preserve behavior and scope. Report searched areas
and conclusions for both usefulness and consistency. Give file and line, purpose,
effect, evidence, related code, impact, alternative and priority for each finding.
Material defects block approval. Missing material context means BLOCKED.
Passing tests alone are insufficient.
