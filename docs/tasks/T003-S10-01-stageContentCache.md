# T003-S10-W01 — Stage content cache

- Work package ID: `T003-S10-W01`
- Milestone: `T003-S10`
- Revision: 1
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S03-W04, T003-S04-W01, T003-S05-W03, T003-S06-W04, T003-S07-W07, T003-S08-W02 and T003-S09-W05; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC10`.

## Goal

Cache per module, source set, variant and extraction stage with all freshness inputs.

## Scope and contracts

- Primary files: `src/kgmaker/graph_provider.py, src/kgmaker/store.py, src/kgmaker/inspection.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. cold and warm runs with worker, rule, configuration and classpath changes.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: cold and warm runs with worker, rule, configuration and classpath changes.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S10-W01-AC01:** Require identical complete keys for hits. Misses preserve the last valid generation.
- **T003-S10-W01-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S10-W01-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S10-W01-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Linux JDK checks

JVM inspection also fingerprints `lib/libjava.so`, `lib/libjimage.so` and
`lib/libzip.so` in the standard Linux JDK. Test missing inputs, changed hashes
and preservation of the last valid generation. AC01 remains PARTIAL.
[Scope](../changes/213_bindObservedJdkLibraries.md) · [#116](https://github.com/p-rum/kgmaker/issues/116)

## Incomplete launcher fingerprints

Even during BYPASS / INCOMPLETE_INPUT_CLOSURE, check available launcher hashes
and captured environment values throughout analysis and publication. Javac 21
tests change locale after analysis and after Mermaid replacement. Both return
STALE and preserve JSON, Markdown and Mermaid. W01-AC01 remains PARTIAL.
[Checks](../changes/261_guardIncompleteLaunchInputs.md) · [#116](https://github.com/p-rum/kgmaker/issues/116)

## TypeScript project preflight

Capture the launcher before the TypeScript handshake and reuse the witness
through project preflight, analysis and publication. On Linux, a changed
`LD_LIBRARY_PATH` after preflight returns `STALE` and preserves the previous
generation. The pinned fixture verifies this path and steady successful
inspection. W01-AC01 remains `PARTIAL` while verified persistent replay is open.
[Change 348](../changes/348_guardTypeScriptPreflightLaunch.md).

## Cost of incomplete input coverage

During this bypass retain canonical UTF-8 JSON validation and freshness checks
while omitting candidate keys and hashes. Complete inputs retain the original
format and size limits. W01-AC01 remains PARTIAL.
[Measurements](../changes/262_skipDiscardedCacheWork.md).

Exercise simultaneous count and size limits during merges. Verify candidate
order, retained contexts and one validation per distinct truncated set.
[Checks](../changes/266_avoidRepeatedCachePrefixValidation.md).

Offline status and check validate the retained cache envelope without redundant
copies in the merge. Compare file bytes and modification times before and after.
[Format and limits](../stage-content-cache.md#store-kompatibilita-a-limity) ·
[Javac checks](../changes/274_validateMergedCacheWithoutCopy.md).

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s10-01-stage-content-cache`.
- Open a separate PR against the verified target. Link this file, `T003-S10`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks in isolated targets under AGENTS.md, current documentation and documented limitations.
