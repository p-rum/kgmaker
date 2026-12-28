# Change 392 — Verify Kafka raw release pin recovery

- Date: 2026-12-28
- Scope: T013-S04 and T013-S05, T013-AC01 through AC06,
  T003-S07-W07-AC01 and AC03
- Actual base: #372, `6d88956118e8c8e7a3220c950d967a35a006d229`
- Tested source and regression tree: `8c5a0cbd18fcd6cef32966eed7f31e7f8e9d6885`
- Verification: PARTIAL

A Kafka release selects an exact captured contract hash. The existing Kafka
fixture changes the decoded schema and separately removes the declaration.
This regression isolates a different case. Replacing the schema's final LF
with CRLF preserves the decoded JSON and the normalized source fingerprint
while changing its raw SHA-256. The fixture captures a producer and two
consumer groups with the existing required K1 worker.

| Criteria | Concrete observation |
|---|---|
| T013-AC01 and AC03 | The current physical interface IDs change. The exact logical endpoint, code fact, context, broker, topic and group still agree with the prior capture. Fresh endpoint selectors with old release hashes produce one unresolved binding with `REMOTE_CONTRACT_UNAVAILABLE_OR_CHANGED` and `REMOTE_CANDIDATE_SET_INCOMPLETE`. There is no remote edge. |
| T013-AC02 and AC05, W07-AC01 and AC03 | Re-pinning the two raw hashes resolves one static source-only publish-subscribe edge for the explicitly selected group `group-one` on `cluster-a` and `orders-blue`. The edge retains the captured hashes and reports delivery and runtime execution as `NOT_OBSERVED`, with payload compatibility, deployment and availability `UNKNOWN`. |
| T013-AC04 | Source file snapshots agree before and after the read-only projections, including stale resolution and recovery. The test deliberately writes only its isolated manifest and schema between observations. |
| T013-AC06 | The selector, test outputs and limits are recorded below and linked from the [task](../tasks/T-013_attach-interface-contracts.md) and [acceptance inventory](../acceptance-inventory.md). |

The fixture exercises the existing explicit Kafka binding and release mapping
contracts using `project_remote_interfaces`. The change adds regression
coverage and documentation. See the [interface contract guide](../interface-contracts.md)
for the captured declaration model.

## Cloud verification

- `python -m pytest -q tests/test_t013_captured_kafka_contracts.py::test_actual_kafka_formatting_edit_requires_current_raw_release_pin` with the pinned JDK 21,
  K1 and declared Maven dependencies, required-worker mode, and an isolated
  checkout. One actual PASS, zero SKIP, with raw pytest, direct launcher,
  shell, Cloud and input-fence exits 0. JUnit SHA-256
  `2d0551d0f32ce337146c5a9262b0640e65e6da8ab5513a473fe3254c682728ba`, native receipt SHA-256 `2714ebcb5fd26907869e08a934f0c08c0008864f179b5b2179b3cc587e5fd96c`.
- Two ordinary CPython 3.13.18 attempts and one CPython 3.11.18 attempt
  encountered ENOSPC in setup of the first installed-worker test. All
  three errors were retained with zero credited cases. A separate
  3.11 collection diagnostic recorded the same 5,372 IDs and isolated
  a standard-library marker serialization difference. A task-local
  alternate scratch directory could not be created before pytest.
- On the supported CPython 3.13.5 recovery, the first two module selections
  succeeded. The initial third selection exited 1 when the T043 fixture
  attempted to write a 38,219,721-byte graph index. Its JUnit and archived
  partial fixture contribute zero credited cases. The full remaining range
  was rerun as 2,074 cases, all 38 tests of the T043 module, and 540 cases.
- The verified ordinary union under CPython 3.13.5 and pytest 8.3.4 consists
  of five sequential, disjoint selections of 1,321, 1,399, 2,074, 38 and
  540 tests. The recovery uses a local copy of the stock Debian binary with
  its original standard library and an offline ensurepip bundle. Exact
  markers and ordering matched the original collection. The first two
  selection receipts match their original membership and order. The
  reporting reserve was 4 MiB for the isolated 38 cases and 16 MiB for
  the other selections. The union recorded
  3,876 PASS, 1,495 SKIP and one expected XFAIL. All 5,371 inherited named
  outcomes match the #372 CPython 3.13.18 baseline. The added test skipped
  in the ordinary environment without the pinned Maven API/POM and
  passed in the separate pinned run. Each shard's raw pytest, direct launcher, shell,
  Cloud and input-fence exits were 0. Union receipt SHA-256
  `8a66167c3b63aeb6e1331fe90406e6932569648a50fdc4a2bd4e36151d080c4a`. Each selection ran in its own pytest session. The inherited
  order was preserved using the same six early installed-worker cases.
- A separate pinned Cloud run under CPython 3.11.18 covered 48 existing
  T013 tests and 16 T052 tests. All 64 passed with raw, launcher, Cloud
  and fence exits 0. JUnit SHA-256
  `4a0fbfa127c23786210ec3404daee766cbc1a85421e1f03c763961d2d3b6015e`.
- Final diff hygiene and the current T052 plan and focused suite are required
  gates. Independent review and hosted checks were NOT_RUN at preparation.

K2 on this new mutation, other contract edits, broader Kafka impact, and live
delivery are outside this fixture. Their verification is NOT_RUN in this
record. The existing T013 delivery is MERGED with PARTIAL verification.
