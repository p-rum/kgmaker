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
