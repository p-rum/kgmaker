# Explicit local process review (T032)

T032 was first merged in [PR78](https://github.com/p-rum/kgmaker/pull/78) (`7e6c838`).
The normalized-context repair merged on 2026-11-21 in
[PR132](https://github.com/p-rum/kgmaker/pull/132) (`4011825`). In the verified POSIX
scope, the saved coverage and diagnostic hashes replay against the current
explicit snapshot and an invalid initial predecessor is rejected before lock
initialization. See the [merge evidence](changes/152_recordNormalizedProcessReviewMerge.md)
and the [current delivery inventory](production-analysis-progress.md).
The historical checkpoint below applies to its stated revision.
The [explicit-file CLI](process-paths.md#review-supplied-process-files-t034) uses this store for a caller-supplied local decision.

The Python API in `kgmaker.process_store` persists a semantic review envelope;
it never changes the technical `ProcessView`, graph, source checkout, evidence or
`ProcessDefinition.revision`. Documentary citations retain their separate captured
binding; they are not technical provenance. Reviewer identity is a local declaration
(`LOCAL_DECLARATION_NOT_AUTHENTICATED`), not authenticated approval.

```python
from kgmaker.process_store import prepare_process_review, persist_process_review, read_process_reviews

review = prepare_process_review(process, packet, candidate, documents=documents)
receipt = persist_process_review(
    root, process, packet, candidate, documents=documents,
    action="APPROVE", reviewer="local:reviewer", operation_id="review:1",
    expected_head=None, expected_payload_hash=review["payload_hash"],
    expected_baseline_hash=review["baseline_hash"],
)
current = read_process_reviews(root, process, documents=documents)
```

`root` must be an existing approved directory. Both prepare and persist rederive
T031 against the current explicit process/documents/conflicts. Invalid input raises
`ProcessReviewError` with a fixed nonsecret diagnostic code, without partial output.
A valid prepared proposal is still PROPOSED/PENDING; only the explicit persistence
call records APPROVE or REJECT. Both conflicting same-target fields and captured
doc/code CONFLICT block APPROVE. REJECT records a decision without publishing new
labels or deleting an earlier approval. Empty proposals are rejected.

The envelope separates monotonically increasing semantic revisions from technical
process revisions. `active_annotations` is the normalized proposal payload under
an explicit APPROVE decision, retaining its original PROPOSED annotation status;
the decision history supplies review authority, never technical authority.
A later REJECT leaves earlier approved labels active if their baseline still matches.

CAS requires the exact predecessor `head` (None for empty), payload hash and baseline
hash. Operation IDs bind reviewer/action/payload/baseline/predecessor. Exact retries
return the immutable receipt without rewriting bytes/mtime; historical retries
have `is_current=False`. Reusing an operation ID differently is an error.
An invalid candidate or stale predecessor against an empty store fails before
coordination state is created.

Reads rederive the current packet with saved validated budgets. A changed explicit
baseline, document/conflict capture, rule, source context or technical/presentation
content gives `NEEDS_REVALIDATION` and no active labels; the historical APPROVE stays
readable. Another scope has a different namespace. Explicit snapshots do not prove
physical freshness of a separately changing checkout.

A stored selection preserves each `coverage_binding` and `diagnostics_binding`
as an exact SHA-256 reference to its capture. Review validates the normalized
fields during admission and replay. A matching packet hash with inconsistent
identity or input binding fails as `INVALID_STORE` before labels can be activated.
This applies to composed HTTP and asynchronous ProcessViews as well as local ones.

Decision storage is a single authoritative JSON under `.kgmaker/process-reviews`, named by
a hash of exact process ID and scope. Format1 caps history at128 entries and encoded
JSON at2MiB, fails rather than prunes, rejects corrupt hashes/duplicate keys/unknown
fields, and uses private sibling temp + fsync + atomic replace. Invalid requests
publish no semantic JSON; coordination infrastructure can remain after failed writes.
A global thread lock and persistent flock coordination inode serialize cooperating
POSIX writers across threads and processes. Windows writes are controlled UNSUPPORTED.
Ordinary symlinks are rejected. There is no hostile same-privilege filesystem-race
or cryptographic tamper-proof/authentication guarantee.

Optional `cancelled` is a caller callback checked before publication. Pre-replace
failure/cancellation preserves the old JSON and removes temp. Replace is the
linearization point: later cancellation returns COMMITTED; directory-fsync failure
returns INDETERMINATE with operation identity for recovery by retry/read. Atomic
visibility/CAS do not promise power-loss durability on every filesystem. Store
calls perform no network, model, compiler/build or implicit discovery operations.

## Read a recorded decision head

Use the head returned by a decision receipt to read its exact history prefix.

```python
recorded = read_process_reviews(root, process, documents=documents, at_head=receipt["head"])
```

Both latest and historical reads use a bounded regular-file read. A directory
at the journal path returns `INVALID_STORE`. The reader validates the full
journal before selecting that prefix. It resolves
active annotations against the supplied snapshot, documents and conflicts.
A changed baseline yields `NEEDS_REVALIDATION`. Invalid tokens yield
`INVALID_HASH_TOKEN` and a well-formed absent head yields `REVIEW_HEAD_NOT_FOUND`.
Omitting `at_head` reads the latest head. See [coverage and scope](changes/344_readHistoricalProcessReview.md).

## Unapproved proposal history (T034)

`persist_process_proposal` revalidates the explicit T031 inputs and their
content tokens. `process apply` is the equivalent three-file CLI. It appends
the normalized proposal and baseline with `PENDING` or `CONFLICT` status.
[Apply command and receipt](process-paths.md#apply-supplied-process-files-t034).

Proposal history is UTF-8 JSON in the same `.kgmaker/process-reviews` namespace
and uses the same coordination lock and atomic writer as reviews. The sibling
artifact `<namespace>.proposals` has format version 1 with rules version
`process-proposal-store-1`, a predecessor hash chain and its own 128-entry and
2 MiB limits. Exact operation replay binds the prior proposal revision and the
whole normalized proposal. The first write uses expected revision 0.

The existing `.json` decision envelope stays at `process-review-store-1`.
`read_process_reviews` reads that envelope for the supplied view. It can still
read an existing decision if an adjoining proposal history is invalid. Proposal
revisions, technical revisions and review heads advance independently.

## Historical validation checkpoint

Current evidence: initial absent API6FAIL0.50s; current36feature tests PASS1.93s,
including real process/thread CAS. Coalesced pure regression269PASS94SKIP8.74s;
skipped compiler cases were not executed. Those pure checks were historical; completed descendant validation follows below.

## Completed descendant validation

Base2c7b38 contains merged T030/T031. Whole store module, testfile and current
process_semantics are exactactual2df55. All36own cases XMLPASS in ONEcompleted
combined strict descendant full2587PASS10allowedoptionalSKIP2042.93sJUnit, with
4897hashes/five recursive member sets unchanged. Original2102parentIDs2092PASS10SKIP;
currentmain2328+36 source/IDunion2364 classified2354PASS10sameSKIP. This is not a
standalone parent run or a new collection. See [proof](validation/t032-descendant-proof.json).
Final exactpairreview/merge remains separate; no new tests/build/fullrepeat.
