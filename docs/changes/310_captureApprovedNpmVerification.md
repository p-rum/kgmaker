# Change 310 — Capture approved local Angular/Vitest test evidence

Date: 2026-12-21. Task: [T047-S19 / T047-R19 / T047-AC19](../tasks/47_addReliableIncrementalContext.md#t047-s19--captured-npm-and-vitest-runs), dependent on T047-S10 and T046-S05. [PR #295](https://github.com/p-rum/kgmaker/pull/295). Base `b251e8e209a562ed8240b90646ff1b01fbd049ed`; original PR product `41050692895d6c88385ef02b1cb214ef1797e103`; corrected exact remote product `b2c8e5fbd1ef276ff9de00da58729c55deedf206`, tree `1b1301788bad67fdcec2073dbecb84d4e7c75f1e` (local frozen commit `664d0f92853b61ca4b0d10d640f609892dee77e2` has exactly the same tree). This evidence is scoped to the unchanged product; additions to this record and the status/index tables are documentation only.

## Step 1 — Resolve and authorize the exact test plan

- [`npm_runner.py`](../../src/kgmaker/npm_runner.py), [`build_runner.py`](../../src/kgmaker/build_runner.py), [`project_cli.py`](../../src/kgmaker/project_cli.py) and [npm-plan-v1 schema](../schemas/npm-plan-v1.schema.json) add an opt-in constrained npm adapter. An existing single Angular checkout with supported builder, Vitest 5, lockfile v3, preinstalled dependencies, explicit selected spec files, and explicit Node version is required. Planning observes script/lifecycle, source/configuration, lockfile and dependency inventory, Node/npm executable/distribution identities, exact test argv, bounded tool-version probes and environment. It does not execute or install. An exact approval reference and single-use plan gate the separate run. Unsupported workspaces, lifecycle hooks, project npmrc, runners/platforms and custom reporter/selection are rejected rather than best-effort executed.
- Independent review identified that the public direct runner must own its validated plan, not retain caller-owned nested mutable collections. The corrected product obtains an independent JSON snapshot before validation or authorization at both direct execution and approval registration. All subsequent use and plan persistence share that private value. At launch the approved step selects its own argv, timeout and capture limit from the same plan under the existing journal lock, rather than a second independently supplied set of arguments. The constructed private PATH uses the observed value whose digest matches the plan. No schema expansion, plan hash or consent reference format change.
- Recheck current consent and tool identities under the journal writer lock for every launch, release it after creation, and own POSIX process-group cleanup for bounded version probes and script. Cancel or revoke prevents later launches; post-run freshness is independently observed. No arbitrary shell dispatch or hidden dependency installation. Private execution snapshot is `LOCAL_TRUSTED`, not a sandbox or proof of authentic human identity.

## Step 2 — Record and qualify only supported captured evidence

- [`verification.py`](../../src/kgmaker/verification.py) reads actual bounded selected Vitest 5 JSON reports. Empty, malformed, contradictory, partial, pre-existing, replayed, missing, zero-executed, stale-time or duplicate-identity evidence, and inconsistent process outcomes, never qualify as a current PASS. Store v3 record with plan/consent, selected paths, hashed case IDs/outcomes, source/dependency/config/tool identities, before/after Git and input observations, exits, counts, source freshness and coverage. Keep the redacted runner receipt plus raw report hash; remove the raw report and discard stdout/stderr. Existing v1/v2 readers and existing default-off policy remain compatible.
- Existing provenance/task traces and handoff policy consume current eligible captured receipts. Imported, agent-declared, stale, unsupported or otherwise unverified evidence cannot silently satisfy a required gate. Verification is local scoped test authority, not full runtime proof. Trace/summary do not execute tests.
- [README](../../README.md), [delivery workflow](../delivery-workflow.md#explicit-angularvitest-npm-capture), [CLI reference](../cli-reference.md), [architecture](../architecture.md), [compiler inspection](../compiler-inspection.md), [acceptance inventory](../acceptance-inventory.md#real-project-audit-criteria), and [progress](../production-analysis-progress.md) describe scope, commands, limits and evidence. Task identity, requirement and dependencies unchanged; no registry renumbering.

## Step 3 — Regression and reproducible verification

- `test_build_runner.py`, `test_verification_records.py`, `test_provenance.py` add fixture executable/reporter tests for exact plans, input/tool drift, revoked consent and consent serialization, hooks and unsupported platforms, bounded/cancelled/time-out/lingering processes, malformed/replayed/missing/partial/contradictory reports, redaction, provenance, source/currentness, active request revisions, and required/optional handoff policies.
- New direct-run regression checks an isolated fake executable capture across each of the two probes and the test launch. A benign caller-side edit to the caller’s dictionaries/lists cannot affect the private validated value; at each launch the spy checks the approved original arguments *before* delegating to the safe local fixture. No edited arguments are executed. RED on original `41050692`: all 3 parametrized cases failed on the detached-value assertion. GREEN on corrected product: all 3 pass plus the approval-registration ownership regression (4 PASS). Previous executor failure lost unpublished state; no obsolete run or canceled gate is reused as current evidence.

| Exact gate | Actual outcome |
|---|---|
| `PYTHONPATH=src python -m pytest -q -rs` on frozen source | 3,559 PASS / 1,446 SKIP / 1 expected XFAIL, 319.57 s, raw exit 0. |
| `PYTHONPATH=src python -m pytest -q -rs tests/test_build_runner.py tests/test_verification_records.py tests/test_provenance.py` | 123 PASS / 3 SKIP, 31.20 s, raw exit 0. Maven/exporter, explicit offline repo, and second JDK initially absent. |
| Actual Maven/JDK Surefire `test_actual_maven_surefire_pass_and_fail` with prepared JUnit/plug-ins, offline repository and trusted exporter | 1 PASS, 0 SKIP, 11.48 s, raw exit 0. Actual red/green/rerun/handoff evidence. |
| Actual Maven reactor/JDK `test_mv02_real_reactor_output_precedes_stale_repository_jar` | Actual reactor selected profile/generated-source/compiler inspection PASS; combined with two-JDK check: 1 PASS / 1 SKIP, 11.04 s, raw exit 0. |
| Two distinct real JDKs `test_external_toolchain_two_real_jdks` | SKIP; available alternate host OpenJDK 21.0.13.1 is a runtime only (no `javac`); only one full JDK was prepared. |
| Installed wheel fixture | Installed npm-focused `pytest -o pythonpath= -q -rs tests/test_build_runner.py tests/test_verification_records.py tests/test_provenance.py -k npm` with only pytest dependencies on PYTHONPATH: 48 PASS / 78 deselected, 18.38 s, raw exit 0. |

CPython 3.12.16; build frozen archive with `python -m pip wheel --no-build-isolation --no-deps --wheel-dir <out> .`; install into an independent clean venv with `pip install --no-deps --no-index <wheel>`. SHA-256 `d95b98dc0da5049c19d7148a53a77ac587a0c569b2f6d678f5521f1ff6f639c8`. All 127 Python input modules match installed files byte-for-byte; import path is the wheel environment. No prepared worker flags in full/focused source run; explicitly report and supplement required native gaps, without claiming optional matrix completion. Native focused checks use actual JDK 21.0.6+7, Maven 3.9.9 and trusted exporter, with independently prepared offline dependencies. Reproduce in a separate exact product archive (never the tested project itself); copy only generated native worker/exporter artifacts, use the actual prepared JDK and Maven paths and a prepared offline Maven repository. The reactor fixture expects the cache at the disposable `$HOME/.m2/repository` and the exporter/worker at its explicit product archive paths.

```sh
export JAVA_HOME="$PREPARED_JDK" PATH="$PREPARED_JDK/bin:$PREPARED_MAVEN/bin:$PATH"
export KGMAKER_WORKERS_HOME="$PREPARED_WORKERS" KGMAKER_TEST_MAVEN_REPOSITORY="$PREPARED_MAVEN_REPO"
KGMAKER_REQUIRE_EXPORTERS=1 PYTHONPATH="$PWD/src" python -m pytest -q -rs tests/test_verification_records.py::test_actual_maven_surefire_pass_and_fail
HOME="$DISPOSABLE_MAVEN_HOME" PYTHONPATH="$PWD/src" python -m pytest -q -rs tests/test_build_runner.py::test_mv02_real_reactor_output_precedes_stale_repository_jar tests/test_build_runner.py::test_external_toolchain_two_real_jdks
```

## Step 4 — Actual pinned acceptance T047-AC19

The installed exact wheel ran the real [Spring Petclinic Angular](https://github.com/spring-petclinic/spring-petclinic-angular/tree/6e7439f6e2b8969f7535d7ac86a2b4ba811e731b) checkout at `6e7439f6e2b8969f7535d7ac86a2b4ba811e731b` in a disposable copy. The clean base checkout stayed unchanged. Before capture, an explicit `npm ci --ignore-scripts` independently prepared 419 locked packages, `package-lock.json` SHA-256 `a8600cfe65108819914883e123c689f31366392914bc9badbf72e4bf1dbedc7e`; Node v24.24.0, npm 11.21.3, Angular CLI/build 22.3.1, Vitest 5.1.2 and TypeScript 6.0.3. No implicit package install/download occurred in KGMAKER. Test plan selected **only** `src/app/owners/owner.service.spec.ts` with script `test:ci`, exact script `ng test --no-watch --no-progress`, absent pre/post hooks, exact command `npm run test:ci -- --include=src/app/owners/owner.service.spec.ts --reporters=json --output-file=<private-run>/vitest.json` and approved Node/npm version probes. The acceptance harness uses an explicitly declared simulated local human consent identity to exercise registration, decision and run separately against isolated fixture plans; actual process/test outcomes are real, but simulated approval is not an authenticated human decision or permission to run arbitrary third-party projects.

Keep the original six tests. Add a single seventh to `OwnerService` with Angular's `HttpTestingController` (no network): call `searchOwners(undefined)` and assert the unchanged base URL, then call `searchOwners('Dvořák + Novák & Sons')`; inspect `new URL(req.request.urlWithParams, 'http://fixture.invalid').searchParams`, after flushing the request assert its entries equal `[['lastName', lastName]]`. In red, the original implementation concatenates the raw query value. In green change only `url += '?lastName=' + lastName;` to `url += '?lastName=' + encodeURIComponent(lastName);` within the existing defined-value branch. In the fourth run, additionally leave a benign source revision so an actual new capture is needed.

| Actual run | Executed / passed / failed / skipped | Process exit | Captured result / freshness at capture | Process / wall seconds | Receipt |
|---|---:|---:|---|---:|---|
| baseline-six | 6 / 6 / 0 / 0 | 0 | PASS / CURRENT | 7.789 / 68.33 | `ref:0ec9d4033afd1f2f0e68821bea413608abb6ab80fb6658a987752f8895829a7d` |
| red-seventh | 7 / 6 / 1 / 0 | 1 | FAIL / CURRENT | 6.568 / 67.4 | `ref:a89c68cc98944f3313d9870326d5c568ba5af37102d8d4f02f6cce654fbc1b43` |
| green-seven | 7 / 7 / 0 / 0 | 0 | PASS / CURRENT | 8.027 / 65.35 | `ref:efa4c8127e2bf2958912916073326f01acd815815199a48c6d6ae9c459bf9a1f` |
| rerun-seven | 7 / 7 / 0 / 0 | 0 | PASS / CURRENT | 7.684 / 61.85 | `ref:d4b198155883773a63992c0a38b30f78263015dd1a24914d5aa8fc2da59b62ca` |

Separate records retain exact consent reference, plan hash, run ID and raw/redacted report hash (see [sanitized observations](../validation/t047-s19-vitestEvidence.json)). The six baseline case IDs match the six passing red case IDs. The seventh failing ID (from `OwnerService sends one intact decoded lastName value and preserves missing value`) is `e61d393c6154beb5339aefeb1493a64243ecd7a1d6133f2addf41e3ba831844d`, exactly the digest of the intentionally added OwnerService test identity, not a compilation error or failure in an original test. The same seven case identities pass in both green receipts. All raw reports were removed. Both a required `advance_task(..., done)` and direct revision-CAS `save_task(... status=done)` were rejected against latest red (`LATEST_RUN_NOT_PASS`), against edits independently to source, test, exact npm script and Angular config (`STALE_RUN`), and against the retained source revision before rerun; task and journal bytes remained unchanged in all six paired gate checks. The first green is a historical captured PASS but is stale after edits, not substituted for the current result. The separately traced optional no-run task was `done` / `UNVERIFIED` / `NO_ELIGIBLE_RUN` (no reference/result); the final required task completed only after the new distinct `PASS/CURRENT` with trace `VERIFIED`. The initial acceptance harness stopped after valid baseline/red at an unregistered optional no-run task trace lookup; the resumption explicitly synced that fixture task and excluded untracked `.kgmaker` from its Git status assertion. No product or existing receipt change, and no fabricated result; all four actual receipts verified against the same frozen installed wheel. T047-AC19 is **VERIFIED_IN_SCOPE** on this product.

The [preliminary independent source review](https://github.com/p-rum/kgmaker/pull/295#pullrequestreview-6437675862) found the corrected contract approvable subject to these exact gates. Report-only commit does not imply completed review/merge. Formal independent current-head review, dependency, ready/mergeable, server rules and post-merge receipt remain separate. Hosted checks observed by the review agent; no complete hosted or broad native platform matrix claim.


## Actual merge receipt

[PR #295](https://github.com/p-rum/kgmaker/pull/295) closed and merged on
2026-12-21 at 09:34:54 UTC (Git merge commit timestamp 09:34:53 UTC). The [independent final T045 APPROVE verdict](https://github.com/p-rum/kgmaker/pull/295#pullrequestreview-6437785910)
was recorded as a GitHub review COMMENT (not the formal APPROVED state) on
exact base `b251e8e209a562ed8240b90646ff1b01fbd049ed` and approved head
`0b1c409af2cdc4212da388c05c321ce4f452c990`. Actual merge
`e7dc30467f7b81acc86c151f87923513c06f325c` has exactly those parents and
merge tree `e950fa8a750c6d32cce0932a33fab79da23f2afd`, identical to the approved
head; the tested product `b2c8e5fbd1ef276ff9de00da58729c55deedf206` / tree
`1b1301788bad67fdcec2073dbecb84d4e7c75f1e` is unchanged apart from the five
record/evidence files on the approved head. At merge the product hosted CI
had eight of nine successful jobs, compiler-workers pending, and final-head
CI queued; no observed concrete CI failure or all-hosted CI PASS at that
checkpoint. The [T047-S19 canonical integration receipt](311_recordNpmVerificationMergeReceipt.md)
updates delivery to MERGED while preserving the bounded VERIFIED_IN_SCOPE
acceptance and all earlier limitations. No new product/native evidence is
inferred from the documentation receipt.
