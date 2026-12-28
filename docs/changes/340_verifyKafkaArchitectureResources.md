# Verify static data resources in the Kafka architecture fixture

2026-12-27. Partial [T041-S01 through S05](../tasks/T-041_verify-architecture-acceptance.md#implementation-steps)
and T041-AC02, T041-AC04 and T041-AC05. The
[existing two-checkout fixture](../../fixtures/architecture-acceptance-kafka/matrix.json)
adds a Java JPA repository and Flyway migration for the production `orders`
service and a declared external ledger. The existing CLI and format versions
apply to the fixture and its captured views.
[Expected relationships](../../fixtures/architecture-acceptance-kafka/expected.json).

## Acceptance evidence

- **T041-AC02.** The topology contains exactly the expected resource edges.
  The database dependency cites the Flyway source and its content hash. The
  read cites the JPA query and its content hash. Both resource views retain
  those edges, with an explicit diagnostic for the mismatched Kafka realm.
- **T041-AC04.** The invalid scope returns exit 2 with
  `CAPTURED_SCOPE_MISMATCH`. Source bytes and the previous valid export are
  preserved. The export validates the JSON, Markdown and Mermaid artifacts.
- **T041-AC05.** The read and its original proof use the selected production
  context. The read is framework-derived and the ledger declaration is
  source-only. Data and runtime availability are unknown.

[Native fixture assertions](../../tests/test_t041_kafka_architecture_pipeline.py).

## Verification

Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`. The scoped source replay
used JDK 21, the rebuilt pinned K1 worker, prepared Maven dependencies and the
repository-pinned Mermaid renderer. The native selector passed one case with
zero skips and exit 0. Mermaid parsing and rendering checked seven vertices
and seven edges.

```sh
KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_MARKDOWN_PARSER=1 python -m pytest -q \
  tests/test_t041_kafka_architecture_pipeline.py::test_pinned_kafka_architecture_pipeline
```

Ten focused offline cases passed with zero skips and exit 0. They checked
resource provenance and foreign scope in public topology and preservation of
an earlier generation after a rejected or interrupted export.

```sh
python -m pytest -q \
  tests/test_t016_aggregate_service_topology.py::test_resource_contradicting_refs_and_original_status_survive_separately_from_remote_proof \
  tests/test_t016_aggregate_service_topology.py::test_foreign_scope_claim_cannot_be_rewritten_into_selected_scope \
  tests/test_t038_publish_architecture_export.py::test_rejected_or_interrupted_export_preserves_previous_generation
```

In this original scoped source replay, the mixed HTTP/Kafka extension, separate
wrong-release cases, live database, broker and external system checks, full
suite and aggregate T041 acceptance were `NOT_RUN`.

## Integration with current main, 2026-12-28

T041-S01 through S05, scoped AC02, AC04 and AC05. The base was
`6d6ce2dcb7feb33d114b07ca3853be13955351fc` (tree
`b11019e9149f8069371a1cd12e9054f7ab0cb847`) and the [#325](https://github.com/p-rum/kgmaker/pull/325)
head was `e67079f6de379c1bea5dbae2ced332261699a113`. The sole conflict was in the
change record index. Record 340 retains its published number and all
existing change records and other task statuses are preserved.

After #320, graph publication leaves `.kgmaker/workflow/graph-publication.guard`
in both disposable checkouts. Each fixture ignores that exact path. The test
checks that the guard remains, that the active `graph-publication.lock`
is absent and that `git status --porcelain` is empty. The original source,
captured evidence and previous export retain their immutability checks.
Production code, workers, CLI arguments and formats are unchanged. The README
and CLI examples are unaffected by the guard correction. No migration is needed.

Cloud Environment verification on tree `5621ac286980d95cb66c822a3644ba68c9f2ee14`:

- Native selector above: 1 PASS, 0 SKIP, raw exit 0. The suite used a freshly
  built pinned K1 worker, Javac 21.0.6 and the locked Mermaid renderer. The
  renderer checked seven vertices and seven edges. The fixture retained static
  JPA, Flyway and external relationships and preserved the export after scope
  rejection and on a saved capture read without the original checkout.
- The three offline selectors above: 10 PASS, 0 SKIP, raw exit 0.
- `python -m pytest -q`: 3822 PASS, 1470 SKIP,
  1 expected XFAIL, raw exit 0 with the standard configuration.
- `git diff --check` and product/test blob parity after recording these results: PASS.

This Cloud preparation did not run hosted Actions or test Windows. A live
database, broker and external system, a single mixed HTTP/Kafka fixture, and
the separate release mismatch in [#328](https://github.com/p-rum/kgmaker/pull/328)
were outside these checks. Aggregate T041 remains `PLANNED / NOT_RUN`.

## Rejoin after the T043 merge, 2026-12-28

T041-S01 through S05, scoped AC02, AC04 and AC05. [PR #325](https://github.com/p-rum/kgmaker/pull/325)
head `5362c98df35f541a65d37b04969b83a2dac2809d` was reconciled with `main`
`1a5827b50916a5d3b628c11d27543ecfff522da5` (tree `d7741436bd47a548ac77fee126368f5c1d9204ca`).
The change record index retains both 340 and the accepted T043 record 342 in
numerical order. Existing status and acceptance entries are preserved.
The two fixture ignores and the guard, active-lock and clean-checkout assertions
are unchanged from the previous head. Product code, worker sources and test
expectations outside the original T041 fixture are unchanged relative to main.

The final base `9f921969341f909efed53e15a682110e3604c38b` (tree `9eb77f3dcfa6b68af76896cb68cb33818aae938b`) adds only documentation. The product and test inputs are byte-identical to the tested tree.

Cloud Environment verification on tree `5bf2c9c044b44d583bb34c843315f708123834dc`:

- The native selector above used a freshly built pinned K1 worker, Javac 21.0.6
  and the locked Mermaid renderer. It passed 1 case with zero skips, raw exit 0.
  The renderer verified seven vertices and seven edges. The invalid scope did
  not alter the saved export, and the missing-checkout read kept the surviving
  source proofs and the captured view.
- The three offline selectors above passed 10 cases with zero skips, raw exit 0.
- `python -m pytest -q`: 3830 PASS, 1470 SKIP,
  1 expected XFAIL, raw pytest exit 0 in standard mode.
- `git diff --check` and product/test byte parity after the documentation update passed.

This preparation did not run hosted Actions or Windows. The mixed HTTP/Kafka
fixture, separate release mismatch, and live database, broker and external
system remain outside this check. Aggregate T041 remains `PLANNED / NOT_RUN`.

## Actual merge receipt, 2026-12-28

[#325](https://github.com/p-rum/kgmaker/pull/325) merged as
`f3de3ba621649f7a80c6e00c4a273ac3187f9ce3` with approved head
`07afee2fe1447b2ab83f8c3bc160ff77277de7ff` and exact tree
`540b2f924a2660d2150d289a2f922440f2e2e287`.
The actual merge retains the scoped Kafka fixture verification. Aggregate T041 acceptance remains open.
[Independent T045 review](https://github.com/p-rum/kgmaker/pull/325#pullrequestreview-6525473617).
