# T057 — Add FX architecture skill
Revision: 1
Date: 2026-12-04
Status: SPECIFICATION
Baseline: 68f66118503e1e5acfb2d70dc031752b4e0bb36d
- Depends on: T046-S01, T046-S02, T046-S03, T046-S04, T050-S01, T050-S02, T053-S01, T053-S02, T053-S03, T053-S04.

These steps cover [T050](50_addTargetProjectSkills.md) and [T053](53_manageProjectInstallation.md) including T046 test generation prerequisites.
[T052 dependency evidence](../production-analysis-progress.md#závislosti-skillů-t057-až-t059) ·
[Change record](../changes/280_declareTargetSkillCompletionDependencies.md).

## Scope

- T057-R01 — Install a host-neutral skill for evidence-based RTDS review, discovery and design of one FX rate sheet. Include host and port priority, failback, data quality, multiple pods, pricing, APIs and extensions.
- T057-R02 — Use the existing catalog and installation lifecycle. Keep managed copies synchronized and protect user edits.

Exclude a runtime RTDS client, bank code changes, new CLI commands, production connections and Czech National Bank implementation.

## T057-S01

Add SKILL.md and 4 references to SKILL_FILES and managed copies.
Keep the existing installer and target project rules.

## T057-S02

Extend installation tests, README, relevant guides, workflow documentation and verification records. Keep the existing installer.

## Acceptance

- T057-AC01 — A clean installation creates 5 files matching the templates with working local references.
- T057-AC02 — Upgrading an older catalog adds all 5 files and protects local edits.
- T057-AC03 — In an authorized target, show audit evidence, ask about unknown endpoint behavior, and design one sheet with A/B/C failover and failback tests. Avoid premature generalization.

## Verification and completion

Run `python -m pytest -q tests/test_skills.py tests/test_installation.py tests/test_installation_distribution.py`.
Check parity and documentation and obtain independent review. AC03 requires a separate host scenario.
No database migration or new dependencies. Roll back with the standard installer and package version.
Record unavailable checks as NOT_RUN.
