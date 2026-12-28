# Preserve graph generations across local publication conflicts

[T047-S05, R05 and AC05](../tasks/47_addReliableIncrementalContext.md#t047-s05--atomická-generace-a-souběh)
· 2026-12-21 · [PR #320](https://github.com/p-rum/kgmaker/pull/320) · PR_OPEN / VERIFIED_IN_SCOPE.
Base `8be29944eb7a4333d616b6eb070103c221807e85` includes the S04 and
T003-S10-W06 dependencies. Original draft `fd23c159`. Rollback correction
`997900feac6068cfe23b9e4f45e95f4acb4046ea`. Updated test harness
`d70ce52f29e38db6c4b748e7558288b7cf751065`.

## Contract and corrections

1. [ChangePlan](../../src/kgmaker/change_plan.py) binds an exact generation and
   the candidate inputs. The [store](../../src/kgmaker/store.py) validates
   the full graph. The authoritative JSON remains the last rename. Indexes
   derive from that generation. The [journal](../../src/kgmaker/graph_transactions.py)
   and stable process lock coordinate explicit publication and recovery.
   Existing graphs remain readable. Preserve the journal and use a compatible
   writer for recovery before any downgrade.
2. Scan, hook and workspace producers guard classification, source, workbook,
   semantic and export observations. Queries and derived checks refuse an
   interrupted publication. Feature coverage explicitly omits a conflicted
   documentation index. See the [recovery example](../stage-content-cache.md#process-interruption-and-explicit-recovery),
   [CLI](../cli-reference.md#update), [feature](../feature-analysis.md) and
   [architecture](../architecture.md) guides and README. No public graph
   schema migration or new worker protocol.
3. [Independent review](https://github.com/p-rum/kgmaker/pull/320#pullrequestreview-6439721685)
   identified a catchable failure that left a foreign index beside the prior
   graph without a marker. The regression failed before the fix. Rollback
   now keeps the marker and staging when an attempted output matches neither
   the owned replacement nor the original. Other owned outputs still roll
   back. Read refusal, unsuccessful retry and explicit owner repair are tested.
4. [Prior CI](https://github.com/p-rum/kgmaker/actions/runs/50794977784/job/156754415980)
   failed six tests, reproduced locally. The negative-lookup wrapper now
   forwards producer hashes. Runtime import tests separate coordination marker
   renames from the ordered output assertions so the late edit still fires
   immediately after both views. The checks for rollback and no worker launch
   remain in place.
5. The W04 cancellation regression previously expected immediate cleanup
   even with an unrecognized external edit. Three concurrent-output cases
   failed after the rollback fix. Test revision `7e216dbf4fd34fde45beae1efba9bbac061297b1`
   verifies every original output, the independent bytes, retained journal
   inventory, refusal to overwrite on retry, explicit prior-byte restoration
   and clean-scan parity after recovery. All nine cases passed with
   `PYTHONPATH=src python -m pytest -q -rs tests/test_reverse_dependency_index.py -k test_w04_cancelled_update_never`.
6. Independent local review reproduced two false current reads if a
   writer cancelled after replacing the views and index, then removed
   its journal during the read. Both regression cases failed at
   `7e216dbf`. At `b7930566c36e01b10679458517ff2276a0bd8eb5`,
   [check](../../src/kgmaker/cli.py) compares both view identities
   around the captured graph and [side reads](../../src/kgmaker/store.py)
   bind the index entry as well as the graph revision. A missing entry
   cannot be filled by a transient read. A graph-only publication still
   permits a coherent check of the captured generation and unchanged views.

## Checks and boundaries

Linux CPython 3.12.14, pytest 8.3.4, isolated targets. Use
`PYTHONPATH=src python -m pytest -q -rs` unless specified.

- [Atomic generations](../../tests/test_atomic_generations.py) PASS 21 at `997900fe`
  from an isolated wheel with Python source byte comparison. Build with
  `python -m pip wheel --no-build-isolation --no-deps --no-index .`, install
  into a separate target and run `python -m pytest -q -rs -o pythonpath= tests/test_atomic_generations.py`.
  Includes actual local concurrent processes, pre/post-commit termination,
  first publication, recovery and captured input changes.
  At `b7930566` the same installed command with
  `tests/test_atomic_generations.py tests/test_scanner.py` passed 67
  with zero skips. Both independent cancellation reproductions now refuse
  transient results. The original captured Confluence check still passes.
- `tests/test_negative_lookup_invalidation.py tests/test_runtime_trace_producer.py -k 'test_final_guard_rolls_back_after or test_runtime_import_validates_payload_once or test_v1_cli_rechecks_worker or test_real_jdk21_v2_cli_rechecks_bytecode'`
  PASS 7, zero skips with the prepared JDK and worker. Repeated against
  the installed `b7930566` wheel with `-o pythonpath=`. PASS 7 / SKIP 0.
- `tests/test_reverse_dependency_index.py -k 'test_actual_jvm_isolated_stale_peer_publication_and_guards or test_w04_cancelled_update_never'`
  on a changing checkout returned one K2 failure when the extraction engine
  detected changed source during inspection. Repeated against the fixed
  `b7930566` installed wheel with `-o pythonpath=`, K1 and K2 workers.
  PASS 11 / SKIP 0.
- `tests/test_incoming_invalidation.py tests/test_incremental_equivalence.py -k 'incoming_invalidation or actual_typescript or actual_jvm'`
  PASS 12 / SKIP 1 awaiting Gradle. Rebuilt K1 worker with Temurin 21.0.13.1,
  Kotlin 2.1.10, Jackson 2.18.2 and prepared TypeScript 5.7.3 on Node 24.22.3.
  Actual Java member and TypeScript module resolver lookup checks passed.
  With Gradle 8.13, KGMAKER_TEST_GRADLE and local prepared worker paths,
  `tests/test_incremental_equivalence.py -k 'actual_jvm or actual_typescript or (changed_kotlin_body and k1)'`
  PASS 3 / SKIP 0 including the previously skipped artifact case.
- `tests/test_completion.py tests/test_completion_handoff.py` PASS 63.
- Local combination of #317 (`82b0d78e`), #319 (`4e0e3f73`) and #320
  (`d70ce52f`) kept both incident_lessons and impact_paths in the optional
  context list. With the prepared native tools, PASS 125 / SKIP 0 across
  `tests/test_context_paths.py tests/test_incident_followup.py tests/test_atomic_generations.py tests/test_feature.py tests/test_feature_fixture.py tests/test_context_roles.py`.
  This was a disposable integration and leaves main unchanged.
- Repeated the combined checks on `82b0d78e`, `38637e6b` and `b7930566`.
  Source merged automatically. PASS 128 / SKIP 0.
- Independent local T045 product review on `b7930566` against `8be29944`
  confirmed both corrected reads and passed the atomic and scanner suites
  (67 checks). No outstanding material finding in scope.
- `git diff --check main` PASS. See the PR for the full rerun, hosted
  checks and exact-head review status. No merge.

Local cooperating processes only. Windows locking NOT_RUN locally. Network
filesystems, power-loss durability, hostile edits, old concurrent writers and
recovery of independent feature or documentation transactions are outside
this scope. ChangePlan coverage remains PARTIAL.

## Base integration, 2026-12-27

T047-S05 / T047-AC05 and T047-S08 / T047-AC08: integrated main
`3eee721a8e9e63f3b70e045f841a51bba70b258c` into
`8725b6dc2d92a958d668d88be18d850b687452a9`. The change-record index
conflicted because both branches added a record at the top. Kept entries
334 and 332 in descending order; source changes merged automatically.
Both existing contracts and record filenames remain unchanged. For example,
the index links to both generation recovery and bounded agent context.
The overlapping CLI and feature changes were inspected for compatibility;
native worker and Windows coverage remains limited as noted below.

- `PYTHONPATH=src python -m pytest -q -rs tests/test_context_paths.py tests/test_atomic_generations.py tests/test_feature.py tests/test_feature_fixture.py tests/test_context_roles.py tests/test_scanner.py`:
  FAIL initially because pytest was unavailable. Installed the CI-pinned
  pytest 8.3.4 into `/tmp/kgmaker-merge-test-deps`.
- `PYTHONPATH=/tmp/kgmaker-merge-test-deps:src python -m pytest -q -rs tests/test_context_paths.py tests/test_atomic_generations.py tests/test_feature.py tests/test_feature_fixture.py tests/test_context_roles.py tests/test_scanner.py`:
  PASS 157, SKIP 2 (prepared Spring classpath unavailable).
- `PYTHONPATH=/tmp/kgmaker-merge-test-deps:src python -m pytest -q -rs tests/test_graph_publication_concurrency.py tests/test_negative_lookup_invalidation.py tests/test_reverse_dependency_index.py tests/test_runtime_trace_producer.py tests/test_evidence_ranking.py`:
  FAIL 23 setup errors because the selected JDK 17 cannot compile release 21;
  567 passed and 41 skipped.
- `JAVA_HOME=/usr/lib/jvm/temurin-21-jdk-amd64 PATH=/usr/lib/jvm/temurin-21-jdk-amd64/bin:$PATH PYTHONPATH=/tmp/kgmaker-merge-test-deps:src python -m pytest -q -rs tests/test_graph_publication_concurrency.py tests/test_negative_lookup_invalidation.py tests/test_reverse_dependency_index.py tests/test_runtime_trace_producer.py tests/test_evidence_ranking.py`:
  PASS 567, SKIP 64 (prepared JVM workers or Maven exporter unavailable).
- Native worker-specific checks and Windows execution: NOT_RUN locally. Hosted
  checks on the integration head and independent current-head review: NOT_RUN.
- `git diff --check HEAD`: PASS on the resolved integration tree.

## Replacement stage cleanup, 2026-12-27

T047-S05 / T047-AC05. If refreshing the publication journal raises an
I/O error after the optional source-read proof is discarded, the replacement
stage now participates in existing rollback cleanup. A failed refresh
preserves the prior graph and views. The transaction keeps its existing
rules for a journal that needs explicit recovery.

- `test_failed_journal_refresh_cleans_replacement_stage` failed on the
  original `61dc1a469d1175829ca4f98dcaa0325394b2429d` store at the residual
  staging-file assertion, after verifying the prior output bytes and journal
  removal. With the cleanup patch, the same test passed and a retry published
  the candidate. Both runs isolated the real store and journal code and
  injected an `OSError` during journal refresh.
- The patched Linux product projection used the verified current-main
  product files and all 27 official PR path changes. On CPython 3.13,
  pytest 8.3.4 and Temurin 21, the generation, scanner and feature checks
  had 157 passing tests and three skips. Two skips required a prepared
  Spring Security and Bean Validation classpath. The Markdown parser test
  skipped in that run passed separately with the pinned parser.

  ```sh
  PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
    python -B -m pytest -q -rs -p no:cacheprovider --tb=short \
    tests/test_context_paths.py tests/test_atomic_generations.py \
    tests/test_feature.py tests/test_feature_fixture.py \
    tests/test_context_roles.py tests/test_scanner.py
  ```

- Publication, concurrency, dependency and content-cache checks on the
  same patched projection had 680 passing tests and 64 skips. Sixty
  required a K1 worker, three required a K2 worker and one required a
  trusted Maven exporter.

  ```sh
  PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
    python -B -m pytest -q -rs -p no:cacheprovider --tb=short \
    tests/test_graph_publication_concurrency.py \
    tests/test_negative_lookup_invalidation.py \
    tests/test_reverse_dependency_index.py tests/test_runtime_trace_producer.py \
    tests/test_evidence_ranking.py tests/test_stage_content_cache.py
  ```

- Verification in a complete official checkout and the full standard
  test suite are both `NOT_RUN` for this candidate. The skipped
  dependency cases and Windows locking remain unverified. The published
  head's `Test` and `PR Review Agent` runs
  reported `action_required` and had zero jobs. The local candidate has
  no hosted run.

## Confluence report destinations, 2026-12-27

T047-S05 / T047-AC05. Scan and documentation checks share the resolved
report-path validation for the graph, generated views, Confluence index and
publication coordination files. The documentation CLI rejects overlaps
before acquiring a publication marker. Direct documentation checks validate
before writing a report or updating the index.

On Linux, `tests/test_scanner.py tests/test_atomic_generations.py` had
85 PASS / 0 SKIP on the product projection of published PR head
`32800a570cceddd8348238edeb69b87d5103e19b` with this correction. All 17
new checks passed, covering both documentation actions, the direct API,
existing output bytes and rejected reports in an empty target. The scanner
suite exercised valid report destinations.

## Base integration, 2026-12-28

T047-S05 / T047-AC05 and T061-S02 / T061-AC03–04: integrated main
`97d9c59cdf6d56ae15ca75b9fdf4648617a04bc5` into
`55dd6b83fd88b1c20a7a9acf47b379b372c56774`. The change-record index
conflicted because both branches added a record at the top. Kept entries
334 and 333 in descending order; source changes merged automatically.
Both contracts and published record filenames remain unchanged. For example,
the index links to generation recovery and incident follow-up. Reviewed the
overlapping CLI and context changes; the other guides and acceptance rows
retain their respective behavior and historical evidence.

- `python -m pytest --version`: FAIL because pytest was unavailable. Installed
  CI-pinned pytest 8.3.4 into `/tmp/kgmaker-merge-320-deps`.
- `JAVA_HOME=/usr/lib/jvm/temurin-21-jdk-amd64 PATH=/usr/lib/jvm/temurin-21-jdk-amd64/bin:$PATH PYTHONPATH=/tmp/kgmaker-merge-320-deps:src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -B -m pytest -q -rs -p no:cacheprovider tests/test_context_paths.py tests/test_incident_followup.py tests/test_atomic_generations.py tests/test_feature.py tests/test_feature_fixture.py tests/test_context_roles.py tests/test_scanner.py`:
  PASS 187, SKIP 3 (prepared Spring classpath and offline Surefire repository
  and exporter unavailable).
- `JAVA_HOME=/usr/lib/jvm/temurin-21-jdk-amd64 PATH=/usr/lib/jvm/temurin-21-jdk-amd64/bin:$PATH PYTHONPATH=/tmp/kgmaker-merge-320-deps:src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -B -m pytest -q -rs -p no:cacheprovider tests/test_verification_records.py tests/test_memory.py tests/test_delivery.py tests/test_provenance.py tests/test_release_handoff.py`:
  PASS 156, SKIP 1 (prepared offline Maven repository and exporter unavailable).
- `git diff --check HEAD`: PASS on the resolved integration tree.
- Native worker-specific checks, Windows execution, hosted CI and independent
  current-head review: NOT_RUN. The omitted integrations remain unverified.

## Confluence validation origin, 2026-12-28

T047-S05 / T047-AC05. Main base `97d9c59cdf6d56ae15ca75b9fdf4648617a04bc5`,
previous PR head `c88785a8c441cee97041a84ec40edcf2619ba4ae`.
A graph-only publication could leave older Confluence assertions eligible even
when the new code contradicted a previously verified assertion.

`scan` and `docs check` record a fingerprint of the ordered code graph used
for validation, excluding the export overlay and the capture timestamp.
Validation considers declaration edges before falling back to edges from the
containing file. A local feature reader reuses assertions while the code graph
and export inputs match. An unbound or stale index yields a coverage limitation.
A prepared packet becomes stale if previously verified coverage becomes
unavailable, even when it had no conflicts. `docs check` writes one validated
index. The binding is optional metadata in the existing Confluence index format.
The existing publication side-byte and generation checks remain in place.
Workspace coverage, configuration switches, the graph schema and the worker
protocol keep their existing contracts.

```bash
kgmaker scan --root .
kgmaker docs check --root . --confluence-dir /path/to/offline-export
```

Cloud regression `tests/test_scanner.py::test_feature_confluence_validation_tracks_the_graph_it_checked`
on the exact previous head tree `8118a735d7b02a461e3464be00e49dd37ef806e4`
with only the regression staged (tree `c28850f4a5841905f8ccb889b18d6cea6d7f1c6f`)
failed at the stale-coverage assertion with raw pytest exit 1. The first
corrected selection (scanner and methodology conflict modules) passed
74 tests with zero skips and raw exit 0.

On the corrected source and test tree
`ce75a7e02d6fb4800e8fa6eb42b3c2dd479ea35e`, the scanner, methodology
conflict, feature, feature fixture, atomic generation, graph publication
concurrency and stage content cache suites passed 406 tests with zero
skips and raw pytest exit 0. The offline pinned JVM worker build returned
exit 0 with JDK 21.0.6+7. Two separate disposable target fixtures exercised
real Javac and Kotlin evidence through scan, docs check and scoped feature
snapshot, one each for K1 and K2. Both passed with zero skips and raw
pytest exit 0. The Windows standard-user pilot and customer runtime
validation were outside these checks.
The default Cloud suite on the first corrected source and test tree
reported 3,805 passes, 1,468 skips and one expected failure with raw exit 0.
This run used the default optional-toolchain selection.

## Publication races during rollback and validation, 2026-12-28

T047-S05 / T047-AC05. Main base `97d9c59cdf6d56ae15ca75b9fdf4648617a04bc5`,
previous PR head `dddf6be4ff2e14f27d512ad3e9c21c6be44c3cbd`.
Four findings concerned an independent edit before the first output rename,
a stale-view result during an overlapping publication, and input mutations
during export or producer verification.

- The graph transaction rolls back outputs it still owns, then checks all
  prepared destinations against their original state. It preserves any foreign
  edit and retains recovery evidence when a destination needs reconciliation.
  After reconciliation, retry the same explicit graph command.
- `kgmaker check --root ./service` validates the final view and publication
  observation before returning either current or stale. Exit 2 still means
  stable stale documentation. Exit 3 reports interrupted verification.
- Producer verification checks workbook inventory and each observed entry after
  hashing. External export verification compares the page list, directory
  identity and the final metadata of pages, approvals and attachments, including
  previously missing references. This supplements validation against captured
  input hashes.

The change uses the existing graph recovery journal, CLI flags and action
codes. The graph schema and worker protocol keep their existing contracts.
Power-loss and network-filesystem recovery remain outside the local contract.

On the previous product tree, the rollback and view regression selection
returned raw pytest exit 1, with five failures and one passing control.
Two authoritative-graph guard tests also failed at the missing recovery marker.
The six input-verification cases on test-only tree
`1ebc2e62483e5ea9257a636c513a08085438ec64` failed at the missing conflict
with raw exit 1. The updated rollback tests verify refusal while foreign bytes
remain and a successful retry after reconciliation.

On exact combined source and test tree
`7ddabf67e03168957c10859578f7d85c3b28dfa4`, the 12 race and reconciliation
cases passed with raw pytest exit 0. Scanner, methodology conflict, feature,
feature fixture, atomic generation, graph publication concurrency and stage
content cache modules passed 418 tests with zero skips and raw exit 0.
The two real Javac and Kotlin fixture cases passed with zero skips and raw
exit 0 on the same product sources after selecting the pinned built workers.
The first invocation used an inherited worker directory and exited 1 during
fixture setup. The Windows standard-user pilot and customer runtime validation
were outside these local checks.

## Integration after the S08 ledger merge, 2026-12-28

Previous PR head `775dda650cf0a960ac6d2d3e3f069c5ce619a173`.
Main `b4fdee5ab695995ff82b77ffef1fee6f1570e767` merged the S08 delivery
record in #322. The only conflict was the changelog index. The index keeps
337, 334, 333 and 332 in descending order. Both acceptance and progress
updates are retained.

The production and test bytes match the previous PR head. Its exact full
Cloud suite passed 3,817 tests with 1,468 skips, one expected failure and
raw exit 0. Its focused and pinned K1/K2 evidence is recorded above. The
isolated combination with the actual new main tree passed 99 completion,
handoff and atomic generation tests with zero skips and raw exit 0. The
indexed diff check passed.
