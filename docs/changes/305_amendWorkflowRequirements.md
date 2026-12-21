# Amend a persisted requirement in place

Date: 2026-12-21.

- Requirement: [T051-S04](../tasks/51_connectProjectWorkflows.md#t051-s04--amend-a-requirement-in-place), T051-R06 / T051-AC06.
- Baseline reproduction: actual merged `fe593b9cb2fbb44988f1b2fae84cb58863c4ced5` (S17); direct mutation of the stored 60-second quote request failed stable-ID validation with the prior task bytes unchanged, and `task amend` was an invalid CLI choice (raw exit 2).
- Initial integrated source: `faf6a72ee015ad392745f0688f02221461f8aedd` after T043-S06. Final unchanged actual base: `faf6a72ee015ad392745f0688f02221461f8aedd`.
- Delivery: PR_OPEN [#291](https://github.com/p-rum/kgmaker/pull/291); verification: VERIFIED_IN_SCOPE only for the commands and isolated targets below. Independent final current-pair review and merge remain separate.

## Work packages and ownership

1. **In-place revision contract (T051-R06)**: [request_revisions.py](../../src/kgmaker/request_revisions.py) validates versioned deltas, deterministic `R001` etc. from nonblank original request lines, exact parent revision and source reference, explicit local human actor, immutable question identity/phase scope, bounded replacement and decision arrays. It derives effective request and accepted/open decisions and computes conservative rewind/retention; no title matching or guessed dependency mapping.
2. **Atomic task save/authorization**: [workflow.py](../../src/kgmaker/workflow.py) upgrades only on explicit apply against the exact task digest under the existing journal lock (optional journal CAS). The single atomic task replacement embeds its exact v1–v3 backup and append-only event; first event binds the backup digest. The original request, stable task ID, immutable profile snapshot, base and iteration cap are unchanged. Duplicate retries do not append; stale parents, competing writers, malformed proposals, unauthorized actor/source, direct-save history tampering and interrupted replacement cannot partially publish. A terminal task stays unchanged and may explicitly link an existing active follow-up through the existing journal.
3. **Current evidence and phase gates**: [workflow_profiles.py](../../src/kgmaker/workflow_profiles.py), [context.py](../../src/kgmaker/context.py), [completion_handoff.py](../../src/kgmaker/completion_handoff.py) and [completion_review.py](../../src/kgmaker/completion_review.py) use only revision-eligible role artifacts. Changed requirements without dependency links reopen analysis; a human-declared phase-specific decision may retain positively current independent earlier stage evidence. Unanswered decisions gate entry/completion of required phases only; no skipped profile checks or retry reset. Effective request and answers/open decisions are mandatory bounded packet context; v4 packets carry revision and phase bindings and distinct suffixes. Public packet publication shares the journal lock and rejects outdated task snapshots before writing. A packetless role artifact must explicitly carry the request revision from dispatch; a verified current packet may establish it. Delayed old responses cannot be rebound by the recorder.
4. **Lineage and approvals**: [provenance.py](../../src/kgmaker/provenance.py) retains original/historical references and connects request revisions by supersedes when explicitly synced. Current task references bind the effective request revision, so prior requirement/plan/review approvals and source-current runner receipts for the old revision cannot authorize completion. Trace preserves source freshness separately from superseded request applicability in JSON and Markdown. Captured changes bind v4 task/request references under the journal lock; recapturing identical diff bytes on a new request cannot inherit an old approval or resurrect it via a mutable lineage link. Unamended v1–v3 identities/references stay compatible.
5. **User and host instructions**: [CLI](../cli-reference.md#task), [workflow/API/backup/export guide](../project-workflows.md#amend-a-requirement-in-place), [delivery trace](../delivery-workflow.md), README, installed shared agent rules/orchestrator/context skill. Explicit preview and apply; no model call, automatic build, arbitrary workflow engine, external authentication or publication.

## Acceptance evidence and independent correction cycle

- `test_quote_age_correction_during_implementation_preserves_task_and_invalidates_prior_review` exercises actual Python quote policy: old 60s check PASS, 30s boundary FAIL against old code, PASS after explicit source mutation. The same task has original and active rule, source-ref history, preserved unrelated rounding answer, an unanswered review-only publicity question that permits analysis/implementation/test but blocks review, and a review-only answer retaining all positively current earlier artifacts. Reopen analysis for changed quote requirement, preserve iteration/old packet/history, reject skipping mandatory phases and old review, require fresh approvals, then complete. Closed v4 rejects correction unchanged.
- `test_amendment_explicit_upgrade_preserves_original_and_exact_legacy_backup[1/2/3]`, `test_amendment_duplicate_reversal_stale_and_tampered_direct_save`, `test_amendment_invalid_references_do_not_write`, `test_amendment_explicit_human_authorization_and_journal_cas`, `test_amendment_competing_writers_only_one_revision_wins`, `test_amendment_failed_publication_has_no_backup_or_partial_write`, `test_closed_task_can_only_link_explicit_followup_without_rewriting_history` and `test_cli_amend_preview_and_apply_with_exact_revisions` cover migration, reversal, retry, unknown reference/parent, concurrency, same-file publication failure and authorized follow-up.
- `test_amendment_source_drift_prevents_unproven_early_evidence_reuse` and `test_amendment_packet_budget_and_direct_artifact_replay_no_mutation` verify conservative fallback, mandatory packet budget and direct-save stale packet rejection.
- Independent pre-review identified real delayed packetless-review replay, old source-current receipt Markdown mislabel, prior capture approval reuse/relink and historical-packet overwrite races. Corrected in-place; added `test_delayed_packetless_review_from_previous_request_cannot_be_rebound`, `test_amended_request_cannot_use_former_source_current_runner_receipt` (real explicit POSIX fixture runner, old receipt still source CURRENT but request SUPERSEDED; both direct save and advance fail until fresh actual PASS), `test_captured_change_approval_cannot_cross_request_revision`, `test_prepared_legacy_context_cannot_replace_historical_packet_after_amendment`. Pre-review source APPROVE at exact `f1ef9e44f4bfbf778ad9d95aab6b385e491e10c0`, tree `9b9eb9e2de4c47a5eff241934f2bc70ea44bdde0` on `faf6a72e`; corrected predecessor independent 231 PASS / 1 SKIP / 38 subtests, final residual 13 PASS / 7 subtests. Preliminary installed venv wheel smoke on earlier corrected `8be17f30` ran 83 observations (79 expected exit 0, three intentional exit 2 phase gates, one real old-source boundary failure exit 1). Temporary preintegration with S18 local product `1779b33be98e3320c2aba773f07e437f752d78e5` combined tree `6cc3879284e4734b966c959288adf01262082dd5`: 336 targeted PASS / 3 SKIP. These are only preliminary checks; final exact integrated gates follow.

## Final exact integrated checks

The exact published draft product was `0ef7fe95e7b5745d1a7d8011be515815aec585e7`,
tree `9b9eb9e2de4c47a5eff241934f2bc70ea44bdde0`, identical to the reviewed
f1ef9e44 local tree. It descends the actual main base faf6a72e. A source-only
independent review comment on the published draft is
[#291 review](https://github.com/p-rum/kgmaker/pull/291#pullrequestreview-6435552447);
final independent review of the documentation/evidence head is separate.
The evidence commit changes no product or test files compared with the tested
draft product.

| Actual command and scope | Result |
|---|---|
| `PYTHONPATH="$PWD/src" ../testenv/bin/python -m pytest -q -rs`, detached exact published product, Python 3.12, Linux, no optional native worker environment | PASS 3,463 / SKIP 1,444 / 1 expected XFAIL, 286.07 s, raw exit 0. |
| `PYTHONPATH="$PWD/src" ../testenv/bin/python -m pytest -q tests/test_workflow.py tests/test_workflow_profiles.py tests/test_delivery.py tests/test_provenance.py tests/test_verification_records.py tests/test_completion_handoff.py tests/test_context_roles.py tests/test_skills.py tests/test_init.py tests/test_installation.py tests/test_installation_distribution.py`, exact product | PASS 340 / SKIP 1, 29.30 s, raw exit 0. |
| Build wheel from exact git archive using `python -m pip wheel --no-deps --no-build-isolation`, install with `pip install --no-index --no-deps` in clean venv, run installed `kgmaker` CLI on disposable quote-policy target. | PASS, raw smoke exit 0. 83 observed subprocess calls: 79 expected exits 0, 3 intended gate exits 2 (unanswered review, missing current analysis, old approval), 1 intentional failing corrected-boundary assertion against old source exit 1; corrected source check exits 0. Preview, duplicate retry and blocked writes compared byte-for-byte; old/new source, same task ID and answer history, explicit current approval then done verified. Wheel SHA-256 `ceffbf7ca94c4b6b884360715a297977093e8bbf8f8ad362776458e6d9549416`; [compact installed observations and raw-log digest](../validation/t051-s04-requestRevisionEvidence.json). |
| Isolated canonical inventory planner/receipt comparison and `tests/test_completion.py tests/test_completion_handoff.py` | PASS 63, 3.30 s. Planner comparison on isolated copies: 154 stable item IDs and unchanged prerequisite/verification dependency sets; only T043-S06 and T051-S04 status/action changed. T043-S06 is MERGED / VERIFIED_IN_SCOPE / none (dispatch false); T051-S04 PR_OPEN / VERIFIED_IN_SCOPE / resume (dispatch true). S18 stays eligible; S05 and S07 remain blocked on prerequisites. |
| `git diff --check` | PASS, no whitespace errors. |

Native compiler, worker installation, external live host/Rovo and unavailable
toolchain cases remain SKIP/NOT_RUN as reported by the full run; this step is
local task/lineage persistence, not compiler or runtime coverage. Hosted
GitHub CI is supplementary under T045: at evidence preparation, the exact product
[Test run 50740134807](https://github.com/p-rum/kgmaker/actions/runs/50740134807)
had eight successful non-compiler jobs (Python 3.11/3.12/3.13, Gradle export,
rendering, Excel Ubuntu/Windows, legacy Windows user install); compiler-workers
[job 156573163331](https://github.com/p-rum/kgmaker/actions/runs/50740134807/job/156573163331)
was pending. Universal CI success is not asserted. An actual
separate T043-S06 merge receipt was transferred into
[Change304](304_distinguishOriginalIndexLimits.md#actual-merge-receipt)
for #289, without changing that tested product or its earlier parent gaps.
The actual base had maximum change note 304; number 305 was allocated here
with the S18 draft reservation explicitly transferred. The isolated plan input
digests before/after canonical documentation updates were
`84a9af77b89a09004261129bb600b2ec214ffd077600cc2c213ceee72c5bfb62` and
`5a0dd457d1d7cf1e40faeabf17b5f8958e9557798c026e1a0eb1804e0ba47390`.

## Operational limits and rollback

Local actors and artifact claims remain LOCAL_DECLARED, not authentication or independent review. A registered source is a recorded source snapshot, not proof of external authority. Requirement IDs are stable original nonblank lines; no arbitrary requirement graph/automatic inference. Human-declared decision phases are explicit. A visible source inventory change may conservatively invalidate earlier evidence; no source binding means no positive retention. Packet budgets still fail before packet publication. Current approval policies remain mandatory and execution authorization remains separate. The task does not implement T051-S05 next-action synthesis, S06 proportionate routing, S07 full independently bound actual diff review, external connectors, arbitrary workflow DAGs, or runtime/data availability. A follow-up relation binds the exact linked successor revision; subsequent amendments preserve that historical relation. The guide has a manual downgrade/export path from the embedded exact legacy backup into a separate disposable older-reader copy; archive v4 history, journal and packets and do not overwrite the authoritative current state. Existing journal lock recovery requires verifying no live writer; no automatic lock stealing.

## Actual merge receipt

On 2026-12-21 at 06:18:05 UTC, [PR #291](https://github.com/p-rum/kgmaker/pull/291)
merged on main as `f6cbffa594290bac77a2a113dc6c8ed58b475c9c`, tree
`f89386758677386aadaae749ae9c410d7c3b9422`, with exact parents
`faf6a72ee015ad392745f0688f02221461f8aedd` and
`fecfb14bd12ba4087d78910d66c7be66703d5766`. The
[independent final T045 APPROVE](https://github.com/p-rum/kgmaker/pull/291#pullrequestreview-6435663828)
is bound to that base/head pair, recorded as COMMENT because GitHub prohibits
formal own-PR approval. GitHub merged status and origin/main were verified;
the merge tree equals the approved head. The exact tested product and scoped
verification above are unchanged. [Change306](306_recordRequirementAmendmentMergeReceipt.md)
records the canonical MERGED/VERIFIED_IN_SCOPE checkpoint and S05/S07 readiness.
Full hosted CI was not asserted at merge. This receipt does not implement S05,
S06 or S07, broaden AC06 or promote locally declared actor claims to authentication.
