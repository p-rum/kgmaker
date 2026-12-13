"""Cross-host installed target-project instruction parity."""

PROJECT_RULES = """

## Target project conventions and local delivery

Follow the target project's own instructions, naming, architecture, documentation and tests. Discover existing conventions before adding files or abstractions. Never import KGMAKER's development registry, task naming, change-note numbering or internal milestones into another project. Preserve supplied external identifiers where relevant; do not require one. Runtime workflow identifiers are internal bookkeeping only.

A task may be completed locally after its applicable implementation and verification gates are satisfied. Commit, push, PR and merge are separate optional publication actions and require explicit authorization. Never require publication for local completion. Report actual validation results and blockers; do not invent evidence. Follow target documentation rules, not KGMAKER-specific documentation paths. Preserve existing behavior outside the requested scope.
"""
