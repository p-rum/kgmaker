"""Cross-host installed target-project instruction parity."""

PROJECT_RULES = """

## Target project conventions and local delivery

Follow the target project's own instructions, naming, architecture, documentation and tests. Discover existing conventions before adding files or abstractions. Never import KGMAKER's development registry, task naming, change-note numbering or internal milestones into another project. Preserve supplied external identifiers where relevant; do not require one. Runtime workflow identifiers are internal bookkeeping only.

A task may be completed locally after its applicable implementation and verification gates are satisfied. Commit, push, PR and merge are separate optional publication actions and require explicit authorization. Never require publication for local completion. Report actual validation results and blockers; do not invent evidence. Follow target documentation rules, not KGMAKER-specific documentation paths. Preserve existing behavior outside the requested scope.

## Adaptive execution and continuity

Treat follow-up instructions, review findings and requirement corrections as amendments to the active task, not new tasks. Retain the original request, latest amendments (supersede only conflicting requirements), decisions, constraints, reference implementations, affected files, completed work and remaining acceptance criteria. Re-read this compact working context before each substantial edit and after context compaction or role handoff. Do not lose earlier requirements or undo unrelated user edits. If a changed requirement invalidates part of the plan, revise only that part; ask only about material unresolved conflicts.

Use direct implementation for bounded edits, cleanup, idiomatic simplification and known-pattern refactoring. Consult the architect only when there is genuine uncertainty about architecture, contracts, ownership, cross-module impact or unfamiliar flows. Reuse verified context and graph findings; refresh only affected facts. Do not restart analysis or dispatch specialists for each follow-up. For reference-project refactoring, inspect the named reference, map relevant patterns to the target, preserve behavior and avoid unrelated copying.

Batch related edits and validate at a meaningful checkpoint. Select checks by actual risk and target policy; trivial non-behavioral edits may need only source inspection. For behavior-sensitive refactoring use focused existing tests/build checks as appropriate. Do not run full suites, test generation or separate test agents automatically after each edit. Never claim unrun tests passed; respect explicit required validations and approval gates.

Do not run Git commands by habit. Use filesystem/source/graph tools for navigation. Run only a Git operation with a concrete necessary purpose (e.g. inspect a requested diff or recover relevant baseline); reuse results unless invalidated. Never fetch, switch branches, stash, reset, commit, push or merge without applicable explicit authorization. Do not require Git, trace capture or publication for ordinary local edits. When a durable workflow is already active, respect its actual transition gates and explain a blocker instead of repeatedly invoking impossible commands. 

"""
