# Read a historical process review decision

2026-12-27. [T032](../tasks/T-032_persist-process-review.md) S01, S04 and S05, scoped AC03–AC06.
Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`.

`src/kgmaker/process_store.py` accepts the optional `at_head` parameter in
`read_process_reviews`. It validates the complete journal, selects the prefix
ending at the recorded decision and revalidates approval against the explicit
process, documents and conflicts. The read reports `NEEDS_REVALIDATION` when
the historical approval's baseline differs. Existing format-v1 journals and
latest-head callers continue to work. A [receipt-based example](../process-review-store.md#read-a-recorded-decision-head)
shows the Python API.

On the isolated Cloud main product projection, the three new tests in
`tests/test_t032_persist_process_review.py` failed on the original reader
with an unsupported `at_head` argument (exit 1). The patched reader passed all
three with zero skips (exit 0). They verify historical approvals and rejections,
document drift, malformed and absent heads, later journal corruption and
preservation of the supplied process and journal. The four-module run on the
candidate over the exact main file tree passed 141 tests with zero skips
(exit 0). Indexed `git diff --check` passed.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest --assert=plain -q -p no:cacheprovider \
  tests/test_t032_persist_process_review.py tests/test_t033_catalog_business_processes.py \
  tests/test_t039_diff_architecture_and_processes.py tests/test_t039_diff_service_topology.py
```

The full standard suite, Windows and hosted checks are `NOT_RUN`. The T039
comparison of two effective review decisions awaits a separate change.

## 2026-12-28 regular-file review correction

T032-S01, S04 and S05, scoped T032-AC04 and AC06. Previous PR head
`edbce803216c22a3a4723b7bde31d686fb7cc4ce` has tree
`b6ee854af9d004f442a8edef8891a3a2461c2c65`.

The common decision reader could attempt to open an ordinary directory at
the journal path. `process_store._read` now uses the existing regular-file
descriptor check from `analysis_model`. Latest and historical reads still
apply the existing cap and validate the complete journal. The format,
public API and CLI arguments stay compatible. The README links to the
[current example](../process-review-store.md#read-a-recorded-decision-head).
PR [#330](https://github.com/p-rum/kgmaker/pull/330) remains a separate
paired-comparison change with an explicit prerequisite on #329.

- FAIL as expected on the test-only tree
  `91ff8459b1d1d11e5827e0ff76c18c1f3fc1975b`. Both directory cases detected
  an attempted file open, with raw pytest exit 1.
- PASS for the same two cases after the correction, with zero skips and raw
  exit 0. The assertions cover the latest and historical public read modes
  and confirm the directory remains intact.
- PASS for 266 scoped tests with zero skips and raw exit 0. These cover
  packet preparation, annotation validation, review storage, process catalog,
  process comparison and service topology across T030, T031, T032, T033 and
  the two T039 modules.
- PASS for 36 explicit T034 review and apply cases with zero skips and raw exit 0.
  The selector deselected 21 other cases in the same module.
- NOT_RUN for the full suite, Windows, native compiler replay and hosted checks
  on the correction. The scope is the existing local journal reader.

## 2026-12-28 current-main integration

The corrected PR head `720978115ea1576b1cd3713dfeaf706d6ddedb08`
was integrated in Cloud with main `97d9c59cdf6d56ae15ca75b9fdf4648617a04bc5`.
The only three-way conflict was the new row in the [change record index](README.md).
The index retains 344, 333 and 332 in descending order. The process-store
implementation and its test file match the corrected PR head.

- PASS in the isolated current-base tree with
  `python -B -m pytest -q -p no:cacheprovider` over the T030, T031, T032,
  T033 and two T039 modules listed below, plus
  `tests/test_completion.py` and `tests/test_completion_handoff.py`.
  This recorded 266 product cases, 16 planner cases and 47 handoff cases,
  for 329 passes with zero skips and raw exit 0.
  The product selectors were `tests/test_t030_prepare_process_label_packet.py`,
  `tests/test_t031_validate_process_annotations.py`,
  `tests/test_t032_persist_process_review.py`,
  `tests/test_t033_catalog_business_processes.py`,
  `tests/test_t039_diff_architecture_and_processes.py` and
  `tests/test_t039_diff_service_topology.py`.
- PASS with the same pytest options on `tests/test_t034_add_process_cli.py`
  and `-k 'explicit_process_review or explicit_process_apply'`. This recorded
  36 passes with zero skips, 21 deselections and raw exit 0.
- PASS for the indexed diff check against the current main tree.
- NOT_RUN for hosted checks, the full standard suite, Windows and native
  compiler replay on this integration. The paired T039 comparison in
  [#330](https://github.com/p-rum/kgmaker/pull/330) retains its own acceptance.

## Integration after the S08 ledger merge, 2026-12-28

Main `b4fdee5ab695995ff82b77ffef1fee6f1570e767` merged #322.
The sole conflict was the changelog index. The integration keeps both
ledger updates and the numbered records in descending order. All production,
test and configuration bytes match the previously published PR head.

On that exact predecessor tree the whole standard Cloud suite had 3762
passes, 1468 skips, one expected failure and raw exit 0. This later
documentation-only join passed 111 targeted checks with zero skips, raw
exit 0 and a clean indexed diff check.

## Full standard suite after the graph-generation merge, 2026-12-28

The PR head `36896fb7756de36a52a0b91f818c17265640603a` combined cleanly with
main `fe1193b5d85b5310eaa25a89ed01ebd925d2b4e7` after
[#320](https://github.com/p-rum/kgmaker/pull/320) merged. The tested tree was
`7fc1ba6af9d9f945e6fba8581ac7e4f4b3e27e40`.

- PASS for the complete standard suite on CPython 3.13.18 in
  Cloud, with 3,822 passes, 1,468 skips, one expected XFAIL and raw exit 0.
  The command was `python -B -m pytest -q -rs -p no:cacheprovider` with an
  isolated temporary directory and JUnit output. The Markdown parser was
  required. Optional worker and Windows cases retain their recorded skips.
- PASS for 329 scoped product, planner and handoff cases and 36 selected
  T034 CLI cases. Both runs had zero skips and raw exit 0. The CLI selector
  deselected 21 other cases.

Current main `cbc81210ab12634d80c812c30bc8b19d50ae4c83` also contains the
documentation-only ledgers from [#332](https://github.com/p-rum/kgmaker/pull/332)
and [#334](https://github.com/p-rum/kgmaker/pull/334). The change record
index preserves descending order, and the merged T061-S02 and T047-S05
rows retain their exact bytes. Product, test, worker, fixture, tooling and
configuration file trees match the tree that ran the full standard suite.

- PASS on the current combined tree for
  `tests/test_t032_persist_process_review.py`, `tests/test_completion.py`
  and `tests/test_completion_handoff.py` with 111 passes, zero skips and
  raw exit 0.
- PASS on the same tree for 36 explicit T034 review and apply cases with
  zero skips and raw exit 0. The selector deselected 21 other cases.
- PASS for the indexed diff check and exact patch replay on current main.
- NOT_RUN for hosted checks, Windows and native compiler replay on the
  current combined tree. The paired T039 comparison in
  [#330](https://github.com/p-rum/kgmaker/pull/330) retains its own acceptance.

## Standard verification after the TypeScript preflight merge, 2026-12-28

The PR head `283dc14a818cf961cd4fd0c7e5ccdd13db1684d6` combined cleanly with
main `95936172841f67548bdc702f0c619a3cf5cfe804` after
[#333](https://github.com/p-rum/kgmaker/pull/333) merged. The tested tree was
`4719060aad11f961afb200867a76ed2f43db6665`. It retains the process reader
and its tests from the PR and the TypeScript source and tests from main.

- PASS for the complete standard suite on CPython 3.13.18 in Cloud, with
  3,822 passes, 1,470 skips, one expected XFAIL and raw exit 0.
  The command was `python -B -m pytest -q -rs -p no:cacheprovider` with an
  isolated temporary directory and JUnit output. The Markdown parser was
  required. Optional worker and Windows cases retain their recorded skips.
- PASS for 111 reader, planner and handoff cases and 36 selected T034 CLI
  cases on the integration with this note. Both runs had zero skips and
  raw exit 0. The CLI selector deselected 21 other cases.
- PASS for the indexed diff check and exact patch replay on current main.
  This note is the sole difference from the full-suite tree.
- NOT_RUN for native compiler replay, Windows and hosted checks on this
  integration. The paired T039 comparison in
  [#330](https://github.com/p-rum/kgmaker/pull/330) retains its own acceptance.

## Verified merge, 2026-12-28

[#329](https://github.com/p-rum/kgmaker/pull/329) merged as
`6d6ce2dcb7feb33d114b07ca3853be13955351fc`. Ordered parents
`95936172841f67548bdc702f0c619a3cf5cfe804` and
`4d7664e91cf848ea4b474761039af7274d7d8031` produce the reviewed tree
`b11019e9149f8069371a1cd12e9054f7ab0cb847`. Whole standard evidence was
3,822 passes, 1,470 skips and one expected failure, raw exit 0. The final
reader/planner and CLI selections passed 111 and 36 tests respectively
without skips. The historical-head reader is available for the separate
paired-review acceptance in #330. [T045 review](https://github.com/p-rum/kgmaker/pull/329#pullrequestreview-6525224308)
