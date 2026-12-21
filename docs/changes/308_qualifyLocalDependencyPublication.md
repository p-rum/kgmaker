# Qualify exact positive local dependency invalidation at publication

Date: 2026-12-21.

- Task: [T003-S10-W02](../tasks/T003-S10-02-reverseDependencyIndexes.md), steps 1–5, W02-AC01–04; contributes to T003-AC10. The W03 negative-lookup requirement is separate.
- Original development base: `b1803e7927bacf482b6c88270498451b0deea30d`.
- Delivery: PR_OPEN / VERIFIED_IN_SCOPE candidate [#293](https://github.com/p-rum/kgmaker/pull/293) (`fix/t003-s10-02-selective-publication`). The existing merged read-only checkpoints remain historical; actual merge of this write package is still pending.
- Actual integrated base: `3e85406412ae9e84a1ac0436af7e9515b0f5bb0d` ([merged S18 below](#actual-s18-merge-receipt)). Tested local product `ccb6358d8b4c392644b860709953eaad1560ac5b`, published draft product `a8eb7fb82a87e78532e8d394b0cc7e9d3d36a208`, identical tree `89e53e37339018a240e0b300666089a08b2549d8` (remote direct parent is that actual base); this evidence note is a documentation-only descendant.

## Step 1 — problem and baseline reproduction

The existing `impact --evidence-only --format json FILE` obtained positive historical compiler, Flyway, OpenAPI and immutable feature receipt reasons from the saved generation. The ordinary publisher rebuilt the source projection and already retired invalid compiler captures, but its previous write diagnostics did not provide a single generation-bound record qualifying the exact affected set across these authorities. A stale compiler proof or former schema/contract projection could not be called freshly qualified merely because a candidate existed. Raw-only cited documentation (including an ordinary `.txt` outside the structural graph) could also change without a structural delta.

The new source fixture fails on the original base because publication does not persist the required transition. In initial W02 product `0b5ffeec2a0409355c50e1238324d5ad2c98c115`, the receipt-only regression returned success (0), rather than 3, when a separately observed non-indexed changed receipt input drifted after view replacement. In `5021ea3a111957f9840324145ef65cfb6044a5ff` the unchanged independent non-indexed receipt input could still drift after view replacement without discovery. Both are real isolated targets, not mocks of compiler output. Corrected publication fails closed in those cases and preserves every prior graph/view/analysis byte. Independent review on `3554b6b493c9766c7243bc95a291bb4b94bd5d09` reproduced malformed optional history (`affected=[null]`, nonhash previous generation with recomputed checksum). Seventeen malformed shape variants failed against that exact product, including a recomputed integrity digest. Correction `610d7a4b54c0f52817802818b4becb5e36e1854f` validates required historical row shapes; 23 focused tests pass including actual direct/inherited receipt invalid revision with recomputed checksum.

## Step 2 — authority, reuse and compatibility

- `graph_provider.py`: share the former positive index and transitive traversal, the applied receipt reader, and the confined regular-file/raw hash observation with the read-only report. Bind qualification to the former saved graph and candidate capture, not a new graph/resolver. Source-normalized differences and raw observations are separate. All admitted independent receipt paths are included in the extra final guard, including no-affected and unchanged-retry cases. Positively confirmed absence is distinct from unavailable/non-regular or excluded input.
- `feature.py`: the existing exact receipt/packet/candidate validation can read all admitted local citations instead of only supplied paths. Direct and inherited reasons retain exact analysis, revision, evidence and conclusion IDs. No additional receipt/cache/catalog, no rewriting or current validity assertion.
- `model.py`, `store.py`: add optional historical `dependency_publication` to the store serialization only. `previous_graph_sha256` is exact former store bytes, `published_graph_fingerprint` is the logical candidate identity. `affected` includes outcome and reasons, raw/normalized inputs and boundary diagnostics, and `record_sha256` checks integrity only (not authenticity). The record belongs to the same atomic graph/view transaction. Existing v1/v2/v3 graph data remain readable; an invalid optional record (including wrong required scalar/hash/row shapes despite a matching checksum) is dropped and cannot become current compiler/schema/feature authority. Heterogeneous schema witness details are retained. Logical graph equality, rendering and fingerprint remain independent of the historical metadata.

## Step 3 — writer integration and explicit boundaries

- `cli.py`: local scan, build/update aliases, and hook-context opt in at the same store commit, under the existing generation revision and final ordinary source/Flyway guards. `inspection.py`: native JVM and frontend publishers carry the separately captured raw source snapshot (worker stage codec is not a source-capture authority), use the same gate and require raw and normalized capture consistency. No new native worker or hidden project process.
- Reject a candidate retaining explicitly invalidated historical compiler evidence, prior schema replay snapshot, or old OpenAPI raw registration. Existing fresh compiler contexts independently validated against their exact sources retain their facts. A changed capture retires its old authority as a whole; the audited exact caller set does not imply the remaining facts in the same stale capture are safe.
- JSON evidence-only impact retains current path-scoped rows. The optional `last_publication` is the latest positive historical event, not current impact or completeness. A later unrelated write or retry may retain earlier event fingerprints. Previously stale receipt observations may accompany a new technical transition without representing a newly stale revision. Source processing still performs ordinary replay. A receipt's bytes and globally conservative packet-validity behavior remain unchanged; W05 selective feature revision is not delivered here. A concurrently new/revised receipt applied after the qualification capture is outside that historical receipt set and remains subject to live validation. Cross-store recovery is separate.
- Negative lookup/new-source invalidation W03, full/incremental equivalence W04, selective feature revision W05, cache/concurrency recovery W06, cross-workspace dependency qualification, unsupported and excluded evidence remain outside this scope. RECHECK is not proof of compatibility, live database/data availability, complete call reachability, or runtime behavior.

## Step 4 — acceptance and exact verification

Relevant tests:

- `test_actual_javac_records_historical_callers_only_in_local_publication`: actual JDK 21, direct/transitive callers, independent content-verified compiler context byte-equivalent, simultaneous Flyway and OpenAPI projections/receipt qualification, late drift rollback; read-only oracle compared to publication outcomes, explicit actual caller identities.
- `test_actual_jvm_isolated_stale_peer_publication_and_guards`: real K1/K2 independent source retention and stale peer retirement.
- `test_actual_javac_signature_change_reaches_transitive_callers_without_workers`: independent positive read evidence.
- `test_actual_frontend_publication_retains_javac_flyway_and_index_owner`: real JVM/TypeScript frontend writer common gate.
- `test_local_source_publication_records_exact_generation_bound_dependency_transition`, `test_write_gate_rejects_historical_projection_relabelled_as_fresh`, `test_raw_contract_publication_preserves_exact_receipt_reasons_and_ignores_corrupt_audit`, `test_publication_qualifies_raw_receipts_without_structural_dependency_witnesses` — exact historical outcomes, receipt-only raw drift, independent receipt, retry and later unrelated changed fingerprint, malformed optional history, atomic rollback, no implicit processes.
- Existing graph publication and compatibility fixtures, legacy v1/v2/v3 and FIFO input, untouched evidence-only read contracts. The historical Flyway warm/cold comparison explicitly checks the new event separately and compares the entire remaining graph; it does not ignore arbitrary fields.

## Exact integrated gate and installed evidence

The detached product was kept immutable throughout every run. CPython 3.12.16;
actual native workers are the prepared Temurin 21.0.6+7 Javac/K1/K2 and
TypeScript worker set with Node 24.24.0 (`JAVA_HOME` points to the actual
JDK, `KGMAKER_WORKERS_HOME` to the prebuilt worker directory, and both
`KGMAKER_REQUIRE_WORKERS=1` and `KGMAKER_REQUIRE_K2=1` are set for native
checks). No worker download, build, runtime execution or database contact
is used for local source refresh.

| Gate | Outcome |
|---|---|
| Full source `PYTHONPATH=$PWD/src python -m pytest -q -rs` | 3,511 PASS / 1,446 SKIP / 1 expected XFAIL, 313.06 s, raw exit 0 |
| Focused actual native source command below | 31 PASS / 0 SKIP / 241 deselected, 186.75 s, raw exit 0 |
| Fresh installed wheel focused command below | 25 PASS / 0 SKIP / 211 deselected, 25.42 s, raw exit 0 |
| Wheel build/install (`pip wheel --no-build-isolation --no-deps`, clean venv `pip install --no-deps`) | PASS; SHA-256 `da3ebcf39793018ca12273ac66e7aeb702f3143312e2a17917a784e62b3733f0`; all 126 tracked Python modules byte-identical to the exact product; package loaded from the wheel venv |
| Prior frozen correction `610d7a4b...` | 330 source/concurrency PASS / 39 required-native SKIP; 28 actual native/focused PASS; independent targeted 23 PASS and preliminary approval |

The full source suite uses no prepared worker requirement flags and explicitly
skips unavailable native build/runtime/Windows/Excel/UI fixture dependencies;
the scoped real native checks above have no skips. No complete build-system,
Kotlin/Java runtime, cross-workspace, W06 reference-host or hosted matrix PASS
is inferred. Earlier mutable test received `Extraction engine/launcher changed
during inspection` while implementation was edited; no PASS is claimed for
that invalid run. Two superseded broad/focused native sessions on old products
were canceled (exit 130); the prior exact focused and full results were retained
as historical only. A first source-only invocation lacked a PYTHONPATH for four
nested CLI FIFO subprocesses; those same four passed when supplied the absolute
path, and the complete detached rerun 312 PASS / 39 SKIP did not weaken checks.
The exact final broad full suite and installed gates supersede those trials.

Focused reproduction in detached product, with the above real native toolchain
and absolute `PYTHONPATH` pointing to its `src` (or the wheel's separate test
dependencies, never source, for installed tests):

```sh
# Use real prepared worker/JDK paths; replace placeholders with absolute paths.
export JAVA_HOME="$PREPARED_JDK" PATH="$PREPARED_JDK/bin:$PATH"
export KGMAKER_WORKERS_HOME="$PREPARED_WORKERS"
export KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1
PYTHONPATH="$PWD/src" python -m pytest -q -rs tests/test_reverse_dependency_index.py tests/test_graph_provider.py -k 'actual_javac_records_historical_callers_only or actual_jvm_isolated_stale_peer_publication_and_guards or actual_javac_signature_change_reaches_transitive_callers or local_source_publication_records or write_gate_rejects_historical or raw_contract_publication or publication_qualifies_raw_receipts or actual_frontend_publication_retains_javac_flyway_and_index_owner or malformed_dependency_publication_history or publication_history_coexists or real_compiler_query_remains_conservative_and_offline'
# Independently install the freshly built wheel in a new venv; use pytest from
# the prepared dependency environment and explicitly suppress source injection.
PYTHONPATH="$TEST_DEPENDENCY_SITE_PACKAGES" "$WHEEL_ENV/bin/python" -m pytest -o pythonpath= -q -rs tests/test_reverse_dependency_index.py -k 'actual_javac_records_historical_callers_only or local_source_publication_records or raw_contract_publication or publication_qualifies_raw_receipts or malformed_dependency_publication_history or publication_history_coexists or write_gate_rejects_historical'
```

The integration fixture `test_publication_history_coexists_with_validated_source_query`
uses a real OpenAPI operation change and verifies both optional store fields in
one committed generation. The `validated_source_read` checksum includes W02
history and excludes only S18's nonsemantic timestamp; it is not a graph
fingerprint or authenticity assertion. The raw generation identity remains
fully guarded. The actual production-scope `alpha` query executes zero full
extractions, returns identical ordered reference output to a copy deliberately
lacking the read proof, and preserves target bytes. An unchanged second scan
retains the exact history and issues a new validated read witness. The late
non-indexed receipt drift fixture exercises both guard paths in the same
integrated store transaction.

### Pinned installed warm-read regression after W02-enabled rescan

Archive each exact project pin into independent disposable targets. The second
explicit scan uses an already-published generation, so the W02 qualification
path runs; these pinned source sets themselves remain unchanged (the separate
positive-transition fixture above proves history and query coexistence). Copy
the graph into an independent archive of the same pin, removing only the S18
optional read proof for the full-query oracle. For each target run the same
`kgmaker query QUERY --limit 6 --root TARGET --read-timings` three warmups and
30 measured independent installed-wheel processes. All 66 invocations have
`VALIDATED_SOURCE_READ`, zero full extractions, byte-identical ordered stdout
to the independently recomputed reference, and identical complete regular-file
manifest before and after reads. The cold/second scan and full oracle are
separate actual processes, not included in the warm percentile.

| Actual pin / query | Cold scan | Second scan (W02 enabled) | Full oracle | Warm p50 / p95 | Peak child RSS |
|---|---:|---:|---:|---:|---:|
| Kotlin Petclinic `c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae` / `findByLastName` | 0.7228 s | 0.7611 s | 0.6390 s | 0.2844 / 0.4478 s | 39,392 KiB |
| Spring Kafka `5c9c927e187f432025df3b7158e7d02559c8b866` / `KafkaTemplate` | 61.7138 s | 63.2237 s | 55.2257 s | 1.4767 / 1.8695 s | 178,252 KiB |

The exact wheel, per-sample timings/stage traces/RSS/load, source manifests,
ordered outputs, raw log SHA-256 and exact test result records are in
[local publication evidence](../validation/t003-s10-w02-localPublicationEvidence.json).
The S18 [measurement procedure](307_validateUnchangedLocalQueries.md#actual-pinned-installed-wheel-measurements)
uses monotonic process wall time, `os.wait4` child peak RSS, p50 median and
p95 nearest rank over all 30 measured samples (no exclusions). Here the same
procedure includes the second explicit scan of each pin before the warm reads.
These are shared-executor observations; the W06 declared reference host was
unavailable. No full performance-budget verification is claimed.

At 06:44 UTC 2026-12-21, the exact published product's
[hosted Test run 50745022838](https://github.com/p-rum/kgmaker/actions/runs/50745022838)
had Gradle and rendering green, other seven jobs pending. No pending check is
counted as PASS. Review/readiness/merge are separate under T045 revision 2.

## Step 5 — scope and delivery

[README](../../README.md#inspection-cache-and-impact), [stage and publication guide](../stage-content-cache.md#generation-bound-local-invalidation), [CLI reference](../cli-reference.md#impact), [production scope](../production-scope.md) and [acceptance inventory](../acceptance-inventory.md#t003-s10-w02--reverse-dependency-indexy) separate historical positive evidence from current authority and include verification boundaries. The local positive-write acceptance is **VERIFIED_IN_SCOPE on the exact candidate** and delivery remains PR_OPEN. W03 requires actual MERGED / VERIFIED_IN_SCOPE W02, not the prior read-only checkpoint or this draft. The overall T003-AC10 and W03–W06 remain separate.


## Actual S18 merge receipt

Also records the [T048-S09 / T048-AC11 integration checkpoint](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff) for [T047-S18 / T047-AC18](../tasks/47_addReliableIncrementalContext.md#t047-s18--fast-reads-with-validated-freshness).
The previously approved [PR #290](https://github.com/p-rum/kgmaker/pull/290)
was actually merged at `3e85406412ae9e84a1ac0436af7e9515b0f5bb0d`
(2026-12-21 06:36:45 UTC), exact parents
`cd7b6ff6834d07abede394c0dc228af972150730` and
`df0abbaf5375980c7fa9b6dfa02c9934bd7d7b2f`, tree
`73ef3d4ad56ceb81424571c9847449fe850a07b3` identical to the approved head.
[Independent T045 APPROVE](https://github.com/p-rum/kgmaker/pull/290#pullrequestreview-6435864922)
was anchored to that exact pair. Earlier exact tested product
`fba7358867c09c51cfdb41a21d0d079559fc91d3` / tree
`a8d7a5c3f7a2ddbc145e2ad8cf267cd8224b5f12` differs from reviewed head only
in six documentation/evidence files (no product/tests difference). The
3,487 full PASS/1,446 SKIP/1 expected XFAIL, 377 scoped PASS, real native
3 PASS and pinned S14 2 PASS plus the actual pinned 3+30 identical
zero-extraction queries per project are separately recorded in
[Change307](307_validateUnchangedLocalQueries.md#actual-merge-receipt) and
[its raw observations](../validation/t047-s18-queryReadEvidence.json). The
acceptance and progress matrices now record S18 `MERGED / VERIFIED_IN_SCOPE`.
This is bounded source-only query evidence, not warm compiler/stage replay or
W06 reference-host verification. S18's prior product CI had eight other
jobs green and compiler pending at the 06:44 UTC observation; no full hosted
CI PASS is claimed. The W02 combined proof and pinned regression above confirm
the two guards remain compatible on this exact integrated base.

## Actual W02 merge receipt

[PR #293](https://github.com/p-rum/kgmaker/pull/293) was independently
[approved under T045](https://github.com/p-rum/kgmaker/pull/293#pullrequestreview-6435969840) on
exact base `3e85406412ae9e84a1ac0436af7e9515b0f5bb0d` and head
`27210a3ff8c2b4745e39450c77e1bbf89a07ccdc`. Actual main merge
`fd48e5dcdead13f8f24b5c9687894c5715b239b7` (2026-12-21 06:49:14 UTC) has
those exact parents and the approved head tree
`1697337f062822163cbc9e82e8c08ae5145c17f8`. The exact product tree
`89e53e37339018a240e0b300666089a08b2549d8` above differs from the
approved tree only in the eight documentation/evidence files of this
change record. W02 is now MERGED / VERIFIED_IN_SCOPE for the bounded positive
local publication contract and AC01–04. W03's verified W02 dependency is
satisfied; W03 itself is still PLANNED / NOT_RUN. No negative lookup, full
parity, selective feature revision, recovery or cross-workspace qualification
is inferred. [Canonical receipt](309_recordSelectivePublicationMergeReceipt.md).
