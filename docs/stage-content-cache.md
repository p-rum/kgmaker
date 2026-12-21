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

<a id="lokální-zápis-grafu"></a>

### Local graph publication

Scan and update check source snapshots before writing. A concurrent change can
invalidate publication. Inspect status and resolve the input problem before
retrying. Keep the last valid graph for diagnosis.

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
cited raw bytes changed. Confirmed absence and separately observed local receipt
inputs (including unchanged cited inputs) are checked again at the final
publication boundary. An unavailable or
excluded input is not evidence of deletion. A conflicting or drifting candidate
fails without replacing the previous graph and views.

`impact --evidence-only --format json FILE` still reports current observations
for the requested file paths. When present, `last_publication` is **the previous
positive publication event**, not another set of current impact rows or a claim
that the event's published fingerprint is the current graph. The event is
stored in the same atomic graph JSON transaction as its replacement. It includes:

- `previous_graph_sha256`, the exact former saved graph bytes hash;
- `published_graph_fingerprint`, the event's logical replacement graph identity;
- `changed_sources`, normalized file differences, and `source_observations`,
  admitted raw observations and former raw hashes (including CRLF-only changes);
- `affected`, the exact historical reasons and publication outcomes
  (`WITHDRAWN_HISTORICAL_PROOF`, `REPROJECTED`, `REMOVED_FROM_PROJECTION`,
  `STALE_RECEIPT_INPUT`), `coverage: PARTIAL`, and boundary diagnostics;
- `record_sha256`, an integrity checksum of the record, not an authenticity proof.

An unchanged retry or a later graph write without a new positive transition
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

This is selective positive **evidence** invalidation, not a new selective parser
or compiler. The ordinary structural replay still runs. A captured context
whose inputs change must retire all old authority belonging to it, even where
only some callers have exact reverse-index reasons. Independent content-verified
contexts retain their facts; source-only name matches never become compiler
proof. Schema evidence does not establish live database availability. Contract
projection does not imply compatibility. Negative lookups, uncaptured edges,
cross-workspace dependency qualification, selective feature revision, cold/warm
parity and recovery are separate work packages or unsupported boundaries.

See [local members](changes/291_indexLocalForeignKeyMembers.md) and
[reverse indexes](changes/145_buildReverseDependencyIndexes.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/stage-content-cache.md)
