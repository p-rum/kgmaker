# Consolidate bounded T039 acceptance evidence

2026-12-28. [T039](../tasks/T-039_diff-architecture-and-processes.md),
steps S01–S05 and acceptance AC01–AC06. The audit base is
`7ace7b8858f5ea89fa65e4baf4c902e5ab1dacf6`, tree
`186f8bbaec9f9f1accd9f78987b84d182c8cc94c`.
This receipt connects existing implementation and verification to the written
matrix. The delivery row remains `IN_PROGRESS / PARTIAL` and the existing
criterion grades stay in place for independent disposition.

## Implementation and evidence

| Step | Current implementation and boundary |
| --- | --- |
| S01 | [Process, catalogue and topology comparators](../../src/kgmaker/view_diff.py) bind explicit captured inputs and compare retained IDs. Only matching complete ProcessView projections support confirmed additions and removals. A missing architecture observation remains `not_observed_before` or `not_observed_after` at the current partial or unknown coverage. |
| S02 | Process labels, effective T032 labels, declared HTTP contract digests, technical relations, freshness and evidence are separate. Historical labels require exact recorded heads. Per-side T030 documents and conflicts undergo existing T032 revalidation. |
| S03 | The [public diff dispatcher](../../src/kgmaker/architecture_cli.py) reads explicit inputs. Incompatible scope, selection or declared releases suppress the change set. A changed contract digest is evidence about captured declaration bytes. Payload compatibility and runtime observation remain unknown or unobserved, as applicable. |
| S04 | The tracked tests below cover the specified positive and negative matrix. Historical worker-backed captures and CLI runs remain attached to their own revisions. |
| S05 | The [CLI guide](../architecture-json-cli.md#compare-supplied-process-views-t039), [process guide](../process-paths.md#compare-supplied-process-views-t039) and [acceptance inventory](../acceptance-inventory.md#t039--porovnání-dodaných-processview) retain these input and result boundaries. This note links the actual merged evidence without changing the existing public contract or delivery row. |

| Criterion | Tracked evidence |
| --- | --- |
| AC01 | `test_reorder_and_generation_metadata_have_no_deltas`, `test_topology_reordering_keeps_records_and_no_implicit_io` and the `reordered` catalogue case assert no changes after reordered captured data. |
| AC02 | `test_public_diff_reports_only_changes_in_the_supplied_pair[label-and-edge]` reports a presentation rename and separately removes the exact conditional edge in a complete process fixture. The explicit HTTP catalogue's `label`, `contract` and `unresolved` cases separate presentation, declared digest and non-observation on an integration interface. `test_topology_public_recorded_edges_stay_unobserved_with_partial_capture` preserves Kafka service identities and calls the missing observations out without asserting deletion. The paired T032 tests add actual local journal and revalidation checks. The new complete supplied-file case below separately verifies a typed cross-service record. |
| AC03 | The process and HTTP catalogue `other-scope` cases, catalogue `different-release`, and topology `test_topology_public_rejects_incompatible_captures` assert empty changes on incompatible inputs. The pinned Java `test_native_http_topology_rejects_release_only_mismatch` demonstrates that a release-only change makes a real HTTP binding unresolved and yields `INCOMPARABLE` with `RELEASE_BINDINGS_MISMATCH`. |
| AC04 | `test_public_diff_rejects_bad_inputs_without_stdout_or_store_writes`, `test_diff_uses_cli_limits_without_starting_live_work` and the per-side replay compare the input and existing test artifact bytes and timestamps. The pure topology test prevents file, process and socket operations. The native release case preserves its fixture and pre-existing sentinel. |
| AC05 | `test_unresolved_and_stale_are_separate_and_retain_proof_and_limits`, `test_local_truncation_qualifies_absence_and_preserves_coverage` and `test_topology_public_retains_upstream_truncation_and_unresolved_edges` retain evidence, scope, context and omitted or unresolved boundaries. The per-side T032 tests preserve technical output when review revalidation is required. |
| AC06 | The [process and catalogue test module](../../tests/test_t039_diff_architecture_and_processes.py), [topology test module](../../tests/test_t039_diff_service_topology.py), [native fixture and assertion](../../tests/test_cross_service_contract_mapping.py) and the published receipts below connect the implementation and test outcomes to the scoped contract. |

## Published Cloud outcomes

| Receipt | Verified scope and exact historical outcome |
| --- | --- |
| [#330](https://github.com/p-rum/kgmaker/pull/330), merge `535b760ad6cfca2d9d0c978b7359cd4ce5fdc1dc` · [Change345](345_comparePairedProcessReviewHeads.md) | Historical T032 heads distinguish effective presentation from technical changes. Full tree `d7244afe2c8b525771428ab4bf1a4f5ab22776ac`: 3,836 PASS, 1,470 SKIP, one expected XFAIL, raw 0. The final focused selection passed 175 cases with zero skips, raw 0. |
| [#341](https://github.com/p-rum/kgmaker/pull/341), merge `19617b1722f6faba7085f2c21a8689336882e3fa` · [Change354](354_replayPerSideProcessReviewEvidence.md) | Two explicit per-side evidence sets. Full tree `d22fca218319f27948b5826ab977430f3659099e`: 3,845 PASS, 1,489 SKIP, one expected XFAIL, raw 0. Affected selection 115 PASS and final tree `6ec472b7f9544004a1a4ef743b40872813fdb833` 131 PASS, both zero skips and raw 0. |
| [#345](https://github.com/p-rum/kgmaker/pull/345), merge `209116b0d952db604b245c48cb569317a51321dd` · [Change361](361_verifyNativeTopologyReleaseDiff.md) | Real Javac 21 and K1 with pinned API dependencies. The 84-case native and adjacent selection, both direct CLI comparisons and the final 17-case selection passed, raw 0. Full tree `74a39c06433188339d9c21d18df73bb60950d828`: 3,845 PASS, 1,490 SKIP, one expected XFAIL, raw 0. The final merged source and test tree matches that run outside documentation, including the root README. |

[Change253](253_compareHttpProviderCatalogues.md) retains the earlier real
Javac/K1 HTTP catalogue and declaration byte comparison.
[Change259](259_compareServiceTopologyCaptures.md) retains actual captured Kafka
comparisons, including the four-to-two observation under `UNKNOWN` and the
public production/test `SCOPE_MISMATCH`. Those CLI replays used retained captures.

The task requires safe refusal for incompatible releases. Pairing unequal
releases as compatible would need another explicit authority covering both
snapshots and remains separate. These checks cover no deployed runtime,
payload equivalence or general service deletion. Hosted checks, Windows and the
Kotlin variant of the Java release fixture have no new result in this receipt.
Public formats, capabilities, examples, the root README, the task specification
and planner dependencies are unchanged. No migration is needed. The native and
full results above are historical evidence.

## Local documentation check

On scoped fixture tree `ef86a1cf4e0a4732c718eef4e774152c98f9e5cf`,
`python -B -m pytest -q -rs -p no:cacheprovider tests/test_completion.py`
passed 16 cases without skips, raw exit 0. JUnit SHA-256
`0b8196d35d2dbbdcfa533ffe41149f5d3097671e3dbee454bcd3c105db694b2c`.
The two jobs=4 isolated planners returned identical results for 154 items,
474 ordinary edges, four conditional edges and two verification edges.
The delivery inventory remains byte-identical. This documentation check
preceded the supplied-file test below.

## Complete supplied cross-service fixture

`test_public_diff_distinguishes_cross_service_rename_from_integration_removal`
uses a hand-authored schema-1 checkout and ledger ProcessView. Both service
contexts and the declared production scope are pinned in the supplied definition.
The static fixture's own evidence has kind `SOURCE_ONLY` and supporting
polarity. Both inputs have `COMPLETE_WITHIN_SELECTED_SCOPE` for their authored
records and pass the existing ProcessView validator. A stable handoff node
belongs to checkout, and a typed `call` transition with
`http_transition=TARGET_ENTRY` and `binding_id=binding:checkout-ledger`
links it to the ledger-owned trigger. Both entries retain their local exits.
The fixture declares a recorded static relationship and no runtime observation.

The same public command returns exactly one `presentation` label change
when the handoff is renamed. A separate input pair keeps the label and removes
the exact typed integration record, including its endpoints, binding and
evidence references in `changes.edges.removed`. Both reports return
`COMPARABLE` with exit 0. Supplied files and the existing sentinel stay
byte- and timestamp-identical. This verifies AC02 for the supplied-file
comparator. Complete natively generated HTTP or Kafka process integration
views remain outside this evidence. Existing native partial results are
unmodified.

The existing T039 modules first passed 67 cases without skips, raw exit 0,
on the unchanged #346 product. JUnit SHA-256 `2918de4569fb298be8bf4cfeb62ff2590ac1c011a2d176f8b69b78454df1dd32`.
On exact candidate `87894f1bbd76fcc67566c500f6a3e8172b3dc27d`,
both T039 modules and the completion selection passed 85 cases without skips,
raw exit 0, including both new public cases. JUnit SHA-256 `f9642ecce88b1d60fb9925629d6b083f1539489a8f015da451f84ebe800b4991`.
The initial #346 source-only run did not rerun the native or standard suite.

## Current verification after the #347 merge

Actual main `a10f1916fdf36fc9918103efccf7f1d972931968`, tree
`7d59c6629a1837b8098f2abea7004ce026de2753`, contains [#347](https://github.com/p-rum/kgmaker/pull/347)
with the exact official topic tree used to prepare the combined checkout.
The whole Cloud test started on that published topic before the merge. The
verified merged tree is byte-identical to it. The exact combined suite tested
tree `1bcabb9000df10bd1560543fef5f265b2690931d`; its only subsequent difference is this evidence
note.

Cloud CPython 3.13.18 and pytest 8.3.4 with Markdown required returned
3,847 PASS, 1,492 SKIP and 1 expected XFAIL,
raw exit 0. JUnit has 5,340 cases with zero errors or failures.
JUnit SHA-256 `696ab2f75570a0efcecdc75f4bed4d81fb84493cb25b8c86b5844655a16553ae`. Both supplied-file AC02
cases passed. AC02 and aggregate T039 remain `PARTIAL`. Complete scope applies
to the authored `SOURCE_ONLY` fixture. The published native HTTP target-entry
transition remains unresolved. The result describes recorded relationships
and carries no runtime or deployment removal claim.
