# Verify source drift after a live runtime value proof

2026-12-28. Scoped [T003-S13-W03](../tasks/T003-S13-03-runtimeValueFlow.md)
steps S03–S05, acceptance AC03 and AC04, under parent acceptance T003-AC13.
Baseline `f3de3ba621649f7a80c6e00c4a273ac3187f9ce3`, tree
`540b2f924a2660d2150d289a2f922440f2e2e287`.

## Live read regression

The existing fixture verifies capture and import failures, field and hook
provenance, ordinary call evidence and time expiry. This test extends
`test_actual_java_value_presence_affects_only_matching_live_data_check` to the
point after a live v4 `PRESENT` proof has yielded scoped `PARTIAL/UNASSESSED`
and before `feature data-check` returns a candidate.

The fixture edits its captured Java source after the proof function returns.
The real final packet validation returns stale exit 3 without a candidate or
report. The graph, runtime export and stored analysis files retain their
bytes. Restoring the source yields exit 0 and the same JSON as the original
read. Both same-line and adjacent-line Java hook variants exercise this path.
The subprocess assertion continues to allow only the existing read-only Git
lookup during `data-check`.

Only the test and its documentation change. The runtime producer, v4
manifest, stored graph and CLI arguments stay compatible. No migration is
needed. The README and capture command examples retain their existing scope.
[Live input contract](../feature-analysis.md#runtime-presence-in-data-check) ·
[Fixture test](../../tests/test_runtime_value_presence.py).

## Earlier merged write-path checks

- [#228](https://github.com/p-rum/kgmaker/pull/228) merged as
  `a4fa44eae26b1131629877ded91e77ef92182fb4`. The direct Java 21 import test
  had 1 PASS, 0 SKIP and raw exit 0. It checks rollback after replacing the
  first Mermaid output. [Change243](243_verifyRuntimeValueImportRollback.md).
- [#235](https://github.com/p-rum/kgmaker/pull/235) merged as
  `7e6bd8f062f179d4e6a64cc12f888b5ef3a5be9d`. The direct Java 21 capture test
  had 1 PASS, 0 SKIP and raw exit 0. It checks cancellation before the
  manifest replacement. [Change250](250_verifyLateRuntimeValueCaptureCancellation.md).

## Verification

```sh
KGMAKER_REQUIRE_WORKERS=1 python3 -m pytest -q \
  tests/test_runtime_value_presence.py::test_actual_java_value_presence_affects_only_matching_live_data_check
python3 -m pytest -q
git diff --check
```

An isolated sensitivity control edits the same captured source after the
same proof, then reuses the earlier preflight result in place of final packet
validation. The unchanged assertion reports the expected FAIL with raw exit
1. The control emits a stale candidate and report with CLI exit 0 while the
real implementation returns exit 3. This control is separate from the
production and release test results.

Cloud Environment ran both suites on source and test tree
`a8dbaa1dec23394a5a3b43bbefc4515401c2eae4` from the stated baseline.

- A freshly built pinned K1 worker and Javac 21.0.6 executed both hook
  placements. The combined suite recorded 2 PASS, 0 SKIP and raw pytest
  exit 0. JUnit SHA-256 `3b2958d9491955f7eff4cd32ae930d28193fce4c7668cac983994f46a0c76e70`.
- The complete standard suite recorded 3830 PASS,
  1470 SKIP, 1 expected XFAIL and raw pytest
  exit 0. JUnit SHA-256 `0558d1dc537da08188cd9b1cf13ed56bb511b407d7ccda735d854b8e583d0cbf`. The separate pinned
  native run supplies the JVM coverage that is optional in standard mode.
- `git diff --check` and product/test byte parity after the documentation
  update passed.

The delivery covers one current run, one local statically bound Java `String`
transfer and one approved exact mapping. Instance fields, multistep value
flow, data quality and availability beyond that run remain outside this
fixture. W03 remains `IN_PROGRESS / PARTIAL`.

## Verification on the scheduled OpenAPI head

The tested base was the exact scheduled [#335](https://github.com/p-rum/kgmaker/pull/335) head `83ee8e1a81dd59f3d2ee633e966ffbb6b5df404c`. The actual merge into `main` as `79ff1b1300cc03d0c4a35704a104c5ffbfdd6e7e` has that exact tree.
The fresh Cloud Environment runs used W03 candidate tree
`1bcc6ca291d16c09abb01a86e610db1103e19f00`. The earlier baseline evidence above remains historical.

- A freshly built pinned K1 worker with Javac 21.0.6 executed the same-line
  and adjacent-line scenarios. 2 PASS, 0 SKIP and raw pytest exit 0.
  JUnit SHA-256 `b4c01036af53b5c384fab12beea9189186bd9afae2e42593ff8d7c16be7dab45`.
- The complete standard suite recorded 3841 PASS,
  1472 SKIP, 1 expected XFAIL and raw pytest
  exit 0. JUnit SHA-256 `089ca86ead3a9ded1c0a27f3d1f015adc103ed31b6cb9bcc2674f943f851f3f1`.
- `git diff --check` and product/test byte parity after the documentation
  recording passed. Delivery remains `IN_PROGRESS / PARTIAL`.

## Publication base

[The #337 receipt](https://github.com/p-rum/kgmaker/pull/337) merged into
`main` as `cc5ef4c2c6bb08a6519f65a75840bfdc03c03c94`, tree
`e9a54b963af3a8230d4f1d45b4c2b911d0b3f3a4`. This candidate preserves those
receipts. All paths outside `docs/`, including `README.md`, are byte-identical
between the tested W03 tree and the release candidate. The original raw
native and full results above apply to those inputs.

A separate read-only replay on the publication candidate used the existing
same-line snapshot. The CLI returned 0 with `PARTIAL/UNASSESSED`. Saved bytes
and timestamps matched before and after the replay. The full suite recorded
pytest exit 0, matching JUnit and empty stderr. The outer Cloud wrapper reported
1 and its cause remains unverified.
