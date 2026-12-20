# T059 — Add Kotlin concurrency skill
Revision: 1
Date: 2026-12-04
Status: SPECIFICATION
Baseline: 68f66118503e1e5acfb2d70dc031752b4e0bb36d
- Depends on: T046-S01, T046-S02, T046-S03, T046-S04, T050-S01, T050-S02, T053-S01, T053-S02, T053-S03, T053-S04.

These steps cover [T050](50_addTargetProjectSkills.md) and [T053](53_manageProjectInstallation.md) including T046 test generation prerequisites.
[T052 dependency evidence](../production-analysis-progress.md#závislosti-skillů-t057-až-t059) ·
[Change record](../changes/280_declareTargetSkillCompletionDependencies.md).

## Scope

- T059-R01 — Install a host-neutral skill covering design, implementation and review of thread safety, synchronous and asynchronous operations, coroutine lifecycle, JVM memory model, Spring MVC and WebFlux, executors, transactions, Kafka and pod coordination.
- T059-R02 — Ground findings in source and explain the invariant, interleaving, fix, tradeoffs and verification. Preserve behavior and ADRs.
- T059-R03 — Support init and upgrade, template parity and protection of user edits.

Exclude a runtime analyzer, target code changes, new dependencies, automatic execution of tests and production operations.

## T059-S01

Add SKILL.md and 3 references to SKILL_FILES and managed copies.
Use existing graph, feature, review and delivery workflows within granted permissions.

## T059-S02

Extend installation tests, README, relevant guides, workflow documentation and verification records. Keep the existing installer.

## Acceptance

- T059-AC01 — A clean installation creates 4 files matching the templates with working local references.
- T059-AC02 — Upgrading an older catalog adds all 4 files and protects local edits.
- T059-AC03 — In a synthetic Kotlin/Spring project, identify volatile increments, compound map updates, coroutine interleavings, blocking event loops, async self-invocation, transaction boundaries, Kafka offset races and stale leaders. Separate defects from unproven risks and propose alternatives and reproducible tests without unauthorized implementation. Avoid unnecessary parallelism for safe synchronous code.

## Verification and completion

Run `python -m pytest -q tests/test_skills.py tests/test_installation.py tests/test_installation_distribution.py`.
Check parity and documentation and obtain independent review. AC03 requires a separate host scenario.
No database migration or new dependencies. Roll back with the standard installer and package version.
Record unavailable checks as NOT_RUN.
