# Local technical process paths (T025)

Delivery status (2026-11-07): T025/T026 is MERGED in [PR66](https://github.com/p-rum/kgmaker/pull/66) (`9442114`).
Current full acceptance is NOT_RUN in this documentation audit. Historical
checkpoint results and pre-merge review gates below describe their stated SHA.
Use the [current delivery inventory](production-analysis-progress.md) and
[change111](changes/111_reconcileDeliveryStatus.md) for present status.

`kgmaker.process_paths.build_local_process` adapts a selected T024 trigger and
existing compiler SOURCE CFGs into the T023 `ProcessView`. It reuses
`flow.process`, including original branch/call/return/exception topology. It does
not build another CFG, guess a business process from a method name, execute a
workflow, or infer business equivalence or runtime/data availability.

```python
from pathlib import Path
from kgmaker.workspace import load_workspace, snapshot_workspace
from kgmaker.process_triggers import discover_process_triggers
from kgmaker.process_paths import build_local_process

manifest = Path("workspace.json")
workspace = load_workspace(manifest)
_, coverage, _, graph, _ = snapshot_workspace(manifest)
triggers = discover_process_triggers(workspace, graph, source_coverage=coverage)
# The caller explicitly selects an existing trigger and process identity.
trigger_id = triggers.nodes[0].id
process = build_local_process(graph, triggers, trigger_id,
    process_id="process:caller-selected", revision=1, max_depth=3, max_nodes=200)
print(process.technical_status, process.definition.trigger_ids)
print([(edge.source, edge.target, edge.relation) for edge in process.transitions])
```

Selection must handle an empty trigger inventory explicitly. The existing
`flow render --view process` uses its CFG report schema and bounds oversized root CFGs as well as
callee expansion. An oversized root becomes one explicit node-limit boundary;
it is not copied in full or converted into a misleading linear prefix.

## Read-only process list (T034)

```bash
kgmaker process list --workspace workspace.json --format json
```

The command emits a JSON schema 1 T033 catalog of local process candidates
derived from the current T024 trigger inventory. It builds one T025 revision 1
view per admitted trigger. Each group's process ID and the current member's
`process_content_hash` match `process render --entry` and `process render --process`
for the same scope and pins. The current record contains the exact trigger ID,
context and evidence references. A compatible local T032 review can contribute
its effective state to that record.

`--workspace` is required. `--root` resolves relative input paths and selects
the local coordinator, defaulting to the current directory. `--scope` defaults
to `production`, with `test`, `test_fixture`, `development` and `unknown` also
available. `--context-selection` uses the same schema 1 pins as
[render](#read-only-process-render-t034). Every supplied pin must match a
`CURRENT` row in the selected scope. Each checkout needs a valid original
index. The shared workspace provider can parse local source in memory and read
Git metadata. The command performs no writes, worker invocation, build or
network request.

Coverage `PARTIAL` or `UNKNOWN` applies to the selected T024 capture. A capture
without admitted triggers returns exit 0, empty rows and `UNKNOWN`. A missing
row carries no proof of deletion, registration, execution or data availability.
The command derives only current local single-trigger views. Historical or
stored view lookup, user aliases and composed cross-service views remain open.
[`process prepare` and `process validate`](#prepare-and-validate-supplied-process-files-t034) accept supplied files.
[Explicit-file apply](#apply-supplied-process-files-t034) and [review](#review-supplied-process-files-t034) share the T032 namespace. Stored-revision lookup remains open.

The catalog accepts at most 256 triggers. The count check runs before
individual path projections. The T033 canonical catalog limit is 2 MiB.
Oversized trigger inventories return `SNAPSHOT_LIMIT`, exit 2. Invalid inputs,
an unavailable original index, a mismatched pin, an admitted trigger whose
projection fails, and unsafe or oversized output return a typed error with
empty stdout. A detected change to the manifest or to a bound source during
capture returns `CURRENT_CAPTURE_CONFLICT`, exit 3.

[Implementation and targeted validation](changes/214_listCurrentProcessCandidates.md).

## Read-only process render (T034)

```bash
kgmaker process render --entry "$ENTRY_ID" --workspace workspace.json \
  --context-selection contexts.json --format json > process.json
kgmaker process render --process "$PROCESS_ID" --workspace workspace.json \
  --context-selection contexts.json --format json
kgmaker process render --process "$PROCESS_ID" --process-view process.json \
  --workspace workspace.json --context-selection contexts.json --format json
kgmaker process render --process "$PROCESS_ID" --workspace workspace.json \
  --context-selection contexts.json --format mermaid
```

Use the exact `trigger:` ID or its corresponding `process_id` from the list
with the same workspace, scope and pins. The process ID is `process:` followed
by the trigger's 64 lowercase hexadecimal digits. A single matching current
trigger yields revision 1 with the same canonical JSON in both forms.
An absent current trigger reports `TRIGGER_UNAVAILABLE`. Other forms of ID
require an explicit view and otherwise report `PROCESS_VIEW_REQUIRED`.

`--process-view` accepts a supplied single-trigger T025 document with its
exact ID and revision, including a custom ID. The same provider rebuilds
the supplied ID and revision and checks the entire canonical content, omitting
generation metadata as defined by `ProcessView`. Stored and historical view
lookup remains open. `--entry` and `--process` are mutually exclusive.

`--workspace` is required. `--root` resolves relative input paths and defaults
to the current directory. `--scope` defaults to `production` and also accepts
`test`, `test_fixture`, `development` and `unknown`. Optional `--context-selection`
uses the [architecture selection JSON](architecture-json-cli.md) schema 1 with
`service_id`, `repo_id`, `module`, and `context_id`. Every supplied pin must
match a `CURRENT` row in the selected scope, even for services outside the
rendered path. Use the same selection on replay. Existing original indexes are
required in every workspace checkout.
Local replay reads those files and current sources through the shared provider.
Both `process list` and current `process render` share the
[architecture original-index preflight](architecture-json-cli.md).
An oversized original yields `INPUT_LIMIT` (exit 2) with `repo_id`,
`observed_bytes`, `allowed_bytes`, and `next_action`; a changed input
during read yields `INPUT_CHANGED_DURING_READ` (exit 3). Neither starts
capture nor produces partial stdout.
Read-only Git may check checkout identity. Rendering issues no worker, build,
network request or store/cache write. T025 defaults bound the traversal to depth
3 and 500 nodes. Input files and canonical JSON use the architecture limits of
32,000,000 bytes per file and 4 million output characters respectively. The
canonical JSON limit also applies when comparing an explicitly supplied view.

The default `json` returns a canonical schema-1 `ProcessView` with exit 0.
`--format mermaid` returns its technical T035 diagram on stdout, with the same
scope, context and origin mapping. The T035 limits of 500 edges, 50,000 UTF-16
flowchart units and 4,000,000 UTF-8 bytes apply. The diagram is written in
UTF-8 and matches the Mermaid artifact from `process export` for the same
view. `--strict` returns the same chosen document with exit 4 for incomplete
coverage. Malformed inputs, invalid selections and renderer limit errors
return exit 2. Stale canonical content or a mismatch with
`--expected-fingerprint` (64 lowercase hexadecimal characters) returns exit 3.
Errors 2 and 3 write a JSON diagnostic to stderr and leave stdout empty.
[Mermaid CLI verification](changes/285_renderCurrentProcessMermaid.md).
[Implementation evidence](changes/193_renderLocalProcess.md) ·
[Verified merge and remaining acceptance](changes/196_recordProcessRenderMerge.md) · [Current process ID change note](changes/236_renderCurrentProcessId.md).

## Prepare and validate supplied process files (T034)

For an agent-assisted proposal, open the installed
`.agents/skills/kgmaker-context/SKILL.md` and find “Propose process labels
from explicit files”. Use the same supplied view, packet and candidate
throughout. Ask the responsible person to decide an unclear business label
and record approval or rejection only on explicit instruction.
[Installed workflow and evidence](changes/238_addAgentProcessInstructions.md).

Use one canonical ProcessView JSON file. Set `PROCESS_ID` to its exact top-level
`process_id`. For the checked-in checkout fixture, copy
`fixtures/process-model/checkout.json` to `process.json` in your coordinator
and use `PROCESS_ID=process:checkout`.

```bash
kgmaker process prepare --root . --process "$PROCESS_ID" \
  --process-view process.json > prepared.json
```

After success, extract the two members of the returned T030 wrapper:

```bash
python3 - <<'PYTHON'
import json
from pathlib import Path

prepared = json.loads(Path("prepared.json").read_text(encoding="utf-8"))
for filename, member in (("packet.json", "packet"), ("candidate.json", "candidate_template")):
    document = json.dumps(prepared[member], ensure_ascii=False, indent=2)
    Path(filename).write_text(document + "\n", encoding="utf-8")
PYTHON
```

Edit `candidate.json` separately. Keep its `packet_hash` and add proposed
entries to `annotations`, using `allowed_target_ids` and `allowed_source_refs`
from `packet.json`. For the checkout example, a proposal is:

```json
{
  "id": "proposal:card",
  "target_id": "card",
  "label": "Verify the order",
  "source_refs": ["ev:card"],
  "semantic_review_status": "PROPOSED"
}
```

Supply the packet member and the edited candidate as separate files:

```bash
kgmaker process validate --root . --process-view process.json \
  --packet packet.json --candidate candidate.json
```

Both commands read regular UTF-8 JSON files under the coordinator using the
shared POSIX descriptor reader. `--root` defaults to the current directory.
The supported Linux path rejects symlinks and traversal. Paths inside the
coordinator can be relative or absolute. The commands replay the supplied
evidence without recapturing a workspace, launching a worker, accessing a
network or database, calling a model, or persisting files. The example's shell
and extraction script own all output files.

`prepare` defaults to an approximate budget of 8,000 tokens. Set
`--token-budget` to change it. Mandatory identity and coverage can exceed that
budget, in which case the packet reports `over_budget` and a reason while
preserving mandatory IDs. `validate` rederives the packet from the supplied
view and recorded budgets with the same empty documents and conflicts inputs.
The report retains captured scope, context, technical binding and uncertainty.
A valid result is `VALID`, requires review, and can carry `PENDING` or
`CONFLICT`. An accepted proposal retains `PROPOSED` status.

Invalid inputs, stale or rehashed packets, rejected candidates and output
limits return exit 2 with a JSON diagnostic on stderr. A detected stamp change
while reading a file returns `EXPORT_FILE_CHANGED` with exit 3. The commands
assemble and check the entire JSON document before the first stdout write.
Failures before that write leave stdout empty. A pipe interruption during
transfer can leave partial output. Shell redirection can open and truncate
a file before KGMAKER starts. Use a fresh caller-owned output file for each
attempt and verify successful completion before replacing a saved artifact.

Store lookup, packet-directory output and additional document and conflict
arguments have separate scope.
[Preparation and validation verification](changes/221_prepareValidateProcessFiles.md).

## Apply supplied process files (T034)

Apply saves an immutable proposal from the same three files. Derive the
payload and baseline tokens with the existing T032 helper. The first proposal
uses `--expected-revision 0`. Later proposals use the current proposal revision
and a new operation ID. Technical revisions and review heads have separate
preconditions.
[Token derivation](#review-supplied-process-files-t034).

```bash
kgmaker process apply --root . --process-view process.json \
  --packet packet.json --candidate candidate.json \
  --expected-revision 0 --operation-id 'proposal:first' \
  --payload-hash "$PAYLOAD_HASH" --expected-baseline-hash "$BASELINE_HASH"
```

The canonical UTF-8 receipt includes `proposal_revision`, `head`,
`operation_id`, `review_status`, `is_current` and `idempotent`. A `COMMITTED`
receipt returns 0. It confirms storage of a proposal with status `PENDING` or
`CONFLICT`. Any active approval continues to come from explicit T032 decisions.

Invalid input or an unreadable or oversized proposal history returns 2.
A stale proposal revision, changed hash token, conflicting operation ID reuse
or a confined input changed during reading returns 3. If storage replacement
cannot complete, exit 1 reports `STORE_IO_ERROR`. If replacement succeeded
and the directory flush could not be confirmed, exit 1 sends an `INDETERMINATE`
receipt. `APPLY_OUTCOME_UNKNOWN` with exit 141, 130 or 1 signals a broken pipe,
an interruption or an unavailable receipt. The proposal may already exist.
Retry the exact same files, operation ID, expected revision and tokens to
recover the original receipt. A historical retry sets `is_current` to `false`.
[Proposal history and limits](process-review-store.md#unapproved-proposal-history-t034).

## Review supplied process files (T034)

Review takes the same three files as validation. The candidate must contain at
least one proposal. Keep the ProcessView, packet and candidate used for the
decision together. After reviewing the exact proposal, derive its tokens with
the existing T032 Python helper. Preparing the tokens leaves the store alone.

```bash
read -r PAYLOAD_HASH BASELINE_HASH < <(python3 - <<'PYTHON'
import json
from pathlib import Path

from kgmaker.process_store import prepare_process_review

names = ('process.json', 'packet.json', 'candidate.json')
inputs = [json.loads(Path(name).read_text(encoding='utf-8')) for name in names]
prepared = prepare_process_review(*inputs)
print(prepared['payload_hash'], prepared['baseline_hash'])
PYTHON
)
```

For the first local decision, supply `--expect-empty` and choose `approve` or
`reject` explicitly. Use your own operation ID once for this decision.

```bash
kgmaker process review --root . --process-view process.json \
  --packet packet.json --candidate candidate.json \
  --decision approve --reviewer 'local:reviewer' --operation-id 'review:first' \
  --expect-empty --payload-hash "$PAYLOAD_HASH" \
  --expected-baseline-hash "$BASELINE_HASH"
```

For the next decision, use a new operation ID and replace `--expect-empty`
with `--expected-head` followed by the exact T032 head. The receipt from a
current decision provides the head. For a history read with an exact view, use
`read_process_reviews` as shown in the [T032 store guide](process-review-store.md).
Review rederives the complete packet and both content tokens. Approval requires
a non-conflicting proposal. Rejection records the decision and leaves an earlier
matching approval active. The reviewer is a local declaration. The stored
decision adds one semantic revision to the existing review store. ProcessView
revision, supplied files, technical evidence and graph stay unchanged.

A confirmed `COMMITTED` receipt returns 0 with canonical UTF-8 JSON,
independent of the text stdout encoding. A malformed request returns 2
with a fixed stderr diagnostic and empty stdout. A valid but mismatching token,
stale head, conflicting reuse of the operation ID or a file changed during
confined reading returns 3. A storage error before replacement returns 1 with
`STORE_IO_ERROR` and preserves the previous semantic artifact. If replacement
succeeded but the directory flush could not be confirmed, the command returns 1
with the `INDETERMINATE` JSON receipt. A broken receipt pipe returns 141
with `REVIEW_OUTCOME_UNKNOWN` on stderr. Other unavailable receipt streams
report that code with exit 1. An interruption during the review write and
receipt step reports that code with exit 130. The decision may already
be in the store. Retry exactly the same files, decision, identity, tokens
and operation ID to recover the original revision without rewriting it.

This command uses the existing POSIX review store and empty document/conflict
inputs, as `process validate` does. [Explicit-file apply](#apply-supplied-process-files-t034) stores proposals separately.
Lookup by stored revision and document/conflict input flags remain open.
[Targeted verification](changes/226_reviewExplicitProcessFiles.md).

## Mermaid for a supplied ProcessView (T035)

The pure Python entry point accepts a typed `ProcessView` schema 1. The caller
loads any supplied JSON document and handles any output file.

```python
import json
from pathlib import Path
from kgmaker.process_model import ProcessView
from kgmaker.process_render import render_process_mermaid

process = ProcessView.from_dict(json.loads(Path("process.json").read_text(encoding="utf-8")))
diagram = render_process_mermaid(process)
print(diagram, end="")
```

The flowchart has one vertex and one directed arrow for each supplied node and
transition occurrence. Decisions, loop edges, conditions and boundaries use the
technical labels and attributes of the view. Dotted arrows mark its `async`
transitions. Parallel arrows remain distinct, and a lane requires an explicit
`service:` owner ID. Nodes without a service owner appear outside the lanes.
An explicit partial/truncated state stays visible in the title. The renderer
preserves reported omissions, diagnostics and limits in the metadata.

`%% process-meta` holds process identity, selected context IDs, entry/exit/outcome
IDs and the technical view fields including scope and provenance. The
`%% process-node`, `%% process-lane` and `%% process-edge` JSON comments map
stable diagram identifiers to supplied occurrences and owners. Mermaid 11.4.1
exposes edges in emitted order, so each edge record also carries a zero-based
`index`. Resolve original IDs and evidence references against the same supplied
view with [supplied process explanation](#explain-a-supplied-process-occurrence-t042).

The renderer validates the input and uses the shared bounded renderer limits
(100,000 items, nesting depth 40, 1,000,000 aggregate characters and 16,384 per
string). Mermaid 11.4.1 defaults allow at most 500 edges and 50,000 UTF-16 code
units of flowchart text after removing the YAML header and metadata comments.
The separate 4,000,000 UTF-8 byte output limit includes those comments. Exceeding
any budget raises `ProcessMermaidError` with code `PROCESS_MERMAID_LIMIT` for the
whole diagram. Invalid input and unsafe output also raise `ProcessMermaidError`.

To add reviewed presentation labels, call the separate read-only Python API:

```python
from kgmaker.process_render import render_reviewed_process_mermaid

diagram = render_reviewed_process_mermaid(root, process, documents=documents, conflicts=conflicts)
```

Pass the existing review root and the explicit document and conflict captures
from [the local T032 review](process-review-store.md). Both capture arguments
default to empty. Effective approval adds label text to the exact process title,
node or transition occurrence. Technical text, edge order and multiplicity,
lanes and all mapping comments are preserved. The approval uses the T032 local
identity assurance `LOCAL_DECLARATION_NOT_AUTHENTICATED`. A later rejection can
leave an earlier approval active when its snapshot still matches.

`ProcessMermaidError` reports `PROCESS_MERMAID_REVIEW_EMPTY`,
`PROCESS_MERMAID_REVIEW_REJECTED` or `PROCESS_MERMAID_REVIEW_NEEDS_REVALIDATION`
when the effective review does not permit rendering. Review input or store errors
retain their `ProcessReviewError` codes. The same escaping and output budgets
apply after adding labels. The reviewed API reads the selected local review.
The caller handles any output file. The pure `render_process_mermaid(view)`
also supplies the direct technical CLI diagram. Reviewed labels use the explicit
reviewed API described here.
[Technical renderer evidence](changes/199_renderSuppliedProcessMermaid.md) ·
[Reviewed label evidence](changes/204_renderReviewedProcessMermaid.md).

## Markdown report for a supplied ProcessView (T036)

```python
import json
from pathlib import Path
from kgmaker.process_model import ProcessView
from kgmaker.process_render import render_process_markdown

view = ProcessView.from_dict(json.loads(Path("process.json").read_text(encoding="utf-8")))
print(render_process_markdown(view), end="")
```

The pure Python function returns one technical report for an explicit schema-1
`ProcessView`. The report and its byte-identical technical Mermaid fence share
one normalized snapshot. Tables retain the selected scope and contexts,
revision and fingerprints, triggers, entries, exits, outcomes, steps and every
directed transition occurrence. Identifiers and reference lists use reversible
JSON spelling so that whitespace and literal escapes stay distinguishable.
Rows follow ID order. They preserve boundary reasons and each occurrence's known
boolean truncation independently of overall coverage. Coverage, diagnostics and
limits stay visible. Unsupported purpose and data availability are `UNKNOWN`.
Source and runtime observation are `NOT_CHECKED`.

Cited evidence retains its captured kind, polarity, freshness and context. A
locator is shown as text when the evidence supplies an explicit path in the same
repository as its qualified source ID, a content hash and a selected context.
The same record can supply a valid range or line. Missing binding yields
`SOURCE_LOCATOR_UNAVAILABLE`. Source freshness is carried from the capture.
Current checkout inspection and the reviewed report extension are separate.
For Markdown, use this Python API or `process export` with an explicit view.

The embedded diagram uses the technical Mermaid limits above. The 4,000,000
UTF-8 byte budget includes the entire report. `ProcessMarkdownError` carries
`INVALID_PROCESS_MARKDOWN`, `UNSAFE_PROCESS_MARKDOWN` or `PROCESS_MARKDOWN_LIMIT`.
The caller handles any output file. [Report evidence](changes/206_renderBusinessProcessReport.md).

## Atomic process export (T038)

```bash
kgmaker process export --root "$PWD" --snapshot process.json --output reports/process
```

The command reads a supplied schema-1 ProcessView from the coordinator's local
filesystem. `--root` defaults to the working directory. Input and output paths
stay within that root. The command rejects symlinks, traversal and output
paths inside `.git` or `.kgmaker`. Use a dedicated output directory for this view.
The input limit is 32,000,000 bytes. Each artifact has a 4,000,000 byte limit
and the existing Mermaid limits apply.

On success stdout and `reports/process/manifest.json` carry the same schema-1
manifest. It names `view_kind` (`process`), `generation`,
`view_fingerprint` and `artifacts`. Read the manifest once per export. Its
`json`, `markdown` and `mermaid` entries each give a `path` relative to the
output directory and a `sha256` of the artifact bytes. All three paths belong
to the same `generation-<id>` directory. The process retains earlier generations
so a reader holding an earlier manifest can finish. Re-exporting the currently
active content returns the same manifest. A different publication creates a new
generation and replaces the manifest in a single switch.

`--expected-fingerprint` checks the canonical input view. The publisher
separately checks whether the active output generation changed, and rechecks
the supplied input bytes before switching. `--timeout` is a cooperative deadline
in seconds and defaults to 30. `--cancel-file` names a coordinator-local
flag outside the output directory. It cancels before the switch when present.
Exit 3 reports a stale input or competing publication, exit 2 invalid input
or an unsupported platform, exit 1 a deadline or I/O failure, and exit 130
cancellation. Errors before the switch preserve the last published manifest.
Once the switch completes, the stored manifest identifies the published
generation. An interrupt during the stdout receipt can leave that receipt
incomplete. The CLI reports `EXPORT_RECEIPT_INTERRUPTED` with exit 1 if it
catches the interrupt while writing the receipt.
The publisher requires POSIX descriptor-relative file operations and directory
locking. The local test evidence covers Linux. [Export evidence](changes/210_publishProcessViewAtomically.md).

The report preserves the supplied technical scope, context, captured evidence,
coverage and unresolved boundaries. The JSON includes annotations supplied in
the input. Markdown and Mermaid use the technical renderer. This export reads
the explicit snapshot and writes the artifact set. Architectural view export
is a remaining part of T038. [Task specification](tasks/T-038_publish-view-artifacts-atomically.md).

## Explain a supplied process occurrence (T042)

```bash
kgmaker architecture explain --root "$PWD" --process-view process.json --element ELEMENT_ID
```

Use the canonical JSON from the export and the exact step or transition ID.
The JSON explanation retains both original fingerprints, selected contexts,
coverage and the occurrence's captured references. It reports available
captured source locators, with current source status `NOT_CHECKED`.
[CLI arguments and exit codes](architecture-json-cli.md#explain-a-supplied-process-occurrence-t042) ·
[Process explanation evidence](changes/290_explainSuppliedProcessView.md).

A native fixture traces a compiled HTTP trigger through separate CFG branches
to a conditional HTTP call and a two-group Kafka fan-out. Only the first
group can reach its declared retry and DLT. The published process and the
retry explanation use the same baseline. In this partial fixture, normal
explanation returns 0 and strict explanation returns 4 with the same JSON.
[Combined fixture evidence](changes/292_verifyHttpKafkaRetryFlow.md).

The accepted branch reaches an unresolved repository call before Kafka publication.
Its explanation points to the captured Java call site. The T015 projection separately
identifies the framework-derived read and its repository and Flyway sources.
Data availability remains unknown.
[Static persistence evidence](changes/336_verifyStaticPersistenceEvidence.md).

## Compare supplied process views (T039)

Use the read-only CLI with two explicit schema-1 `ProcessView` JSON files.

```sh
kgmaker architecture diff --root ./snapshots --before before.json --after after.json --format json
```

`--root` resolves the relative filenames. The command writes one JSON report
to stdout, with `status`, `reasons`, `before`, `after` and `changes`.
Both `COMPARABLE` and `INCOMPARABLE` are valid reports with exit 0.
The command reads the two supplied snapshots and preserves their saved bytes.
[CLI input and diagnostic rules](architecture-json-cli.md#compare-supplied-process-views-t039).

For the same comparison in Python, pass two validated schema-1 `ProcessView` objects to
`kgmaker.view_diff.diff_process_views`. This example uses the checked-in
checkout snapshot and changes one captured step label.

```python
import json
from pathlib import Path

from kgmaker.process_model import ProcessView
from kgmaker.view_diff import diff_process_views

raw = Path("fixtures/process-model/checkout.json").read_text(encoding="utf-8")
before = ProcessView.from_dict(json.loads(raw))
edited = json.loads(raw)
card = next(row for row in edited["technical_view"]["nodes"] if row["id"] == "card")
card["label"] = "Review card"
after = ProcessView.from_dict(edited)
result = diff_process_views(before, after)

assert result["status"] == "COMPARABLE"
assert result["changes"]["nodes"]["changed"][0]["fields"] == {"presentation": ["label"]}
```

Comparison requires the same process ID, scope, rules version and selected
context IDs, with matching captured context selection. Supported selection
shapes are a service-to-context-ID map and the structured local T025 capture
with exact current rows. Reordering the selected context's diagnostic
records leaves the selection equivalent, including repeated entries.
A shared build variant key alone cannot establish
a matching capture. `INCOMPARABLE` includes reasons and an empty change
map. `before` and `after` each preserve the input's fingerprint, coverage,
diagnostics, limits, unresolved IDs and local truncation IDs.

Within a comparable pair, the result groups changes by recorded identity.
Parallel edges keep their own IDs and directions. Presentation, topology,
resolution, freshness and provenance have separate fields. The result
carries supplied annotation status as captured metadata. `added` and
`removed` describe membership changes between matching complete
projections. For incomplete, truncated or differently limited projections,
`not_observed_before` and `not_observed_after` identify which supplied
view lacks the record. A current snapshot can report complete overall
coverage alongside a local `attributes.truncated = true` marker. Local
markers appear in `truncated_node_ids` or `truncated_edge_ids` and qualify
membership changes for that pair. Changes to these lists appear under
`changes.coverage`.
Use [paired T032 review decisions](architecture-json-cli.md#compare-effective-t032-process-review-labels)
for effective labels from the local review journal. Supply each side's original
T030 document or conflict arrays if its recorded decision binds them. Cross-release
pairing remains open.
[Python implementation and evidence](changes/215_compareCapturedProcessViews.md) ·
[CLI implementation and evidence](changes/247_compareExplicitProcessViewsCli.md).

## Input and evidence boundaries

Pass the matching T024 inventory and provider graph. The function validates the
selected trigger's exact identity, canonical method/endpoint, selected current
context, scope, source hash and original declaration edge/proof tuple. Existing
source-CFG witnesses must bind that same canonical method/context/snapshot.
Caller-to-site `declares_call` and site-to-declaration `resolves_to` edges and
proofs must agree with the original call-site/context/source/range. Mutation of
an unrelated target, scope or proof cannot borrow a different method's body.

The definition and technical view share the selected trigger's current compiler
context. Services bound to that context retain their original matching context
rows and coverage rows without a selected context. The input inventory remains
part of the baseline fingerprint. Other fields of the supplied selection
envelope are preserved for downstream validation. This lets [T030](process-label-packets.md)
prepare a packet for one local trigger in a workspace that has other current
compiler contexts. [T025/T030 regression evidence](changes/190_bindLocalProcessContext.md).

The adapter is pure and validates supplied content relationships. It does not
read, refresh, attest or authenticate a physical checkout; callers remain
responsible for obtaining current compiler/provider snapshots before projection.
The normal workspace/trigger workflow performs its own freshness checks. No
unsupported proof is promoted merely because a document declares CURRENT.

SOURCE CFG retains its original SYNTAX_CANDIDATE (or explicitly supplied symbol)
evidence kind and polarity. Static topology never means observed execution.
The trigger-to-body association is explicitly UNKNOWN; the returned technical
status is PARTIAL. Semantic annotations are empty and their review state remains
PROPOSED. Original symbols, CFG block/edge origins and call-site IDs are retained.
Finally continuations sharing one lexical call-site receive distinct structural
callee clones; transition `caller_block` and original references preserve each
normal/exception continuation without creating a cross-branch join.

## Supported scope and limits

Actual Javac and K1 fixtures cover a diamond with separate left/right methods,
nested private-static/top-level calls, returns, exceptional exits, recursion or
uncertain-dispatch boundaries and root-budget overflow. Opposite if branches
never become a left-to-right execution path. Source CFG is reused, not rebuilt.

Missing or unsupported entry bodies retain the trigger plus an opaque entry
boundary. At `max_nodes=1` the trigger itself holds the node-limit boundary;
otherwise one slot is reserved for the trigger and the remaining budget bounds
the adapted CFG. Child depth/node limits, recursion and ambiguous dispatch retain
original call-site boundaries. No output step list can bypass the requested
budget. Branch condition labels, exception exits and loop metadata survive.

Current compiler call-site nodes carry canonical invocation kind, but do not
independently mirror receiver/complete-dispatch witnesses. Virtual/interface
sites without that independent proof remain boundaries even if the mutable site
table claims complete dispatch. Supported private-static/top-level calls still
expand. Async annotation hints or suspend calls remain unsupported boundaries;
no scheduling, global async order or coroutine execution is inferred. K2's
unavailable annotation/CFG trigger input remains UNKNOWN upstream.

Invalid input raises structured `ProcessPathError.diagnostic` without mutating
inputs or writing a source/store artifact. Legacy graph v1/v2/v3 decoding is
unchanged; a legacy graph without compiler witnesses cannot acquire a stronger
process claim. Current supplied SOURCE CFG must match the imported builder VERSION; an older
unsupported body stays opaque until provider reinspection. No schema/store
migration is required. T026+ grouping, cross-service
projection, business labels, catalog, CLI and rendering remain separate tasks.

## Compiler-bound local operations

T025 revision2 (`local-process-path-2-operations`) introduces a separate optional
`java-local-operations-1` proof for named Java methods without source-file compiler
errors. Supported operations are literal evaluation and assignment of a literal
to a compiler-attributed LOCAL_VARIABLE with a primitive or canonical
java.lang.String type. Field/parameter/boxed/array/call/cast/arithmetic assignments,
Kotlin/bytecode/initializer/lambda and legacy bodies are not certified. Literal
evaluation inside an otherwise unsupported assignment does not certify the
assignment itself. No method body or application is executed by this projection.

The producer retains existing Arg and HTTP IR. The materializer validates the
selected source/caller/context/hash, typed IR path and escaped canonical JSON
IR/body digest, then binds each occurrence to its precise CFG block. Finally
clones receive distinct proof IDs. Graph schema3 remains unchanged; optional
worker/body versions absent in old inputs yield no operation proof.

A certified operation node carries only its admitted SYMBOL_RESOLVED operation
proof as resolution evidence. Its original CFG refs remain in
`attributes.cfg_evidence_refs`; transitions include these original syntax refs
and remain UNRESOLVED. Entry/exit, call and boundary nodes are not upgraded.
Workspace wrapping qualifies the new references without rewriting their original
content hash. Javac LF and CRLF proofs retain their original byte hash during
T025 replay. Local graphs check the normalized scanner hash alongside it.
Missing, stale, foreign, borrowed or tampered operation evidence
cannot authorize a resolved node or mutate the last valid store.
Scope projection retains malformed optional block metadata for validation. Only
version 1 metadata with a single string reference can contribute an operation
reference to evidence selection, subject to the existing scope and context checks.

Existing read-only usage is unchanged:

```bash
kgmaker inspect code --root /repo --kotlin-backend k1 --kotlin-version 2.1.10
kgmaker flow render --root /repo --entry METHOD_ID --view process --format json
```

The T025 ProcessView adapter consumes the existing selected trigger inventory and
provider graph; no new implicit inspection or CLI apply path is added. This is an
upstream prerequisite for T026, whose business-step grouping remains a separate
task. Corrected actual focus passed341 tests. A descendant superset full passed1566
tests (10 explicit skips), including all1471 passing parent cases; change79
records exact source hashes, pre/post closure and remaining limitations.

## Reversible business-step projection (T026 candidate)

`kgmaker.business_process.collapse_business_steps(process)` groups maximal
acyclic chains of at least two adjacent certified local-operation basic blocks.
It consumes the explicit T025 `ProcessView`, checks the embedded existing
certificate's content identity and exact method/context/scope/CFG tuple, and
reuses the shared process/view validators. It does not re-attest the physical
checkout or issue new compiler certificates. Missing legacy certificates remain
ungrouped. PR65 (runtime `a6170c18`) is merged as main `32a3bca` and integrated here.

```python
from kgmaker.business_process import collapse_business_steps, expand_business_steps

business = collapse_business_steps(process)
assert expand_business_steps(business).to_json() == process.to_json()
print([(node.id, node.kind) for node in business.steps])
```

Only same-method/owner/context/scope single-entry/single-exit normal adjacency
is eligible. Decisions, calls, side effects, unknown/service/transaction/async
boundaries, cycles and finally continuations stay visible. Equal DTO names,
labels and semantic approvals do not supply eligibility. Annotated and explicit
entry/exit/outcome targets are retained. A group has a neutral `action` label,
versioned `attributes.business_group` records containing ordered complete origin
nodes/internal edges and original external transitions. Its ID hashes those
records. Expansion verifies the supported deterministic projection, including
digest-consistent tampering; all external parallel edges and the unused
exceptional exit survive. Canonical `ProcessView` order is restored exactly;
member order follows CFG adjacency, not lexical sorting of node IDs.

Normal CFG edges still carry UNRESOLVED/SYNTAX_CANDIDATE evidence. Aggregation
preserves all operation and internal-edge evidence, polarity and freshness and
keeps the action UNRESOLVED and the process PARTIAL. This proves static grouping,
not execution, feasibility, business equivalence or semantic approval.

Both APIs are pure, do not execute workers or perform I/O, and leave inputs
unchanged on invalid/stale/foreign/tampered evidence. Invalid input raises
`BusinessProcessError` with `diagnostic`. Bounds reject cyclic/deep metadata,
more than 500,000 structural occurrences, depth above80, text above32 million
characters, collections above50,000, or topology above10,000 nodes/30,000 edges.
Expanded/grouped outputs obey the same structure limits. There is no new CLI,
persistence format migration or runtime observation. Older documents without
group metadata remain readable and expand unchanged.

## Explicit HTTP process boundary (T027)

`kgmaker.business_process.project_http_process_boundary(local_process,
remote_interfaces, target_processes=())` joins a local T025 `ProcessView` to a
remote T014 topology snapshot. It matches the consumer's exact
`origin_call_site` to the local process callsite, then follows only a T014
`remote_http_request_response` binding whose release, contract, service, scope,
and selected context passed the upstream resolver. A supplied target process is
eligible only when its selected service/context and trigger handler match the
bound provider interface.

```python
from kgmaker.business_process import project_http_process_boundary
from kgmaker.remote_interfaces import project_remote_interfaces

remote = project_remote_interfaces(workspace, graph, interfaces,
    captured=remote_capture, scope="production")
cross_service = project_http_process_boundary(
    checkout_process, remote, target_processes=[orders_process])
print([(step.kind, step.attributes.get("target_service_id"))
       for step in cross_service.steps if step.kind == "service_boundary"])
```

The projection is pure and consumes only supplied snapshots. A missing target
process/CFG, unresolved or incompatible binding, ambiguous candidate set,
or context mismatch remains an external boundary; the local continuation remains
in the result. An unmatched callsite leaves the original process unchanged. The boundary records HTTP
request/response and a separate `TRANSPORT_BOUNDARY_ONLY` error meaning. It
does not create a business failure outcome, promote runtime/data availability,
or infer an unrelated handler. Imported target steps preserve their evidence
and receive source-process provenance. The composed view remains `PARTIAL`; no
CLI or persistent format is introduced. See
[T027](tasks/T-027_cross-http-process-boundary.md) and
[change123](changes/123_crossHttpProcessBoundary.md).

Review corrections (see [change123](changes/123_crossHttpProcessBoundary.md)):

- Only the supported T014 `rules_version` is admitted. Expansion requires a
  resolved, non-STALE HTTP binding and provider, `PROVIDED`/`PROVIDER` direction,
  matching endpoint scope/context and a target service/context selection in the
  same scope. T014's normal UNKNOWN freshness is retained; it is not upgraded to
  observed current state. Unsupported versions reject without input mutation;
  stale or incompatible candidates remain external.
- REQUEST originates only at the single matching local call node. T025 annotates
  `call`, `returns_to` and `exception` transitions with the same lexical callsite;
  callee exit nodes are not new request origins. This applies equally to resolved,
  ambiguous and unresolved-selector boundaries.
- RESPONSE edges join only normal target `exit` nodes to explicit normal caller
  continuations (or matching original `returns_to` witnesses). Original local
  exception paths remain unchanged. Target exceptional exits do not establish a
  client error or HTTP response mapping: they stay visible with
  `HTTP_TARGET_ERROR_BOUNDARY` diagnostics. Terminal-only targets have no CFG body.
  Each response retains its original continuation ID and attributes.
- Imported target diagnostics retain their code and carry source process/revision;
  original limits are combined without dropping local/remote limits. Output
  truncation is the OR of local, remote and imported-target truncation. Full remote
  and imported target coverage remains in `coverage.http_upstream_coverage` with
  document fingerprints; local counters are not relabelled as combined counts.

These checks validate supplied snapshots, not a live deployment or arbitrary
replacement JSON authenticity. No transport failure is converted into a proved
business outcome. `ProcessView` and `ViewDocument` schema versions remain unchanged;
new metadata uses their existing extensible attributes/coverage fields.

## Potential asynchronous process paths (T028)

`kgmaker.business_process.project_async_process_boundary(local_process,
remote_interfaces, *, target_processes=(), max_depth=4, max_expansions=32)` consumes
explicit T025 `ProcessView` documents and the current T014 remote topology. It is a
pure API: it performs no capture, I/O, worker invocation, application execution or
artifact publication. A caller supplies already validated snapshots; their
consistency is not authentication or a fresh physical checkout check.

```python
from kgmaker.business_process import project_async_process_boundary

async_process = project_async_process_boundary(
    publisher_process, remote, target_processes=[billing_process, audit_process],
    max_depth=4, max_expansions=32)
subscriptions = [step for step in async_process.steps
                 if step.attributes.get("async_role") == "subscription"]
print([(step.attributes["consumer_group"], step.attributes["boundary_reason"])
       for step in subscriptions])
# Original remote proof IDs remain inspectable, including rejected authority.
print([step.attributes["remote_evidence_refs"] for step in subscriptions])
```

The example uses the same explicit `remote` snapshot creation shown in the T027
example above. T028 adds no CLI command; existing `graph view` and `flow render`
commands retain their contracts. [Export a supplied ProcessView](#atomic-process-export-t038).

The projection matches producer `original_ids` to concrete T025 node call-site IDs,
then matches a consumer's original listener symbol to the selected target trigger.
It requires the same service, scope and context, current non-STALE endpoints, and
an exact individually supported T014 candidate/mapping/release membership. T012
origin/subscription identity survives T014 sanitization; older T014 documents can
still join through `original_ids`. Topic equality alone creates no membership.

For downstream failure projection, each verified subscription now carries the
bounded additive `membership_witness` schema1: exact T014 source, target, binding
and edge documents, with their rules/capture identity. It carries only existing
refs, not a duplicate proof catalog or a new resolver. T028/T029 reuse one pure
membership guard: canonical edge/candidate and declaration IDs, mapping/capture,
selected contexts, scope, endpoint pair and contract/release identity must agree.
The raw SOURCE_ONLY/UNKNOWN declaration is distinct from FRAMEWORK_DERIVED endpoint
or reference-only envelope evidence. Reusing an endpoint proof as a mapping proof
cannot establish membership. Original IDs, provenance and async ordering stay
unchanged. See [change130 step9](changes/130_projectProcessFailures.md) for this
necessary T028 addition and the second T029 review correction.

Each admitted publication retains separate `async_boundary` steps with
`async_role=publish|channel|subscription`, connected by `async` transitions. A
subscription can enter a supplied consumer CFG through `CONSUMER_POTENTIAL`; its
exits never connect back to the publisher. Existing local success/exception edges
remain unchanged. Two consumer branches have no A-before-B path. Consumers in the
same group remain separate potential alternatives; the static view does not claim
that both receive the message. A generic T014 AMBIGUOUS status is not proof of
fan-out: every membership is checked independently. Duplicate members, conflicting
release selectors, stale/proof/context conflicts retain unresolved subscriptions.

`delivery=NOT_OBSERVED`, `processing_completion=UNKNOWN`, `exactly_once=UNKNOWN`
and `runtime_execution=NOT_OBSERVED` apply to derived steps/transitions. Supported
inputs contain **no instance-correlation mapping contract**. Consequently every
boundary records `instance_correlation=UNKNOWN` and `correlation_evidence_refs=[]`;
`membership_evidence_refs` documents a static binding, never correlation of one
business instance. Missing correlation never hides or removes a boundary.

Missing consumer/CFG, unknown membership, async ancestry loops, depth and expansion
limits retain reachable subscription boundaries and diagnostics. `max_depth` accepts
0–32 and `max_expansions` 0–128 (integers; zero preserves all immediate boundaries
without expanding targets). Loop/depth/expansion stops set `coverage.truncated`;
selected target diagnostics/limits/coverage survive even when expansion stops.
Root coverage counters remain root counters; `async_upstream_coverage` records
upstream contributions without presenting their sum as execution coverage. Output
is PARTIAL, with original evidence kinds/provenance and context IDs retained.
Malformed documents, unsupported T014 versions and hard topology/structure budget
overflows reject without mutation. At most 128 target process documents are accepted;
their combined structure/text budget is checked before copying (500,000 items,
32,000,000 text characters, depth 80). The output topology bound is 10,000 nodes and
30,000 edges; it never silently drops a candidate to fit that bound.

Compatibility: the existing ProcessView schema is unchanged; no store migration or
worker protocol change is introduced. Actual positive fixture uses Javac 21 on
prepared K1/K2 worker configurations; upstream Kotlin/unsupported annotation/CFG
limits remain boundaries, not new language support claims. See
[change127](changes/127_crossAsyncProcessBoundary.md) for exact AC tests and results.

T028 provenance and selector review corrections ([change127, steps 7–8](changes/127_crossAsyncProcessBoundary.md)):
endpoint summary UNKNOWN does not hide referenced STALE, contradictory or foreign
proofs. Every candidate's original evidence IDs must match its endpoint refs;
binding/edge declaration proofs must retain their exact T014 mapping/context/scope
and shared capture authority. Rejected memberships stay reachable boundaries.

Original proofs with compatible process scope/contexts are retained unchanged.
When an upstream record has missing/foreign scope or virtual Kafka contexts, an
explicit `REMOTE_PROOF_ENVELOPE` with `authority=PROVENANCE_REFERENCE_ONLY` retains
the entire unchanged record under `original_provenance` and its `original_id`.
Envelope scope/context describes only the derived reference's placement. Its kind
and polarity are UNKNOWN, freshness is STALE for a stale origin and otherwise
UNKNOWN. It never supplies compiler authority or bypasses the raw-proof guard;
`ASYNC_REMOTE_PROOF_REFERENCE_ONLY` preserves the original scope/context gap.
`remote_evidence_refs` lists original IDs; `membership_evidence_refs` remains only
the static declaration refs, never instance-correlation evidence.

Duplicate/conflicting release selectors for the same canonical membership are
checked across all bindings. Each subscription remains visible with
`ASYNC_MEMBERSHIP_SELECTOR_CONFLICT` and every `conflicting_selectors` entry, but no
consumer is imported from that conflict. Different canonical endpoints, contexts,
groups and explicitly compatible versioned endpoints retain independent potential
paths. No selector name alone creates another consumer or orders its execution.

## Static failure projection (T029)

`kgmaker.business_process.project_process_failures(process, graph=None, *,
compensation_proposals=(), max_policies=128)` returns the shared immutable
`ProcessView` (`process-failures-3`). Supply the original T025/T027/T028 process
and an explicit `KnowledgeGraph` snapshot or graph dictionary. A previously
projected failure view (rules v1, v2 or v3) is rejected; recompute from its original inputs.
The review correction and actual invocation regressions are recorded in
[change130, step 6](changes/130_projectProcessFailures.md).

```python
from kgmaker.business_process import project_process_failures, collapse_business_steps

failures = project_process_failures(process, graph, max_policies=128)
business = collapse_business_steps(failures)
for node in business.steps:
    if node.attributes.get("failure_role"):
        print(node.attributes["policy_status"], node.attributes["execution"])
```

Catch and distinct finally continuations retain all existing CFG edges and origin
IDs. Supplied T026 groups are expanded only through their validated stored members;
normal/return/throw continuations are not reconstructed from names. The existing
collapse contract continues to protect finally operations and exceptional edges.

Retry/DLT uses the existing `kafka-retry-1` producer and pure policy replay. The
supported positive scope is Java/K1 with pinned Spring Kafka 3.3.2, literal attempts
and suffixes, and one owner/context-bound `DltHandler`. The declared listener's
current selected exceptional-exit CFG certificate must exactly match the supplied
graph. Admission is per invocation: the canonical Kafka trigger must enter its
exact T025 root body, or be imported through a witnessed T028 subscription and
`CONSUMER_POTENTIAL` transition. Trigger/body/exit IDs, source process revision and
original trigger/membership proofs must agree. Imported occurrences require the
exact T028 `membership_witness`, replayed against retained raw T014 declarations;
all source/target/binding/edge refs must be present. A copied witness from another
endpoint, binding or capture cannot authorize this subscription. Older T028
outputs without the tuple remain readable, but their retry policy stays UNKNOWN;
regenerate the async projection from the original T014/T025 inputs to supply it. An ordinary Java call of a listener
method does not enter its Kafka container, even when another occurrence of that
same method is a legitimate imported consumer. `RETRY_POTENTIAL` connects that exit to one bounded retry declaration;
`DLT_POTENTIAL` connects it to the declared DLT boundary. Neither edge executes a
handler, unrolls attempts, implies a retry destination, or guarantees success.
Normal exits and ordinary callee exits do not initiate retries. The latter keep
a separate UNKNOWN policy boundary, raw refs and `KAFKA_ENTRY_OCCURRENCE_UNPROVEN`.
A declared boundary exposes `kafka_entry_occurrence` with exact trigger, entry and
exceptional-exit IDs; `source_exceptional_exit` also identifies rejected occurrences.
T012 Kafka owner IDs are manifest service IDs; T025 uses the exact `service:`
namespace prefix, with no name-based identity inference. Separate listener
groups are selected by original method/policy identity, never by topic/name.

Both roles retain `execution=NOT_OBSERVED`, `delivery=NOT_OBSERVED`,
`processing_completion=UNKNOWN`, `activation=UNKNOWN` and static policy status.
Raw policy/compiler and cross-context subscription records survive exactly inside explicit UNKNOWN
`PROVENANCE_REFERENCE_ONLY` envelopes; their process scope is projection metadata,
not an upgrade of the original proof. Admission checks raw proofs and exact CFG
anchors before creating a transition. A reference envelope never authorizes a
Kafka invocation; original trigger and subscription authority is checked separately. Stale/contradicting/foreign/unsupported
inputs retain an UNKNOWN boundary and diagnostic. Missing graph or policy does not
infer retries from names, attempts attributes or annotations in a process label.
K2 Kafka annotation capture is not supported by this policy producer and stays
UNKNOWN; actual K2 capture is tested as a negative case, not a positive retry claim.

An already explicit `transaction_boundary` is a `LOCAL_DECLARATION_ONLY` scope;
actual rollback remains UNKNOWN. Existing HTTP/Kafka boundaries carry
`local_transaction_rollback=NOT_PROVEN`. No remote effect is included in local
rollback and no compensation relation is inferred from a method name.

Compensation input uses only the existing semantic annotation schema:

```python
proposal = {
    "id": "proposal:compensation", "target_id": target_step_id,
    "label": "Proposed compensation", "source_refs": [existing_source_id],
    "semantic_review_status": "PROPOSED",
}
failures = project_process_failures(process, graph, compensation_proposals=[proposal])
annotation = next(a for a in failures.to_dict()["semantic_annotations"] if a["id"] == proposal["id"])
assert annotation["semantic_review_status"] == "PROPOSED"
```

Targets/source refs must already exist in the supplied process. An APPROVED input,
unknown field, invalid ref or cyclic value fails before output; proposal acceptance
creates no technical edge or confirmed rollback. The nested witness shares the
existing bounded-input limits; cyclic or oversized metadata fails without mutation. Existing technical diagnostics,
truncation and limits remain visible. `max_policies` is an integer 0–512 (default
128); omitted policy IDs appear in `FAILURE_POLICY_LIMIT` and coverage is truncated.
There are at most 128 proposals, 10,000 output nodes and 30,000 edges, with the shared
bounded input guards. Coverage is PARTIAL because static failure feasibility and
runtime outcomes remain unknown. Schema v1/v2/v3 graph inputs stay readable;
legacy graphs without the policy contract gain no retry facts.

This pure API performs no filesystem, worker, application, network or database
operation. There is no new CLI command, store or migration. Existing `graph view`
and `flow render` arguments are unchanged; T034/T035 remain separate tasks.
[Change130](changes/130_projectProcessFailures.md) records actual tests and limits;
Spring Kafka 3.2.0 actual version-matrix regression is NOT_RUN here because that
pinned JAR is unavailable, and full suite/runtime delivery are NOT_RUN.
