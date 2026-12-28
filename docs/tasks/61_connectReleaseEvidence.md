# T061 — Release handoff and incident follow-up in target projects

- Task ID: T061
- Revision: 1
- Date: 2026-12-21
- Status: SPECIFICATION
- Baseline: `ab176ebd186b88c44b57438ac61431f4f8370f20`
- Depends on: T046-S06, T051-S05, T051-S07. Use the per-step edges below.
- Handoff: [T048 real-project audit](48_completeImplementationHandoff.md#real-project-audit-handoff).

## Scope and ownership

Let the next developer answer what changed, who verified it, which risks
remain and which regression test came from an incident. Reuse
[T046 traceability](46_addTemplatesTestsAndTraceability.md),
[T047 evidence](47_addReliableIncrementalContext.md) and
[T051 task status](51_connectProjectWorkflows.md).
[T003-S11-W08](T003-S11-08-releaseDocumentation.md) owns KGMAKER's own
release documentation. T061 covers handoff for an application under analysis.

Default to offline, read-only inspection. No PR creation, Git write, release,
migration, monitoring integration, network, model invocation or deployment.
Each publication or execution requires separate authorization outside this
contract. No live credentials, raw production logs or inferred approvals.
An exported plan cannot establish what ran in production.

### T061-S01 — Export a revision-bound release handoff

- Depends on: T051-S05, T051-S07.
- Branch: `feat/t061-s01-release-handoff`.
- T061-R01. Produce a reproducible draft and an explicit readiness verdict.
- T061-R02. Keep incomplete evidence visible and protect existing output.

1. Extend the existing delivery CLI, `provenance.py` and workflow projection.
   Accept a task ID, expected revision, repository bindings, release target
   and optional declared rollout decisions. Read a consistent snapshot.
   Classify each entry as observed, declared, unresolved or stale, with source
   reference. No new task store. Validate an explicit allowlist of public fields.
2. Define a versioned JSON schema and render Markdown from the same object.
   Include requirement and plan revisions, base/head and working diff digests,
   feature references, affected repositories and consumers, API/schema/message
   compatibility, required migration order, test IDs, result provenance and
   coverage gaps, reviewers, open findings and decision owners.
3. Include rollout steps, rollback trigger, reversible actions or explicit
   forward fix, post-release signal, threshold, observation window and owner.
   Do not invent a safe rollback for an irreversible migration. Missing required
   information, stale bindings or an unresolved mandatory policy produce a
   blocked draft with actionable reasons. Separate task completion, release
   readiness and actual deployment status.
4. Support a read-only preview and explicit export to a safe destination.
   Recheck bindings before atomic publication. Protect edits, reject path
   escape, redact sensitive fields and leave the last valid artifact intact
   on error. Keep content deterministic for the same inputs.

**T061-AC01.** Starting with a reviewed change, JSON and Markdown agree on the
requirement, diff, tests, actors, unresolved risks and rollout order. A reviewer
can follow each decision back to its source. Repeated export of the same
snapshot yields the same content digest. No external operation occurs.

**T061-AC02.** A completed task with only declared tests under required
verification, a missing consumer decision, an unresolved irreversible migration,
an old approval or a changed file during rendering cannot produce a ready
handoff. Every blocker includes its owner or an explicit unknown and next action.

**Tests.** Add `tests/test_release_handoff.py` for schema and CLI parity,
deterministic ordering, multiple repos, staged and unstaged changes, stale
approval, absent rollback, skipped test, blocked draft, interrupted write,
symlink, redaction and unknown schema. Use spies for network, execution and
Git writes. Run delivery, provenance and workflow profile regressions.

Implementation evidence: [Change328](../changes/328_exportRevisionBoundReleaseHandoff.md), [target release handoff contract](../delivery-workflow.md#application-release-handoff). Actual merged delivery: [Change329](../changes/329_recordReleaseHandoffMergeReceipt.md).

### T061-S02 — Link an incident to a regression and a follow-up

- Depends on: T046-S06, T061-S01.
- Branch: `feat/t061-s02-incident-followup`.
- T061-R03. Preserve the released snapshot and append evidence of the outcome.
- T061-R04. Make the resulting regression discoverable in later work.

1. In `provenance.py`, `memory.py` and the delivery CLI, accept an explicit
   sanitized observation containing a stable incident reference, release digest,
   environment alias, time window, symptom, source, owner and optional verified
   deployment reference. An unconfirmed deployment stays unknown. Distinguish
   hypotheses from confirmed cause. Do not copy raw reports into prompts.
2. Preview the match. Reject ambiguous release references and conflicting
   retries. Append via the existing expected-revision journal only on explicit
   request. Make identical retries idempotent. Allow a linked bugfix and test
   to be added later without mutating the released task or its prior verdict.
3. Project the chain from both incident and test lookup into scoped task context.
   Show test revision, failure before repair, current eligible rerun and
   outstanding follow-up. Decouple incident resolution from regression coverage.
   Make superseded or stale lessons visible with a reason.

**T061-AC03.** Given a synthetic duplicate publication after a pod takeover,
follow the incident to its exact release, original requirement, corrective task,
failing reproduction and passing regression, then navigate back from the test.
A related future task finds the sanitized lesson. An unrelated repository does
not receive it. A new edit marks affected evidence stale without rewriting history.

**T061-AC04.** Missing confirmation, replay, competing updates, unrelated
test evidence or an agent claim cannot create a verified fix. Duplicate accepted
input results in one event. An invalid import leaves the journal unchanged.

**Tests.** Add `tests/test_incident_followup.py` with two releases of one task,
two environments, collision, replay, interrupted journal update, wrong test ID,
incomplete failure/pass pair, tampered digest, sensitive payload and unrelated
repository. Run `test_memory.py`, `test_delivery.py` and `test_provenance.py`
and the [W07 scenario](T003-S11-07-fullEndToEndAcceptance.md) when available.

Implementation and scoped checks for T061-AC03, T061-AC04 are recorded in [Change 333](../changes/333_traceIncidentRegressions.md).

## Compatibility and definition of done

Read existing tasks and traces without migration or implicit writes. Use optional
versioned references with explicit rejection of unknown versions. If an event
requires a journal upgrade, specify atomic migration, backup and downgrade
limitations before writing. Removing an export must not remove evidence.

For each step open one PR against the rechecked base. Link this task and a new
change record. Follow the common checks in T048. Include CLI examples showing
success and a blocked result, machine schema, redacted sample, exact test
commands, exit codes, limitations and updated acceptance and delivery rows.
Verify the focused suite, full applicable regression suite and no mutation on
error. Report unavailable integration cases separately. No automatic merge.
