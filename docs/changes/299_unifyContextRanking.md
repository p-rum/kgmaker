# Unify scoped source and test navigation — T047-S16

- Requirement: T047-R16; acceptance: T047-AC16.
- Specification: [T047-S16](../tasks/47_addReliableIncrementalContext.md#t047-s16--consistent-source-and-test-selection).
- Base for the final comparable measurement:
  `2947beb564ef5c1fbad1a15d6fa00423c02e0226` (#282 merged).
- Dependency T046-S03/AC09 verified by [Change296](296_discoverJvmTestsByModule.md)
  and [merged receipt Change298](298_recordJvmDiscoveryMergeReceipt.md);
  integrated base after that receipt `a84f76c3e5ac16827ebe29c88cdf77e871868d35`.
  T047-S01 is merged; its broader verification remains separately scoped.
- Product PR: [#284](https://github.com/p-rum/kgmaker/pull/284), draft product
  `940bc91b027386bd2bc6a55ad8bd251ab644449f`, source-equivalent local
  `00079e6753f17eace7028fb5f7ee14fa0b183963`, exact product tree
  `a17254fbbba29dae3eb8ae6bae378c1ab7308cf3`.
  Immutable test checkout `824b578cc477153b4161e40ead299229ee70a0da`
  (same product with S15 receipt; exact tree
  `f25272417968dbaa73464369f50fe436cb1eaafe`).
  Evidence handoff descends from the published draft, not an unrelated
  replacement branch. Delivery PR_OPEN; final merge and server CI are not
  claimed here.

## Change and compatibility

Previously, store query and role context independently counted words and
propagated arbitrary outgoing references. Stable tie-breaks differed; the
feature packet sorted supported paths by filename substrings without a
symbol ranking. The new `navigation-1` policy ranks the scope-/context-selected
graph once for each surface, using the existing classifier and W08 execution
evidence authority/freshness checks. This is **navigation** rather than
execution significance, call completeness, runtime availability or business
importance. Exact qualified declaration (1100), exact type (1000), constructor
(950) and other exact definition (900) precede authoritative incoming caller
(850), then syntax-only name-match caller (750). Lexical text hits have a much
smaller score (preferred 300, other 100, plus bounded 4/2/1 name/text term
contributions). Duplicate prose or arbitrary references do not increase
caller strength. Stable identity breaks display ties, while diagnostic
ambiguity retains equal definitions, including genuinely conflicting modules.
The shared canonical graph edge ordering breaks provenance witness ties.

For source-only, a short qualified owner/member lookup may identify a
candidate via a unique source type in its file, not a compiler-qualified
package or overload. A fully qualified compiler owner requires current
authority, including non-stale proof references. The Kotlin controller
caller is a scanner file-level name-match edge with line 73; its nearest
preceding callable declaration at line 71 is a **SYNTAX_CANDIDATE navigation
lead**, not a compiler-supported caller. No call graph facts are created by
ranking. On a stale task graph, lexical history is marked stale and no
caller/qualified compiler strengthening is applied; graph bytes are not
rewritten.

Test sources use the existing classifier and remain outside code-intent
production hits. Suggestions are grouped by path, labeled with a caller
witness or explicit absent link, and content-bound local framework evidence
reuses the revision-7 JVM testgen recognizer. Unknown framework or stale
source remains explicit. Graph-only queries do not reopen arbitrary graph
paths. Test-expert can inspect classified unlinked inventory; implementation
keeps accepted plan paths in a separate anchor section without displacing
the preferred definition. Explicit test/documentation intent and scope
remain available; bare identifiers `test` or `docs` are not modifiers.

Legacy `query_nodes` tuple-list return is unchanged. Passing a diagnostic
dictionary adds policy, scope, intent, top results, reason/provenance, tied
IDs and separate suggestions. Local CLI text and workspace JSON report the
same reason; workspace `matches` and its AS_IS rows remain compatible.
Structured data-check and testgen selectors use literal inventory intent
inside the requested scope: existing field/name matches and outgoing
locator leads remain discoverable, including explicit test scopes, without
production code score tiers or availability inference. One-hop relationship
leads are deterministically lower than direct literal exact hits. No graph
or packet schema migration is required; old packets remain readable and
new packet fields are additive. Existing testgen discovery output is retained.

Feature `ranking` explains the actual symbol prioritization **before**
optional source excerpts are grouped by path in that order; eligible unmatched
paths follow deterministically. Full manifest and evidence inventory are still
mandatory, and the selected optional context budget is still honestly
reported. This step does not solve the S17 full-inventory/model-budget issue.

Current surfaces: [README](../../README.md), [CLI](../cli-reference.md#query),
[API and ranking](../evidence-ranking.md#source-navigation),
[feature analysis](../feature-analysis.md#source-relevance-before-excerpt-selection),
[role context](../project-workflows.md#navigation-in-role-context).
No new command, profile, task or graph identity; testgen and data-check APIs
are compatible. The task registry identity/dependencies are unchanged.

## Frozen oracle and comparable measurements

The independently source-labeled
[oracle](../validation/t047-s16-frozenOracle.md) was frozen before tuning.
SHA-256 `de8af76b3a224cd312e30227555f6d19516d6442356c60d423ffbd30692059ad`
is unchanged. Strict precision@5 counts distinct relevant symbol labels
among five positions, missing slots zero; test suggestions, unrelated
members sharing a file and duplicated file/symbol representations are not
counted twice. Target pins are exact:
- Spring Kafka `5c9c927e187f432025df3b7158e7d02559c8b866`.
- Kotlin Spring Petclinic `c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`.

Independent clean target clones before/after, unchanged tracked inputs.
Literal query text is both task request/title, and a same-content
`s16-requirement.txt` (unsupported scanner input, no graph node) supplies the
feature request. No target build, dependency installation, project test or
runtime call. Base detached code is read through PYTHONPATH; after is executed
from an installed archive-built wheel in a separate virtualenv (not from
product checkout). The [evidence JSON](../validation/t047-s16-rankingEvidence.json)
preserves per-entry IDs, paths, lines, scores/reasons, matched oracle labels,
scope, candidate-set identity hashes, actual optional excerpts, test suggestions
and framework evidence. No oracle labels were changed. Both candidate
inventories and production scope graph identity sets are equal before/after;
Kafka: 11,594 all / 5,176 production nodes, 13,820 all / 6,816 production
edges, 684 indexed files; Petclinic: 421 all / 237 production nodes,
430 all / 274 production edges, 70 indexed files.
The feature packet's selected allowed_graph_ids set is also compared, not just a count.

| Exact query | Entry / comparable scope | Before P@5 | After P@5 |
|---|---|---:|---:|
| KafkaTemplate | store, production | 0.4 | 1.0 |
| KafkaTemplate | direct context rank, production | 0.4 | 1.0 |
| KafkaTemplate | task context, default all | 0.4 | 1.0 |
| OwnerRepository.findByLastName | store, production | 0.0 | 0.4 |
| OwnerRepository.findByLastName | direct context rank, production | 0.2 | 0.4 |
| OwnerRepository.findByLastName | task context, default all | 0.2 | 0.4 |

Kafka now ranks the core type at line 99 first, then the four exact
constructors at lines 160/173/188/214; Petclinic the repository method at 44
and controller method at 71. The direct legacy split-term context call
treats the owner term as independently exact, so places the owner type in
second place for Petclinic, but the preferred declaration and both relevant
top-five hits still agree. Actual task context, store and feature raw literal
query share the same order; the new task API also supports explicitly selecting
production (matching the store ranking). No fixture regresses.

Feature old pre-budget selection is **path ordering only**, not a node
ranking; reporting a fabricated prior node precision is invalid. Its exact
old top five supported paths are in the evidence JSON. New pre-budget
symbol ranking maps the same scoped allowed IDs, precision 1.0 and 0.4
respectively, with the same required declarations/caller. Actual optional
feature excerpts at 8,000 requested tokens before/after are zero for both
fixtures (actual emitted precision 0/5 -> 0/5), because mandatory metadata
alone exceeds budget (Kafka 760,238 -> 761,793 estimated tokens, 817 omitted
sources each; Petclinic 30,715 -> 31,906 tokens, 103 omitted sources each). This is explicitly separate from the new true
ranking; no claim of model excerpt coverage. T047-S17 remains separate.
Both real target clean scans repeated query calls with identical top IDs
and reasons; unit regressions compare shuffled nodes/edges, duplicated docs,
enum, unrelated name, tied module names, actual classified JUnit/TS test
sources, docs intent, short vs full owner, explicit stale proof, stale task
graph, deterministic provenance, literal fields, role anchors and public
testgen selection.

## Verification

| Check (exact local immutable product tree `f25272417968dbaa73464369f50fe436cb1eaafe`) | Result |
|---|---|
| Full Python regression, Python 3.12, absolute source PYTHONPATH and detached immutable tree | PASS: 3,377 passed; 1,444 skipped; 1 xfailed (225.75 s); no failures |
| Offline K1 JVM worker build (JDK 21.0.6, Kotlin 2.1.10, pinned installed Jackson 2.18.2; separate archive) | PASS, worker JAR SHA-256 `021584a2c6b14626d8af4a6907aed1837dc7c8ee51da1d9ad56c3326b87e0e3b` |
| Real JVM-worker focused regression (`test_evidence_ranking.py test_context_roles.py test_delivery.py test_data_check.py`, worker required) | PASS: 200 passed, no skips |
| Native copied Java fixture exact query `ranking.Currency.decide` | PASS: compiler-qualified enum method first, `ranking.Orders.entry` second with SYMBOL_RESOLVED witness; method reference not promoted; [actual diagnostic](../validation/t047-s16-nativeNavigation.json) |
| Archive-built local installed wheel, no dependency download | PASS, SHA-256 `e632cbe3685ce5f5034c7c888596e046727cb25ea15b1c798b70be0229b27e74` |
| Real local pinned before/after independent target measurements, oracle and top reasons | PASS for both fixtures as above; [measured diagnostic](../validation/t047-s16-rankingEvidence.json) |
| Fresh repeat scan and two successive calls on each separately cloned pinned target | PASS: identical diagnostic IDs and reasons to first clean scan and repeated calls |
| Git diff --check / frozen oracle checksum / candidate-set equality | PASS |
| Server CI / wider native matrix, Windows, runtime application builds and tests | NOT_RUN for this candidate; optional full-test skips are not PASS |

A preliminary non-authoritative full run was intentionally not used:
it ran while development changed the extraction engine and lacked absolute
PYTHONPATH for subprocesses (10 failures). The exact immutable full run
above corrected that harness mistake and passed. This does not relabel
skipped native tests as successful.

Reproduction (local developer commands; never manage the KGMAKER checkout
with KGMAKER). Use separate detached base and product/receipt checkouts,
fresh pinned target clones, and a fresh installed wheel environment. Commands
used for the definitive regression and archive wheel, with `BASE` pointing
at the scratch directory:

```sh
# Detached immutable checkout s16-final-check at 824b578...
cd "$BASE/s16-final-check"
PYTHONPATH="$BASE/s16-final-check/src" PATH="$BASE/testenv/bin:$PATH" \
  PYTHONHASHSEED=21 "$BASE/testenv/bin/python" -m pytest -q

# Separate export of the same exact tree in s16-final-wheel-src:
cd "$BASE/s16-final-wheel-src"
"$BASE/testenv/bin/python" -m pip wheel --no-build-isolation --no-deps -w "$BASE/s16-final-wheel" .
python -m venv "$BASE/s16-final-wheel-env"
"$BASE/s16-final-wheel-env/bin/pip" install --no-index "$BASE"/s16-final-wheel/*.whl
sha256sum "$BASE"/s16-final-wheel/*.whl

# Separate native-check export of exact tested tree:
cd "$BASE/s16-native-check"
"$BASE/testenv/bin/python" workers/jvm/build.py \
  --kotlin-home "$BASE/toolchain/kotlinc" --maven-repository "$BASE/toolchain/m2" \
  --java-home "$BASE/toolchain/jdk-21.0.6+7"
JAVA_HOME="$BASE/toolchain/jdk-21.0.6+7" \
 PATH="$BASE/toolchain/jdk-21.0.6+7/bin:$BASE/testenv/bin:$PATH" \
 PYTHONPATH="$BASE/s16-native-check/src" KGMAKER_REQUIRE_WORKERS=1 PYTHONHASHSEED=21 \
 "$BASE/testenv/bin/python" -m pytest -q tests/test_evidence_ranking.py \
 tests/test_context_roles.py tests/test_delivery.py tests/test_data_check.py
```

Pinned measurements used the following actual calls from an independent
scratch probe, not a mock. Run each query on each exact fresh pinned checkout
with its respective base PYTHONPATH / installed after interpreter; matching
root path requires a per-target clone. The base `query_nodes` and
`_rank_nodes` have no new diagnostic argument (score/reason replay from
their old direct term weights and edge traversal is recorded in the evidence
JSON); the excerpt paths are actual feature packet output.

```python
from kgmaker.cli import scan
from kgmaker.store import load_graph, query_nodes
from kgmaker.context import _rank_nodes, _query_terms, prepare_task_packet
from kgmaker.feature import prepare
from kgmaker.workflow import add_task
from kgmaker.views import project, select_context

# root is the pinned fixture, q is the literal query above
(root / "s16-requirement.txt").write_text(q, encoding="utf-8")
assert scan(root, generate_docs=False) == 0
graph = load_graph(root)
context = select_context(graph, "production", None)
prod = project(graph, "production", context_id=context)
task = add_task(root, q, title=q)
terms = _query_terms(task)
# Before: omit diagnostics, scope kw on _rank_nodes, and new packet fields.
query_nodes(graph, q, 5, "production", context, diagnostics={})
_rank_nodes(prod, terms, 5, scope="production", diagnostics={})
prepare_task_packet(root, task["id"], "architect", token_budget=4000)
prepare(root, "s16-requirement.txt", "s16-candidate", token_budget=8000, scope="production")
```

The source-only separate fresh repeated scan used `scan_repository(root)`,
`select_context` and two calls to the same production `query_nodes` with
distinct diagnostic dicts; both matched the first clean scan diagnostic.
The Java native probe used `inspect_jvm(root, classpath=[], publish=True)`
on a copied `fixtures/evidence-ranking/src`, then read the actual
`KnowledgeGraph` and selected BUILD_IMPORT context for `query_nodes`; the
worker worktree was not the target.

**Known integration hold:** earlier post-merge S14/#280 native CI surfaced
concrete UI-events and persistence-realm regressions under separate
independent investigation. This S16 source and scoped native evidence
does not certify those tests; they are not silently claimed passed.
Release/merge remains dependent on resolving that integration gate and
rechecking the actual current base/head.

## Limits

Pinned fixture evidence is SOURCE_ONLY. Compiler-supported caller behavior is
separately demonstrated by the actual copied Java evidence-ranking fixture,
not by pretending the pinned Kotlin call is compiler-resolved. The real worker
has PARTIAL coverage due to an unresolved external call; neither static
ranking nor framework discovery proves dispatch, test execution, data
availability or completeness. S17 is responsible for model-budget/inventory
separation; other source, compiler, native platform and optional toolchain
combinations remain covered only by their owning checks where actually run.


## Corrective native CI integration checkpoint (2026-12-21)

The prior integration hold was not ignored: [#285](https://github.com/p-rum/kgmaker/pull/285)
was independently [approved](https://github.com/p-rum/kgmaker/pull/285#pullrequestreview-6434939473)
at `4fe254fbfb65522bbbb616d214fdd303311d0afc` and merged into actual
main `bcb39b5e5e58ee4a91ff95efadb90e4a1d619c39` (tree
`d32a77b004001edca47f2a8d45b29c3323cece64`). See
[Change300](300_canonicalNativeGraphOrder.md) for the reproduced five failures,
scoped correction tests, and actual merge receipt. That correction resolves
the prior known hold; current integrated #284 verification is separate
and pending at this checkpoint. Earlier frozen measurements remain historical.

## Current-base integrated verification

The exact published integrated product [#284](https://github.com/p-rum/kgmaker/pull/284)
head `54e3da597e3fe1b951adc6b3d34b89eedb466e1c` has tree
`a75e3b00a9476eb36ff3a31b3867b7574fcbed3b`, identical to the immutable local
merge `1c8a9338a3785b189d44c05929ef703048841bbc`. Its first parent is
the previous published S16 evidence `81eaa9f320109e84e772499e1b66d8a14086dd1b`
and its second parent is actual corrective main
`bcb39b5e5e58ee4a91ff95efadb90e4a1d619c39`. Tests read only the exact
detached/archived integrated product; later evidence changes are documentation
and measured JSON only. The previous evidence is retained, not promoted to a
new revision without rechecking.

| Current integrated check | Result |
|---|---|
| Full Python regression (absolute PYTHONPATH, immutable detached product, no optional prepared native workers) | PASS: 3,377 passed / 1,444 skipped / 1 expected xfail, exit 0, 254.10 s |
| Scoped real K1/K2 S16 + persistence realm regression | PASS: 240 passed / zero skipped, 91.25 s; all 40 persistence realm cases including both original #280 native failures; 200 S16 scoped tests |
| Real TS/React adapter mutation and freshness regression | PASS: 5 passed / 78 deselected, 26.20 s; all three original #280 library change failures |
| Actual Java native navigation on copied evidence-ranking fixture | PASS: compiler-qualified `ranking.Currency.decide` first and actual SYMBOL_RESOLVED `ranking.Orders.entry` second; [current diagnostic](../validation/t047-s16-integratedNativeNavigation.json) |
| Fresh archive-built installed wheel | PASS: SHA-256 `041c9da5727cfdf276dd5c0576ca11ed0676496c68eb9b7777a5480104c65f6b`; all 123 Python modules byte-identical to the archived product |
| Current main before and integrated wheel after — two exact pinned target clones, frozen oracle and repeated fresh scans | PASS: [current before/after top IDs, reasons and equal candidate-set evidence](../validation/t047-s16-integratedRankingEvidence.json); both repeated clean scans and repeated calls produce identical diagnostics; no regression |
| Evidence-only status/documentation parser and diff hygiene | PASS: tests/test_completion.py 16 passed; git diff --check clean |
| Remote broader native matrix / optional QueryDSL, runtime and OS-specific combinations | Not certified by this scoped check; prior correction's optional blocked prerequisites remain explicit |

Native assets were copied (not hardlinked to the original prepared checkout,
not downloaded or installed) into a separate archive of the integrated
product. Worker source/lock and React fixture dependency definitions are
unchanged from the verified #285 product. The validated prepared K1/K2 worker
JAR digests respectively
`021584a2c6b14626d8af4a6907aed1837dc7c8ee51da1d9ad56c3326b87e0e3b`
and
`26b3a614f9204b37458e2b5475d0fbf8cfa752601301ff5ea212fab248c03bb5`;
JDK 21.0.6+7, Kotlin 2.1.10, Node 24.24.0, TypeScript 5.7.3.
The JPA/Spring dependency lock was validated by the existing test fixture
against the prepared local Maven repository; neither project nor database
was run. Worker-required commands used:

```sh
# s16-postci-immutable: exact detached integrated product
PYTHONPATH="$BASE/s16-postci-immutable/src" PATH="$BASE/testenv/bin:$PATH" \
  PYTHONHASHSEED=21 "$BASE/testenv/bin/python" -m pytest -q

# s16-postci-native: separate archive with verified copied native assets
export JAVA_HOME="$BASE/toolchain/jdk-21.0.6+7"
export PATH="$JAVA_HOME/bin:$BASE/testenv/bin:$PATH"
export PYTHONPATH="$BASE/s16-postci-native/src"
export KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1
# KGMAKER_TEST_MAVEN_REPOSITORY points to the prepared local pinned repository
export PYTHONHASHSEED=21
"$BASE/testenv/bin/python" -m pytest -q -rs tests/test_evidence_ranking.py \
  tests/test_context_roles.py tests/test_delivery.py tests/test_data_check.py \
  tests/test_persistence_realms.py
"$BASE/testenv/bin/python" -m pytest -q -rs tests/test_ui_events.py \
  -k 'changed_or_unsupported_library or intrinsic_and_verified_wrapper or published_context_detects_package_change'
```

The current Java probe again inspected the copied external fixture and selected
the actual BUILD_IMPORT context before querying. Coverage remained PARTIAL
(4 calls found, 3 resolved, 1 unresolved); no execution/completeness inference.

Reproduced the same precision results against **actual current base**
`bcb39b5e5e58ee4a91ff95efadb90e4a1d619c39` (base detached PYTHONPATH)
and the installed integrated wheel, using four fresh pinned target clones
and the exact commands/API pattern above. Direct scope-projected candidate
IDs and selected feature allowed IDs are equal before/after, not merely
counts (Kafka all 11,594 / production+feature 5,176; Petclinic all 421 /
production+feature 237). The manually frozen oracle SHA-256 remains
`de8af76b3a224cd312e30227555f6d19516d6442356c60d423ffbd30692059ad`;
all tracked target source files remain unchanged. The new raw evidence JSON
SHA-256 is `cd51e83991357cdf8cd1a743c25b7401aa3cc92f1e4b01f55f0f87e39d9f0208`
and actual native navigation JSON SHA-256
`35ecd81ec76244c54072e0650d7c08dce861df41b5b81568ca4cc344797abc1d`.

| Current exact query & entry | Current base P@5 | Integrated P@5 |
|---|---:|---:|
| KafkaTemplate / store-production | 0.4 | 1.0 |
| KafkaTemplate / direct context-production | 0.4 | 1.0 |
| KafkaTemplate / public task-default all | 0.4 | 1.0 |
| OwnerRepository.findByLastName / store-production | 0.0 | 0.4 |
| OwnerRepository.findByLastName / direct context-production | 0.2 | 0.4 |
| OwnerRepository.findByLastName / public task-default all | 0.2 | 0.4 |

Actual integrated feature pre-budget symbol P@5 1.0 (Kafka) / 0.4 (Petclinic);
the old baseline has path-only ordering and no prior node ranking. At
the exact 8,000 requested token budget optional excerpts 0 -> 0 for both:
Kafka mandatory metadata 760,238 -> 761,793, omitted sources 817 -> 817;
Petclinic 30,715 -> 31,906, omitted 103 -> 103. This is unaltered from the
earlier measurements; the bounded model payload is still S17, not claimed
here. All entry points select the same preferred definition; both required
Petclinic definition/caller remain top-five, with Kotlin SOURCE_ONLY name-match
provenance distinct from actual current compiler-supported Java evidence.

A third independent pinned clone for each query was used for a fresh scan
and two successive `query_nodes(...scope="production", diagnostics={})`
calls. Both before-vs-repeat first diagnostic and successive-call diagnostics
match; Kafka SHA-256 `44b2f3015d36f4dcc65640fd2d834173dfaf8f795dadea7330ef98499a8f2164`,
Petclinic `73699a6b945c00a68f6bf79eb7177f771d81786c6b7743f1d5e452feb1c8dd`
(canonical JSON of the current diagnostic).

The previous known five-case integration hold is resolved on actual current
main and rechecked on the integrated S16 candidate. Final independent
current-head review and merge remain necessary; S16 delivery PR_OPEN.


## Actual merge receipt — 2026-12-21

The [independent T045 verdict](https://github.com/p-rum/kgmaker/pull/284#pullrequestreview-6435009195)
approved exact base `bcb39b5e5e58ee4a91ff95efadb90e4a1d619c39` and head
`4bf477f036e521c45a6f9434d35c248dd33c9eb9`. It was published as COMMENT
because GitHub disallows formal own-PR approval. The review recorded
89 focused PASS, 41 newly added relative links and anchors verified, clean
diff and no remaining material findings; it confirmed the exact integrated
product and native/wheel evidence above.

Actual [PR #284](https://github.com/p-rum/kgmaker/pull/284) merged as
`3ec515fd12769e8e649fcf17ce7e3fac1eafb13f`; the merge tree
`fb202a2e9400fa3942cdf07621cb96d311a868a7` equals the approved head.
Only documentary evidence differs from the tested integrated product;
no previous scope, provenance, frozen oracle, precision result or limitation
changes. CI was queued/in progress at review and is not claimed passed.
[Change301](301_recordContextRankingMergeReceipt.md) records the separate
T048-S09 integration checkpoint and dependency test. The current merged
S16 satisfies T047-AC16 in scope; S17 remains its own model-payload work.
