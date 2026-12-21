# 294 — Plan the real-project audit follow-up

2026-12-21 · T048-S09 / T048-AC11 · [baseline ab176ebd](https://github.com/p-rum/kgmaker/tree/ab176ebd186b88c44b57438ac61431f4f8370f20)
· branch `docs/real-project-audit-tasks`. The audit exposed repeatability,
retrieval, evidence and delivery gaps across existing programs. Assign each
gap once with a reproducible check. Only T061 needs a new principal ID.

## Ownership and changes

All rows below are specification changes on the same baseline. The
[handoff](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff)
links the precise steps and pinned public examples. The
[acceptance table](../acceptance-inventory.md#real-project-audit-criteria)
maps each criterion to its owner. All 23 product criteria are NOT_RUN.

| Step | Criterion | Problem and new implementation assignment |
|---|---|---|
| T047-S14 | T047-AC14 | Varying fingerprints. Canonicalize tied evidence and validate fresh processes. |
| T047-S15 | T047-AC15 | Lost relative imports. Compare scoped file and symbol evidence. |
| T046-S03 | T046-AC09 | Missed JVM tests. Extend discovery in the existing test proposal contract. |
| T047-S16 | T047-AC16 | Incidental text outranks definitions. Align ranking and measure the first five hits. |
| T047-S17 | T047-AC17 | Metadata consumes the budget. Bound actual model input separately. |
| T047-S18 | T047-AC18 | Expensive repeated reads. Validate freshness without replaying unsafe cache entries. |
| T043-S06 | T043-AC07 | A large valid index appears corrupt. Preserve size diagnostics. |
| T003-S10-W04 | W04-AC05 | Prove local updates against an independent clean scan. |
| T003-S10-W05 | W05-AC05 | Retain only supported conclusions across revised requirements. |
| T051-S04 | T051-AC06 | Preserve request identity and the source of changed decisions. |
| T051-S05 | T051-AC07 | Reconstruct the next legal action across linked artifacts. |
| T051-S06 | T051-AC08 | Avoid redundant work for local cleanup while preserving mandatory checks. |
| T047-S19 | T047-AC19 | Distinguish approved npm execution from an imported or declared result. |
| T003-S11-W03 | W03-AC05 | Extend the scoped Windows evidence to an offline, no-admin pilot. |
| T051-S07 | T051-AC09 | Bind independent review to the current request, policy and actual change. |
| T061-S01 | T061-AC01/02 | Export a release draft with blockers and rollout decisions. |
| T061-S02 | T061-AC03/04 | Link a sanitized incident to its release and corrective test. |
| T003-S11-W05 | W05-AC05 | Pin the four external cases and independent labels. |
| T003-S11-W06 | W06-AC05 | Measure latency and quality together under a declared runner. |
| T003-S11-W07 | W07-AC05 | Check a changing hourly publication rule with two pods and legacy consumers. |
| T047-S13 | T047-AC20 | Compare matched historical changes and severe misses. |
| T048-S09 | T048-AC11 | Link all eight priorities to owners and test the dispatch dependencies. |

## Integration and compatibility

The [registry](../tasks/README.md), [root overview](../../README.md) and
[delivery inventory](../production-analysis-progress.md#real-project-audit-follow-up)
point to the revised specifications. T003 package criteria use the full package
prefix in the acceptance table. The inventory gains 13 PLANNED / NOT_RUN steps.
No earlier ID, delivery decision, verification requirement or result is replaced.
A changed inventory or specification fingerprint may invalidate an older planning
snapshot. Re-read the current source before dispatch. The T052 algorithm and
its priorities are unchanged.

Example for a coordinator. Start T047-S14 on the Kotlin reproduction. S16
requires the merged and verified revision-7 T046-S03 classifier (AC09 and
selection regressions), not merely its historical partial delivery. This uses
T052's existing verified dependency mechanism. The host checks the cited
current evidence; prior untested or unsupported variants remain explicitly
scoped. S17 requires both S14 and S16. In the workflow track T051-S04 precedes S05 and S07.
Either can finish first. T061-S01 waits for both and S02 waits for S01.
[Planner tests](../../tests/test_completion.py) cover both orders with copied
specifications and controlled upstream delivery in temporary directories.

No product source, commands, schemas, data, installation files, host templates
or runtime examples changed. Current CLI, API and capability guides therefore
retain their existing claims. No migration is required. The new examples and
thresholds are scoped to the specifications. Use the same owners for fixes
and attach actual evidence before upgrading a verdict.

## Verification

- PASS · `PYTHONPATH=src python -m pytest -q tests/test_completion.py tests/test_completion_handoff.py`
  on Python 3.12.16, 61 passed. The isolated plan read 154 unique items.
- PASS with exclusions · `PYTHONPATH=src python -m pytest -q -rs tests/test_completion.py tests/test_completion_handoff.py tests/test_init.py tests/test_symbol_identity.py tests/test_incremental_equivalence.py tests/test_rovo_handoff.py tests/test_workflow_profiles.py tests/test_delivery.py`
  gave 160 passed including the preceding selection. SKIP for 24 JVM cases
  without an active JDK 21 in this run and one Gradle 8.13 case. One existing
  expected failure covers T047-S02 line-sensitive identities after a comment.
- PASS · `git diff --cached --check` and a local check of added Markdown targets,
  heading anchors, inventory IDs, dependency changes and acceptance owners.
- PASS · checked the main registry and open PRs #4 and #118 for collisions.
  Previous maxima were T060 and change 293.
- NOT_RUN · full product suite, new product scenarios, independent review,
  live IDE, Windows, release and team pilot. This change only prepares the work.
  Earlier audit measurements serve as reproduction inputs.

### Review follow-up — classifier readiness gate

2026-12-21 · T048-S09/T048-AC11, T047-S16, T046-S03/T046-AC09 · base
`157f3bd98f4690ec8a0da33e7bfa601cc163012c` (initial PR #279 head).
The independent review found a concrete readiness mismatch: an ordinary merged
dependency let T047-S16 dispatch while the new JVM classifier was still unverified.
The copied-inventory regression `test_ranking_waits_for_verified_jvm_discovery`
failed before the fix: the dispatch list included S16 with S03 MERGED/PARTIAL.

The T047-S16 specification now uses T052's existing `Verified dependencies`
declaration for T046-S03. T046 revision 7, the handoff and both inventories
explain when the current step verdict may be upgraded: after the new classifier
is merged and AC09 with affected AC03 regressions is verified in scope and
cited by revision. Historical verdicts, untested variants, unrelated T046
criteria, ordinary dependencies and the planner's implementation are unchanged.
The host still checks actual evidence freshness; simulated dispatch outcomes
are not product verification. No CLI, API, runtime or registry identity changes.

- RED → GREEN · `PYTHONPATH=src python -m pytest -q tests/test_completion.py::test_ranking_waits_for_verified_jvm_discovery`
  failed before the new declaration (1 failed), then passed (1 passed). It
  covers partial, failed, unmerged but verified, and merged/verified evidence,
  plus continued eligibility of ordinary T046-S04 after partial delivery.
- PASS · `PYTHONPATH=src python -m pytest -q tests/test_completion.py tests/test_completion_handoff.py`
  62 passed, including the new regression.
- PASS with exclusions · the broader selection from the preceding verification
  section yielded 161 passed, 25 skipped and 1 xfailed (24 require a full JDK
  21+ with `javac`, one requires Gradle 8.13, the same expected T047-S02
  failure). Python 3.12.16 and pytest 8.3.4.
- PASS · `plan(tmp_copy, jobs=32)` on an isolated copy of the actual revised
  inventory read 154 items and blocks S16 on `T046-S03: MERGED/PARTIAL;
  VERIFIED_IN_SCOPE required`.
- PASS · `git diff --check`. No product acceptance status changed; full suite,
  actual classifier, platform and pilot checks remain NOT_RUN for this follow-up.
