# T058 — Add task analysis skill
Revision: 1
Date: 2026-12-04
Status: SPECIFICATION
Baseline: 68f66118503e1e5acfb2d70dc031752b4e0bb36d
- Depends on: T046-S01, T046-S02, T046-S03, T046-S04, T046-S05, T046-S06, T050-S01, T050-S02, T051-S01, T051-S02, T051-S03, T053-S01, T053-S02, T053-S03, T053-S04.

These steps cover [T050](50_addTargetProjectSkills.md), [T051](51_connectProjectWorkflows.md) and [T053](53_manageProjectInstallation.md) including all T046 dependencies required by T051.
[T052 dependency evidence](../production-analysis-progress.md#závislosti-skillů-t057-až-t059) ·
[Change record](../changes/280_declareTargetSkillCompletionDependencies.md).

## Scope

- T058-R01 — Install a host-neutral skill that preserves the original task, source evidence, alternatives, tradeoffs, recommendation and every question and answer. Turn unknown answers into blocking discovery tasks.
- T058-R02 — Optionally split work into independently deliverable packages with dependencies, readiness, acceptance, tests and documentation. Preserve existing workflow and feature contracts.
- T058-R03 — Support init and upgrade with template parity and protection of user edits.

Exclude a scheduler, new feature candidate schema, automatic implementation or publication and runtime enforcement of model behavior.

## T058-S01

Add SKILL.md and 2 references to SKILL_FILES and managed copies.
Include workflow.md and document-contract.md. Reuse feature, data audit, context and role contracts. Never mark unknown answers resolved.

## T058-S02

Extend installation tests, README, relevant guides, workflow documentation and verification records. Keep the existing installer.

## Acceptance

- T058-AC01 — A clean installation creates 3 files matching the templates with working local references.
- T058-AC02 — Upgrading an older catalog adds all 3 files and protects local edits.
- T058-AC03 — Use a synthetic request on a live host. Preserve original text and revisions of confirmed and unknown answers. Define actionable discovery blockers. Compare two real alternatives with benefits and drawbacks or explain the only available option. Give a conditional recommendation when blocked and independent packages with correct dependencies and acceptance. Cover a simple unsplit task, greenfield and contradictory answers. No unauthorized implementation.

## Verification and completion

Run `python -m pytest -q tests/test_skills.py tests/test_installation.py tests/test_installation_distribution.py`.
Check parity and documentation and obtain independent review. AC03 requires a separate host scenario.
No database migration or new dependencies. Roll back with the standard installer and package version.
Record unavailable checks as NOT_RUN.
