# Bound process return-consumer details per call occurrence

2026-12-27. Partial [T043-S02, S04 and S05](../tasks/T-043_bound-view-performance.md#implementation-steps).
The process flow report bounds return-consumer detail at 256 rows for each
call occurrence before rendering. The first 256 rows retain their producer order
and exact proof. A `FLOW_PROCESS_RETURN_ANNEX_LIMIT` gap identifies the affected
node and records the omitted count and ordered-ID digest. The existing flow
report format and CLI options apply.
[Public flow guide](../unified-flow-views.md).

## Acceptance evidence

- **T043-AC01.** The fixture exercises exact fit at 256 and overflow at 258
  with a separate nested call. JSON, Mermaid and Markdown agree on the retained
  call details and the omission gap. CFG node and depth limits keep their
  separate meaning.
- **T043-AC04.** Invalid omitted rows fail before file publication and preserve
  the last valid output in all three formats. A missing CFG node ID retains the
  existing diagnostic. Input graphs and supplied reports are checked for mutation.
- **T043-AC05.** Retained return-consumer rows, node IDs, selected scope and
  evidence keep their original values. Coverage exposes the per-call gap and
  records `NOT_OBSERVED` execution and `UNKNOWN` availability.

## Verification

Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`. With the generated
[process return-consumer fixture](../../tests/test_t043_bound_view_performance.py),
the original projection emitted 258 details for the overflowing call.
The focused regression failed with exit 1. After applying the cap, the two
selections passed 46 cases without skips and exit 0.

```sh
python -B -m pytest -q -p no:cacheprovider \
  tests/test_t043_bound_view_performance.py \
  tests/test_unified_flow_views.py::test_process_expansion_requires_current_executable_authority
```

A public `flow render --view process --format json` replay on a disposable
stored fixture returned 0, emitted 256 details and a two-row omission gap,
and preserved source and stored graph bytes and timestamps.

Aggregate report bytes, broader structural gaps, new performance measurements
and full T043 acceptance remain `NOT_RUN` for this change. The nested CFG
node-budget example has separate evidence.

## Current-base integration, 2026-12-28

T043-S02/S04/S05, scoped AC01, AC04 and AC05. Integrated PR head
`dacbead78a16e265cd0d001f79b2b35b45413ae5` (tree
`41420adddfb807be6e3842cc6892c6de9536cb95`) onto main
`b4fdee5ab695995ff82b77ffef1fee6f1570e767` (tree
`b9c38fb4ab761bd1306c6e7b638aa6036e5c045b`). The sole merge conflict was
the change-record index. It keeps entries 342, 337, 333 and 332 in descending
order and preserves the incident-follow-up and bounded-agent-context records.
The integrated `flow_report.py` and T043 test blobs exactly match the published
PR head. The accepted report contract and CLI remain compatible.

- **RED**, 1 FAIL / 0 SKIP, raw exit 1. The published per-call regression
  over test-only tree `6171d758aa3b23d93124a973ecc9d5253bfec6d1` on preceding
  main `97d9c59c` observed 258 rows where the cap requires 256. The subsequent
  main changes are confined to four documentation files.
- **PASS**, 46 / 0 SKIP, raw exit 0. The historical focused selection above
  was repeated on the first integration, before main advanced to `b4fdee5a`.
- **PASS**, 147 / 0 SKIP, raw exit 0. The two-module suite ran on the
  refreshed integrated source and test tree
  `137b95dbe7f115808e836cc8ba504d2956540fef` using Python 3.13,
  JDK 21.0.6+7 and rebuilt pinned Kotlin 2.1.10 K1. The earlier attempt with
  an inherited worker path had 146 PASS / 1 FAIL, raw exit 1. The successful
  runs used the worker home in the isolated fixture. Native frontend coverage
  used Node 24.22.3, TypeScript 5.7.3 and the locked React fixture.
- **PASS**, raw exit 0 for each JSON, Mermaid and Markdown command on the
  public overflow fixture. The report retained 256 rows on the overflowing
  call and one on the nested call, with two omitted rows. Source and index
  bytes and mtimes were preserved. Locked Mermaid 11.4.1 and jsdom 26.0.0
  parsed the result and rendered 15 nodes and 14 edges to SVG.
- **PASS**, 1 / 0 SKIP, raw exit 0 for the exact #323 nested-node-budget case
  on separate test-only composition
  `1d7a6b1125ce400efca97b2ca1c4b9ab80537f5a`. The composition does not add
  the #323 test to this PR.
- **PASS** for the indexed diff check and product/test byte comparison.

```bash
PYTHONPATH=src KGMAKER_REQUIRE_WORKERS=1 python -B -m pytest -q -rs -p no:cacheprovider \
  tests/test_t043_bound_view_performance.py tests/test_unified_flow_views.py
```

The full standard suite, Windows, hosted CI on this integration, aggregate
byte and structural-gap limits and new benchmark measurements remain
`NOT_RUN`. This record supports scoped review of the per-call annex.

## Integration after atomic publication and the ledger updates, 2026-12-28

Main `cbc81210ab12634d80c812c30bc8b19d50ae4c83` includes the #320
publication code and the #332 and #334 ledger receipts. The only conflict
was the changelog index. The index preserves records 349, 347, 342, 337,
334, 333 and 332 in descending order. Both merged ledger transitions remain
in the acceptance and progress inventories.

The exact combined source and test tree
`9b8574086045909ec9ea1655b59069602514639d` passed the whole standard Cloud
suite with 3,825 passes, 1,468 skips, one expected failure and raw exit 0.
It includes the merged #320 source. Joining the subsequent ledger
commits and adding this receipt changes only documentation. The current
exact candidate passed 109 focused cases with zero skips and raw exit 0,
using the bound-view tests, executable-authority case, completion and
handoff suites. The indexed diff check passed. The earlier real-tool
and renderer observations remain scoped to their recorded tree. This
work remains limited to the per-call annex.

## Integration after the TypeScript launcher merge, 2026-12-28

Main `95936172841f67548bdc702f0c619a3cf5cfe804` merged #333. The report
cap joined cleanly. The updated index and inventories keep the TypeScript
launcher record and both accepted ledger transitions. The original report
implementation and regression test bytes are preserved.

The full standard Cloud suite on the exact combined source and test tree
`497b34eabd8d83baf1025dd9d88d29c93bc5a5ee` passed 3,825 tests with 1,470
skips and one expected failure, raw exit 0. The final candidate adds this
receipt to that tree. Its 109 focused bound-view, executable-authority,
completion and handoff tests passed with zero skips and raw exit 0. The
indexed diff check passed. The pinned real-tool and renderer observations
retain their recorded earlier scope.

## Integration after the historical review merge, 2026-12-28

Main `6d6ce2dcb7feb33d114b07ca3853be13955351fc` merged #329. The only
conflict was the changelog index. The index puts 344 immediately before 342,
and preserves the TypeScript launcher and both delivery-ledger changes.
The report implementation and regression test retain their published bytes.

The full standard Cloud suite on the exact combined source and test tree
`d01dec10bec149908e044cb85a8f6e0895b24da9` passed 3,830 tests with 1,470
skips and one expected failure, raw exit 0. Only this receipt is added to
that test tree. The final candidate passed 109 bound-view, executable
authority, completion and handoff tests with zero skips and raw exit 0.
The indexed diff check passed. The earlier pinned real-tool receipts remain
scoped to their recorded environments.

## Merge receipt, 2026-12-28

[#327](https://github.com/p-rum/kgmaker/pull/327) merged as `1a5827b50916a5d3b628c11d27543ecfff522da5` with approved head
`00ac146c023e4ca630d5352445d5c8557732f96c` and tree
`d7741436bd47a548ac77fee126368f5c1d9204ca`. The final approved tree
and the merged tree are identical. The full standard and focused
results above apply to their recorded tree and scope. Broader T043
acceptance remains PARTIAL. [Independent T045 review](https://github.com/p-rum/kgmaker/pull/327#pullrequestreview-6525343526).
