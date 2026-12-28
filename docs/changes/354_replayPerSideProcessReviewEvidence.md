# Replay per-side evidence for effective process review

T039-S02–S05, scoped T039-AC02–AC06. The paired effective comparison
accepts explicit T030 document and conflict arrays for each selected
historical T032 decision. Both exact decision heads are required. The
ordinary view compatibility check precedes supplemental input and journal
reads. The existing bounded JSON loader and T032 reader validate the
captures. Different or omitted previously bound evidence preserves the
technical comparison and reports `NEEDS_REVALIDATION` for the affected
side. The effective changes include only validated labels.

The four `--{before,after}-review-{documents,conflicts}` options apply to
process comparisons. Existing paired-head calls remain valid. The command
reads accepted inputs and the existing journal without writes. The command uses the existing report, source and journal formats.
Cross-release pairing and aggregate T039 coverage remain PARTIAL.

## Acceptance evidence

- AC01 regression control. `test_reorder_and_generation_metadata_have_no_deltas`
  and the reordered public runner fixture preserve an empty technical diff.
- AC02. `test_public_effective_review_replays_documents_and_conflicts_per_side`
  selects two separate approved labels by their recorded heads and reports
  precisely the effective-label replacement. The technical report keeps
  separate edge/removal semantics.
- AC03. `test_effective_review_head_validation_and_incompatible_inputs_stay_offline`
  exercises the incompatible scope/context and invalid head shapes, including
  explicit supplemental files that must not be read on an incompatible pair.
- AC04–AC05. The per-side replay verifies omitted and swapped evidence,
  preserves the captured files and suppresses raw documentary text.
  `test_public_effective_review_rejects_malformed_supplemental_inputs`
  checks fixed exit 2 with no stdout, no leaked payload and a preserved
  fixture snapshot. The incompatible test also refuses subprocess,
  network and journal calls.
- AC06. The public CLI examples, task contract, acceptance inventory and
  progress record describe this scoped behavior and its omissions.

## Local verification

- Test-only RED at `c91ea46445a443baa8f4b6545be9c17dc489728c` from
  `e7dbaa060383f348d5344e81ac67cdd218784d14`: four expected failures at the
  missing CLI arguments, five passes, raw exit 1. Product and regression
  GREEN at `4c9a165bf40bf8c9d6555714b5698098de67ffca`: nine passes, zero
  skips, raw exit 0.
- Three affected modules run in Cloud via `python -B -m pytest -q -rs -p
  no:cacheprovider` with `tests/test_t032_persist_process_review.py`,
  `tests/test_t039_diff_architecture_and_processes.py` and
  `tests/test_t039_diff_service_topology.py`. Exact documented integration
  against merged #339 tree `9d7f20f88729c7a5f6ee6e75d3a85880d0345b4a`:
  115 PASS, 0 SKIP, raw exit 0.
- Exact standard-tested tree `d22fca218319f27948b5826ab977430f3659099e`
  includes the official #340 test blob. Cloud Python 3.13.18 and pytest
  8.3.4 with Markdown required and no optional native toolchains.
  `python -B -m pytest -q -rs -p no:cacheprovider` returned raw 0 with
  3,845 PASS, 1,489 SKIP and 1 XFAIL in 519.62s. JUnit has 5,335 cases
  and zero errors or failures. JUnit SHA-256
  `dd4d0be66bddbfb72a4e356eb70171769c366c9bcd1c223a93158d025456fa5d`,
  stdout SHA-256
  `45d2018837c4d7d7575fcb3f06f26821a63f2a1cccff239bd07483c198023a01`.
  Focused scope on the same tree 115 PASS, 0 SKIP, raw 0 in 23.85s.
  JUnit SHA-256
  `dee3be881d24568810a32c5bd51451c4785cb05f1e1e580a7ffa9b5c57e3b4ed`,
  stdout SHA-256
  `b65fa244fb9e2a74db960c62bf696feef6eb35ee03d852d413f133b1f4c9c4d0`.
- Actual main after #340 `46bfebf2a253d234a313a4514216528ee4ca957d`,
  tree `e9603b669c3c4f338ead841da335ae331ca94461`. Pre-note integration
  `4ae480866248cf64ea9063baffdeadda729cd100` incorporates the five
  official T041 documentation updates. The complete non-documentation
  roster, including the root README, is byte-identical to the
  standard-tested tree. The scoped candidate has a clean `git diff --check`.
- Direct dependencies T032, T037 and T038 use the existing journal,
  explicit input and view authority already present on this base.
- Windows and hosted CI are NOT_RUN. The scoped CLI diff makes no worker
  or renderer change. All execution uses disposable target fixtures.
