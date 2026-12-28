# Inspection cache and change impact

<a id="použití"></a>

## Read the stage result

Repeat inspection against the same target and toolchain. The PATH and locale
examples assume local POSIX tools and ASCII paths.

```bash
kgmaker inspect code --root ./service --repo-id service --module core --source-set main --scope production
kgmaker inspect code --root ./service --repo-id service --module core --source-set main --scope production
kgmaker inspect frontend --root ./ui --repo-id ui --module app --source-set main --scope production --tsconfig tsconfig.json

PATH="./tools:$PATH" kgmaker inspect frontend --root ./ui --tsconfig tsconfig.json

LC_ALL=C kgmaker inspect code --root ./service
```

Inspect `cache.version` (extraction-stages-1) and `cache.stages`. A saved
candidate does not guarantee replay. Explicit inspection still performs worker
handshake, analysis and projection. BYPASS reasons include UNVERIFIED_REPLAY,
INCOMPLETE_INPUT_CLOSURE and CACHE_SIZE_LIMIT. An incomplete closure still
requires live validation. See [cache costs](changes/262_skipDiscardedCacheWork.md).

<a id="klíč-a-kontrola-odvozených-údajů"></a>

<a id="store-kompatibilita-a-limity"></a>

## Inputs and publication

The key binds the actual root, repository, module, source set, variant, scope,
configuration, selected build and source inputs, discovery results, classpath,
bytecode, worker distribution, launcher, platform, extractor code and upstream
results. Display names alone cannot authorize reuse. JVM inputs include ct.sym
and locale settings. Linux checks include launcher configuration, observed native
libraries and loader environment. A change during inspection can return STALE
(exit 3). See [launcher checks](changes/252_bindJvmLaunchConfiguration.md) and
[verification library](changes/257_bindLinuxJdkVerifyLibrary.md).

TypeScript inspection captures its launcher inputs before the worker handshake
and project preflight. If a later observation differs, the command returns
`STALE` (exit 3). The Linux fixture changes `LD_LIBRARY_PATH` after the project
response and confirms that analysis never starts and the previous graph and
views are preserved. [Change 348](changes/348_guardTypeScriptPreflightLaunch.md).

<a id="lokální-zápis-grafu"></a>

### Local graph publication

Scan and update check source snapshots before writing. A concurrent change can
invalidate publication. Before commit, the publisher verifies producer content
hashes and finishes the pass by checking the input metadata and workbook
inventory. The external Confluence export check applies this to pages,
attachments and the approval sidecar, including missing referenced files.
Inspect status and resolve the input problem before retrying. Keep the last
valid graph for diagnosis.

For catchable publication interruptions, the replacement temporary file's
identity is tracked before its rename. This also covers cancellation delivered
just after a successful rename, before control returns to Python. The previous
graph and generated views are restored when the failed publication still owns
the replaced files; an independently changed destination is not overwritten.
The optimistic publisher now compares the exact saved graph SHA-256 as well as
its file observation. An unreadable or concurrently changed generation is not
a valid content-bound revision; timestamps are never a substitute. The existing
query metadata witness still separately verifies exact bytes. Local classification,
semantic bytes, discovered workbooks and captured export inputs are rechecked
with the candidate and before final publication. Workspace cache keys include
an updated producer-input witness; existing old-key cache entries are not
silently reused, and a valid earlier-key cache may survive a later abort.

### Process interruption and explicit recovery

The existing `.kgmaker/graph.json` is the only authoritative graph commit and
manifest. Evidence and reverse-dependency indexes are derived from that same
loaded JSON generation; they do not have a second independent commit pointer.
An internal pure ChangePlan binds the prior raw generation SHA, captured source
snapshot and producer observations, candidate content, changed sources, revoked
proofs, dirty assertions, qualified lookup/incoming/receipt reasons and PARTIAL
coverage. The shared store validates the candidate and base before applying it.
The public historical dependency report and workspace cache-reuse metadata
retain their existing roles; the diagnostic plan is staged in the journal, not
new current facts, a public graph schema migration or a selective parser.

On supported local filesystems, cooperating publishers share a stable
`.kgmaker/workflow/graph-publication.guard` file: POSIX uses non-blocking `flock`,
Windows uses a non-blocking byte-range lock. Unsupported/unavailable locking
fails closed. The guard file is intentionally retained even after a first
aborted publication: unlinking the coordination inode could split concurrent
publishers. Its presence does not indicate an active writer. The separate
`graph-publication.lock` marker is the read/recovery boundary. Before replacing
outputs, a graph writer records a versioned checksum-protected journal of owned
staged files, backups, exact before/after content and identity, and the graph as
last commit point. An abrupt process exit releases the kernel lock but leaves
that marker and owned staging for recovery. A cooperating explicit next graph
publisher under the same kernel lock restores the prior side outputs when the
graph did not commit, or preserves the committed candidate when it did; then
it evaluates its own expected generation. Loaded graph readers are not staging
cleanup targets. Unknown unregistered debris is not deleted by guessing names.

Raw generated Markdown, Mermaid and Confluence compatibility files can be
partially replaced during an active/interrupted publication. They are derived
outputs, not a second authoritative graph generation. `query` and `check`
refuse the interrupted state rather than advertise current derived results;
feature snapshots omit the conflicted documentation index with an explicit
limitation. Graph-only evidence reports use one atomic graph generation and
identify its raw SHA. Read-only commands do not repair state. Explicit `docs`
writers share arbitration but are not an independent graph recovery mechanism.

A writer can publish tentative views and roll back entirely during a single
read. `check` observes both view identities around the comparison and returns
3 if a replacement would otherwise appear current. A completed
`scan --no-docs` may advance the graph alone while the check finishes
against its captured graph and unchanged views. Feature analysis also
observes the index entry around the read and rejects a transient replacement
even when the graph revision is unchanged.

After an interrupted graph publication, retry the same explicit graph command;
for a Confluence graph capture, include the originally authorized report and
export options, for example:

```bash
kgmaker scan --root ./service --confluence-dir ../export --confluence-report ../confluence-report.md
```

If a marker is unrecognized (including a legacy or non-graph interruption), a
required backup/output is unavailable or independently edited, or a recovery
path is no longer authorized, the writer refuses without guessing an old/new
state. Preserve the journal and files for local diagnosis; do not delete the
marker or stable guard merely to force a retry. A machine-only `--no-docs`
update does not touch an invalid unused view, but cannot recover through an
unsafe view named by an older interrupted transaction.

If another writer changes a prepared side output during a caught interruption,
rollback preserves that edit and keeps the journal and remaining staging files,
even if the transaction has yet to replace that output. Derived reads stay blocked. Check the original and edited versions
locally. After the owner restores the prior content and permissions, the same
explicit publication can reconcile the recorded generation and retry.
An unrecognized edit cannot trigger automatic restoration over that edit.

The contract is local process interruption and ordinary cooperating publishers
on filesystems honoring the stated lock and same-directory replacement
semantics. It is not a universal network-filesystem, power-loss, hostile-root,
concurrent-old-version or arbitrary external-edit guarantee; integrity hashes
are not authentication. Staged bytes are flushed, but directory/power-loss
atomicity across distinct side destinations is not claimed. A non-graph
standalone documentation or feature transaction has its own existing caught
failure rollback and is not interpreted as a graph recovery journal.

```bash
kgmaker status --root ./service
kgmaker check --root ./service
```

## Validated local query reads

An explicit full local `scan --no-docs` can publish an optional private
`validated_source_read` witness in the existing authoritative graph JSON. It
binds one stable SOURCE_ONLY projection to the scanner's selected bounded raw
source bytes (including readable non-UTF8 omissions), normalized graph file
inventory, classifier, local configuration, engine/interpreter identity and
graph schema/content. It does not change the public graph model or logical
identity. Its graph checksum omits only the nonsemantic capture timestamp;
the full raw file is still checked for generation stability. Other graph
publishers do not inherit the witness. A reader verifies
the current selected membership and hashes every admitted byte, checks the
generation and in-request observations after ranking/rendering, and only then
prints results. Size and mtime are not persisted equality shortcuts. Reads
do not refresh or publish the graph, and a race retries once before returning
exit 3 with a refresh instruction and no ranked output.
The result describes the verified consistency point, not a filesystem lock
held indefinitely; edits after that point need another read.

On schema v2 or v3, `kgmaker graph migrate` preserves an existing read
witness along with the graph. The command checks the publication generation
before returning. See [graph migration](cli-reference.md#graph).

```bash
kgmaker scan --root ./service --no-docs
kgmaker query --root ./service KafkaTemplate --limit 6 --read-timings
```

Normal stdout retains the same ordered matches, scores and provenance as the
fresh full producer. The optional stderr JSON uses version `source-read-1`,
`paths` (including `VALIDATED_SOURCE_READ`, `FULL_EXTRACTION:<reason>`,
`RACE_RETRY` and `STALE`), `full_extractions` (top-level full graph producer
invocations), and `seconds` by stage (inventory, hashing, graph load, ranking,
rendering, configuration, toolchain and any full extraction/compiler validation).
An unchanged warm read never calls the graph extractor, workbook/template
producers or inspection stages. It still reads current source bytes and can
enrich already-ranked test suggestions with bounded source-framework evidence.

An absent, malformed or mismatched witness, changed input, unsupported or
unavailable input closure, compiler/semantic/workbook/active Flyway layer,
or non-local query uses the respective conservative reader or its explicit
input diagnostic. Compiler validation can itself run scoped source extraction
on that full path; it does not launch an inspection/build worker. Status,
check, impact, workspace and feature readers retain their individual freshness
contracts. The private unkeyed digest detects accidental drift and corruption
in a trusted local publication; it is not authentication of an adversarially
rewritten store, compiler evidence or cached stage payload. It does not change
the `UNVERIFIED_REPLAY` policy of issue #116 / PR #118. Selective writes and
the complete W06 benchmark/scorer remain separate work packages.

<a id="historická-změna-jvm-zdrojů"></a>

<a id="historické-důvody-volání-jvm"></a>

### Historical JVM changes

A refreshed local graph can retain changed or deleted source paths from an older
compiler context. A historical caller needs rechecking against the selected current
context. A historical diagnostic cannot establish a current call.
[Source drift](changes/276_preserveHistoricalJvmSourceDrift.md) ·
[Caller checks](changes/279_preserveHistoricalJvmCallerRechecks.md)

<a id="místní-čtení-s-volitelnou-konfigurací-flyway"></a>

<a id="historické-důvody-vlastněných-omezení-flyway"></a>

<a id="nedostupný-migrační-adresář-flyway"></a>

<a id="nečitelný-migrační-soubor-flyway"></a>

### Flyway ownership

An unchanged declaration can need RECHECK when the migration creating its table
changes. Confirm that the complete replay still establishes both owner and
constraint. Unreadable migration files, inaccessible directories and configuration
changes require fresh validation. Never treat a failed read as proof of absence.
Check explicit and implicit workspace inputs as well as local sources.
[Ownership](changes/282_preserveHistoricalFlywayOwnerRechecks.md) ·
[Local publication](changes/241_guardLocalFlywayScanPublication.md)

<a id="závěrečná-kontrola-zápisu-workspace"></a>

### Workspace publication

Recheck captured sources and migration inputs across repositories before writing.
A changed input invalidates the combined result. Resolve the drift and repeat the
operation with the same workspace selection. See [workspace proofs](flyway-workspace-proofs.md),
[explicit inputs](changes/248_bindExplicitWorkspaceFlywayInputs.md),
[implicit inputs](changes/249_bindImplicitWorkspaceFlywayInputs.md) and
[source validation](changes/254_guardWorkspaceSourcePublication.md).

<a id="selektivní-dopad-změn"></a>

## Selective change impact

Use evidence-only impact to inspect stored dependencies without rebuilding.
Supply repository-relative paths. Distinguish a direct change from downstream
rechecks and unsupported dependencies.

```bash
kgmaker impact --root ./service --evidence-only --format json \
  src/main/java/Api.java src/main/resources/db/migration/V1__schema.sql openapi.json
```

For a composite foreign key, inspect each local member as well as the owning
migration. Keep the distinction between schema evidence and live data.

```sh
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V2__second_local.sql
```

### Generation-bound local invalidation

Local `scan`, `build`, `update`, hook-context refresh and explicit JVM/frontend
inspection qualify the previous local generation against the captured candidate
before publishing. The existing source, compiler and Flyway final guards remain
authoritative. The same positive reverse-index witnesses used by evidence-only
impact identify historical compiler caller proofs to withdraw, schema and
OpenAPI projections to recheck, and exact applied feature conclusions whose
cited raw bytes changed. Complete applied local negative search inventories
provide a separate membership witness (see below). Captured unresolved
compiler requests contribute separately bounded historical recheck reasons.
Confirmed absence, separately observed local receipt inputs (including
unchanged cited inputs), and captured negative inventory membership and bytes
are checked again at the final publication boundary. An unavailable or
excluded input is not evidence of deletion. A conflicting or drifting candidate
fails without replacing the previous graph and views.

`impact --evidence-only --format json FILE` still reports current observations
for the requested file paths. When present, `last_publication` is **the previous
historical publication event**, not another set of current impact rows or a claim
that the event's published fingerprint is the current graph. The event is
stored in the same atomic graph JSON transaction as its replacement. It includes:

- `previous_graph_sha256`, the exact former saved graph bytes hash;
- `published_graph_fingerprint`, the event's logical replacement graph identity;
- `changed_sources`, normalized differences of previously captured graph files,
  and `source_observations`, admitted raw observations and known former raw
  hashes (including CRLF-only changes). A negative scope addition has no
  fabricated former hash; its new raw hash is recorded even if there is no
  previously captured graph file;
- `affected`, the exact historical reasons and publication outcomes
  (`WITHDRAWN_HISTORICAL_PROOF`, `REPROJECTED`, `REMOVED_FROM_PROJECTION`,
  `STALE_RECEIPT_INPUT`), `coverage: PARTIAL`, and boundary diagnostics;
- `record_sha256`, an integrity checksum of the record, not an authenticity proof.

An unchanged retry or a later graph write without a new captured transition
may retain the earlier historical event. Current stale receipt-input reasons
can accompany a new technical transition; not every such receipt became stale
in that transition. Applied analysis receipts remain unchanged; no preserved
receipt is thereby certified current. History qualifies the captured receipt
set; a new or revised receipt published concurrently after that capture is
outside the event and remains subject to live validation. Selective feature
revision and cross-store recovery are separate work. The graph's ordinary
logical identity, rendering and old graph schema readers do not depend on the
optional historical
record. An optional record with invalid required field/row shapes or integrity
checksum is ignored; heterogeneous schema witness details are retained.

This is selective **evidence** invalidation, not a new selective parser
or compiler. The ordinary structural replay still runs. A captured context
whose inputs change must retire all old authority belonging to it, even where
only some callers have exact reverse-index reasons. Independent content-verified
contexts retain their facts; source-only name matches never become compiler
proof. Schema evidence does not establish live database availability. Contract
projection does not imply compatibility. Uncaptured edges, cross-workspace
dependency qualification, selective feature revision, general cross-store
recovery and unsupported compiler configurations remain separate boundaries.

### Filesystem mutation equivalence

The source-only `update` and clean `scan` paths use the same structural scanner.
Canonical facts, evidence identities, counts and diagnostics can be compared
between independent targets after caller edits, file addition, deletion,
movement, case changes, import collisions and content changes with restored
timestamps. A missing or ambiguous import remains a diagnostic, not a resolved
execution fact. The normal structural stage runs for all selected sources;
this comparison does not imply selective parsing or a performance speedup.

Explicit compiler snapshots carry selected input and classification identities.
An offline update retires stale compiler authority without running a worker;
independent, still-valid compiler stages and evidence can survive a local edit.
The offline source partition and retained compiler partition are checked
separately, because a new explicit inspection can strengthen source-set
classification or produce a new content-addressed compiler context. Compiler
snapshots binding absolute inputs are compared in separate disposable trees
run sequentially at the same target path, preserving proof IDs and all public
provenance. A fresh explicit capture of the same selected scopes is the cold
oracle; an offline update must not claim that it already performed one.

Receipt-bound positive and negative recheck reasons remain historical rather
than active graph facts. Compare current feature status and exact affected
receipts between the twins; a clean scan without a prior graph cannot reproduce
the prior technical transition. Invalid optional history cannot add evidence.
See [source and compiler equivalence tests](../tests/test_incremental_equivalence.py)
and [receipt and cancellation tests](../tests/test_reverse_dependency_index.py).

### Historical unresolved compiler requests

The same local historical report can emit `COMPILER_LOOKUP / RECHECK` for an
earlier unresolved request in a content-verified raw JVM or scoped TypeScript
capture. A reason binds the exact caller/site, raw caller SHA-256, prior
declaration and unresolved-boundary evidence, resolver realm and conditions
fingerprint. The native worker may record an attributed Javac owner/member/
erased-argument request or a TypeScript relative named-import module/export
request. Missing owners and unsupported expressions do not invent a key.

A captured input edit/deletion, admitted new ordinary Java/Kotlin source in
the selected captured scope, captured TypeScript absent file probe or
directory membership addition, or confined recorded classpath file change
can cause a conservative context recheck. The observed input is not proof
that the file supplies a symbol. Prior positive same-context incoming callers
are followed via the existing reverse index. The target of 50,000 reason
pairs per capture (at least one per captured caller when needed) and maximum
64 triggering paths limit the cross-product; truncation is an explicit
PARTIAL boundary. An unknown prior raw source hash is never fabricated.
Unattributed requests, incomplete/legacy captures, unsupported toolchains,
classpath directories and external artifacts do not gain exact negative
file witnesses; ordinary compiler context replay remains authoritative.

The shared source publication and final guard withdraw affected historical
proof, preserve independently verified contexts and fail without replacing
the previous graph if admitted bytes drift. Reads do not write, run a worker
or execute a build. Only explicit inspection re-resolves the current call.
The compiler recheck is independent of the applied feature membership
witness below.

### Explicit mapped workspace contract requests

A workspace snapshot can project a static literal HTTP request under a
unique explicit service/prefix map to the declared method/path in the
inventoried OpenAPI 3 JSON contract. A `contract_lookup` node/edge binds
manifest, consumer and contract raw hashes; DECLARED is a syntax candidate,
NOT_DECLARED_IN_CONTRACT is UNRESOLVED. Ambiguous applicable prefixes or
duplicate normalized endpoint keys cannot yield a positive service link;
templated, dynamic, malformed or unsupported contract inputs and requests
remain unknown. No runtime, release deployment, compatibility or arbitrary
cross-repository symbol proof is implied.

With unchanged consumer bytes and unchanged service declaration, a mapped
contract byte change can store a `CONTRACT_LOOKUP / RECHECK` historical row
with the prior lookup and current DECLARED/NOT_DECLARED_IN_CONTRACT/UNKNOWN
state in the coordinator's existing atomic `dependency_publication` metadata.
Missing replacement contract bytes or a changed service manifest provide no
continuous exact witness. The normal workspace input/final guard and
expected revision still control publication; existing release-byte mapping
checks are unchanged. Workspace `--evidence-only` is not a new supported
CLI mode.

### Complete local negative lookup membership

A local applied feature input with `availability: NOT_FOUND_IN_SCOPE` records
the fingerprint of the searched source manifest. The same receipt reader used
for positive file citations checks the immutable candidate/packet/revision
binding. A negative scope is admitted only when the exact manifest digest
matches the search fingerprint, coverage lists all and only the included
supported manifest paths with no omitted or unsupported sources, the ordinary
inventory policy is applicable, and conclusion identities and packet graph
selection are unambiguous. Non-policy exclusions, missing/corrupt receipts,
legacy or incomplete bindings and workspace packets do not supply a negative
scope. A valid `UNKNOWN` input is not a negative lookup.

When a supported file admitted by ordinary feature inventory policy was absent
from that historical manifest, evidence-only impact for that path emits
`FEATURE_CONCLUSION / STALE`. Its `NEGATIVE_SCOPE_ADDITION` reason gives the
analysis/revision, packet ID, conclusion ID, search fingerprint, packet graph
selection, explicit verification scope, new path and raw SHA-256. There is no
old file hash, positive evidence ID or provider resolution. A source with no
matching symbol or an ambiguous new provider can still invalidate the old
search. The packet graph selection scopes the graph projection, not the
full-root inventory fingerprint; free-text verification scope is not parsed
into a new file filter. Hidden/sensitive, generated and unsupported artifacts
that are not admitted supported sources do not create scope-addition reasons.

The write gate observes the same strict source inventory when a complete
negative scope is present, even if there are no additions yet. It rechecks
inventory membership and bytes around the ordinary final guard. Late source
additions or content drift reject the write without replacing the prior graph,
views or analysis receipt. The history record remains outside the graph's
logical fingerprint and supports the existing graph v1/v2/v3 without
migration. `changed_sources` continues to mean normalized differences of
previously captured graph paths; the new member is recorded in its reason and
`source_observations`. The current evidence-only report is limited to requested
paths; the local source publication qualifies all admitted additions.

No input becomes AVAILABLE, no applied receipt is rewritten, and no caller
is promoted to a compiler-resolved relationship by this reason. Existing
file edits/deletions without a captured positive citation are not this
source-addition mechanism; normal global feature freshness still applies.
An unavailable inventory yields a partial diagnostic on read or aborts
qualification before write. New or revised concurrent receipts outside the
captured receipt set remain the responsibility of live feature validation.

See [local members](changes/291_indexLocalForeignKeyMembers.md) and
[reverse indexes](changes/145_buildReverseDependencyIndexes.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/stage-content-cache.md)
