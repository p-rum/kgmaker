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
