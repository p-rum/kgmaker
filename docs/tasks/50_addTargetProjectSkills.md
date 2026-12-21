# T050 — Target project skills

- Task ID: T050
- Revision: 2
- Date: 2026-11-24
- Status: SPECIFICATION
- Baseline: `193c89b4d461047fd3330fd74892c5830ba8ac81`
- Depends on: existing `init`, semantic, feature and data-check commands and T046 test generation contracts. [T049](49_separateTargetAgents.md) has separate acceptance criteria.
- Branch: `feat/t050-target-project-skills`.

## Scope

Install independent Agent Skills for context, semantic relationships, requirements analysis, data audits and test design. These five skills describe the original T050 scope. Use existing tools, distinguish static findings from runtime evidence and keep KGMAKER development governance out of target projects. Discovery depends on the host. Support opening `SKILL.md` manually without registration or delegation.

Exclude changes to existing Copilot and Junie roles, a profile wizard, T049 migration, shell enforcement, automatic builds, dependency installation, Git writes, new model APIs and graph, store or packet schema changes.

| ID | Requirement |
|---|---|
| T050-R01 | Declare installed paths and Python templates explicitly in `src/kgmaker/skills.py`. Include resources in installed wheels. |
| T050-R02 | Give each skill a distinct name and description, working relative references and current CLI examples. Respect target rules and permissions independently. |
| T050-R03 | Install into `.agents/skills/` through `init`. Preserve existing content on ordinary reruns. Reject invalid or symlinked new paths before any init writes. Keep installation out of `scan`. |
| T050-R04 | Match templates in temporary targets. Keep skills inactive in the development checkout under T049-S08. Leave the user-deleted legacy `.agents/skills/kgmaker` absent. Document delivery and verification separately. |

## Steps

### T050-S01 — Distribution and installation

- Depends on: T046-S03 and T046-S04.

Provide templates, instructions and managed target copies for five workflows, CLI preflight checks, README and guide. Cover T050-AC01 through T050-AC03.

### T050-S02 — Verify target skills

- Depends on: T050-S01.

Test file protection and parity, check the wheel outside the checkout, validate skills and update the change note, matrix and acceptance inventory. Cover T050-AC01 through T050-AC05.

For `kgmaker-context`, verify local `query` navigation, exact ID lookup in the stored graph and `impact --entity` within the same scope. For workspaces, read IDs from `query --workspace`. See the [guide](../agent-skills.md#entity-ids-for-impact) and [record](../changes/281_guideContextSkillEntityLookup.md).

## Acceptance

- **T050-AC01** Compare every declared skill and reference byte for byte with templates after init in an empty target and from a standalone wheel.
- **T050-AC02** Preserve content and modification times on repeat init. Retain user edits, unrelated skills and instructions. Only explicit `--force` may restore declared templates.
- **T050-AC03** Reject symlinked outputs or parents and file/directory mismatches with nonzero status. Leave both target and external paths unchanged even with `--force`. Verify that `scan` installs no skills.
- **T050-AC04** Run `skill-creator/scripts/quick_validate.py` on all five skills, check references and compare commands against the parser. Exercise context, semantic, feature, data-check and testgen locally. Host model behavior requires separate verification.
- **T050-AC05** Record baseline, files, compatibility, checks and limits in English per step. Link the change from README, capability and CLI guidance, matrix and inventory. Mark unavailable hosts NOT_RUN.

## Migration and completion

Keep `init(root, force=False)` and CLI compatibility without data migration. Users reconcile edited files with new templates. Run regressions, skill validation, a wheel smoke test and `git diff --check`. Record skipped checks. Recheck numbering before publication. The original registry, main and PRs #4 and #97 reserved change116 for #97 and assigned change117 to T050.

Verify automatic discovery and response quality on each host. Instructions alone cannot enforce a sandbox. The original preflight excludes atomic rollback of other legacy init outputs and concurrent path changes. T049 covers broader migration and profile isolation.
