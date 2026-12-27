# Record offline pilot implementation and review evidence

- Task: [T003-S11-W03 revision 2](../tasks/T003-S11-03-windowsNoAdminInstall.md),
  T003-S11-W03-AC05.
- Date: 2026-12-27. PR #300 is PR_OPEN / PARTIAL.
- Base: `add218d4860224e571cedd3656a5bcdeb6a96bdf`.
  Reviewed implementation head: `c616e1b4b486259777e290cc86dcd370bb7f52b0`.
  The review corrections below are the changes accompanying this note, not
  verification of that earlier head.

## Implementation and review corrections

The PR adds a separately verified offline wheel bundle, side-by-side venv
installation, and an isolated standard-user pilot. `tooling/offline_bundle.py`
verifies manifest and wheel digests, stages the wheel and uses offline pip.
`tests/windows/offline_pilot.py` tests isolated source-only, managed-file and
worker fixtures. `docs/windows-install.md` describes preparation, upgrade,
rollback, prerequisites and limitations.

This review corrects three bounded issues: stage teardown failures now enter
identity-checked destination rollback; Java version detection accepts a
whitelisted header after inherited option banners; and worker probes require
complete inspection rather than treating a resolved call as complete evidence.
`tests/test_windows_install.py` covers these paths, including a replacement
destination. Existing CLI and bundle formats are unchanged. For example, a
PARTIAL inspection with a resolved call no longer yields a passing worker.
Staging cleanup itself can still fail, and replaced destinations are not removed.

The guide, acceptance inventory and progress record link this note. README and
other API guides require no changes: their existing broad offline-route claims
are unchanged. The earlier portable result described in PR #300 is not repeated
as independently verified evidence here.

## Checks and limitations

- PASS: `python -m pip install --user pytest` restored the existing test runner.
- FAIL then PASS: `python -m pytest -q tests/test_windows_install.py` initially
  had no pytest module; after installation it reported 46 passed, 1 skipped.
  The skipped test requires an actual restricted-user Windows executor.
- PASS: `python -m pytest -q tests/test_installation_distribution.py` — 1 passed;
  this is a Linux isolated core-wheel lifecycle, not prepared worker acceptance.
- PASS: `git diff --check`; secret scan reported no findings.
- PASS: scoped independent code review found no significant issues. It examined
  the changed pilot, installer, tests and linked records for correctness,
  usefulness, consistency and reuse; it is not a T045 merge approval.
- NOT_RUN: native Windows 11, Python 3.14, standard-user token, real ACL/reparse
  behavior, disconnected networking, and Java/K1/K2/TypeScript pilot. AC05
  remains NOT_RUN on Windows; portable fixtures cannot close it.
- NOT_RUN: full repository and native worker suites; these focused changes do
  not establish arbitrary project or runtime compatibility.

## Base integration

The conflict resolution integrates base
`3eee721a8e9e63f3b70e045f841a51bba70b258c` into published head
`7536a773bfc18562ee5c644cbbc64470516ba8d8`. The acceptance inventory preserves
the base's W04 and W05 verified results and this PR's AC05 NOT_RUN entry.
The change index retains both sets of records. No runtime contract changes are
intended by this integration.

- PASS on the resolved tree: `python -m pytest -q tests/test_windows_install.py`
  — 46 passed, 1 skipped.
- PASS on the resolved tree: `python -m pytest -q tests/test_installation_distribution.py`
  — 1 passed in an isolated Linux target.
- NOT_RUN: prepared worker pilot and native Windows acceptance; prepared JVM
  and TypeScript worker resources were unavailable in this environment.
- CodeQL before integration reported zero Python alerts; analysis of other
  languages timed out and is not reported as passed.
