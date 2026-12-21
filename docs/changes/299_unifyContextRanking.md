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
