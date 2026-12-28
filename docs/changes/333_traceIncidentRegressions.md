# Trace an incident to a current regression case

[T061-S02, R03–04 and AC03–04](../tasks/61_connectReleaseEvidence.md#t061-s02--link-an-incident-to-a-regression-and-a-follow-up)
· 2026-12-21 · [PR #319](https://github.com/p-rum/kgmaker/pull/319) · PR_OPEN / VERIFIED_IN_SCOPE.
The original draft `9dd4c40c` includes the S01 receipt. Integration `0afcdd82`
brings in `main` at `8be29944eb7a4333d616b6eb070103c221807e85` including
W05. First corrections `4e0e3f73ea6f94a0097585c0654d81c3ebf285d6`.
Compatibility fix `38637e6b3961464d948a6adcbf44ae257b4abe59`.

## Contract and corrections

1. [Incident handling](../../src/kgmaker/incident_followup.py) adds explicit
   preview, import, deployment-reference confirmation, case listing, follow-up
   and reverse lookup to the existing delivery CLI. Versioned document
   references preserve the release and append only via the expected-revision
   journal. Duplicate submissions leave the journal unchanged. Historical
   task data remains readable without migration. Keep the updated reader for
   incident validation. See [input schema](../schemas/incident-input-v1.schema.json),
   [sample](../../examples/workflows/incident-observation.json), [workflow](../delivery-workflow.md#incident-follow-up)
   and [CLI](../cli-reference.md#incident), also linked from the README.
2. [Case observation](../../src/kgmaker/incident_cases.py) checks historical
   runner input, test bytes and retained reports. The current task and latest
   eligible receipt must independently support the same case. The bounded
   context and memory projections exclude raw logs. A current passing test
   does not establish incident resolution or deployment.
3. [Review findings](https://github.com/p-rum/kgmaker/pull/319#pullrequestreview-6439683221)
   reproduced as two failing tests on the integrated draft. A superseded
   plan contributed a test and an unrelated replacement checkout at the same
   path could reuse the journal. Only the latest active completed architect
   plan now supplies corrective scope. Its tests must name the exact case
   file. Local metadata reads verify both historical commits and tree
   fingerprints with transport disabled, including on retries and recall.
   Missing objects withhold the evidence. A clone with identical paths and
   the same historical objects remains indistinguishable.
4. [Declaration scope](https://github.com/p-rum/kgmaker/pull/319#pullrequestreview-6439724368)
   is explicit in preview, chain and lesson output. A canonical export cannot
   authenticate its issuer or its declared readiness. Release paths must also
   match a local completed implementation linked to the task revision before
   they can select a lesson. Linked corrective plans carry separate scope.
5. Independent local review reproduced a legacy compatibility failure with
   a user document named `t061:manual`. The reader and trace filter now
   recognize incident references by their typed payload. A legacy ID remains
   readable, while an exact collision with a typed ID in either direction
   or an unknown record version is refused without a journal write.
   Historical lesson hints drop before current navigation under budget pressure.

## Checks

Linux, CPython 3.12.14, pytest 8.3.4. Use isolated targets with
`PYTHONPATH=src python -m pytest -q -rs` unless specified.

- [Incident tests](../../tests/test_incident_followup.py) and
  `tests/test_verification_records.py::test_actual_maven_surefire_pass_and_fail`
  PASS 13 / SKIP 0 on `4e0e3f73`. Maven 3.9.9, Temurin 21.0.13.1, JUnit 5.11.4 and
  Surefire 3.5.2, prepared offline repository and Maven exporter.
  Set KGMAKER_TEST_MAVEN_REPOSITORY and KGMAKER_WORKERS_HOME.
  AC03 covers a real failing then passing Java case with unchanged test,
  reverse lookup and separate open resolution. AC04 covers replay, conflict,
  interruption, superseded scope, replaced checkout and false path hints.
  The npm case uses the controlled runner fixture, without a live deployment.
- Installed wheel PASS 105 / SKIP 0 on `4e0e3f73`. Built with
  `python -m pip wheel --no-build-isolation --no-deps --no-index .`,
  installed into a separate target with matching Python source bytes.
  `python -m pytest -q -rs -o pythonpath= tests/test_incident_followup.py tests/test_memory.py tests/test_delivery.py tests/test_provenance.py tests/test_release_handoff.py`
  used that target and the same prepared tools.
- Default suite on `4e0e3f73` PASS 3,750 / SKIP 1,466 / XFAIL 1.
  Repeated the installed wheel command on `38637e6b` with the legacy
  regression. PASS 106 / SKIP 0. Independent local T045 product review
  of that revision against `8be29944` found no remaining material issues
  after the compatibility fix. Its native run passed 106 cases and
  separately verified loading a journal written by the previous reader.
- W07 NOT_RUN. The integrated scenario is still PLANNED. The historical
  declarations and supported local reports do not establish production scope.
- `tests/test_completion.py tests/test_completion_handoff.py` PASS 63.
- Local combination of #317 (`82b0d78e`), #319 (`4e0e3f73`) and #320
  (`d70ce52f`) kept both incident_lessons and impact_paths in the optional
  context list. With the prepared native tools, PASS 125 / SKIP 0 across
  `tests/test_context_paths.py tests/test_incident_followup.py tests/test_atomic_generations.py tests/test_feature.py tests/test_feature_fixture.py tests/test_context_roles.py`.
  This was a disposable integration and leaves main unchanged.
- Repeated the combined checks with `82b0d78e`, `38637e6b` and
  `7e216dbf`. The source merged automatically and passed 126 / SKIP 0.
- `git diff --check main` PASS. See the PR for the final full-suite
  rerun, hosted CI and exact-head review status. No merge.

## Base integration

T061-S02/AC03–04 and T047-S08/AC08: integrated base
`3eee721a8e9e63f3b70e045f841a51bba70b258c` into `13b54cff`.
Kept both change-index entries in `docs/changes/README.md`; the automatic
context merge retains both incident lessons and bounded impact paths. Their
contracts and historical evidence are unchanged.

- `PYTHONPATH=/tmp/kgmaker-merge-test-deps:src python -m pytest -q -rs tests/test_context_paths.py tests/test_incident_followup.py tests/test_context_roles.py`:
  PASS 46, SKIP 3. Prepared Spring classpath and offline Maven exporter were
  unavailable; native acceptance and the full suite were NOT_RUN.
- Hosted CI and current-head independent review remain NOT_RUN for this integration.

## Current integration verification

2026-12-27. T061-S02 / T061-AC03 and T061-AC04.
The published [PR #319](https://github.com/p-rum/kgmaker/pull/319) has head
`4064cec08c999ddc8d80a03944798af75e1addf9` on base
`3eee721a8e9e63f3b70e045f841a51bba70b258c`.

- All nine [hosted Test jobs](https://github.com/p-rum/kgmaker/actions/runs/51112697240)
  succeeded. The [CPython 3.12 unit job](https://github.com/p-rum/kgmaker/actions/runs/51112697240/job/161126764925)
  recorded this base and head and checked out synthetic merge
  `0fa982f67c0514aa71cf2a87f7c4591b3046ab27`. It reported
  3,758 PASS / 1,467 SKIP / 1 expected XFAIL.
- A separate isolated Cloud run used source imports from the current product
  projection and verified all 16 changed product, test and fixture blobs
  against the published head. With Maven 3.9.9 in offline mode, JDK 21,
  a prepared disposable Maven repository and the prepared exporter,
  `tests/test_incident_followup.py` and
  `tests/test_verification_records.py::test_actual_maven_surefire_pass_and_fail`
  completed with 14 PASS / 0 SKIP and exit 0. The suite covered the real
  Surefire incident failure and repair and the generic Maven verification case.
- The earlier 106-pass installed-wheel run, three-PR integration checks and
  independent review retain the revision scope recorded in [Checks](#checks).
  The current T061 installed-wheel rerun and W07 are `NOT_RUN`. W07 remains
  `PLANNED`. Independent approval for the current exact pair is pending.

## Completion inventory link, 2026-12-27

The T061-S02 primary link points to its Markdown task file so the
completion planner can load it. The acceptance links and the evidence
links in the progress row still point to their specific sections.

The [hosted completion failures](https://github.com/p-rum/kgmaker/actions/runs/52142024691/job/161232965528)
on PR head `c34ccc3d162c645eca806ad2938f25faf33d7562` reproduced in the
three affected cases from `tests/test_completion.py`. With the link corrected,
`tests/test_completion.py tests/test_completion_handoff.py` had
63 PASS / 0 SKIP in an isolated Cloud product projection.
The read-only `completion plan` command loaded all 154 current task rows.
T061-S02 retained `PR_OPEN` / `VERIFIED_IN_SCOPE` and dependencies
`T046-S06` and `T061-S01`. W07 and a fresh full suite on this correction
are `NOT_RUN`.
