# Target project workflows

Profiles coordinate people and host agents. KGMAKER records evidence, prepares
role context and checks transitions. The host performs the work and runs approved
commands. For an informal request, use [task analysis](agent-skills.md#task-analysis)
first and record unanswered questions before choosing a workflow.

<a id="t060--adaptivní-preimplementační-analýza"></a>

## Select a profile

The first three commands inspect the configuration. Each subsequent example
creates a separate task. Keep the ID of the task you want to continue.

```bash
kgmaker workflow list
kgmaker workflow show greenfield
kgmaker workflow check
kgmaker task add "Add user registration" --workflow greenfield
kgmaker task add "Extend the existing export" --workflow existing-feature
kgmaker task add "Handle empty input" --workflow bugfix
```

`--workflow` takes precedence over the overridable project default, unless the
team has configured a mandatory `required_profile`. Without any selection,
tasks retain the legacy behavior (three iterations and a 4,000-token budget).
Override these with `--max-iterations` on creation or `--token-budget` on context
requests. A mandatory profile also fixes its iteration limit. An existing task
keeps its pinned profile and gates, even when the configuration later changes.
The catalog is validated as a whole even for a built-in selection.
Invalid configuration returns 2.

## Configuration

Save a profile in `.kgmaker/workflows.json` or adapt the
[Python example](../examples/workflows/python-project.json). Initialization leaves
this optional file alone. The task retains a profile snapshot. Validation commands
are data and require separate authorization.

```json
{
  "schema_version": 1,
  "default": "team",
  "required_profile": null,
  "profiles": {
    "team": {
      "extends": "existing-feature",
      "max_iterations": 3,
      "token_budget": 5000,
      "instructions": {"review": ["Check API compatibility, acceptance, tests and documentation."]},
      "validations": [{"label": "unit", "command": "python -m unittest discover -s tests"}]
    }
  }
}
```

The optional `required_profile` may be omitted, null (no mandate), or set to a
known profile, for example `"team"`. That makes its exact profile, validations,
phase gates and iteration limit mandatory for newly created tasks; conflicting
explicit profiles or iteration limits are rejected even if the caller uses
the task-persistence API directly. `workflow show` can still inspect any
available profile. The existing active-task snapshot is not replaced; advice
reports a conflicting current team policy for explicit reconciliation.

## Recommend only the necessary work

Before creating a task, or when an existing task's scope changes, request
read-only advice from **declared** intent, impact, and current local evidence.
No task is created, advanced, or executed. The command does not run tests, scan
the graph, commit, migrate, deprecate, or start agents; neither the command nor
its recommendation authorizes implementation.

```bash
kgmaker workflow recommend --input routing-evidence.json
kgmaker workflow recommend --input routing-evidence.json --task TASK_ID --observe-diff
kgmaker workflow recommend --input routing-evidence.json --observe-diff --base FULL_COMMIT_SHA --format text
```

The version-1 JSON request is deliberately explicit. Replace each placeholder
hash below with the lowercase SHA-256 of that local file's current bytes, and
list **all** affected paths and module identities. For an existing task also
include `task_revision` from its current `task status --format json` task digest
(or `task amend` read-only preview). Stale or missing bindings are not proof.
Use an absolute input filename if it is outside the current working directory.

```json
{
  "schema_version": 1,
  "intent": "cleanup",
  "requested_paths": ["src/app.py"],
  "scope_complete": true,
  "impact": {
    "api": "none",
    "database": "none",
    "messaging": "none",
    "behavior": "preserved",
    "modules": ["app"]
  },
  "evidence": [
    {"kind": "scope", "path": "src/app.py", "sha256": "ACTUAL_SHA256"},
    {"kind": "pattern", "path": "src/other.py", "sha256": "ACTUAL_SHA256"}
  ]
}
```

Intent is `cleanup`, `defect`, `feature`, `mixed` or `unknown`.
Declare API, database and messaging impact as `none`, `change` or `unknown`;
declare behavior as `preserved`, `changed` or `unknown`. Evidence kinds are
`scope` (one current source binding per affected path), `pattern` (verified
existing implementation pattern), and `regression` (current source or test
supporting the bounded defect). Verify these roles in source before supplying
them. The command verifies file bytes, **not** the semantic truth of the
classification or absence of external consumers.

- **DIRECT**: proven internal cleanup preserving behavior, single-module and
  using an existing pattern; no automatic architect, test run or durable workflow.
- **FOCUSED_REGRESSION**: bounded source-backed defect with a focused regression;
  run applicable checks only with separate authorization.
- **CONTRACT_ANALYSIS**: REST/API, database/Flyway, messaging/Kafka,
  cross-module, mixed or materially expanded scope; examine affected consumers,
  migration lifecycle and contracts proportionately.
- **CLARIFY**: missing baseline, unclear impact, incomplete scope or stale
  evidence; ask the smallest unresolved question before proceeding.

Optional diff observation uses an exact 40-character local commit ID supplied
with `--base`, or the existing task's pinned baseline. It reads names from the
working tree, index and nonignored untracked paths, not file contents in the
returned result; sensitive
paths are excluded and their count triggers conservative advice. No observation
is attempted when not requested. Conventional contract filenames and additional
changed paths are grounds for escalation, not proof of actual contract changes.
A requested comparison with no usable exact baseline returns uncertainty.
This limited local comparison disables inherited Git configuration overrides,
filesystem monitors, remote transport, lazy fetch and automatic index refresh
writes, with a time and metadata bound per Git command. It combines an
index-to-baseline cached diff with index-relative working-tree status (including
nonignored untracked paths); even stale stat caches are not written back.
Checkouts declaring partial/promisor configuration, external filter settings,
submodule entries or assume-unchanged/skip-worktree flags are not compared. The result
requests clarification instead of silently omitting those paths or starting
external tooling. Use a quiescent local checkout and configuration during the
observation: this preflight is not an atomic lock against other processes
editing Git configuration or files.
Keep the routing input outside tracked source scope (or in an existing ignored
working area) when comparing diffs. The existing task's accepted paths and
profile are retained if scope grows; use the existing task's coordination
process to reconsider the plan.

Plain JSON (default) or text reports the recommended and effective route,
confidence, reasons, source freshness and hashes, exact task/baseline when
available, mandatory policy checks and separate suggested checks. `--workflow`
can show the effect of an explicit profile selection. A team mandate or active
pinned task takes precedence over direct advice, including any independently
configured review gate on that task. The validation-command list describes
profile checks; use `task status` for current approval gates. A configured default is shown
but remains overridable for new work. A closed task is not reopened by advice.
The caller still decides whether to opt into a workflow or authorized direct
work. Preserve existing project edits, contracts and applied migrations.

<a id="předání-mezi-rolemi"></a>

## Role handoff

Substitute the returned ID for TASK_ID. Create each JSON artifact from the actual
work before recording it. Stop at a failed gate. The sequence below assumes the
happy path.

```bash
kgmaker task advance TASK_ID analyze
kgmaker task context TASK_ID --role architect

kgmaker task record TASK_ID --role architect --artifact .kgmaker/workflow/inputs/analysis.json
kgmaker task advance TASK_ID plan
kgmaker task context TASK_ID --role architect
kgmaker task record TASK_ID --role architect --artifact .kgmaker/workflow/inputs/plan.json
kgmaker task advance TASK_ID implement
kgmaker task context TASK_ID --role implementation

kgmaker task record TASK_ID --role implementation --artifact .kgmaker/workflow/inputs/implementation.json
kgmaker task advance TASK_ID test
kgmaker task context TASK_ID --role test_expert

kgmaker task record TASK_ID --role test_expert --artifact .kgmaker/workflow/inputs/tests.json
kgmaker task advance TASK_ID review
kgmaker task context TASK_ID --role review
kgmaker task record TASK_ID --role review --artifact .kgmaker/workflow/inputs/review.json
kgmaker task advance TASK_ID done
```

## Amend a requirement in place

Use `task amend` on the same active task rather than creating a second task for
a corrected requirement. The default command is read-only: it returns the task
digest, journal revision, original and effective requests, stable requirement
IDs, answers with source, unresolved decisions and the revision history.
For example, the original request may be two lines:

```text
Quote expires after 60 seconds.
Keep currency rounding.
```

The nonblank original lines are assigned `R001`, `R002`, and so on, in order.
Blank lines remain separators. IDs do not change after a replacement. A whole
line can be replaced with nonempty multi-line text; do not invent IDs from a
later rendering or search for substrings. Each request revision is anchored by a
digest; reversing a replacement creates a new revision, not a return to an old
identity or approval.

An explicit local human first registers a sanitized captured decision source
as a requirement or document, then inspects the task. The source reference is
the exact `ref:…` returned from the journal, not a title, mutable filename or
unverified URL. These local identities and references are declarations, **not**
authenticated signatures or evidence of external permission.

```bash
kgmaker trace identity --actor customer --kind human
kgmaker trace register --kind document --id quote-policy --revision 2 --path requirements/quote-confirmation.md
kgmaker task amend TASK_ID
```

Write a proposal JSON within the target project, substituting the actual
`task_id`, `parent_revision` (the current `request_revision` in the inspection)
and `source_reference` from the above commands. Example:

```json
{
  "schema_version": 1,
  "task_id": "TASK_ID",
  "parent_revision": "REQUEST_REVISION",
  "author": "customer",
  "source_reference": "SOURCE_REF",
  "reason": "Customer corrected the expiration boundary",
  "changed_requirement_ids": ["R001"],
  "replacements": {"R001": "Quote expires after 30 seconds."},
  "answers": [
    {"id": "rounding", "question": "Currency rounding?", "answer": "HALF_UP", "required_phases": ["plan"]}
  ],
  "unresolved_decisions": [
    {"id": "publicity", "question": "Disclose policy in release notes?", "required_phases": ["review"]}
  ]
}
```

```bash
kgmaker task amend TASK_ID --amendment .kgmaker/workflow/inputs/amendment.json
kgmaker task amend TASK_ID --amendment .kgmaker/workflow/inputs/amendment.json --apply --expected-revision TASK_DIGEST --expected-journal-revision JOURNAL_REVISION
```

The first command previews superseded rules, the earliest required phase,
eligible retained and invalidated artifacts, and the resulting effective
request without writing. The second requires the exact **task** digest from the
preview (distinct from the request revision) and optionally the exact journal
revision. The local journal serializes writers and checks the declared human
identity and registered source at publication. Apply is explicit; an agent
must not represent itself as a human or apply without authorization. Retrying
the identical proposal with the original task digest is a no-op; a competing
proposal with a stale parent or task digest fails. Neither command executes
tests, installs dependencies, edits source or publishes Git changes.

For an answer-only revision, use empty `changed_requirement_ids` and
`replacements`. An answer supersedes the prior state of the same decision ID;
the question and ordered, nonempty `required_phases` remain immutable. Use
`unresolved_decisions` to reopen an answer. Previously recorded unrelated
answers remain. An unanswered question blocks entry to, or completion of,
its declared required phase, not independent earlier phases. Terminal stopping
and a legal retry to an unaffected phase remain possible.

An edited requirement conservatively reopens analysis because existing plans
have no complete requirement-to-artifact dependency mapping. An answer-only
change can retain earlier independent role evidence when the human explicitly
identified its required phases and the earlier artifacts have current matching
source/HEAD bindings. Missing or stale bindings reopen analysis instead of
asserting independence. Visible changes to supporting files may change the
source inventory too. The amendment never resets iteration counts or raises
the retry limit. Prior artifacts and packet files stay auditable; only
eligible role artifacts contribute to current plan paths and gates. New
artifacts and role packets bind the exact request revision and phase, and
approval/verification references to an obsolete revision cannot pass the
current gate. Local artifacts remain declared evidence, not independent
review or authenticated test execution.

Closed tasks are not reopened. Explicitly create the successor task using the
normal task creation command and link it without rewriting either task:

```bash
kgmaker task amend CLOSED_TASK_ID --follow-up ACTIVE_TASK_ID
kgmaker task amend CLOSED_TASK_ID --follow-up ACTIVE_TASK_ID --apply --expected-revision CLOSED_TASK_DIGEST
```

## Resume one current task

`task show` preserves the stored task document. Use the read-only status
projection instead to resume the effective request after restarting a session:

```bash
kgmaker task status TASK_ID
kgmaker task status TASK_ID --format json
kgmaker task status TASK_ID --feature quote --feature-revision 2 --test-suite quote-cases --test-suite-revision 1 --trace TASK_REF --snapshot SNAPSHOT_REF
```

Selectors are optional and explicit: the feature ID must be paired with its
numeric revision; a test suite revision is required if multiple linked
revisions match. `--trace` and `--snapshot` accept exact journal reference
keys, not display titles. To prepare the optional offline snapshot, sanitize
the existing T060 versioned JSON, register it as a document using its exact
analysis ID and revision, and link it to the task. This registration/link
workflow is explicit and separate from status.

```bash
kgmaker trace sync-task --id TASK_ID
kgmaker trace register --kind document --id quote-policy --revision 1 --path decisions/sanitized-snapshot.json
kgmaker trace link --source SNAPSHOT_REF --target TASK_REF --relation depends_on
```

Use the exact returned reference keys. Likewise, explicitly sync and link an
applied feature and test proposal. Status accepts exact historical plan
references of the same request; links from superseded requests are visible
but stale. Unrelated tasks with matching titles are never joined. A missing,
conflicting or unavailable selection is reported, not silently replaced.
External snapshot statements are unverified data: an external approval is
not a local authorization. A local amended answer wins over a duplicate
external question. Owners from exact matching feature/snapshot questions
include the source and its freshness. When the exact selected prior feature
receipt has a pending selective revision, the projection exposes its new packet
ID and revalidation plan without selecting or approving that revision. Once a
new applied feature is explicitly linked, a retained decision identifies its
verified original receipt-bound packet and current binding separately. Missing
original lineage is reported, not accepted; no approval is transferred to the
workflow. See [selective revision](feature-analysis.md#selective-revision-from-an-applied-packet).

Both views derive from the same projection: current request and revision,
sourced answers, unresolved questions, reported decisions, plan-step
evidence, local approvals, selected receipts/packets, runner verification,
and permitted or blocked transitions. The next action uses the persistence
gates, not an external instruction. A terminal task has no next implementation
action. Commands are suggestions, never executed by status.

The local source binding and immutable receipt hashes are observations, not
a graph/compiler freshness proof. Status never refreshes the graph, contacts
an external API, builds, runs tests, invokes a model, or writes state.
Feature and test proposals are flagged for revalidation unless already known
stale; test proposals remain `NOT_RUN`, separate from recorded execution
evidence and a missing trace. Reused plan evidence is limited to the current
request history and matching source binding. Selective revise is not silently
performed: if the necessary dependency proof is absent, revalidate explicitly.
The projection is not an atomic multi-store transaction; task, journal and
source binding are rechecked before returning. The runner receipt used in the
preview gate and displayed verification is one observation, so the two cannot
disagree if a saved report changes during the read. Mutation commands still
independently validate their own gates under lock.

### Python API and migration

`kgmaker.workflow.amend_task(root, task_id, proposal=None, *, apply=False,
expected_revision=None, expected_journal_revision=None)` exposes the same
inspection, preview and explicit apply contract. Its result contains
`request_revision`, `task_revision`, `effective_request`, `answers`,
`unresolved_decisions`, `amendments` and phase. Proposal previews additionally
show `proposed_task_revision`, `superseded_requirements`,
`retained_artifact_ids` and `invalidated_artifact_ids`.
`link_follow_up(root, task_id, follow_up, *, apply=False, expected_revision=None,
expected_journal_revision=None)` provides the closed-task link operation.
`save_task` cannot add, remove or rewrite amendment events directly. Unamended
v1–v3 tasks and their identity, packet paths and readers remain unchanged.

The first authorized amendment upgrades only that task to schema v4 and embeds
an exact v1–v3 `legacy_backup` in the same atomic task replacement; the first
event's `parent_task_digest` verifies that backup. The original `request`,
`task_id`, profile snapshot, base commit and artifact history are preserved.
No separate backup write can be stranded before the event publication. V4
role packet filenames add the request-revision suffix; old packet filenames
and local audit data remain intact. Packet publication shares the task
journal lock and rejects delayed preparation against a superseded task
snapshot rather than overwriting historical packet bytes. Existing versions
cannot read v4.

**Downgrade/export:** stop all writers and archive the entire current workflow
directory (including journal and packets). In a separate disposable copy,
export the `legacy_backup` object as the legacy task JSON using the same
task filename, verifying its digest against the first event before using the
old tool to inspect the pre-amendment state. This intentionally exposes the
old request and evidence, not the revised workflow. Never overwrite the active
v4 document or claim that its amended history can be resumed on older readers.
An interrupted writer retains the existing journal lock semantics: verify no
writer is active before any manual lock recovery.

### Role context freshness

For graph-oriented roles, choose [bounded impact paths](feature-analysis.md#bounded-impact-paths)
with `--target`, `--scope`, `--context` and traversal limits. When several
compiler profiles are active, an unqualified task packet falls back to source
leads and reports the selection gap. An orchestrator packet cannot take a graph
target. Task safeguards appear at the top level. Use the digest-bound local
inventory to recover entries listed under `omitted_required_context.ids`.

`graph_status` checks source hashes including workbook bytes. Changed or corrupted
workbooks can make a packet stale. Context preparation does not rewrite the graph
or start compiler workers. Check compiler and runtime evidence separately.

### Artifact fields

A minimal analysis has the following shape. Replace the summary and cite the
actual sources. The recorder assigns identity, role, phase and iteration.

```json
{"summary":"Findings, gaps and impact","status":"completed","cited_paths":[],"cited_node_ids":[],"packet_id":null,"disposition":null}
```

Use completed, failed or blocked for status. Keep paths relative and supply the
prepared packet ID when applicable. After amendment (v4), a packetless
role response must contain the explicit `request_revision` captured at its
dispatch; it cannot be inferred at later record time. A current validated
packet can supply that binding instead. Never rebind a delayed old response
to a new requirement revision.

| Phase | Role | Additional evidence |
|---|---|---|
| analyze | architect | Findings, gaps and impact |
| plan | architect | Nonempty `steps` with id, intent, paths and tests, plus `out_of_scope` |
| implement | implementation | `changed_paths` and `notes` |
| test | test_expert | Nonempty `validations` with label, command and status (passed, failed, skipped or unknown) |
| review | review | `overall` (approve, request_changes or block) and `findings` with severity, path, summary and disposition |

Correct failed checks or review findings and repeat affected phases. The profile
cannot disable artifact validation or active approval policy. Local completion
can work without a commit unless a policy requires Git evidence. Publishing
changes is a separate host action. See [delivery and approvals](delivery-workflow.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/project-workflows.md)


### Navigation in role context

Role packets share the [source navigation policy](evidence-ranking.md#source-navigation)
and expose score/provenance as additive `nodes[].ranking`, explicit
`ranking_ambiguities` and separate `test_suggestions`. Implementation-role
`accepted_path_context` keeps plan-selected paths without displacing the
preferred definition; test-expert may receive labeled unlinked test inventory.
A stale stored graph can supply historical lexical leads, but not strengthened
current caller or qualified compiler-owner claims. Role citations and mandatory request, workflow instructions, validations, accepted
paths, legal transitions, warnings, approval/verification and lineage bindings
are reserved first; optional navigation lists are truncated with omissions
recorded. The canonical role JSON is the model payload. Its version/estimator
and exact UTF-8 byte estimate cover JSON delimiters and final LF, not the host
tokenizer. The local digest-named `*.inventory.json` beside the role packet
retains the pre-truncation evidence and full ranked candidates; it is bound to
the same selected graph and source binding. For amended tasks the effective request, revision,
answers and unresolved decisions are mandatory context. Its digest and actual bytes are
checked on packet receipt; legacy packets remain readable. The Markdown is a
human audit view, not another model input. If required context cannot fit,
return a minimum and missing categories without replacing the prior packet.
The existing handoff also counts its canonical JSON wrapper and preflights the
exact next role payload before phase CAS.

## Independent review of the actual change

T051-S07 extends the existing role artifact and journal; it is not the KGMAKER
repository's T045 PR-merging workflow. On an authorized target, opt in before
recording the implementation. `JOURNAL_REVISION` is the current revision from
`kgmaker trace show --format json`; stale revisions are rejected. The default
is off, and older tasks and artifacts remain readable.

```bash
kgmaker trace policy --independent-review-before-done on --expected-revision JOURNAL_REVISION
kgmaker trace identity --actor builder --kind agent
# Record the implementation under this real local actor, then record test evidence.
# Run only explicitly authorized supported tests with --record-verification TASK_ID.
kgmaker task review-binding TASK_ID --reviewer independent-human
```

The preview is read-only. It includes the task/request revision, current plan
and implementation artifact identities, source fingerprint, policy and the
actual Git scope: task base, HEAD, repository-local identity, object/mode
bindings for base/committed/index/worktree layers, new files, deletion pairs,
exact-blob rename pairs, ADR and configuration digests and observed exclusions.
Provide the preview JSON unchanged as `review_evidence` in the ordinary review
artifact (the other fields remain `summary`, `status`, `cited_paths`,
`cited_node_ids`, `packet_id`, `disposition`, `overall`, `findings`, and the
existing v4 `request_revision` when required). Place temporary inputs in the
excluded `.kgmaker/workflow/inputs/` runtime directory to avoid changing the
implementation under review. Do not copy a previous task's binding.

```bash
kgmaker task record TASK_ID --role review --artifact .kgmaker/workflow/inputs/review.json
kgmaker trace sync-task --id TASK_ID
# Use the actual review reference from sync-task, not the artifact ID.
kgmaker trace identity --actor independent-human --kind human
kgmaker trace decide --subject REVIEW_REF --action approved --reason 'I reviewed this exact request, plan, test evidence and diff.'
kgmaker trace show REVIEW_REF --format json
kgmaker task advance TASK_ID done
```

Only the actual distinct human should locally confirm; do not make an agent
impersonate a human. The journal captures implementation submission actor(s)
under the same lock as role recording, and a distinct explicit confirmation of
the precise bound review reference is required. Review claims, artifact digests,
local identity strings and journal hashes are not authentication or external
approval. Imported claims are never automatically authorized. A self-review,
missing identity/evidence, changed binding, revoked confirmation or unresolved
major/blocker fails the strict completion gate. A prior open finding survives
an approving artifact that omits it; an explicit matching `resolved` finding
in a locally confirmed current review is required. Neither a test PASS nor a
new empty disposition resolves it. Trace shows freshness, origin, independence,
current/historical selection and eligibility separately from local declarations.

Strict required validation commands must match actual recorded runner plans;
profile checks are not shell-executed. JVM receipts use v4 with a bound detached
`plan.json` from the exact private plan used for validation and launch (older v1/v2 receipts remain readable but opaque for strict review).
For example, `mvn -o test` matches the explicit offline Maven test plan; `mvn
-Pother test` or `python -m unittest discover` cannot be satisfied by that
receipt. The latest eligible matching command needs a current PASS. An opaque
later receipt cannot be bypassed by selecting an older pass. Native supported
Maven/Gradle test phases are normalized only by removing runner-owned export
and logging arguments; offline/profile selection is retained. The same rule
applies to S19 npm receipts with an exact `npm run SCRIPT -- --include=PATH`
selection and bound detached plan when that runner is available. All Angular `.spec.ts` paths in the current plan must be covered by the matching current npm receipts. If there are
no profile requirements, every declared passing check must match, and at least
one needs current captured PASS. A stale input or report prevents completion.

### Optional Review Council file

A Council file is imported data, not a model or server operation. Native review
works without it. Use a single local JSON file with schema version 1 and the
exact `binding_sha256` from the preview. The [example](../examples/workflows/review-council.json)
contains illustrative placeholders, not actual evidence. Distinct rounds are
kept in order; a non-approving round must declare open major/blocker findings.
A single conclusive approving round is supported. Import with:

```bash
kgmaker task review-binding TASK_ID --reviewer independent-human --council .kgmaker/workflow/inputs/council.json
```

Use the returned evidence in the artifact. A human local confirmation is still
required and open Council dissent survives an approving round until an explicit
current resolution. An imported file cannot establish identity.

### Scope limitations

The strict check covers a single local Git checkout, including all tracked and
non-ignored untracked regular files. It fails closed for linked external repo
scope, partial/promisor Git checkouts (no lazy fetch), unresolved index entries, symlinks, submodules, sensitive/unsupported
paths, missing required paths, ignored required paths or ignored ADRs, and
unavailable/oversized observations. Ignored untracked paths and generated
KGMAKER runtime prefixes are disclosed; their contents are outside the review
scope. Unknown ignored directory descendants are inspected by name, without reading ignored files, to detect hidden ADRs/configuration; recognized ignored dependency, cache and generated output directories remain explicit exclusions. An observation that exceeds the bound or encounters an ignored symlink in an unknown directory blocks completion. Explicit review citations must be covered as well. Exact-blob renames are identified; an edited or ambiguous rename is
represented by deletion and addition, never silently skipped. The scope is
recomputed under the save lock; independent concurrent external Git/FS writes
are not serialized by the KGMAKER journal lock. Reinspect stale evidence; no
read-only operation updates the target. No Git write, checkout, test execution,
installation, agent spawn, external request or merge is performed. Strict completed tasks cannot be rewritten through a direct save. The user or
host remains responsible for authorization and any OS-level actor assurance.

## Preview and export an application release handoff

The completed task and an application release are separate: the exporter
observes the current task revision, exact local Git scope and linked evidence,
then checks declared compatibility, consumers, migration order, rollout,
rollback or forward-fix decisions, and post-release observation. An old
completion or generic review declaration is not a current release approval.
Release readiness requires the exact independent review binding and actual
captured required commands even when the optional task-completion review
policy was off (older completions can still yield a blocked draft).
Deployment remains UNKNOWN. See [release input and output contracts, local CLI
examples and limits](delivery-workflow.md#application-release-handoff).
