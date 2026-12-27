# Qualify complete negative lookup scopes on local source publication

- Work package [T003-S10-W03](../tasks/T003-S10-03-negativeLookupInvalidation.md),
  milestone T003-S10, parent T003-AC10, W03-AC01–AC04.
- Dependency verified: W02 merged #293 / receipt #294; initial verified base
  `b251e8e209a562ed8240b90646ff1b01fbd049ed`.
- PR [#297](https://github.com/p-rum/kgmaker/pull/297). Actual current base `31236a12caafd9b655553b0eb6a97ac46864b372` (merged S05
  and canonical receipt #302), actual product merged locally as
  `e5baeaf6d2a45ccd189f1f58307b95b272f3209c` and published as
  `4bc2dcbb4f63683f8e14029c7f3104f3ae793111`, both tree
  `4e36bd37c3186a702a812b7c32859fe47e687ac0`. Both have parents
  `19e2f8b8a9dedcad89ccc2549f8f178d3e888105` and the actual current base.
  Delivery PR_OPEN; verification limited to demonstrated local scope.
  No W03 merge is claimed in this note.

## Baseline and contract

A temporary Python target initially had `src/main/caller.py` calling
`missing_provider()` and no provider file. `feature.prepare` supplied complete
source coverage (empty omitted/unsupported lists), and `feature.apply`
accepted a negative availability input with the exact searched working-tree
inventory fingerprint. The caller was not edited. Adding
`src/main/provider.py` made normal feature status exit 3 (stale), but the
evidence-only report returned no affected conclusion and
`DEPENDENCY_PATH_NOT_CAPTURED`; `scan` published the new provider with empty
dependency history. Receipt bytes were untouched. The initial focused test
against that actual W02-verified source failed at the expected missing
affected row: 1 FAIL in 0.60 s, exit 1.

The implementation does not decide which newly supplied file provides the
missing input. It qualifies additional root-inventory membership against
the packet's exact historical search manifest.

- `feature.py`: reuse the W02 applied receipt/candidate/packet validation
  path, extracting only explicit NOT_FOUND_IN_SCOPE inputs with matching
  packet manifest hash, complete supported and included inventory paths,
  explicit graph selection and unique conclusion IDs. The packet graph
  selection is preserved, not reinterpreted as a narrower path filter.
  Free-text verification scope is preserved. Ordinary hidden/sensitive and
  generated exclusions stay outside supported inventory admission, and
  unsupported, unavailable or non-policy-excluded historical inventories,
  malformed or unbound receipts, workspace packets and UNKNOWN do not
  produce a negative-scope witness. Strict ordinary source observation is
  reused rather than a new catalog.
- `graph_provider.py`: merge the exact `NEGATIVE_SCOPE_ADDITION` reason
  into the existing historical affected accumulator and W02 generation
  record; report current requested members read-only. Distinguish a
  receipt-bound negative scope addition from exact positive changed-file
  witnesses; no old file hash, positive evidence ID or provider resolution
  is fabricated. `source_observations` carries the admitted new raw hash,
  with an empty known-old raw list unless another independent witness
  really captured those bytes. `changed_sources` continues to mean
  normalized differences for previously captured graph paths. Coverage
  remains PARTIAL.
- `store.py`: around the existing final publication guard, recheck
  inventory membership and bytes even when no addition was present when
  qualification began. Unstable inventory or source drift rejects the
  transaction; no independent store/receipt write. Existing positive
  separate observations, compiler/Flyway guards and atomic graph
  publication remain authoritative.
- `model.py`: accept the new typed historical reason in optional existing
  history schema 1; reject malformed shapes, missing exact digests or
  inconsistent observed raw hashes, even with a recomputed record checksum.
  Graph schema versions 1/2/3 are unchanged; optional malformed history is
  ignored and logical fingerprint excludes history. This checksum is not
  authentication.

## Verification

The exact test module `tests/test_negative_lookup_invalidation.py` uses
real feature prepare/apply/status, public evidence-only CLI, local scan and
hook-context source publication, cold full scan logical fingerprint
comparison, no subprocess on evidence-only read/scan, and preserved caller,
receipt and graph bytes. Tests cover CRLF newly admitted raw bytes; scoped
packet projection versus full-root manifest; same-name ambiguous and
unrelated new source; independent receipts with different captured
membership; unavailable inventory; excluded and unsupported artifacts,
old file modification, UNKNOWN or unapplicable incomplete negative
candidate; corrupt/missing receipt integrity, fingerprint, coverage and
duplicate conclusion ID; no-op and initially affected late addition/byte
drift across the final guard with rollback; malformed optional history
six variants; graph versions 1/2/3.

W03-AC01: observed stale conclusion and exact in-memory vs stored reasons,
full/incremental logical graph parity, independent receipt preservation.
W03-AC02: old schemas read without migration, existing history compatibility.
W03-AC03: limited PARTIAL historical inventory reason, no synthetic
resolution or positive availability; ambiguous and unavailable variants
and rollback covered. W03-AC04: this note, acceptance inventory and
progress row link exact evidence and bounded capability.

Initial base frozen code `fe38f75c2fd382c6ecc15245d2a1aea4245fa114` tree
`7eea75ec8ee5ff29c971c2d27a8454568b7a3025`. Test/documentation
correction `91711b1d1ce62bc99aa4034a05907d8789ba773b` tree
`90dbe72ef76dfe3c423db4b3c2dc7571ee3e1ef0` published #297 head
`19e2f8b8a9dedcad89ccc2549f8f178d3e888105`. Initial local scope/core
regression 88 PASS/207 deselected (24.22 s). Final expanded new module
25 PASS (6.53 s); independent review initial product 190 PASS/2 SKIP
(compiler tool availability), one trailing EOF whitespace finding fixed.
Initial native broad selections began before all hardcoded tooling was
prepared; failures were seen without completed final reports and runs were
interrupted (exit 130). Neither canceled run is claimed as passing.

Real restored JDK 21.0.6+7 / TypeScript 5.7.3 W02 publication regressions:
`KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 PYTHONPATH=$PWD/src
python -m pytest -q -rs tests/test_reverse_dependency_index.py -k
'test_actual_javac_records_historical_callers_only_in_local_publication or
test_actual_javac_signature_change_reaches_transitive_callers_without_workers or
test_actual_frontend_publication_retains_javac_flyway_and_index_owner'`
3 PASS, 233 deselected in 37.89 s, exit 0. No skips. These are regressions
against existing positive witness qualification.

Initial wheel from exact corrected product built with `pip wheel
--no-build-isolation --no-deps .` and installed fresh venv with
`pip install --no-deps`. 126 tracked Python modules byte-identical to
wheel entries; wheel SHA256
`9bed4a4ec60027c84fcb0df0af9d8e8048bf57a953e653c5ec328cf1161090a0`.
Separate test dependency import path and `-o pythonpath=` prevent source
injection. Actual module loaded from installed wheel directory;
25 scoped PASS in 7.50 s, exit 0.

The initial exact detached full source on `fe38f75c` (no mandatory native
flags) completed 3,533 PASS / 1,446 SKIP / 1 expected XFAIL in 333.78 s,
raw exit 0. This predates the final three new test variants and current
integration.

### Actual current base and complete product-equivalence gate

Before S05 merge, a **provisional, unpublished** test-only integration
`2210d0a365aef04dbfdde5a202aa6fc4113740db` (tree
`7225b647cd45a3fe927c078a6ffb56d4792ace95`) combined the already published
W03 head `19e2f8b8` with then-unmerged S05 product `d4aa4d4a7b99da3827e682926785cb46f263f23f`.
The actual W03 integration was subsequently recreated from the real merged
main after S05 receipt #302, not from the unmerged candidate. Full tracked
tree comparison (`git ls-tree -r -z`, comparing Git object, mode and path)
found **exactly seven documentation-only differences**:

- `docs/acceptance-inventory.md`, `docs/production-analysis-progress.md`,
  `docs/changes/README.md`;
- `docs/changes/312_resumeCurrentTaskStatus.md`,
  `docs/changes/313_recordTaskStatusMergeReceipt.md`;
- `docs/project-installation.md`, `docs/tasks/51_connectProjectWorkflows.md`.

All other **1,083 tracked entries** are byte/mode/object-identical, including
all 128 source modules, 167 test files, 134 fixture entries, 33 worker
entries, bin, examples (11) and pyproject. This preserves the complete
tested product/test tree, not just the W03 code. The comparison log SHA-256
is `7d638e1f03351cc8d8ebfcbab166bbdaf300933843fe7286f2e42c9cfa54b116`.
The actual merged-base inventory was separately copied into isolated test
targets and compared with provisional input: all 154 task identifiers,
declared, conditional and verified dependencies, ownership and specification
paths were preserved; only S05 delivery/verification/evidence changed from
PLANNED/NOT_RUN to MERGED/VERIFIED_IN_SCOPE (comparison log
`b605a2dfe4a9d959d6a91cb9b2689587255cd032c74a2ce328abfd88e94aafe5`).

| Gate | Exact revision and result | Log SHA-256 |
|---|---|---|
| Full default source suite | Provisional `2210d0a3` whose complete product/tests are identical as demonstrated above: 3,590 PASS / 1,446 SKIP / 1 expected XFAIL, 351.82 s, exit 0 | `a0dea86e0b8f205428afff4df93de33dd70fe3b0c1807d43d80a63c59004e9e4` |
| Actual JDK/TypeScript W02 publication regression | Provisional `2210d0a3`: 3 PASS / 233 deselected in 42.78 s, exit 0 | `433426eb77d793012dd8eff01373fddbb1e2ee8c43460c3b4a07f763dd347108` |
| Fresh installed scoped module | Provisional `2210d0a3`: 25 PASS in 7.92 s, exit 0; all 128 tracked Python modules byte-identical to wheel entries, installed import path verified; wheel SHA-256 `b32ee50201458db8221ab87e6aed2e868cd25077f808b3aa42cf53ed1b1ac5a2` | `714eef1a937e8581c40dd4a751b998b0ea0dc54ddb78ca297d5b89a3021b8b85` |
| Current exact source focus | Actual local `e5baeaf6` / published exact tree `4bc2dcbb`: 259 PASS / 2 SKIP / 207 deselected, 81.56 s, exit 0 (all 25 new W03 variants included) | `7610d0e0694b9d16381000426b9c2acbe3b7618b9bb26c4047f78e61141d49a5` |
| Current actual JDK/TypeScript regressions | Actual `e5baeaf6`: 3 PASS / 233 deselected, 37.87 s, exit 0, no SKIP | `6e8a9103a8d9f072fa830a8856cabbe1ac024295e92cc0b3f804138c8cafd91c` |
| Current real compiler query regressions | Actual `e5baeaf6`: both of the source-only optional skips rerun with prepared tools, 2 PASS, 9.76 s, exit 0 | `11157d7231e109d5d41e24ea1eb96ab85b07b2daa8daf88224714f89a33cebbb` |
| Current completion and handoff | Actual `e5baeaf6`: 63 PASS, 3.96 s, exit 0 | `caaab93d3f1b5062ce9e223c19bdc56ade2ee7552f29c74254bee571db4dac76` |

The default full suite used an isolated actual HOME and no prepared worker
availability requirement flags; the 1,446 explicit native/platform/etc.
skips and one expected XFAIL remain reported, not converted to passes.
The installed result and full execution belong to the provisional revision;
the product-equivalence check and exact current-base focused/native/plan
checks establish applicability to the published product, not an assertion
that the full suite was rerun on its documentation metadata.

Exact focused/source commands (absolute interpreter and source path in each
isolated worktree; paths below use a prepared test Python interpreter and
explicitly configured isolated HOME):

```sh
# Default full source gate, without prepared worker environment.
env -u JAVA_HOME -u KGMAKER_WORKERS_HOME -u KGMAKER_REQUIRE_WORKERS -u KGMAKER_REQUIRE_K2 \
  HOME="$ISOLATED_HOME" PYTHONPATH="$PWD/src" "$TEST_PYTHON" -m pytest -q -rs

# Current exact source focus (includes all 25 W03 variants).
env -u JAVA_HOME -u KGMAKER_WORKERS_HOME -u KGMAKER_REQUIRE_WORKERS -u KGMAKER_REQUIRE_K2 \
  HOME="$ISOLATED_HOME" PYTHONPATH="$PWD/src" "$TEST_PYTHON" -m pytest -q -rs \
  tests/test_negative_lookup_invalidation.py tests/test_reverse_dependency_index.py \
  tests/test_feature.py tests/test_graph_provider.py tests/test_graph_publication_concurrency.py \
  -k 'test_negative_lookup_invalidation or test_feature or test_graph_provider or test_graph_publication_concurrency or test_local_source_publication_records_exact_generation_bound_dependency_transition or test_write_gate_rejects or test_raw_contract_publication_preserves or test_publication_qualifies_raw_receipts_without_structural_dependency_witnesses or test_malformed_dependency_publication_history_is_ignored_even_with_valid_checksum or test_publication_history_coexists_with_validated_source_query or test_openapi_impact_discards_input_dependencies_of_invalid_receipt'

# Prepared JDK 21.0.6+7 and TypeScript 5.7.3 worker with Node 24.24.0;
# actual isolated HOME, JAVA_HOME, PATH and KGMAKER_WORKERS_HOME set to the
# prepared toolchain, mandatory worker flags.
KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 PYTHONPATH="$PWD/src" "$TEST_PYTHON" \
  -m pytest -q -rs tests/test_reverse_dependency_index.py \
  -k 'test_actual_javac_records_historical_callers_only_in_local_publication or test_actual_javac_signature_change_reaches_transitive_callers_without_workers or test_actual_frontend_publication_retains_javac_flyway_and_index_owner'
KGMAKER_REQUIRE_WORKERS=1 KGMAKER_REQUIRE_K2=1 PYTHONPATH="$PWD/src" "$TEST_PYTHON" \
  -m pytest -q -rs tests/test_graph_provider.py::test_real_compiler_query_remains_conservative_and_offline

# Installed test isolated from source injection.
"$TEST_PYTHON" -m pip wheel --no-build-isolation --no-deps . --wheel-dir "$WHEEL_OUT"
"$WHEEL_ENV/bin/python" -m pip install --no-deps "$WHEEL_OUT"/kgmaker-*.whl
PYTHONPATH="$TEST_DEPENDENCY_SITE_PACKAGES" "$WHEEL_ENV/bin/python" \
  -m pytest -o pythonpath= -q -rs tests/test_negative_lookup_invalidation.py

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" "$TEST_PYTHON" \
  -B -m pytest -p no:cacheprovider -q tests/test_completion.py tests/test_completion_handoff.py
git diff --check
```

All CLI and API fixture product operations ran in temporary target roots;
the completion inventory checks read only independent copies of docs as
test input data, not the development repository. With this acceptance/status
note in place, the completion/handoff suite passed again (63 PASS, 3.84 s,
exit 0; log SHA-256 `b11f82b6772d7f92c4c85c45e27ccf33f4834bf5df8da6550958a828064e5ab4`).
The isolated before/after inventory plans preserve all 154 identifiers,
declared/conditional/verified dependencies, ownership, specification paths,
and every other delivery/verification row. W03 changes PLANNED/NOT_RUN
to PR_OPEN/VERIFIED_IN_SCOPE and action implement to resume; no new
blocker. S04 remains PLANNED/NOT_RUN, shared under W03 with its separate
broader acceptance unverified (comparison log
`af12668d67e65263aba4a853d937512fc9e7adb47adcb7b061b2b30390aa209b`).

## Boundaries

No new parser/worker/startup/build, compiler authority, cross-workspace
scope, automatic feature revision or receipt modification. Negative
invalidation is conservative inventory membership, not name matching or
symbol/provider availability. An unsupported or unadmitted artifact has
no addition reason; unrelated admitted files can invalidate the searched
manifest. Old-file edits/deletions without positive citations remain under
global feature freshness, not this new scope-addition mechanism. History
qualifies only the captured applied receipt set; concurrent new revisions
outside the captured set remain subject to live validation. Optional
history is not a timeline, and a repeated stale-receipt reason need not
generate another event. Root-inventory strict check is needed only for a
complete admissible historical scope. Coverage remains PARTIAL; T003-AC10
and broader recovery/portable/offline production matrices are not closed.
For shared T047-S04 / T047-R04 / T047-AC04 this demonstrates only the
local feature negative inventory membership slice and offline preservation
of the previous generation. The broader supported explicit compiler
refresh, resolver-realm/symbol/contract keys, new caller resolution,
dirty closure and cross-repository revalidation are not W03 acceptance
and remain unverified. No separate S04 delivery/verification claim or
double-counting of shared work. W04 has its own acceptance and direct
verified W03 dependency.
Hosted CI on the actual product `4bc2dcbb` was observed queued
(Test run 50775360664 and PR Review Agent run 50775360576 at 10:02Z);
no completed hosted CI PASS or concrete failure at this checkpoint.
Final state is separately recorded at review; no arbitrary production
support or Windows/runtime matrix PASS is claimed.


## Actual W03 merge receipt

The PR_OPEN checkpoint above describes the review candidate at its
verification time. [PR #297](https://github.com/p-rum/kgmaker/pull/297)
is now actually merged as `b08030db3c14daa15cbb217186234537dbe0ef4b` (2026-12-21
10:04:10 UTC). The [independent T045 APPROVE verdict](https://github.com/p-rum/kgmaker/pull/297#pullrequestreview-6438170654)
was recorded as a COMMENT because formal own-PR approval was unavailable;
it binds exact base `31236a12caafd9b655553b0eb6a97ac46864b372` and
approved head `bc18c3c23cffe6a02c0e8a1c35341dd58dfa3ffd`. The actual merge has
these parents and tree `f7efb8e9423e0a01c3f8de083ee7e71512cff4e6`, identical to the
approved head. [Change315](315_recordNegativeLookupMergeReceipt.md) binds the actual merged
delivery, preserves VERIFIED_IN_SCOPE, and records the isolated canonical
inventory/planner checks. Neither the wider T047-S04 resolver/cross-repository
contract nor T003-AC10 is closed by this local feature negative-scope evidence.
