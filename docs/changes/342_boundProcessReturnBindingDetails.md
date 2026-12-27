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
