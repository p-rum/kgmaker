# T045 — Project pull request reviewer

- Task ID: T045
- Revision: 3
- Date: 2026-12-08
- Status: SPECIFICATION
- Baseline: `b947fc3201161eacf71aaae050bcab0ba5f752eb`
- Original branch: `feat/impl`. Target revision at publication: `a39a24dde36ab104cf3d3f7dd07ef3a19f9d04cf`. T004–T044 were already assigned on `main`.
- Depends on: the T003 registry and 60 work package profiles. Each PR must meet its own specification and acceptance criteria.

## Scope

Use `.codex/agents/code-review.toml` to review the current diff, return findings to implementing agents and integrate approved changes safely. Reuse GitHub PRs and checks. The profile does not install or run the project. Exclude new stores, background daemons, parallel task catalogs and changes to `kgmaker task review`.

The specification defines a process. It cannot certify reviews, merges or T003 completion. Preserve branch protection and required tests. Never merge drafts or stale heads.

## Review and merge contract

- `T045-R01` Inspect the actual PR, current base and head SHAs, task, change note, source, tests, checks, dependencies and applicable reviews. Provide reproduction steps and priority for each finding.
- `T045-R02` Bind `APPROVE`, `REQUEST_CHANGES` or `BLOCKED` to the exact base and head pair. If either changes, review again and rerun required tests against the new integration.
- `T045-R03` Require `APPROVE`, passing mandatory local acceptance and toolchain checks for that revision, resolved blocking reviews, satisfied dependencies, readiness and mergeability. Only the author, implementation workflow or separate explicit instruction can take a draft out of draft status. Recheck both SHAs immediately before merging with `expected_head_sha`. Apply revision 2 below and respect server rules.
- `T045-R04` Publish the review and verify both PR and target branch after merge. Report authorization failures and GitHub rejections without bypassing them.

## Steps and acceptance

1. `T045-S01` Separate the profile from implementation agents and the internal `.github/agents/kgmaker-review.agent.md` reviewer.
2. `T045-S02` Document review, merge and usage rules in the agent registry, AGENTS.md and user guides.
3. `T045-S03` Check profile syntax, registry, links and live open PRs read-only. Run relevant tests and diff checks.

- `T045-AC01` Codex loads a unique `code_review` profile. Implementers create their own PRs without merging them.
- `T045-AC02` Give concrete evidence for blocking findings. Discard approvals for changed revision pairs.
- `T045-AC03` Verify merge results from PR state. Only integrate approved, ready and current heads with all required local checks and dependencies satisfied. Block drafts.
- `T045-AC04` Distinguish configuration from performed reviews and merges. List unavailable checks.

Verify with `tomllib`, `codex debug prompt-input`, current PR state, relevant tests, `git diff --check` and link checks. [T049-S08](49_separateTargetAgents.md#t049-s08--vývoj-bez-vlastního-kgmakeru) supersedes the original semantic, memory and scan self-checks. Use isolated fixtures. Verify live merging only on a real approved PR. Avoid demonstration PRs.

## Compatibility and completion

Preserve the Python CLI, API, worker protocol and graph/store v1–v3. Keep the project profile out of `kgmaker init`. Require a valid profile, updated instructions, an English change note with precise evidence, a separate branch and a reviewable PR against a verified target. Integration follows publication and approval.

## Revision 2 — GitHub CI

On 2026-11-03 the user made GitHub CI supplementary when all other checks pass. Preserve existing workflows, acceptance criteria, actual toolchain checks and mandatory server rules. Disclose CI status and reasons for failures or missing runs. Concrete correctness findings from CI block integration until resolved. Historical CI-only BLOCKED or CI_PENDING notes alone cannot block an otherwise verified merge. Retain T045-R01 through R04 and AC01 through AC04.

## Revision 3 — Purpose and consistency

- `T045-R05` Review the entire affected flow for purpose, necessity, reuse of compatible methods, duplicated behavior, responsibilities and appropriate structure. Substantiated material defects prevent approval. Return BLOCKED for missing material context.
- `T045-S04` Extend the PR profile, internal reviewer and installation template without changing merge permissions or artifact format.
- `T045-AC05` Identify unnecessary operations and duplicated rules. Cite existing alternatives, preserve legitimate framework side effects and avoid mechanical deduplication or unsolicited refactoring. Withhold approval if context is missing. Verify installed template parity and scenarios against real source.
