# Discover JVM tests within the selected module

- Task: [T046-S03 revision 7](../tasks/46_addTemplatesTestsAndTraceability.md#revision-7--jvm-test-discovery)
- Requirement and acceptance: T046-R06 / T046-AC09; preserve AC03, AC07 and AC08.
- Base: `3c496f26dcf68c7adcdd225c0c16ec785c4f9ed1` (merged audit handoff #279). Initial RED used `157f3bd98f4690ec8a0da33e7bfa601cc163012c`; final new tests also failed on corrected handoff `35cd548`.
- Branch: `fix/t046-s03-jvm-discovery`.
- Delivery: local candidate pending independent review; no merge or PR approval claimed.
- Prerequisites: T046-S01 and T046-S02 are MERGED / VERIFIED_IN_SCOPE in the step inventory. T046-S03 remains the existing owner; T047-S16 and S17 are not implemented here.

## Problem and actual changes

The previous `testgen._frameworks` filtered by Python/JS-style filenames and
searched the complete repository/workspace. It overlooked `OwnerRepositoryTest.kt`
and could select a framework exclusively from a different module. Context
suggestions had their own Python-only path heuristic despite the graph's scope
classification.

- `src/kgmaker/classification.py`: added a common predicate for classified
  executable test sources. No scope-classification rules, context versions or
  graph schema changed; explicit source-set and override precedence remain.
- `src/kgmaker/context.py`: uses the same predicate for candidate test suggestions.
- `src/kgmaker/testgen.py`: selects framework evidence and test candidates within
  the selected source's repository/module; uses exact build memberships where
  both are present and conventional module/config roots otherwise. It recognizes
  JUnit imports and fully qualified test annotations in test-scoped Java/Kotlin,
  masks comments/strings, and records the JUnit variant, path, source hash, line
  and quote. Evidence is verified against the read bytes. It prioritizes distinct
  candidate test files matching the subject name, without claiming verified coverage.
  Conventional module roots use `src/<source-set>`, not a later package named `src`.
- `tests/test_delivery.py`, `tests/test_production_scope.py`: RED/GREEN
  regressions for JVM and TS discovery, explicit module isolation, ambiguity,
  comments, production helpers, integration tests, stale citations and invalid
  selection without writes; shared suggestions, including a declared production
  source set overriding a test-looking name.
- `README.md`, `docs/delivery-workflow.md`, `docs/production-scope.md`: updated
  discovery behavior, examples, compatibility and source-only limitations.
  The existing task revision and registry identity, CLI arguments, skill
  proposal flow and candidate schema remain unchanged.
- `docs/acceptance-inventory.md`, `docs/production-analysis-progress.md`: record
  criterion-specific evidence, preserving the historical T046-S03 merge result
  and current PARTIAL verdict, documenting scoped verification for the
  candidate separately from the current merged owner revision.

## Compatibility and limits

`framework` remains the existing proposal family (`junit` for JUnit). Existing
schema-v1 packets remain readable; JVM evidence rows gain optional `variant`,
`line` and `quote` fields. Existing explicit framework selection and tie handling
are preserved. Missing framework leaves cases/data available, code blocked.
Current packet and citation hashes retain the existing validation contract.
There is no migration or implicit execution, build, install or network call.

Conventional source sets and existing explicit memberships are supported;
custom undeclared source sets, inherited parent configuration, dynamic build
logic, unrelated or ambiguous test links and unsupported/malformed source
syntax need explicit evidence. JVM framework discovery masks nested Kotlin block
comments, ordinary Java comments and string/literal contents. It rejects
unterminated or unsupported lexical constructs rather than reporting evidence
from an uncertain token stream. Two variants are reported as
JUnit family evidence, not resolved version dependencies or assertion coverage.
Model budget and ranking beyond this scoped test selection remain T047-S16/S17.

## Evidence and acceptance

The product code candidate is `59048f9fcb60f450d400201d6e5f1feee6d3bb10`
against merged handoff `3c496f26`. The final evidence record only changes docs.

Linux, CPython 3.12.16, pytest 8.3.4; Java 21.0.13.1 runtime present.
`javac`, Maven and Gradle unavailable. No native compiler worker is required
for this static contract; no target JVM test is run. Existing full-suite tests
that require unavailable native toolchains/fixtures must be reported separately.

- **RED**, prior source: five new tests from the two named modules failed
  (`test_jvm_discovery_scoped_to_module_and_cited`,
  `test_jvm_discovery_comment_and_production_do_not_select_framework`,
  `test_framework_ambiguity_stays_within_module`,
  `test_typescript_test_and_spec_discovery`,
  `test_jvm_and_typescript_test_sources_shared_by_context_suggestions`). The
  final RED rerun used the hardened tests at corrected handoff `35cd548`
  (`scope=all` in the TS fixture, matching the pre-existing classifier),
  with 5 FAIL / 38 deselected.
- **RED**, pinned [Petclinic Kotlin `c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`](https://github.com/spring-petclinic/spring-petclinic-kotlin/tree/c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae):
  in a disposable target copy, `testgen.prepare(..., selector='src/main/kotlin/org/springframework/samples/petclinic/owner/OwnerRepository.kt', scope='production', token_budget=50000)` returned `framework=None`, `framework_evidence=[]`, despite matching test nodes.
- **GREEN**, targeted after implementation: `PYTHONPATH=src python -m pytest -q tests/test_delivery.py tests/test_production_scope.py tests/test_workflow.py tests/test_workflow_profiles.py` — 89 PASS, 0 SKIP, 0 FAIL. The five tests above pass. Existing `test_framework_unknown_and_ambiguous` checks missing framework blocks code only, preserves case/data validation and requires selection for ambiguity. Python proposal and behavior-sensitive test regressions also pass.
- **GREEN**, pinned fixture, source API with default 8000 token budget: same
  production target and JUnit test path
  `src/test/kotlin/org/springframework/samples/petclinic/owner/OwnerRepositoryTest.kt`
  included in selected source excerpts. Evidence framework `junit`, variant
  `junit-jupiter`, line 4, quote `import org.junit.jupiter.api.Test`, SHA-256
  `fb90f0c23a4c0fd5a5d9cccf1f130005ff49430b95bff9a6fa97b4141cc463e2`.

- **PASS**, final candidate built with `git archive HEAD` into an external
  source tree, `python -m pip wheel --no-build-isolation --no-deps` and
  `pip install --no-deps --no-index` into an isolated environment. The wheel SHA-256
  is `d527f93aa510d401b8b82b7d6ba1d9c1c6d3471bc04eaacdd11e0b82a605e539`.
  A fresh independent Petclinic worktree at the pinned revision passed:
  `kgmaker testgen prepare --root <fresh-target> --id owners --target src/main/kotlin/org/springframework/samples/petclinic/owner/OwnerRepository.kt --scope production`.
  The full packet was returned with the same test and exact citation; tracked
  target source files were unchanged. The output packet SHA-256 was
  `1d17606fa7e24b54f3a98fd9aae552d4e103a0bfc817ac3716bb4b00902f59b1`.
- **PASS**, exact hardened candidate: run targeted and planner checks with
  `PYTHONPATH=src python -m pytest -q tests/test_delivery.py tests/test_production_scope.py tests/test_workflow.py tests/test_workflow_profiles.py tests/test_completion.py tests/test_completion_handoff.py` — 151 PASS, 0 SKIP, 0 FAIL.
- **PASS with disclosed skips**, exact product candidate `59048f9`:
  `PYTHONPATH=src python -m pytest -q -rs` — **3346 PASS, 1442 SKIP,
  one expected strict XFAIL**, exit 0 in 245.73 s. Skip reasons include absent
  javac/compiler, Maven/Gradle exporters and dependencies, Kotlin/TypeScript/Excel
  workers, prepared React fixtures and non-admin Windows runner. The XFAIL is
  the existing T047-S02 scanner identity line-number criterion. Full log SHA-256
  `0730a6bd38970808b656e362c7528350b5113bee2fc12fafc74aa916d8e52ce1`.
- **PASS**, planner regression on the initial candidate evidence tree:
  `PYTHONPATH=src python -m pytest -q tests/test_completion.py tests/test_completion_handoff.py`
  — 62 PASS. Dependency gate regression still blocks READY/DISPATCH for a
  partial, failed or unmerged prerequisite and permits current verified delivery.
- **PASS**, `git diff --check`.

T046-AC09 verification is for the supported static source convention and fixture
scope. Code proposals remain NOT_RUN. GitHub CI and live host model behavior
are NOT_RUN. The original delivery/verification and omitted variants are
retained in the step inventory; no whole-project certification is inferred.

## Independent review correction, PR #281

Reviewer reproduced a false positive on current PR head `92e279f28d83439904adfa8c4dd9154bb8e2c666`:
a valid Kotlin outer comment containing an inner comment and a line resembling
`// */` incorrectly exposed a JUnit import inside the still-open outer comment.
The shared shallow masker removed the apparent line comment and hid the leftover
delimiter, so testgen selected JUnit and did not block code proposals.

`src/kgmaker/testgen.py` now masks JVM lexical spans specifically for discovery;
Kotlin block comments nest, Java block comments end at their first close, and
comments do not parse string tokens or line markers within them. Literal and
backtick contents remain masked with original offsets/line numbers; Kotlin
interpolation expressions are consumed with bounded nesting, including their
own comments and literals. Missing terminators, excessive template nesting and
Java Unicode escapes (preprocessed before Java lexing) are conservatively
unsupported. The generic dataflow masker and other source analysis behavior
remain unchanged. Actual supported imports and fully qualified annotations
still supply original byte-hash-bound citations. No execution is inferred.

`tests/test_delivery.py` adds public-prepare regressions for the exact review
case, a genuine import after the outer block closes, Java non-nested comments,
strings/escaped quotations and Kotlin interpolation, valid Java/Kotlin evidence
and refusal to select a framework based on lexically uncertain sources.
Two initial regressions failed on the existing PR head before the correction.
The exact scoped/planner selection above now returns **154 PASS, 0 SKIP,
0 FAIL**. Product commit `adea3a9922360862aa9f1163838ca8795936c404`
has the same tree `8f9b797b91b3c2d81dcdd8d9b1a7654c307d434c` as PR head
`47de8b0cba9dd502bfde59ca9ae4b45159509aef`. All checks ran without changing
that product tree.

- **PASS**, rebuilt wheel from `git archive` of the corrected product tree
  using `python -m pip wheel --no-build-isolation --no-deps`, and installed
  it in a fresh environment with `pip install --no-index --no-deps`. Wheel
  SHA-256: `e75498de31f96c4f1bd82f92472989f89a56b19df1141dd512ce9976c89d15f7`.
  A separate archive of the pinned Petclinic commit passed the same
  `kgmaker testgen prepare --root <fresh-target> --id owners --target src/main/kotlin/org/springframework/samples/petclinic/owner/OwnerRepository.kt --scope production`
  CLI exercise at the default 8000-token budget. The packet still included
  `OwnerRepositoryTest.kt`, `junit-jupiter`, line 4 and exact source hash/quote
  shown above. Packet output SHA-256:
  `07af83eb3738d726e027afdd92041efa3b94b22d00ebd93cd856078dbf1aa9db`.
  All 108 tracked fixture files were verified byte-identical after preparation.
- **PASS with disclosed skips**, immutable corrected product tree:
  `PYTHONPATH=src python -m pytest -q -rs` — **3349 PASS, 1442 SKIP,
  one existing expected XFAIL**, exit 0 in 215.29 s. Full log SHA-256:
  `72801db9e6e2758622a392d84e20d41074038bd33d237e09c9d8139ee55f6b42`.
  The same optional native/Windows toolchain and fixture categories are skipped
  as in the earlier run; no JVM test is executed by discovery. Planner checks
  on the evidence-only document tree: 62 PASS, 0 SKIP, 0 FAIL. Diff hygiene:
  `git diff --check` passes. Independent review and merge remain pending.

## Integrated review correction and current base

This T046-S03 revision-7 follow-up was integrated with main at
`8c81aa04022481a41e19dd7e264de356f10572f7` (merge of T047-S14, PR #280).
The exact prior PR #281 head was
`47de8b0cba9dd502bfde59ca9ae4b45159509aef`.
The integration keeps T047-S14's version-bound graph fingerprint baseline
and stale-proposal checks. It does not alter the requirement for a currently
verified, merged T046-S03 before dependent T047-S16 delivery. The exact
candidate has VERIFIED_IN_SCOPE evidence for AC09 and affected AC03/AC07/AC08,
but the canonical step inventory remains MERGED/PARTIAL and current merged
AC09 remains NOT_RUN until the classifier is merged and a receipt records
the approved head and merge revision. This preserves the T046 revision-7
gate against premature dependent dispatch.

Additional review found that supported Java imports in compact layout
(`package api; import org.junit.jupiter.api.Test; class ...`) and with
whitespace/comments between qualified-name tokens were not recognized.
The discovery patterns now accept statement boundaries and masked comments,
including multiline names, while rejecting prefixes of unrelated names such
as `Testing`, `Test$Other` and `Test .Nested`. Original source offsets
continue to bind the evidence quote and starting line. Public prepare tests
reproduced both review gaps before the fix and now cover both positive and
negative examples. Comments, literals and unsupported lexically uncertain
sources remain excluded; the source inspection does not become a Java/Kotlin
parser, compiler or test runner.

The immutable integrated product commit
`625b517ad1489738019e72ddbad08c15aa46abba`
and current remote candidate `f4a25aecd92176c5b5d627ad9c65a3553c5cb26e`
have identical tree `c0b7301e00722ffe97b35f53b066995f61ec9d01`.
The remote candidate descends from both the previous #281 head and the actual
main merge of #280. Tests ran on that identical product tree.

- **PASS**, `PYTHONPATH=src python -m pytest -q tests/test_delivery.py tests/test_production_scope.py tests/test_workflow.py tests/test_workflow_profiles.py tests/test_completion.py tests/test_completion_handoff.py`
  — 156 PASS, 0 SKIP, 0 FAIL in 8.84 s (log SHA-256
  `0f1073ddea9982f44d88e83f9410f1aa906134c64eba59ec90e01cc566de5d4e`).
- **PASS with disclosed skips**, `PYTHONPATH=src python -m pytest -q -rs tests/test_delivery.py tests/test_production_scope.py tests/test_workflow.py tests/test_workflow_profiles.py tests/test_completion.py tests/test_completion_handoff.py tests/test_feature.py tests/test_incremental_equivalence.py tests/test_workspace.py`
  — 227 PASS, 14 SKIP, one existing XFAIL, 0 FAIL in 31.68 s (log SHA-256
  `f597b3b4b1eae3f753cefafe208e44681f499fbe40877f70d01e2e84cdeb967f`).
  Skips: 12 JDK 21+ cases, missing Gradle 8.13 and pinned fixture environment
  variable for that invocation. The latter is exercised separately below.
- **PASS**, wheel built from the exact archived product candidate using
  `python -m pip wheel --no-build-isolation --no-deps`, installed into a new
  environment with `pip install --no-index --no-deps`; wheel SHA-256
  `c309163c66b84e4a50832a76f77c1dc5bb902322408853bfe29201e835f836aa`.
  In a separate copy of Petclinic at
  `c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`, the above CLI prepare command
  at its default budget retains the production target, includes the owner
  repository test source and its exact Jupiter line 4/hash/quote, and now
  records graph fingerprint version 2. All 108 tracked fixture files remain
  byte-identical; packet SHA-256
  `18852c740685edaf3a40fdae24eba70626ee27e2c75435332b96fa5a16bef2d7`.

- **PASS**, `KGMAKER_TEST_PETCLINIC_KOTLIN_ROOT=<pinned-checkout> PYTHONPATH=src python -m pytest -q -rs tests/test_incremental_equivalence.py::test_s14_pinned_petclinic_kotlin_across_processes_and_mutations`
  — 1 PASS in 84.03 s (log SHA-256
  `5f74e10ecfa85f4bf6961f5bbd52747dc8c72aa835d6ce343843580a0e9da969`).
  The test archives a new target and runs the existing 20-seed source-only
  owner mutation and restoration matrix. This confirms the merged prerequisite
  remains valid alongside the corrected testgen source, not new compiler proof.

- **PASS with disclosed skips**, immutable integrated product tree:
  `PYTHONPATH=src python -m pytest -q -rs` — 3358 PASS, 1443 SKIP,
  one existing expected XFAIL, 0 FAIL in 263.21 s (log SHA-256
  `5c743604ae66a91f3523c273d31a6b8d4292437f3471b4d4b91f43c3dc494739`).
  The earlier native/Windows and prepared-fixture limitations remain; the
  pinned S14 fixture is skipped in this invocation and checked above.
- **PASS**, planner regressions on the final evidence-only tree, with the
  canonical T046-S03 gate still PARTIAL:
  `PYTHONPATH=src python -m pytest -q tests/test_completion.py tests/test_completion_handoff.py`
  — 62 PASS, 0 SKIP, 0 FAIL in 3.06 s (log SHA-256
  `04267d772c0c4830ebefb598aa9403269477e6f7a3b0db79265e8d32c6c0fc64`).
- **PASS**, `git diff --check`. No target JVM compilation or test execution,
  live model behavior, or GitHub CI is claimed; independent review and merge
  for #281 remain pending.

### T048 integration checkpoint: previously merged T047-S14

The shared T047-S14 progress row had correctly recorded PR_OPEN at the time
of its pre-merge evidence. The actual merged [PR #280](https://github.com/p-rum/kgmaker/pull/280)
has approved head `c738f748d96b10511016e7859e9f9a20a506df0e`
and merge `8c81aa04022481a41e19dd7e264de356f10572f7`, now incorporated
as the base of this follow-up. Its [independent T045 review](https://github.com/p-rum/kgmaker/pull/280#pullrequestreview-6434634101)
records APPROVE on that exact head and base (published as COMMENT because
GitHub disallows a formal own-PR approval). The review records 19 exact
final-head tests and confirms the tested product tree, native/wheel evidence
and 20-seed mutation matrix in [Change295](295_canonicalGraphOrder.md).
Only this row's delivery state is advanced to MERGED while its verification,
task/acceptance links and scope remain intact. No additional compiler or
identity guarantee is inferred. This checkpoint enables the existing T047-S17
dependency gate; it does not claim that S17 is implemented.


## Actual merge receipt — 2026-12-21

Independent [T045 review](https://github.com/p-rum/kgmaker/pull/281#pullrequestreview-6434707325)
approved exact head `f61d95302db1c6a86b12b2736a743aab7ad32934` on
base `8c81aa04022481a41e19dd7e264de356f10572f7`.
The review was published as COMMENT because GitHub disallows own-PR formal
approval. It confirmed 74 focused PASS on the exact final head, the product
tree equality and prior source-only/Petclinic evidence documented above.
Actual [PR #281](https://github.com/p-rum/kgmaker/pull/281) merged as
`8c6be70a21a058803712124fb28d50a34d6bebc5`.
The merge tree is identical to the approved head; only documentation differs
from the tested integrated product tree. CI was queued/pending at review;
no CI PASS is claimed. All historical verification scopes, skips and
unsupported/native limits remain unchanged. The current merged revision
satisfies T046-AC09 and affected AC03 in the supported discovery scope.
[Change298](298_recordJvmDiscoveryMergeReceipt.md) records the separate
T048-S09 inventory checkpoint; T047-S16 must still check current evidence
before dispatch.
