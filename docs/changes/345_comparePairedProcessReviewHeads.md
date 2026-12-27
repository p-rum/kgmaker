# Compare paired process review heads

2026-12-27. [T039 Revision 2](../tasks/T-039_diff-architecture-and-processes.md#revision-2--compare-effective-process-review-labels).
T039-S02–S05, scoped T039-AC02–AC06.
Main baseline `3eee721a8e9e63f3b70e045f841a51bba70b258c`. Dependent base
[#329](https://github.com/p-rum/kgmaker/pull/329) at `edbce803216c22a3a4723b7bde31d686fb7cc4ce`
provides historical T032 reads. The target is main after that prerequisite lands.

`src/kgmaker/architecture_cli.py` accepts a pair of recorded T032 review head
tokens with two explicit process snapshots. `src/kgmaker/view_diff.py` compares
effective labels by target after validating process identity, scope, rules and
context. The optional `effective_review` result carries local review status
and presentation changes separately from technical deltas. A stale documentary
or conflict baseline yields `NEEDS_REVALIDATION` with empty review changes.
The existing snapshots, journal format and default technical JSON remain
compatible. See the [CLI example and diagnostic rules](../architecture-json-cli.md#compare-effective-t032-process-review-labels).

On isolated current-main product sources with the T032 reader, all six
paired cases failed before the T039 source patch and passed after it.
`test_public_effective_review_diff_uses_pinned_approvals_and_not_rejected_labels`
checks label-only changes, rejected decisions and unknown heads (AC02, AC04).
`test_public_effective_review_projects_labels_by_target` checks coverage boundaries
(AC05). `test_effective_review_head_validation_and_incompatible_inputs_stay_offline`
checks scope and incomplete flags (AC03, AC04). The documentary drift case checks
that the technical report survives while review changes remain empty (AC04, AC05).

The source-only composition `388fd11fc78d2ca2dfdeefe399b21357cb27a392` passed
150 focused cases with zero skips, exit 0. A separate public CLI witness
recorded five decisions and verified comparison, renderer parity, an unknown
head and unchanged inputs and journal. Indexed `git diff --check` passed.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_t039_diff_architecture_and_processes.py -k effective_review
```

Per-side documentary or conflict inputs, cross-release pairing and aggregate
T039 acceptance remain open. The full standard suite, Windows and hosted
checks are `NOT_RUN`.
