# Change 375 — Verify topology diff at the local display limit

- Date: 2026-12-28
- Scope: `T039-S04`, `T039-AC02`, `T039-AC04` and `T039-AC05`.
  T039 stays IN_PROGRESS / PARTIAL.
- Documentation base: `1edc3fb5f4c169505db51cc232347a0352b1a446`.

The T039 topology tests already cover capture truncation and missing
captured integration records. The new cases exercise the default local
T017 display limit through the public comparison. They use the existing
trusted synthetic T016 Kafka handoff and two matching explicit selections.

The first topology has 200 nodes. Adding one independent resource makes
201 nodes, with the same unfiltered integration edges and release
bindings. The display filter omits `service:orders` and its
`consumes_from_channel` edge. The report retains the exact omitted IDs,
the `NODE_LIMIT` frontier, complete omission inventory and no upstream
truncation.

The two comparisons return `COMPARABLE`. The omitted edge appears as
`not_observed_after` or `not_observed_before`, according to which side
was filtered. The complete reported edge preserves its captured evidence
and runtime `NOT_OBSERVED`. The supplied captures and a pre-existing
report retain their bytes and metadata during comparison.

The test extends `test_t039_diff_service_topology.py` using the existing
public command and topology capture format. The new evidence covers a
display cutoff in authored snapshots. The native typed cross-service
ProcessView producer and compatibility across unequal releases remain open.

## Verification

- Provisional Cloud base `223fb414d1fb0add970157a93a8b70d6ddf8498d` (#356),
  tested source tree `f0575919d5ee49071f662368a9d0e5faa23014de`.
- The two T039 test modules and `tests/test_t017_filter_topology_scope.py`
  passed 104 cases with zero skips, raw exit 0. JUnit SHA-256
  `20d3f24beed1fa38e390c0b6d76e7bf22b6d567615394397a0ddc02381f6af9f`.
- The in-memory sensitivity check treated projected absences as confirmed.
  Both new cases failed on the exact edge result, with a false `removed`
  and a false `added`, raw exit 1. Control JUnit SHA-256
  `b45f36abdaa71764808ed04249939f848ed5e86d800eb0faf33bf217106754a1`.
- The full Cloud suite ran on official #359 head
  `b56f8c0afe59b0af4a35edd39ddcab66b54b2854`, tree
  `9d461cecc93fbbccf3333f535824ead92f650a0c`.
  `python -m pytest -q -p no:cacheprovider` with private temporary paths and
  JUnit output reported 3,849 PASS, 1,492 SKIP, one expected XFAIL,
  zero failures or errors, raw exit 0 and verification wrapper exit 0.
  The run used CPython 3.13.18, pytest 8.3.4, markdown-it-py 3.0.0 and
  the ordinary optional workers policy. Native skips retain their reasons
  in the original JUnit. The XML SHA-256 was
  `5f4342b72c595e01cb4988ab8456b85837026d0d3916137ad8b3d71c7bcaad26`
  and the full log SHA-256 was
  `56d9690641eed05b9eeae6bb143a5a7f98fd03c7a59ef642cfea41c3608c1638`.
- All 633 non-documentation paths in the final rejoin on merged #360
  match that full-tested tree by path, mode and blob. The same targeted
  selection passed 104 cases and the planner passed 16 cases, both with
  zero skips and raw exit 0. The item graph and dispatch match the base.
  The scoped five-file diff passes `git diff --check` and restores the exact
  base tree when reversed.
- Previously verified architecture and effective-review evidence is linked
  in [Change 364](364_consolidateT039AcceptanceEvidence.md).

The [progress record](../production-analysis-progress.md) and
[acceptance inventory](../acceptance-inventory.md) link the new scoped
result. The existing CLI examples, capability guides and task registry
already describe the tested contract. The change requires no migration.
