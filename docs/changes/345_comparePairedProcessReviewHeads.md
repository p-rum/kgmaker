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

## Current-main integration after the T032 reader merge, 2026-12-28

The T032 prerequisite [#329](https://github.com/p-rum/kgmaker/pull/329) merged
into main at `6d6ce2dcb7feb33d114b07ca3853be13955351fc`. This integration
combines that revision with draft head `f00152f27b5b66874a72e32f58b0a9fe22d51e54`.
The sole conflict was the [change record index](README.md), resolved in
descending record order. The T039 product and test files retain the draft
bytes. The T032 reader matches main.

- PASS for the complete standard suite on tested tree
  `ec920e82657849642eae3b4069c01a82b7f32fcd` using CPython 3.13.18 in
  Cloud. It recorded 3,828 passes, 1,470 skips, one expected XFAIL and raw
  exit 0. The command was `python -B -m pytest -q -rs -p no:cacheprovider`
  with an isolated temporary directory and JUnit output. The Markdown
  parser was required. Optional worker and Windows cases retain their
  recorded skips.
- PASS with six paired cases, zero skips and raw exit 0 on the integration
  with this note. The selector `-k effective_review` deselected 48 other
  `tests/test_t039_diff_architecture_and_processes.py` cases.
- PASS with 175 focused cases, zero skips and raw exit 0 in T032,
  both T039 comparison modules, completion planning and handoff. This
  selection includes the six paired cases.
- PASS for the indexed diff check and exact patch replay against current
  main. The files changed after the full suite are this note and the T039
  dependency receipt in the specification.
- NOT_RUN for Windows and hosted checks on this integration. The draft
  awaited current-main retargeting and independent T045 review when these
  checks finished. Per-side
  documentary or conflict inputs, cross-release pairing and aggregate
  T039 acceptance retain their separate scopes.

## Standard verification after the process-return report merge, 2026-12-28

The draft head `2a5a256f33e8e7df11c574d75ca9c9315bd26a91` combined cleanly with
main `1a5827b50916a5d3b628c11d27543ecfff522da5` after
[#327](https://github.com/p-rum/kgmaker/pull/327) merged. The tested tree was
`6aaf8633d5e77c0f5e145c95671cbd59c0daba61`. The T039 product and test files
match the draft. The T032 reader and T043 report and tests match main.

- PASS for the complete standard suite on CPython 3.13.18 in Cloud, with
  3,836 passes, 1,470 skips, one expected XFAIL and raw exit 0.
  The command was `python -B -m pytest -q -rs -p no:cacheprovider` with an
  isolated temporary directory and JUnit output. The Markdown parser was
  required. Optional worker and Windows cases retain their recorded skips.

Current main `9f921969341f909efed53e15a682110e3604c38b` also includes
[#336](https://github.com/p-rum/kgmaker/pull/336). That merge updates five
documentation files. Every non-documentation path matches the full-suite
tree. The three reconciled change records are preserved in this integration.

- PASS on the current combined tree with six paired cases, zero skips,
  48 deselections and raw exit 0 using `-k effective_review` in
  `tests/test_t039_diff_architecture_and_processes.py`.
- PASS on that tree with 175 focused cases, zero skips and raw exit 0
  across T032, both T039 comparison modules, completion planning and
  handoff. This selection includes the six paired cases.
- PASS for the indexed diff check and exact patch replay on current main.
- NOT_RUN for Windows and hosted checks on this integration. The draft
  targets main and awaits independent T045 review. Per-side documentary
  and conflict inputs, cross-release pairing and aggregate T039 acceptance
  retain their separate scopes.

## Verification after the Kafka fixture merge, 2026-12-28

Main `f3de3ba621649f7a80c6e00c4a273ac3187f9ce3` includes the actual
[#325](https://github.com/p-rum/kgmaker/pull/325) merge. The clean join
preserves the published paired-review implementation and tests, along
with the Kafka fixture and its regression. The indexed diff is limited
to the existing 12 T039 paths.

The full Cloud standard suite on tested tree
`d7244afe2c8b525771428ab4bf1a4f5ab22776ac` passed 3,836 tests with
1,470 skips, one expected XFAIL and raw exit 0. The independent
175-case selection covering T032, both T039 comparison modules,
completion and handoff passed without skips, raw exit 0. The standard
suite ran as `python -B -m pytest -q -rs -p no:cacheprovider` with
isolated temporary storage, a required Markdown parser and JUnit output.
The post-test changes are this receipt and the direct T032 dependency
declaration in the task, registry and T004 work table. The isolated
completion plan records T032 as a delivered direct dependency and
preserves dispatch. Broader T039
acceptance remains partial.

## Actual merge receipt, 2026-12-28

[#330](https://github.com/p-rum/kgmaker/pull/330) merged as
`535b760ad6cfca2d9d0c978b7359cd4ce5fdc1dc` with approved head
`3ae153fec36eceec5cb6dd65d2f0da3a117ccc47` and exact tree
`21c57fda6fe0072434c37ce444a85e39576d543e`.
Both explicit T032 decisions can be compared on the merged path. Broader T039 acceptance remains partial.
[Independent T045 review](https://github.com/p-rum/kgmaker/pull/330#pullrequestreview-6525606000).
