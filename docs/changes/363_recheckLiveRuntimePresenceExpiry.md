# Change 363 — Recheck runtime presence expiry before returning live data

28 December 2026. This change covers [T003-S13-W03](../tasks/T003-S13-03-runtimeValueFlow.md)
steps S03–S05 and acceptance AC01, AC03 and AC04 under T003-AC13.
The base is `7ace7b8858f5ea89fa65e4baf4c902e5ab1dacf6`
(tree `186f8bbaec9f9f1accd9f78987b84d182c8cc94c`). Verification stays `PARTIAL`.

A v4 runtime presence proof can pass source, compiler, graph and approved mapping
validation shortly before its freshness deadline. The live `feature data-check`
command previously returned `PARTIAL/UNASSESSED` if that deadline passed after
the final proof evaluation and before the result was ready.

[The data-check adapter](../../src/kgmaker/data_check.py) now reuses the already
loaded graph to check the stored run start against the previously validated
mapping's freshness duration immediately before returning a live result. The
[availability checker](../../src/kgmaker/availability.py) uses the same deadline
calculation for initial validation and the terminal clock check. Expiry at the
terminal check returns code 3 without a candidate or report. Proofs already
expired on input still yield `UNKNOWN`. The existing v4 observation, graph and
CLI contracts apply.

For example, an approved `PT1H` window on a v4 `PRESENT` record between two static
Java `String` fields can pass validation one second before the deadline. The
result is stale if it is ready one second after the deadline. The existing
[Java fixture](../../tests/test_runtime_value_presence.py) drives the real CLI
with a controlled clock, compares source and output bytes, and exercises both
hook positions. The evidence applies to one live, bound Java value transfer.

## Cloud verification

CPython 3.13.18, pytest 8.3.4 and markdown-it-py 3.0.0 were used. Native runs
also used Temurin Java/Javac 21.0.6+7 and the offline-built K1 worker with
SHA-256 `bf00273fa3f9ab617fae6885f43eef87a90e3fce2d59b45647f3e3128ac93a23`.

- The same-line fixture on test-only tree
  `0e3e32b11a232559b51e932092a96f96f8793c6e` failed as expected, with 1 FAIL,
  0 SKIP and raw exit 1. Both real checks accepted the proof before the clock
  advanced. The baseline then returned code 0 and a candidate.
- `python -B -m pytest -q -rs tests/test_runtime_value_presence.py::test_actual_java_value_presence_affects_only_matching_live_data_check[<hook>]`
  ran separately for `same-line` and `adjacent-line` on
  `57ac99ff854110898f959f4e40703db6d21c571e` with `KGMAKER_REQUIRE_WORKERS=1`.
  Each had 1 PASS, 0 SKIP and raw exit 0.
- `python -B -m pytest -q -rs tests/test_availability.py tests/test_data_check.py`
  on the same tree had 18 PASS, 0 SKIP and raw exit 0.
- `python -B -m pytest -q -rs` on current candidate tree
  `ffb82c08cfc0009a8dbfed5b544a9d4e932281c2` had 3,845 PASS, 1,492 SKIP,
  one expected XFAIL and raw exit 0. JUnit SHA-256
  `f2f0ae2c636ad856795f4deca61e3e364857bb8f38d85970b58ed8574b2c8000`.
  The standard run used `KGMAKER_REQUIRE_MARKDOWN_PARSER=1`. Both Java fixture
  variants were skipped without the optional JDK 21 override and passed in the
  separate native runs above.
- `git diff --check` on the three tested source and test paths returned raw exit 0.

All pytest invocations used `-p no:cacheprovider` and isolated `--basetemp` and
`--junitxml` paths. The documentation-only handoff preserves source, tests,
worker files and the root README from the verified current candidate. The existing
README command and feature-guide link still apply. A direct run on a public merge
is `NOT_RUN`.
