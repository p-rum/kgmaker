# Developing KGMAKER

Follow [AGENTS.md](../AGENTS.md), the [task registry](../docs/tasks/README.md)
and the applicable task. Inspect current source, callers, tests and Git directly.
Status records apply to the revisions they identify.

Use native development profiles in `.codex/agents` and GitHub PRs. Never index
this checkout with KGMAKER or use its semantic, memory, task, workflow or completion
features here. Keep target hooks, agents, skills and graphs out of this checkout.
This supersedes historical instructions. Test the product in isolated targets.

Write all documentation in English. Record each step, acceptance IDs, base SHA,
actual changes, commands and PASS/FAIL/SKIP/NOT_RUN results in an English change
note. Check compatibility, relevant tests and `git diff --check`. Preserve other
work. Report unavailable toolchains. Apply T045 and the usefulness, consistency
and reuse checks in AGENTS.md.

Keep the published T005–T044 names `docs/tasks/T-<NNN>_<kebab-case-slug>.md`
under the 2026-10-20 convention. Later tasks follow AGENTS.md. Change notes use
an independent `<N>_<lowerCamelCase>.md` sequence. Preserve IDs and history.
