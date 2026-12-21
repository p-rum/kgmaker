# Validate unchanged local query reads

Date: 2026-12-21.

- Task: [T047-S18](../tasks/47_addReliableIncrementalContext.md#t047-s18--fast-reads-with-validated-freshness), T047-R18, T047-AC18; [T048-S09](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff).
- Initial base: `b1803e7927bacf482b6c88270498451b0deea30d`; first integrated target: `faf6a72ee015ad392745f0688f02221461f8aedd` ([T043-S06 merge](304_distinguishOriginalIndexLimits.md#actual-merge-receipt)). Final actual base: `cd7b6ff6834d07abede394c0dc228af972150730` ([T051-S04 receipt](306_recordRequirementAmendmentMergeReceipt.md)).
- Delivery: PR_OPEN candidate [#290](https://github.com/p-rum/kgmaker/pull/290) (`perf/t047-s18-validated-reads`); final independent review and merge separate.
- Exact final integrated tested product: local `5fb513e38a9c6e9d7f80f663d17d27093a9b7b3a`, published `fba7358867c09c51cfdb41a21d0d079559fc91d3`, identical tree `a8d7a5c3f7a2ddbc145e2ad8cf267cd8224b5f12`, parents actual prior draft `da808497355028ccedcc488645058938672b641e` and actual main `cd7b6ff6834d07abede394c0dc228af972150730`; this note and recorded observations are documentation-only descendants.

## Problem and boundary

The initial isolated, actual pinned Kotlin Petclinic tree at
`c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae` reproduced a full source scan of
70 files, 351 declarations and 430 relationships (0.408 s in-process), then
two identical local `query findByLastName` calls (0.267 and 0.247 s in-process)
each independently invoked `feature.scan_repository` once. Both produced the
OwnerRepository.kt:44 declaration and OwnerController.kt:71 syntax caller
lead in that order; a complete regular-file manifest was unchanged by the
queries. These are individual baseline observations, not W06 timing results.

The actual [issue #116](https://github.com/p-rum/kgmaker/issues/116) and
[PR #118](https://github.com/p-rum/kgmaker/pull/118) history distinguish an
untrusted cached compiler-stage payload from proof of its inputs. An unkeyed
stage self-digest can be recomputed for fabricated data. `InspectionStages.run`
still reports BYPASS / UNVERIFIED_REPLAY; no cache replay path is re-enabled.
S18 uses the existing authoritative graph generation and source-selection /
publication contracts from the merged W02 read interface, not selective-write
implementation or a second cache/store.

## Implemented contract

- [Scanner](../../src/kgmaker/scanner.py): bounded, strict discovery via the
  existing selected-file and generated-report admission; hash raw bytes and
  normalized text without extracting declarations, and retain raw identities
  for readable non-UTF8 omissions. Unreadable/oversized inputs cannot establish
  a warm-read witness. Observe paths, directory membership and in-request
  changes; never use file size/mtime alone as persisted identity.
- [Provider](../../src/kgmaker/graph_provider.py): capture source bytes, scope /
  classifier, absence or raw content of applicable configuration, interpreter /
  extractor identity and supported-layer boundary before the ordinary full
  producer. Bind the stable input snapshot to the graph's raw and normalized
  inventory after projection; this includes template rereads. A final proof
  recapture checks drift before the established publication guard. The private
  witness applies only to local v2 SOURCE_ONLY graph facts; workbook, active
  Flyway, semantic, compiler, workspace and proposal readers keep conservative
  behavior, with their existing evidence distinctions. A full fallback also
  guards source files, classifier/configuration, migration inputs, workbook
  inventory, and retained compiler contexts across its read.
- [Store](../../src/kgmaker/store.py): optionally append versioned private
  `validated_source_read` metadata binding independent inputs and authoritative
  graph body except the nonsemantic capture timestamp; the query still guards the complete raw generation including that time. The timestamp must be a string. Only explicit full local scan/build/update's shared producer asks
  for the witness. It is not inherited by other writers, added to public
  KnowledgeGraph serialization, or considered compiler/stage-cache evidence.
  Missing, malformed or mismatched proof remains conservative. If an optional
  witness drifts during publication it is omitted before the existing ordinary
  final guard; unrelated unsupported-only changes do not undo otherwise sound
  publication. A meaningful source/Flyway change still aborts the write and
  preserves the valid generation. Legacy v1/v2/v3 remain readable; no schema
  migration or independent persistent cache is introduced.
- [CLI](../../src/kgmaker/cli.py): rank and render in memory, check full
  generation identity, publication coordination marker and inputs again, retry
  once on observed race, then print only the verified result or return stale
  exit 3 with refresh guidance. No state publication occurs from the query.
  `--read-timings` adds opt-in stderr JSON with read paths, top-level full
  producer invocations and observed elapsed stages; stdout is unchanged.
  `--analysis` and `--workspace` reject this local-only flag.
- [Workbook discovery](../../src/kgmaker/workbooks.py) reuses the existing
  discovery exclusions for a strict no-workbook check without parsing.
  [README](../../README.md), [CLI reference](../cli-reference.md#query) and
  [validated query guide](../stage-content-cache.md#validated-local-query-reads)
  describe the same contract and example.

A local unkeyed proof detects accidental corruption and input drift under the
trusted-local-publisher contract. It is not authentication against malicious
recomputation of a graph/witness or interpreter distribution, is not
authoritative compiler evidence, and is not an indefinite filesystem lock.
A change after the verified consistency point needs a subsequent read. The
ordinary full reader may itself perform scoped compiler source validation;
only the validated SOURCE_ONLY path claims zero graph extraction. Already
ranked test suggestions can still use bounded test-framework reads. Status,
check, impact, feature, workspaces, compiler/semantic/workbook/Flyway layers
do not claim a new warm acceleration.

## Regression and independent review evidence

The initial named test set failed four new red checks, including hidden
extraction, missing proof, racing read, fresh subprocess. A first broader
check exposed three late unsupported binary/non-UTF8 publication failures
and one changed unavailable Flyway exit contract. The optional witness now
drops without blocking an otherwise valid guarded generation; the prior
Flyway diagnostic and exit 2 are restored. Subsequent regression tests
exercise the original contract plus proof/graph corruption, mutated toolchain,
invalid-to-valid bytes, transient template projection, meaningful late drift,
concurrent generation replacement during ranking, repeated racing source and
stable explicit stale or legacy fallbacks without writes.

The first published product `9436daa6521afb66af9139aa2d63f6653ee6e87b`
(tree `537c49ab36a11e80b548fb07e2059d161c7efa1c`) passed 370 scoped
checks (3 additional SKIP) and two actual native query checks. Its full suite failed
the existing S14 cross-process canonical-byte test: 3,454 PASS / 1,446 SKIP /
1 XFAIL / 1 FAIL, 348.21 s, raw exit 1. The independent
[REQUEST_CHANGES](https://github.com/p-rum/kgmaker/pull/290#pullrequestreview-6435550688)
correctly identified that the internal graph-body checksum included volatile
`generated_at`, so two otherwise identical generations had distinct private
metadata even after excluding the timestamp. A two-capture red probe
confirmed identical input hashes and different graph-body checksums.
The correction excludes only that nonsemantic timestamp from the stored body
checksum (retaining a string-shape check); the in-request graph generation
guard still hashes the entire authoritative file. The new deterministic
timestamp regression and integrity cases passed 6/6 before the corrected
integrated regression. [Initial hosted Python 3.13 job 156571472173](https://github.com/p-rum/kgmaker/actions/runs/50739598842/job/156571472173)
independently failed the same S14 test (3,455 PASS / 1,445 SKIP /
1 XFAIL / 1 FAIL). Python 3.11/3.12 were cancelled by matrix fail-fast;
six other jobs, including the historical Windows smoke, succeeded;
compiler job was ongoing at that observation. The corrected product's
six non-compiler jobs were green, Python matrix and compiler results
ongoing when observed by the designated reviewer. No overall corrected
CI PASS is inferred from those snapshots. The timestamp-corrected product
`4a0bb2f0a8241fb800b94e2874ebde653af4e6e7` passed the full suite
(3,457 PASS / 1,446 SKIP / 1 XFAIL, 466.18 s), 372 scoped PASS / 3 SKIP
(all three actual native regressions separately PASS), and the actual
20-process S14 source and pinned Kotlin checks (2 PASS). The second
[independent REQUEST_CHANGES](https://github.com/p-rum/kgmaker/pull/290#pullrequestreview-6435623426)
then found a separate conservative-path typed race residual: the actual
scanner's final source hash raised the ordinary `AnalysisError` exit 3,
which the generic local query converted to exit 2 without retry or stale
trace. No stale stdout or write escaped, but the specified retry was missing.
A dedicated `SourceSnapshotRace` subclass retains the original error
messages/exit code for other callers, and the provider translates precisely
this source/classifier race in the full producer and final hash into the
existing bounded query retry. Stable unavailable Flyway code-3 input errors
remain their ordinary explicit query exit 2, including activation after an
older eligible source-only witness. Independent actual final-hash mutation
reproduction now returned fresh bravo output after two reads with
RACE_RETRY, no graph change; repeated mutation returned exit 3/STALE, empty
stdout and actionable refresh. Four actual producer/hash once/repeated
races, the new warm-to-unavailable Flyway case and original publication
guards passed 18 focused cases. The locally corrected descendant
`d7b78ae998ab642e20b4a55546106f9465416653` / remote
`da808497355028ccedcc488645058938672b641e`, tree
`a4e91295607b5c0162c502da86733ff6a259a03b`, received independent narrow
APPROVE pending exact integration. Both earlier measurement cohorts are
retained separately below. Later observation: timestamp-corrected
[Test run 50740203630](https://github.com/p-rum/kgmaker/actions/runs/50740203630)
had all eight non-compiler jobs green and compiler pending. The final
integrated product's [Test run 50742465298](https://github.com/p-rum/kgmaker/actions/runs/50742465298)
and [PR Review Agent run 50742465286](https://github.com/p-rum/kgmaker/actions/runs/50742465286)
were queued/in progress at 06:28 UTC on 2026-12-21 (compiler, Python 3.12,
Windows and Gradle jobs started; other jobs queued). A later 06:30 UTC observation confirmed six completed
SUCCESS jobs (Python 3.12, Windows non-admin, both Excel jobs, Gradle,
rendering), while Python 3.11, Python 3.13 and full compiler job remained
pending. These hosted checks are supplementary under T045 revision 2;
no all-jobs current-head CI success is claimed.

Named regression files are [test_graph_provider.py](../../tests/test_graph_provider.py)
and [test_stage_content_cache.py](../../tests/test_stage_content_cache.py).
Their warm stage spies explicitly forbid full source extraction, template and
workbook producers and inspection stages in a fresh process. Additional cases
cover same-size restored-mtime edits, add/delete/rename, classifier-only and
racing classifier edits, graph-body and malformed witness corruption, source
and toolchain drift, stale retained compiler contexts, lock interruption and
non-local trace flag rejection. Real native query cases exercise both existing
JVM and TypeScript source verification with no implicit compiler process on the
read. The unchanged ordinary guard is also covered by
[test_graph_publication_concurrency.py](../../tests/test_graph_publication_concurrency.py).

Exact final integrated product checks (all raw exits 0):

```sh
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -rs
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -rs \
  tests/test_graph_provider.py tests/test_stage_content_cache.py \
  tests/test_graph_publication_concurrency.py tests/test_scanner.py \
  tests/test_production_scope.py tests/test_feature.py
KGMAKER_TEST_PETCLINIC_KOTLIN_ROOT="$PINNED_KOTLIN" PYTHONPATH=src \
  PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -rs \
  tests/test_incremental_equivalence.py -k 'test_s14_source_only_owners or test_s14_pinned_petclinic'
JAVA_HOME="$FULL_JDK21" PATH="$FULL_JDK21/bin:$PATH" \
  KGMAKER_WORKERS_HOME="$PINNED_WORKERS" KGMAKER_REQUIRE_WORKERS=1 \
  PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -rs \
  tests/test_graph_provider.py tests/test_production_scope.py \
  -k 'real_compiler_query or file_impact_configured_alias_and_compiler_caller'
git diff --check
```

| Check | Result |
|---|---|
| Full dependency-free suite | PASS 3,487 PASS / 1,446 SKIP / 1 expected XFAIL in 475.16s (0:07:55). Optional worker/build/renderer/Windows and pinned inputs retain explicit skips. |
| Exact scoped read/publication/source/feature regressions | PASS 377 / 3 SKIP in 166.52s (0:02:46). Three actual-worker skips separately exercised below. |
| S14 canonical and pinned Kotlin matrix (actual pin c8a715b8) | PASS 2 passed, 20 deselected in 131.03s (0:02:11). Source fixture and pinned project both repeat the 20-process oracle, persisted canonical bytes apart from capture time, mutation detection, no implicit reader writes. |
| Actual native scoped checks | PASS 3 passed, 49 deselected in 23.01s. Temurin JDK 21.0.6+7, Node 24.24.0, TypeScript 5.7.3; unchanged previously built worker source/distribution (JVM jar SHA-256 `021584a2c6b14626d8af4a6907aed1837dc7c8ee51da1d9ad56c3326b87e0e3b`, TS worker.cjs `0fefaa4c7a3936a90f9f06b8c5b257e4795f7ca7cb2b9db4086a2d9046ca7f9a`). The system JRE-only invocation was unavailable; the actual full JDK resolved it. |
| Exact installed-wheel pinned query protocol | PASS both pins, below; reference-host W06 unavailable. |
| Diff, documentary links and planner | PASS clean diff, existing task identities/dependencies retained; isolated planner recognizes PR_OPEN S18 and the MERGED S04/S43 receipts, no self-index. |

Scratch log SHA-256 receipts: final full `a0d795f22fdc4cfae356599c06b44ca73a013aa56baf0fd12e8a5f1ec6b84747`,
scoped `7f19616be198743f3ee1b4ec037365499f46c18116c9b1ad63ace0c3242cad4d`,
S14 oracle `58bf641287644de6b71df893972e3e62fe05617aa592544dd7b5ecf2bbc38ced`,
actual native `de43f23101a1e9987bfe893c16f19715c67c9f13bfcab0835dedb675cef4b426`.
Original failed full `073032c7ee6cf2930d83f9beec3c46f810168e4a2e4f9dc3715b687a56a0f6dc`; timestamp-corrected full
`faaf18fd136d939a8fdaa791967746a0b97ebe6072dafe04e7738b535748c07f`.
Actual raw observations JSON SHA-256 `e51231ba84506ecf4b0dd958d5341e725772b1f414049bd3e838bc2818581477`.

The isolated planner comparison on copies of actual task specifications and
inventory returned PASS: S18 moves from PLANNED/NOT_RUN/implement to
PR_OPEN/VERIFIED_IN_SCOPE/resume, with all direct dependencies unchanged.
The merged T043-S06 and T051-S04 remain MERGED/VERIFIED_IN_SCOPE with no
dispatch. All other operational rows remain identical; the shared T047
specification fingerprint changes because the S18 evidence link was added.
Serialized plan SHA-256 before
`8930c10abe85780bd78ebb5b60cce180a5d2d1848a7a278cc6cc76e25bc54ca4`,
after `aace7ae8f4aee7623b65a44196c76be1bc3a1e3bfe3e0c2935451f42d30fa899`.
All 26 new/changed relative links and anchors resolve. No dispatch or
self-indexing was performed.


## Actual pinned installed-wheel measurements

The original W06 reference host is not declared/available in this shared
executor. The observations below are the S18 local query slice only, not proof
of the W06 pilot performance target or the W05 corpus, selective-write no-op
and mutation equivalence, feature-preparation, or W07 scenario criteria.
All timings are process start to exit, including freshness validation and
the diagnostic stderr trace. No warm sample is discarded, and all are
checked against an actual fresh full recomputation in a separate clean
archive of the same pinned source tree using a legacy/proofless generation.
A byte manifest of the complete target regular-file tree is unchanged across
all measured queries.

[Raw samples, stage traces, ordered stdout, graph counts, input/target
manifests, wheel hashes, and host observations](../validation/t047-s18-queryReadEvidence.json)
retain the initial, timestamp-corrected and final integrated runs. Pinned targets:
[Spring Kafka 5c9c927](https://github.com/spring-projects/spring-kafka/tree/5c9c927e187f432025df3b7158e7d02559c8b866)
and [Kotlin Petclinic c8a715b8](https://github.com/spring-petclinic/spring-petclinic-kotlin/tree/c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae).
All three measured revisions used a wheel built from its exact archived product, installed
without dependencies in a new venv, fresh Git archives per pin, production
scope, limit 6, source-only worker distributions unavailable and no worker
execution. Final integrated wheel SHA-256
`e433513215226e0b10d98d3f586eb971ddb6c6ed4fdc72138391a44d2eaa25f5`; timestamp-corrected
`145c9f93ccffceb4fcb28a6ea239ad4c00dfe6d7e2c55a78652e79d5a15921af`;
initial wheel `ee985806a0ea97680ae8a3b8327de6ef670c0a9ae62f22cf1c484a04046c4577`.
The graph counts were 684 files / 11,594 nodes / 13,820 edges and evidence
(33,088,049 B authoritative store) for Kafka, and 70 files / 421 nodes /
430 edges and evidence (1,026,538 B) for Petclinic.

| Product / query (limit 6) | Initial cold scan (s) | Fresh full query (s) | Warm p50 (s) | Warm p95 nearest rank (s) | Warm max RSS (KiB) |
|---|---:|---:|---:|---:|---:|
| First candidate / KafkaTemplate | 64.197 | 66.669 | 1.7773 | 2.0288 | 178,084 |
| First candidate / findByLastName | 0.676 | 0.477 | 0.3107 | 0.7426 | 39,016 |
| Timestamp-corrected / KafkaTemplate | 61.784 | 64.832 | 1.5668 | 1.9406 | 178,088 |
| Timestamp-corrected / findByLastName | 0.593 | 0.559 | 0.2781 | 0.4895 | 39,016 |
| Final integrated / KafkaTemplate | 63.328 | 59.762 | 1.6498 | 1.8970 | 178,208 |
| Final integrated / findByLastName | 0.822 | 0.603 | 0.2895 | 0.5395 | 39,268 |

Each row contains **3 warm-up and all 30 measured separate process
invocations**; every warm-up and sample had exit 0, exactly
`VALIDATED_SOURCE_READ`, zero full extractions, the complete ordered stdout
identical to the independent fresh full computation, and the same target
regular-file manifest before/after the query sequence. The fresh full oracle
used a second identical archive with the private proof omitted; its trace
confirms one full producer invocation. The same stdout hashes were observed
on all three measured revisions: Kafka
`be0c82c8a901c840c1fadc0f12b5692faf05702741fb2867a56aafae56c4fc7e`
and Petclinic
`6f4eb6d451452c8d52838869c84b6f9d6c9a449922b56c39efee23c39ebe025a`.
KafkaTemplate.java:99 remains the first exact type declaration
(score 1000), followed by its actual constructors and tied definitions;
Kotlin OwnerRepository.kt:44 score 900 and OwnerController.kt:71 score 750
remain declaration versus SYNTAX_CANDIDATE, not compiler-backed caller
claims. No test or runtime execution is implied.

The timestamp-corrected Kafka median stage times in seconds were graph load 0.77823,
inventory 0.13775, hashing 0.05629, toolchain 0.04237, configuration
0.00312, ranking 0.30375, rendering 0.00003. The timestamp-corrected Petclinic median
graph load was 0.01974, inventory 0.01485, hashing 0.00386, toolchain 0.04990,
configuration 0.00226, ranking 0.01051, rendering 0.00001. Medians of stages
are not a sum of per-run wall-clock medians. Final integrated median stage
observations (seconds): Kafka configuration 0.00246, graph load 0.79565,
hashing 0.05630, inventory 0.12615, ranking 0.32656, rendering 0.00003,
toolchain 0.04187; Petclinic configuration 0.00263, graph load 0.02160,
hashing 0.00440, inventory 0.01680, ranking 0.01133, rendering 0.00001,
toolchain 0.05336. Process startup and other overhead is
included in the wall-clock samples. Cold scan is process end-to-end and is
not itself a read-stage trace.

Host: Linux 6.18.64 x86_64 / glibc 2.41, AMD EPYC 9V74, 9 available and
affinity CPUs, 10,206,448 KiB total memory, ext4 workspace, Python 3.12.16;
the source-only wheel requires no external dependency or compiler process.
All measured revisions ran alongside other regression work on a shared executor.
Kafka's initial 1-minute load-average range was 4.64–5.26; corrected
4.93–5.34; final integrated 4.71–5.24. Load before each process, memory and filesystem snapshots are
recorded in the raw evidence. The initial 2.0288 s p95 exceeded 2 s on this
runner and remains recorded; timestamp-corrected 1.9406 s is below 2 s on this runner.
Final integrated Kafka p95 1.8970 s is a further observation on the same shared host. None is a W06 reference-host PASS: the declared reference host is
unavailable and no exclusivity, calibrated variance, or complete workload
corpus is claimed.

Reproduction (run outside the KGMAKER development checkout; archive its
exact tested product into a temporary build directory first):

```sh
python -m pip wheel --no-deps --no-build-isolation . -w "$DIST"
python -m venv "$ENV"
"$ENV/bin/python" -m pip install --no-index --no-deps "$DIST"/kgmaker-0.1.0-py3-none-any.whl
git -C "$PINNED_CLONE" archive "$PIN" | tar -x -C "$TARGET"
"$ENV/bin/kgmaker" scan --root "$TARGET" --no-docs
"$ENV/bin/kgmaker" query "$QUERY" --limit 6 --root "$TARGET" --read-timings
```

Repeat the last command in 3 separate warm-ups and 30 measured subprocesses.
For the full oracle use a second fresh archive of that same pin, copy its
authoritative source-only graph while omitting only the optional
`validated_source_read` property, then invoke the same command; the reader
recomputes. Capture complete stdout/stderr, Python monotonic
`time.perf_counter()` immediately before process start to after exit,
Linux `os.wait4` child `ru_maxrss`, and per-invocation `os.getloadavg()`.
Calculate p50 as median and p95 as sorted sample at
`ceil(0.95 * 30) - 1` zero-based (no discarded samples), compare stdout
bytes and SHA-256 regular-file manifests. The recorded raw observations
contain executable argv and every stage; no unchecked saved-graph diagnostic
is counted as a successful fast read.


## Limits

No worker/stage replay, new compiler-backed scope, unchecked saved-graph
timing, change to selective-write dependency contracts or data/build/test/
runtime availability claim. Both source-only pinned measurements preserve
the previously verified S16 ordered ranking and provenance; the actual
native regression checks compiler paths conservatively rather than claiming
fast compiler reads. Independent final head review, PR readiness and merge
receipt remain distinct. Hosted CI status is time-bound as documented above; do not infer a successful current CI run from historical results or the local gates.

## Actual merge receipt

[PR #290](https://github.com/p-rum/kgmaker/pull/290) was independently
[approved under T045](https://github.com/p-rum/kgmaker/pull/290#pullrequestreview-6435864922)
against exact base `cd7b6ff6834d07abede394c0dc228af972150730` and head
`df0abbaf5375980c7fa9b6dfa02c9934bd7d7b2f`. Actual main merge
`3e85406412ae9e84a1ac0436af7e9515b0f5bb0d` (2026-12-21 06:36:45 UTC)
has those exact parents and the approved head tree
`73ef3d4ad56ceb81424571c9847449fe850a07b3`. The earlier tested product
`fba7358867c09c51cfdb41a21d0d079559fc91d3` / tree
`a8d7a5c3f7a2ddbc145e2ad8cf267cd8224b5f12` differs from that head only
in the six documented evidence/status files, no product or test changes.
Delivery is now `MERGED / VERIFIED_IN_SCOPE` for the bounded local
SOURCE_ONLY contract above. Hosted checks are supplementary and their
recorded time-bound status is not a claim of all current CI jobs passing.
[Canonical integration receipt and W02 regression](308_qualifyLocalDependencyPublication.md).
