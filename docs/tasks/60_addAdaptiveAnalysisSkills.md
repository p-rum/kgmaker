# T060 — Adaptive analysis skills

- Task ID: T060
- Revision: 2
- Date: 2026-12-13
- Status: SPECIFICATION
- Baseline: fa6679ead13d16f0ac26219717372b2468c210bc (revision 1 used 67540f7a4f2e8ec7e1bd214b514db4cea59442ee)
- Branch: feat/t060-adaptive-analysis-skills

Use the local catalog and installation from [T050](50_addTargetProjectSkills.md)
([#98](https://github.com/p-rum/kgmaker/pull/98)), upgrade and file protection
from [T053](53_manageProjectInstallation.md) ([#154](https://github.com/p-rum/kgmaker/pull/154))
and technical analysis and handoff from [T058](58_addTaskAnalysisSkill.md)
([#218](https://github.com/p-rum/kgmaker/pull/218)). Host reload and discovery
require separate verification.

## Scope

Provide ten standalone SKILL.md files in `examples/rovo/skills`, corresponding
Python templates for target `.agents/skills` and a read-only local projection of a
versioned JSON snapshot. Exclude new storage, network integration, MCP, automatic
approval, feature or trace contract changes and runtime orchestration.

- T060-R01 / S01 — Provide portable instructions for adaptive checks, requirements,
  business value, discovery, evidence, licenses, decisions, readiness and review.
  Preserve user files through existing init and upgrade.
- T060-R02 / S02 — Export version 1 JSON using kgmaker-rovo-handoff. Locally
  validate IDs, types, references, cycles and transitive dependencies and evidence.
  External truth remains unverified.
- T060-R03 / S03 — Document limits and test the delivered workflow.

## Acceptance

- T060-AC01 — Install 19 target skill entry points and verify template parity and
  upgrade of each new skill without overwriting user edits.
- T060-AC02 — Read without mutation. Retain required evidence and dependencies
  when focusing. Reject unsupported versions, duplicates, cycles, dangling
  references and approvals without provenance. Keep independent packages unblocked.
  Accept regular UTF-8 files up to 8 MiB and 50,000 explicit references overall.
  Limit projections to 100,000 blocker ID transfers and 16 MiB UTF-8 output.
  Return 2 without partial output on overflow.
- T060-AC03 — Pilot Rovo and the local host on a synthetic FX scenario without
  hindsight, a simple bug without excessive process and a scope change. Check
  JSON and guard against false approvals.

Run `python -m pytest -q tests/test_skills.py tests/test_rovo_handoff.py tests/test_installation.py tests/test_installation_distribution.py`.
Verify portable copies and actual CLI invocation from a clean wheel. Record host
pilot results separately, using NOT_RUN when Rovo is unavailable. Reuse existing
upgrade behavior without snapshot migration. Submit a reviewable PR, documentation
and real results. Automated feature and trace integration requires a separate task.
