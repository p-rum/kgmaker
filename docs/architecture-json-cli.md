# Architecture JSON CLI (T019 source checkpoint)

Delivery status (2026-11-07): T019 is MERGED in [PR84](https://github.com/p-rum/kgmaker/pull/84) (`a60f02d`).
Current full acceptance is NOT_RUN in this documentation audit. Historical
checkpoint results and pre-merge review gates below describe their stated SHA.
Use the [current delivery inventory](production-analysis-progress.md) and
[change111](changes/111_reconcileDeliveryStatus.md) for present status.

Default commands replay explicit captured JSON. They do not read a live workspace,
run workers, build indexes, publish caches, or execute applications. The topology
command may explicitly read or publish one derived-view cache artifact with
`--view-cache PATH`; without that option the command stays cache-free. This flag
does not capture a new workspace or graph and is not a worker/build instruction.
Publication occurs only for exit 0, after filter, expected fingerprint, output safety,
size and stdout write/flush checks. Invalid format/filter/fingerprint, cancellation,
strict exit 4 or an output failure leaves the previous cache and inputs unchanged.
The target must be a dedicated cache path: input/selector/manifest/cancel-file aliases,
symlinks (including parents), hardlinks and non-regular targets are rejected. For
local capture, destinations inside a source repository are limited to `.kgmaker/views/`.
A failed final atomic cache write returns 2 and preserves previous bytes/removes
new empty cache directories; stdout may already contain the valid view. Consumers
must check the exit status; stdout and cache are not one atomic export transaction.
Python callers may use the same [derived-view cache API](view-cache.md). See
[T037 implementation evidence](changes/121_invalidateDerivedViews.md).

```sh
kgmaker architecture interfaces --root /repo --catalog http-providers --interface-capture interfaces.json
kgmaker architecture interfaces --catalog kafka --capture-local --workspace workspace.json
kgmaker architecture topology --root /repo --capture-snapshot topology-inputs.json --max-nodes 50
kgmaker architecture topology --root /repo --capture-snapshot topology-inputs.json --max-nodes 50 --format mermaid
kgmaker architecture topology --root /repo --capture-snapshot topology-inputs.json --max-nodes 50 --format markdown
kgmaker architecture explain --root /repo --snapshot filtered.json --capture-snapshot topology-inputs.json --element service:checkout
kgmaker architecture diff --root /repo --before before.json --after after.json --format json
kgmaker architecture topology --root /repo --capture-snapshot topology-inputs.json --view-cache .kgmaker/views/topology.json
# Rejected context returns 2 and leaves the capture and last valid cache unchanged:
kgmaker architecture topology --root /repo --capture-snapshot topology-inputs.json --view-cache .kgmaker/views/topology.json --filter-contexts ctx-that-does-not-exist
```

Interfaces input is a versioned transport bundle with exactly `schema_version: 1`,
`rules_version: "architecture-interface-inputs-1"`, `workspace` (public normalized
manifest), `graph` (original public graph), and `captured` (W07 handoff). The output
is the exact requested canonical catalog ViewDocument, preserving IDs and evidence.
Topology input is the T016 capture handoff; output preserves the complete T017
`document` plus `filtering` envelope, including omissions/frontier. Explain with
`--snapshot` accepts the original T016 view or that full envelope and preserves
the original T018 handoff.
Optional `--graph-snapshot` supplies the exact original graph, never a newer repair.

`--context-selection` reads `{schema_version:1, contexts:[{service_id,repo_id,module,
context_id}]}`. In replay it asserts captured pins; `--scope` likewise asserts scope.
Neither option reselects or rewrites a snapshot. `--expected-fingerprint` asserts its
existing view fingerprint; mismatch returns 3 without output or repair.

Monorepo captures use per-file [service ownership](architecture.md#service-ownership-and-coverage).
A source-only repository inventory can cover several disjoint service roots. A
path with overlapping owners keeps its ambiguity. A resolved static HTTP binding
can be read, explained and exported from its exact production capture while
runtime execution remains `NOT_OBSERVED`. The same method and route at another
provider require a compatible explicit contract and release.
[First native HTTP scenario](acceptance-inventory.md). [Change note](changes/220_retainDisjointSourceOwners.md).

Explicit `--capture-local --workspace workspace.json` is available for interfaces
and topology. JSON interface attachments can report a
`request_required_properties_fingerprint` for current OpenAPI 3.0 provider
operations. [Supported request schema and authority](interface-contracts.md).

Every declared repository must already have a valid original
`.kgmaker/graph.json` BEFORE parser/capture work begins. Missing/corrupt originals
return `ORIGINAL_INDEX_REQUIRED` / `ORIGINAL_INDEX_INVALID` (exit 2);
capture never creates them. The per-input byte cap remains 32,000,000 bytes.
An oversized original returns `INPUT_LIMIT` (exit 2) with its validated
`repo_id`, `observed_bytes`, `allowed_bytes` and a safe `next_action` on
stderr, regardless of the requested JSON, Markdown or Mermaid output. For example:

```json
{"code":"INPUT_LIMIT","exit_code":2,"repo_id":"angular","observed_bytes":38219721,"allowed_bytes":32000000,"next_action":"Prepare a smaller valid original index explicitly, preserving the required inventory; capture-local never builds or truncates indexes."}
```

No catalog is emitted and no source capture starts. A file changed during
the bounded read (including removal or atomic replacement) returns
`INPUT_CHANGED_DURING_READ` (exit 3), unless the byte cap is already
exceeded as the opened file grows. Structural input bounds remain separate
(`REMOTE_INPUT_LIMIT`, exit 2). These are preflight checks, not a multi-repository
transaction or proof of subsequent source freshness. A missing consumer facts
inventory remains incomplete even with valid provider files.
[Index limit verification](changes/304_distinguishOriginalIndexLimits.md).

Capture reads local sources/parsers, uses existing bounded APIs and disables
workspace/index cache publication.
Only topology with `--view-cache` may separately publish its derived-view cache. This
is source replay, not a compiler, application, deployment or runtime proof.
For Kafka, a saved raw JVM capture can include a supplied project model. The
catalogue validates the saved and public File nodes for the same source bytes
and scope before returning the interface. [Kafka evidence contract](kafka-interfaces.md).

Explain's separate `--check-source --workspace workspace.json --graph-snapshot graph.json`
observes confined original source hashes through T018. Default pure explanation is
NOT_CHECKED. A supplied `--source-status` replays that explicit sidecar rather than
checking files now. Neither changes original view fingerprints or context freshness.

In the verified Kafka fixture, a missing consumer checkout makes `--capture-local`
return exit 2 with `ORIGINAL_INDEX_REQUIRED`. Replaying an explicit capture
still returns the same topology. An explicit source check reports `SOURCE_MISSING`
for the missing consumer and `CONTENT_MATCH` for the reachable original sources.
[Missing-checkout verification](changes/286_verifyMissingKafkaCheckout.md).

The verified Kafka fixture also projects a declared ledger external system and
a Flyway database resource with a JPA read in the selected production context.
The wrong-realm capture retains those resource edges and reports the missing
Kafka link. Runtime and data availability remain unknown.
[Resource verification](changes/340_verifyKafkaArchitectureResources.md).

Successful default stdout is one JSON document. [Interfaces](interface-markdown.md) accept `--format markdown`
over the same validated catalog. Topology accepts `--format mermaid` and
`--format markdown` over the same validated T017 envelope. Each format preserves
the captured evidence and the command's exit semantics. Explain and diff use JSON.
Diagnostics use fixed JSON on stderr and
never echo raw argument values or absolute paths. Exits: 0 valid (including partial), 4 valid partial
with `--strict`, 2 invalid input/original index or input limit, 3 typed baseline/capture conflict,
130 cancellation, 141 broken pipe, 1 controlled unexpected internal error.
`--cancel-file` checks an explicit cancellation marker before/after computation.
Inputs/output are bounded; unsafe output fails without partial stdout or ID rewriting.
Legacy `graph view`, `flow render`, and global version behavior remain available.

## Explain a supplied process occurrence (T042)

```sh
kgmaker architecture explain --root /repo --process-view reports/process/generation-ID/view.json --element ELEMENT_ID
```

Use the canonical JSON artifact named by `artifacts.json.path` in a
`process export` manifest. Relative inputs resolve against `--root`. Select a
technical step or transition by its exact ID from the JSON, Markdown or Mermaid
metadata. The report retains the supplied process identity and revision, full
`view_fingerprint`, `baseline_fingerprint`, scope, contexts, coverage and
captured evidence partitions. Captured locators list a logical path, hash and
available range or line. The report has `current_source_status: NOT_CHECKED`.

`--process-view` is exclusive with `--snapshot`. The process mode rejects
`--capture-snapshot`, `--graph-snapshot`, `--source-status`, `--check-source`,
`--workspace` and `--context-selection` with `INVALID_ARGUMENTS` and exit 2.
`--scope` asserts the captured scope. `--expected-fingerprint` asserts the
full ProcessView fingerprint used by the export manifest. A mismatch gives
exit 3. `--cancel-file` and the existing input and output limits apply.
An absent occurrence returns JSON with `UNKNOWN_ELEMENT` and exit 0.
`--strict` returns the JSON with exit 4 when coverage or the explanation is
incomplete. The top-level `truncated` reflects the snapshot coverage, and
`element.truncated` reflects the selected occurrence. Either true flag triggers
exit 4 in strict mode. The command reads the explicit snapshot and writes JSON
to stdout.
[Process evidence](changes/290_explainSuppliedProcessView.md).

## Compare supplied process views (T039)

`architecture diff` reads two explicit schema-1 `ProcessView` JSON files.
Supply `--before` and `--after`. `--root` resolves relative input paths.
The report preserves the captured scope, context, evidence, coverage and
omitted or unresolved boundaries. A comparable pair reports differences
between recorded identities. An incompatible pair returns `INCOMPARABLE`
with reasons and no changes. Both valid reports return exit 0. Malformed or
unavailable inputs and exceeded input or output bounds return exit 2 with
a bounded JSON diagnostic on stderr and empty stdout. The existing read
guard uses exit 3 when a snapshot changes while it is being read. The
default command reads only the two supplied snapshots and writes the result to stdout.
[Comparison rules and Python API](process-paths.md#compare-supplied-process-views-t039) ·
[CLI implementation evidence](changes/247_compareExplicitProcessViewsCli.md).

### Compare effective T032 process review labels

Use two `ProcessView` files and the two `head` tokens from their T032 review
receipts. Set `BEFORE_REVIEW_HEAD` and `AFTER_REVIEW_HEAD` to those exact
64-character lowercase hexadecimal tokens. Both receipts must refer to the
matching process and scope in the local journal under `--root`.

```sh
kgmaker architecture diff --root ./snapshots --before before.json --after after.json \
  --before-review-head "$BEFORE_REVIEW_HEAD" --after-review-head "$AFTER_REVIEW_HEAD" --format json
```

For a document-bound decision, record its [T030 captures](tasks/T-030_prepare-process-label-packet.md)
with the [T032 API](tasks/T-032_persist-process-review.md). Supply those same
captures independently for each review side. Each file contains a JSON array
of existing T030 document or captured conflict records. Omit a flag for an
empty array. A conflict record's document and technical references must qualify in
that same side's capture. Both exact review heads are required when supplying
any of these four flags.

```sh
kgmaker architecture diff --root ./snapshots --before before.json --after after.json \
  --before-review-head "$BEFORE_REVIEW_HEAD" --after-review-head "$AFTER_REVIEW_HEAD" \
  --before-review-documents before-documents.json --before-review-conflicts before-conflicts.json \
  --after-review-documents after-documents.json --after-review-conflicts after-conflicts.json
```

The process, scope, rules and context checks run before any supplemental file
or journal read. For a comparable pair, `effective_review` reports each head,
local identity assurance and review status. Its presentation changes are grouped
by target ID separately from the top-level `changes`. The command reads the
explicit captures and local journal without writing artifacts or fetching
referenced material.

If a side omits capture data bound to its head, supplies a different valid
capture or presents a different review baseline, `effective_review` returns
`NEEDS_REVALIDATION` with empty review changes. The technical comparison still
returns. With valid captures, a comparable pair with an unknown head returns
`REVIEW_HEAD_NOT_FOUND`.
Missing or malformed head flags return `INVALID_ARGUMENTS`. An unavailable or
invalid supplemental input returns an input error. These input errors exit 2
with empty stdout. Cross-release pairing remains outside this scope.
[Paired-head verification](changes/345_comparePairedProcessReviewHeads.md).

## Compare supplied HTTP provider catalogues (T039)

Pass two saved schema-1 `ViewDocument` JSON outputs from
`architecture interfaces --catalog http-providers --format json`. Use the
currently supported catalogue rules
`http-providers-2-ambiguous-variants+interface-contracts-1`.
`--before` and `--after` take the emitted catalogue outputs. The interface
capture bundle is used by `architecture interfaces` to produce each catalogue.

```sh
kgmaker architecture interfaces --catalog http-providers --interface-capture before-interface-inputs.json --format json > before-http-providers.json
kgmaker architecture interfaces --catalog http-providers --interface-capture after-interface-inputs.json --format json > after-http-providers.json
kgmaker architecture diff --before before-http-providers.json --after after-http-providers.json --format json
```

The comparator requires the same catalogue identity, supported scope and
captured compiler context selection. It compares unique selected provider
variants by logical ID, with matching owner, captured context, HTTP method and
normalized route. `before` and `after` retain each view's coverage, limits and
unresolved or truncated IDs. Multiple selected variants remain ambiguous.
A missing selected observation is recorded as `not_observed_before` or
`not_observed_after`.

A changed row under `changes.interfaces.changed` distinguishes
`presentation: ["label"]` from `contract: ["raw_sha256"]`. The contract record
retains the declared revision, exact file identity, operation pointer and
evidence reference. The qualified contract path must match its proof locator.
The OpenAPI pointer must identify the same method and route after the existing
route normalization. The raw digest describes the captured declaration bytes.
`payload_compatibility` remains `UNKNOWN`.

Different supported scopes, context selections or unproven release compatibility
produce `INCOMPARABLE` with empty `changes` and exit 0. An inconsistent source
locator or operation pointer reports `UNPROVEN_CONTRACT_BINDING`. An unsupported
scope or malformed snapshot returns exit 2 with empty stdout and a fixed JSON
diagnostic. The command keeps the same read and output limits as process diff.

Python callers can use `kgmaker.view_diff.diff_http_provider_catalogues(before,
after)` with two validated `ViewDocument` objects. The comparison reads only the
two supplied catalogue snapshots and writes the report to stdout. Cross-release
comparison and effective T032 process reviews remain outside this catalogue
comparison. [Implementation evidence](changes/253_compareHttpProviderCatalogues.md).

## Compare supplied service topology captures (T039)

Supply two trusted T016 `service-topology-capture-1` JSON files with
`LOCAL_COMMON_CAPTURE` authority. The existing Python capture boundary reads
one explicit workspace and its existing indexes. Save its returned capture
at each point you intend to compare. Pass the same explicit compiler pins
for matching contexts. The pin file in this example uses the existing
schema-1 `contexts` rows with `service_id`, `repo_id`, `module` and `context_id`.

```python
import json
from pathlib import Path

from kgmaker.service_topology import capture_topology_inputs

pins = json.loads(Path("production-pins.json").read_bytes())["contexts"]
selected = {
    (row["service_id"], row["repo_id"], row["module"]): row["context_id"]
    for row in pins
}
captured = capture_topology_inputs(
    "workspace.json", scope="production", selected_contexts=selected
)
Path("before-topology-capture.json").write_text(json.dumps(captured), encoding="utf-8")
```

Save the later capture as `after-topology-capture.json`. A normal topology
read can replay either capture. Diff takes the two capture files directly.

```sh
kgmaker architecture topology --capture-snapshot before-topology-capture.json --format json
kgmaker architecture diff --before before-topology-capture.json --after after-topology-capture.json --format json
```

Both inputs replay the existing default T017 view, with direction `both`,
a limit of 200 nodes and no extra selection filters. The workspace, scope,
whole normalized captured selection, including unresolved rows, and full
declared release roster must agree. Each chosen compiler context must match
its explicit pin and recorded verification. Rows with `context_id: null`
remain in the report. Different supported scopes, context selections or
release bindings return `INCOMPARABLE`, empty `changes` and exit 0. T017 JSON
output, including a T038 `view.json`, omits the full release roster. Those
files and mixed input formats return `INVALID_INPUT`, exit 2 and empty stdout.

A comparable pair preserves evidence, limits, coverage and unresolved or
truncated boundaries. An edge missing from one recorded view is
`not_observed_before` or `not_observed_after`. For example, the captured
Kafka pair changes from four recorded edges to two under `UNKNOWN`, with
the same three services. The two retained edges have evidence-only changes.
The comparison reads the two supplied files and writes the report to stdout.
The existing input, read and output bounds apply. Python callers can use
`kgmaker.view_diff.diff_topology_captures(before, after)` with two capture
objects. [T016 capture contract](service-topology.md) ·
[Implementation evidence](changes/259_compareServiceTopologyCaptures.md).

## Architecture topology Mermaid (T021)

`--format mermaid` renders the existing topology result after T017 filtering. The
renderer reads the supplied result and returns a diagram without I/O. With
`--capture-snapshot` the CLI reads the explicit capture. An explicit `--view-cache`
uses the existing publication path after successful rendering. Diagram node IDs
are SHA-256 hashes of the model logical ID; where a node supplies
`attributes.logical_id`, the identity also includes its realm facets, scope, selected
contexts and owner. This keeps equal display/logical names in separate realms distinct.
Each edge uses the corresponding hashed endpoint IDs; model edge IDs and complete
edge/node/provenance records remain in escaped JSON Mermaid comments.

Each rendered entity includes its model kind, label, resolution, freshness and
evidence kinds. Relations have distinct text labels (HTTP request/response, Kafka
publish/consume, resource reads/writes); unknown relations remain explicitly
`UNKNOWN`. Async relations include `ASYNC; delivery UNKNOWN`. The title reports the
captured scope, evidence kinds, coverage and truncation and states that runtime/data
availability and ordering/delivery are not observed. Filtering omissions and the
entire provenance/context envelope remain in the comments. No synthetic legend or
truncation nodes, click directives, raw HTML or external resource references are emitted.

```sh
kgmaker architecture topology --root /repo --capture-snapshot topology-inputs.json --format mermaid
```

The pure `kgmaker.architecture_render.render_topology_mermaid(document_or_t017_result)`
API accepts a topology `ViewDocument`, its serialized document, or the T017 filter
result. It does not spawn processes, use the network, mutate input, or publish files.
T021 parser/render coverage is in `tests/test_t021_render_topology_mermaid.py` and
`tests/rendering/validate_t021_topology.mjs`. Current delivery and test results are
recorded in [change138](changes/138_rejectForeignTopologyEvidence.md).

Before rendering, the renderer checks the captured scope and any explicit T017
context selector against displayed nodes and edges and the provenance they
cite directly. Conflicts return `TOPOLOGY_MERMAID_FOREIGN_SCOPE` or
`TOPOLOGY_MERMAID_FOREIGN_CONTEXT`. Unknown scope and absent context metadata
stay eligible. Provenance cited only by an omitted frontier entry remains in
the metadata. [Scope validation evidence](changes/138_rejectForeignTopologyEvidence.md).

## Architecture topology Markdown (T022)

```sh
kgmaker architecture topology --root /repo --capture-snapshot topology-inputs.json --max-nodes 50 --format markdown
```

The report embeds the exact T021 Mermaid output and lists captured services,
relationships, original IDs and evidence references. It shows the selected scope
and contexts, coverage, limits, unresolved elements, each known omitted boundary
and whether upstream truncation leaves the omission inventory incomplete.

The pure `kgmaker.architecture_render.render_topology_markdown(document_or_t017_result)`
API uses the same scope and visible-evidence validation as Mermaid. It operates
on captured inputs. Source references remain in the captured provenance, while source
locations report `SOURCE_LOCATOR_UNAVAILABLE` and current source observation is
`NOT_CHECKED`. Use the explicit T018 explanation inputs for source observations.
The CLI keeps its usual strict partial exit 4 and publishes an explicit derived
view cache only after a successful exit-0 render and output. [Topology model](service-topology.md#markdown-report-t022)
and [test evidence](changes/195_renderTopologyMarkdown.md).

## Atomic topology export (T038)

```sh
kgmaker architecture export --root /repo --capture-snapshot topology-inputs.json --output reports/topology
kgmaker architecture export --root /repo --capture-snapshot topology-inputs.json --output reports/topology \
  --scope production --focus service:orders --max-nodes 50 --timeout 30 --cancel-file cancel-export
```

Supply the explicit [T016 capture](service-topology.md) as one JSON input.
The command validates and replays that capture, applies the existing topology
filters and publishes the complete T017 envelope as `view.json`. The same
generation contains `view.mmd` and `view.md`, which embeds the exact diagram.
The output receipt on stdout is the stored `manifest.json`, which identifies
one immutable generation. Read all three files through this manifest and
their recorded SHA-256 hashes. The manifest's `view_fingerprint` is the same
filtered document fingerprint used by the topology read command.

The capture carries its selected contexts. `--scope` asserts the captured
scope and `--filter-contexts` narrows the displayed selection. The command
also accepts `--focus`, `--direction`, `--max-hops`, `--max-nodes` and
`--relations`. A valid partial result may be published with exit 0. The
JSON envelope, diagram and report retain captured scope, original IDs,
provenance and omitted frontiers.

The verified publication platform is Linux with POSIX descriptor operations.
Choose a dedicated output directory inside the coordinator. Traversal,
symlinks and incompatible existing manifests are rejected. The command
reads the explicit input snapshot, checks its bytes and file identity through
publication, and uses read-only captured data to compute the view. A competing
write or changed input returns 3. A cancellation marker returns 130 before
publication. The cooperative deadline defaults to 30 seconds and returns 1
if exceeded before publication. Invalid paths, input or render errors return 2.
These failures preserve an existing active generation. A confirmed manifest
remains authoritative when its stdout receipt is interrupted. A repeated export
of the same active artifacts returns the existing manifest. Older generations
are retained for readers that already opened their manifests.

[Reproduction and checks](changes/216_publishArchitectureTopology.md).

## Historical validation checkpoint

Current1005b9f includes merged T014/T016/T017/T018/Common/T012/T013/W07/process
dependencies and exact CI. Owned architecture_cli, five CLI registration/dispatch
lines and34tests are exactabad/accepted2df. Current2597-case union equals the whole
acceptedfull set (2587PASS10allowedSKIP there); all302present runtime/test/fixture/
workflow files match that descendant, with no CLI exception remaining. This is
source/per-ID transfer, not a new full on this head. Independent current-pair
review remains a gate. T020/21formats are NOT in this JSON-only implementation
or acceptedfull. See [note99](changes/99_addArchitectureJsonCli.md).
