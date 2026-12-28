# T032 — Persist process review

- Task ID: `T032`
- Parent: [T004 — High-level project views](4_addHighLevelProjectViews.md)
- Revision: 3
- Date: 2026-11-05
- Status: SPECIFICATION. This describes the target behavior and makes no delivery claim.
- Design baseline: `c39f8adf2e3004d201960a18575bc7659808ae94` on `main`. Check current HEAD and related open PRs before implementation.
- Depends on: [T031](T-031_validate-process-annotations.md).
- Branch: `feat/t032-persist-process-review`
- PR title: `feat(t032): persist process review`
- Primary modules: `process_store.py`, `process_semantics.py`. Module names are suggestions. Extend existing equivalents and explain placement in the PR.

## Revision 2 — bounded local review

The approved baseline was T031 `a3590aaca15a8caa53fb73671ce57f6970e2c6af`,
T030 `3ae82b4` and main `c193748` with `/workspace/t032-architecture-brief.md`.
Upstream full checks were separate. Use kgmaker.process_store.

- `prepare_process_review(process, packet, candidate, *, documents=(), conflicts=())`
  reruns T031 without I/O. Invalid proposals raise ProcessReviewError with a fixed
  code and no input or path. Return version 1, ID-sorted proposals, payload hash,
  complete baseline binding and hash, separate document bindings, technical
  uncertainties and review status.
- `persist_process_review(root, process, packet, candidate, *, action, reviewer, operation_id, expected_head, expected_payload_hash, expected_baseline_hash, documents=(), conflicts=(), cancelled=None)`
  records explicit APPROVE or REJECT. None as expected_head requires empty history.
  Match all tokens against fresh local derivation without rebasing. Preserve exact
  IDs and reject known credentials generically. Reviewer identity is locally declared.
- `read_process_reviews(root, process, *, documents=(), conflicts=())` returns
  history, head and active approvals separately. Recompute baseline with stored
  validated budgets. Drift yields NEEDS_REVALIDATION without altering prior
  approval or carrying active labels forward. Return EMPTY for an absent store.
  Reject corrupt or unsupported formats.

Field and captured document conflicts block approval without bypass. Rejection
can record a structurally valid conflicting proposal without activating labels
or erasing previous approvals. Reject EMPTY_PROPOSAL. Advance semantic revision
monotonically while preserving ProcessDefinition.revision, technical ProcessView
and graph. Keep document citations outside technical provenance and known_sources.

One envelope at `.kgmaker/process-reviews/<hash>.json` binds exact process ID
and scope and contains immutable history, hash chain and head. Limit version 1
to 128 decisions and 2 MiB. Bound inputs before read, copy and serialization.
Reject overflow without pruning, duplicate keys, nonfinite numbers, unknown fields,
wrong types, broken chains and symlinks.

Use POSIX fcntl.flock plus a shared thread lock for cooperating writers. Return
UNSUPPORTED on unverified Windows. Lock read, compare-and-swap, write, fsync and
replace. Keep the lock inode. Lock setup does not publish decisions. Reject known
confinement or symlink errors. Concurrent hostile directory replacement by a
same-privilege actor is outside the guarantee. No subprocess, network, model or Git.

Atomically replace a sibling temporary file. Before replacement, cancellation
or failure preserves JSON and cleans up temporary files. After replacement report
COMMITTED or INDETERMINATE, including directory fsync uncertainty. Recover using
operation ID. Exact retries matching action, payload, baseline, reviewer and
predecessor return the original receipt without changing mtime. If superseded,
return is_current=false. Conflicting reuse fails. Atomic visibility cannot guarantee
power-loss durability on every filesystem.

Explicit snapshots cannot guarantee physical freshness. History does not replace
authentication, archival or the graph catalog. Exclude T034 CLI, changes to the
technical model and implicit discovery.

## Independent delivery scope

Deliver the single testable contract below independently after its dependencies are satisfied. Keep upstream implementation out of this PR. If a contract is missing, report BLOCKED with the specific missing acceptance criterion. A PARTIAL or UNKNOWN fallback must still meet all criteria here.

## Implementation steps

1. **T032-S01:** Store immutable semantic revisions and explicit approval or rejection decisions bound to payload hash and baseline.
2. **T032-S02:** Publish atomically with compare-and-swap and reject writes based on stale revisions.
3. **T032-S03:** Treat approval as a local user or host decision without claiming authenticated identity or technical proof.
4. **T032-S04:** Add the positive and negative tests below against the public contract. Retain concrete reproductions. Do not compute expected results using the same function under test.
5. **T032-S05:** Update CLI and capability examples, delivery and acceptance matrices and an English change note with actual results. Prepare a separate PR.

## Inputs, outputs and invariants

Use content-bound graph, provider and workspace snapshots or the explicit documents specified above. Preserve scope, context, logical IDs and provenance. Apply T004 schema and status definitions for COMPLETE, UNKNOWN and RUNTIME_OBSERVED. Pure projections and renderers may read explicit inputs only. They start no processes. Writes require an explicit apply, review, export or cache contract and atomic publication.

Non-goals include other T004 tasks, parallel stores or resolvers duplicating T003, live infrastructure discovery, automated approval of business meaning, implicit application builds or tests and claims of data availability from static paths alone.

## Acceptance criteria

- **T032-AC01:** Repeated application of the same payload is idempotent.
- **T032-AC02:** Concurrent writes preserve newer revisions and valid JSON.
- **T032-AC03:** Changed inputs require revalidation while keeping history readable.
- **T032-AC04:** Invalid inputs and supported-path failures preserve the checkout and last valid artifact. Compare inputs before and after pure calls. Also compare the filesystem and store for writers.
- **T032-AC05:** Preserve evidence strength, scope and context. Expose relevant unresolved and truncated boundaries. Include a negative test from the matrix below.
- **T032-AC06:** Include implementation, concrete tests and outcomes, documentation and a new English change note in the PR. List omissions. A file or mock alone cannot prove completion.

## Required tests and verification

Test matrix: **Approval, rejection, CAS conflict, cancellation, idempotence and changed baseline.**

- Suggested test file: `tests/test_t032_persist_process_review.py`. If extending another test, give its name and acceptance mapping in the PR.
- First test each of T032-AC01–03 and a negative case, then run affected regression tests. Map each criterion to a specific test in the change note.
- Run `python3 -m pytest -q` and `git diff --check`. Use a real supported worker fixture for compiler or framework changes and a real parser/render job for Mermaid.
- Verify that offline paths perform no unauthorized subprocess, network, database or model API operations. Read-only Git baseline access follows the workspace contract. Never launch implicit workers or builds.
- Separate runtime observation from static fixtures. Report missing tools as SKIP or BLOCKED with a reason. Keep the PR in draft while any mandatory gate cannot run.
- Match examples to implemented arguments. Avoid tests that simply repeat the specification.

## Compatibility, migration and limitations

Preserve graph v1/v2/v3 reads, original IDs, `graph view` and `flow render` behavior. Add serialized fields compatibly or version and test migration. Preserve foreign manifests and the freshness limits of old or unknown evidence. If no persistent format changes, identify the verified contract and record that migration is unnecessary. Report parser and framework gaps in coverage.

## Branch, separate PR and definition of done

1. Read AGENTS.md, the registry and T004. Inspect source and tests directly. Record HEAD and actual upstream dependency commits. Follow T049-S08 for development without self-indexing.
2. Create an isolated worktree on branch `feat/t032-persist-process-review` from current `main`. Wait for dependencies unless a stacked PR explicitly identifies the base and dependency PR and is retargeted later. Keep other tasks separate.
3. Add `docs/changes/<N>_<lowerCamelCase>.md` after checking main and open PRs for the next maximum plus one. Include T032, acceptance IDs, changes, compatibility, commands, results and NOT_RUN checks.
4. Record evidence and blockers in the task, note and PR under AGENTS.md. Do not create a graph or semantic patch in this checkout.
5. Commit and push this branch. Open one PR for T032 against current main or the declared dependency base using the stated title. Include the problem, solution, specification and change note links, acceptance-to-test results, dependencies and limits.
6. Check the remote diff and required checks under AGENTS.md. Meet every scoped acceptance criterion and submit a reviewable PR with evidence and no unrelated edits. Do not merge without explicit instruction. Return the PR URL.

## Revision 3 — read a recorded decision head

2026-12-27. Base `3eee721a8e9e63f3b70e045f841a51bba70b258c`.
T032-S01, S04 and S05, scoped T032-AC03–AC06.

`read_process_reviews(root, process, *, documents=(), conflicts=(), at_head=None)`
accepts the head from a decision receipt. The reader validates the full journal
before returning the history prefix ending at that decision. It revalidates the
approval against the explicit process, documents and conflicts. Drift yields
`NEEDS_REVALIDATION`. A malformed token yields `INVALID_HASH_TOKEN` and a
well-formed absent head yields `REVIEW_HEAD_NOT_FOUND`. Omitting `at_head`
reads the latest head. Existing format-v1 journals support both forms.
Both forms reject nonregular journal files within the existing byte limit and
error contract. The directory regression covers the shared reader.

Cloud verification of the candidate covered three historical-head regressions
and a 141-case focused run with zero skips. See the [API example](../process-review-store.md#read-a-recorded-decision-head)
and [test evidence and limitations](../changes/344_readHistoricalProcessReview.md).
