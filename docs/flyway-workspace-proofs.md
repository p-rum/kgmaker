# Flyway, local workspaces and scoped availability proofs

All commands are offline. No clone/pull, build, test, migration execution or DB
connection is performed. Source repositories and semantic/AS_IS artifacts are
read-only during feature analysis. `--root` is the coordination/output directory;
`--workspace` takes the path to a JSON manifest and selects only explicitly
declared checkout roots. To inspect one repository directly, use `--root`
or run the command in its directory. Missing checkouts
remain visible as coverage gaps, never evidence that business data does not exist.

## Flyway schema reconstruction

```bash
kgmaker schema inspect --root backend --target latest --format json
kgmaker schema diff --root backend --from 2 --to 10 --format json
kgmaker schema inspect --workspace kgmaker.workspace.json --repo backend --stream main --target latest
```

Explicit JSON configuration can be supplied using `--config`, and workspace
repositories can provide one `flyway` object or a list of independent stream
objects. Supported settings: database_id, stream_id, dialect=postgresql, locations,
target, default_schema, schemas, prefix, repeatable_prefix, baseline_prefix,
undo_prefix, separator, suffixes, placeholders, profile, mode, baseline_version,
initial_snapshot. Explicit settings override selected-profile and base config.
Properties, scoped scalar Spring YAML, Flyway TOML, literal Gradle assignments and
Flyway Maven-plugin XML are inspected without executing build scripts. Conflicting
settings, dynamic expressions, remote/JAR locations and missing roots are diagnostics.
Credentials are not extracted; model context redacts sensitive config lines.

If enumeration fails in an active local migration directory or a nested
directory, `schema inspect` and workspace publication return exit 3 with
`Unavailable Flyway migration location` and the repository-relative path.
Workspace publication preserves the prior graph and disk cache in both
explicit and implicit Flyway configurations. Restore access before retrying
the command. A readable empty directory is a valid empty input and a missing
or non-directory location produces `Missing migration location`.
[Local publication diagnostics](stage-content-cache.md#flyway-ownership) ·
[Change note](changes/264_guardActiveFlywayInventory.md).

If permissions prevent reading a selected migration file during inventory,
`schema inspect` returns exit 3 with the repository-relative file path.
Workspace `status` and `update` report the same diagnostic when Flyway
inventory encounters the permission error, for example under
`target/migrations` outside structural source inventory. A read failure in
workspace structural source inventory returns exit 1. Both failures
preserve the prior graph and disk cache.
[Local reader and publication behavior](stage-content-cache.md#flyway-ownership) ·
[Change record](changes/269_diagnoseUnreadableFlywayFile.md).

Versions use numeric dotted/underscore ordering with trailing-zero equivalence.
Equivalent duplicates within one migration kind/stream invalidate the plan.
Numeric gaps alone are not diagnosed as missing history. Repeatables follow
versioned migrations in description order for clean bootstrap. Current repeatable
contents are not silently applied to historical targets. Baseline-script mode uses
the latest applicable B script, then strictly newer V scripts; undo scripts never
participate in forward replay. Snapshot mode requires an explicit initial schema
JSON (`schema_version: 1`, `objects`) and baseline_version. A baseline marker is
not treated as a baseline migration script.

The lexer respects comments, quoted identifiers, strings and dollar-quoted bodies.
Replay supports explicit CREATE TABLE columns and constraints; ALTER add/drop/rename
column, rename table/schema/index, type/nullability/default; schemas, simple indexes,
sequences and simple SELECT-projection views. Unknown DDL, programmatic migrations,
callbacks, DO/function/trigger bodies and unsupported expressions make the stream
PARTIAL. A failed statement rolls back its model effects; other known statements
can still be inventoried. DML is a transformation/backfill operation, not current
populated-data evidence. Lifecycle tracks origin, last change, old names and drops;
only active objects enter the current graph. Quoted dots cannot collide with schema
qualification. Views and constraints have explicit source dependencies.

The read-only impact report can recheck an owned constraint after a raw-only
newline change to a previously evidenced `CREATE TABLE` or exact latest
`ALTER TABLE ... RENAME TO ...`. The captured migration SHA-256 must match
the historical structural hash. The existing dependency path and table
identity limit the recheck. `changed_sources` continues to use normalized
text. An original mismatch or a path outside the captured structural
inventory lacks the evidence required for this recheck.
[Impact command](stage-content-cache.md#selective-change-impact) · [Change note](changes/237_recheckRawFlywayOwnerChanges.md).

Ordinary local `scan`, `build` and `update` replay the captured plan.
Publication rechecks the plan and the captured migration bytes under the
graph store guard. Drift or an unavailable configuration for a prior local
replay returns exit 3 and preserves the previous graph. A syntax error or a
non-table value for `flyway` in `flyway.toml` also blocks an implicit
default-only fallback that would exclude a migration recorded in the prior
local replay outside the default location. A usable default-only plan may
still publish `PARTIAL`. Readable deactivation, explicit location selection
and stable partial replay remain supported.
[Change note](changes/241_guardLocalFlywayScanPublication.md).

The live graph for local `status`, `check`, `query`, entity impact and
`feature prepare` uses the ordinary local Flyway capture. Local `status` and
`query` first require a readable saved graph and return exit 1 if it is
missing or unreadable. A passing `check` requires the rendered views. It can omit an
unavailable optional configuration when no local Flyway replay is active
and the saved graph is absent or readable without evidence of an earlier
local replay. If an existing saved graph cannot be read or verified while the
optional configuration is unavailable, feature preparation stops before
creating a packet.
Local `status` and `check` report the path and return exit 2 when an optional
configuration path is rejected for active or previously captured Flyway, or
when the active migration directory is rejected or cannot be listed. A local feature packet with
active Flyway uses the same captured replay as its graph projection.
[Commands and diagnostics](stage-content-cache.md#flyway-ownership) ·
[Change record](changes/267_alignLocalFlywayReaders.md).

The local `hook-context` used by Copilot `sessionStart` shares those Flyway
publication checks. A skipped refresh preserves the last valid graph and
returns the hook response `{}`, a diagnostic on stderr and exit 0. The next
hook run can refresh once the inputs are stable. [Hook behavior](changes/245_guardFlywayHookPublication.md).

`ALTER TABLE ... DROP COLUMN` also retires exactly the active indexes known to
contain that column. Replay learns membership from `CREATE INDEX ... ON ...
(column [, column ...])` using the active table and column identities. It keeps
evidenced unrelated indexes and records the retired index in `history` with its
drop operation. A column, table or index rename preserves the existing binding.
An expression, partial index, `INCLUDE`, ordering, opclass or legacy snapshot
index on the same table can leave this dependency unknown. Replay rolls back the
entire drop statement and reports `PARTIAL` with the unresolved index name.
For example `CREATE INDEX ix ON customer(retired, id)` followed by
`ALTER TABLE customer DROP COLUMN retired` records `ix` as `DROPPED`.

After a local scan or a publishing local JVM or frontend inspection
without a manifest, `kgmaker impact --evidence-only` can report a saved index
when the supplied path to its owner's `CREATE TABLE` migration is confirmed
missing. The captured graph must establish both successful CREATE operations
in separate selected versioned migrations, one `contains_index` relation,
matching original source hashes, and the same schema and replay scope. This
optional graph evidence comes from a complete clean-install replay. The
read-only report retains `PARTIAL` coverage and identifies the original table
operation and the index declaration. [Impact command](stage-content-cache.md#selective-change-impact) · [Change 235](changes/235_preserveFlywayFrontendPublication.md).

Results are MIGRATION_DERIVED, never DEPLOYMENT_VERIFIED. COMPLETE means complete
within the supported offline declaration plan, not an actual deployed database.
Prefix checkpoints reuse unchanged parsed prefixes in Python API/diff runs; changing
old migrations, configuration or initial snapshot invalidates dependent prefixes.
Workspace repository caches persist in the coordination directory and avoid
reparsing unchanged repositories across CLI processes. Validation reads caches but
does not write them. Cache entries are versioned and content-integrity checked.

For an explicit `flyway` stream in a workspace manifest, the repository cache
key uses the captured migration plan and the raw SHA-256 of any active initial
snapshot. This includes selected inputs outside the ordinary source inventory.
On a rebuild, replay uses that plan and decodes and hashes the initial snapshot
from the same bytes. The captured-input checks return exit 3 on a mismatch
before cache or graph publication. A replay I/O error returns exit 1.
Final graph replacement retains its existing revision guard.
[Change note](changes/248_bindExplicitWorkspaceFlywayInputs.md).

The repository cache also binds an active local Flyway plan, whether the
default migration directory or repository configuration activates it. This
includes a local plan alongside an independent explicit workspace stream.
An edit outside the ordinary source inventory can therefore make `status`
return exit 2 for a stale graph. `update` replays the captured plan. A detected
input change during snapshot preparation returns exit 3 before cache publication.
Repositories without an active local replay retain their existing cache keys.
Entries written before implicit plans were bound require recomputation because
the old key can still refer to a removed migration. `status` leaves those entries
alone. A successful `scan` or `update` records replay-input validation in the
cache payload at the applicable key, allowing reuse on later runs.
[Implicit plan evidence](changes/249_bindImplicitWorkspaceFlywayInputs.md).

Prepublication tests covered edits to selected migration bytes and manifest
selection, plus removal of an empty selected location. The tested writes
returned exit 3 and preserved the previous graph revision. The active cache
key includes the captured plan diagnostics. In the tested multi-location
plans, a missing empty location produced the same partial replay in warm and
cold commands. Existing active keys are bypassed once during upgrade, and
already validated entries can remain at their original keys. Repositories
without active replay reuse their existing keys. `status --workspace` reads
without writing the cache or outputs.
[Publication evidence](changes/251_guardWorkspaceFlywayPublication.md).

Workspace publication performs one final ordinary source inventory before
replacing `graph.json`. It checks the declared checkout path and captured
directory identity around that read. It also checks the resolved manifest
target and physical file around hashing. An observed change or final read
failure returns exit 3 and restores the previous bytes of any generated view
already written and still owned by that publication. Rerun `update` after
the inputs stabilize.
[Ordinary source publication evidence](changes/254_guardWorkspaceSourcePublication.md).

Explicit Kotlin @Table/@Column mappings are compared with the selected schema for
missing fields, type, nullability and declared precision/scale. Unsupported Java
annotation layouts or implicit naming conventions remain unproven. Test INSERT
fixtures are checked against an unambiguous selected backend schema. Diagnostics
reference the test source, schema target and migration scope; no automatic fix occurs.

### Compare one later Flyway column-type change

Use two current local workspace manifests with the same workspace and repository
identity and the same explicit Flyway configuration except for its target.
For this example, both manifests select database `money`, stream `main`, schema
`public` and migration location `db` for repository `backend`. The before
manifest selects target `1` and the after manifest selects target `2`. Each
workspace needs a complete migration-derived replay and one matching current
production JVM build-import context for its target. Keep the module, source set,
persistence unit and persistence schema consistent.

Flyway numeric version rules bind the replay target to the selected migration.
An after target of `2.0` selects `V2__type.sql`. Use an after compiler context
explicitly captured for target `2.0`. The operation retains migration version
`2` in its evidence. A context captured for target `2` needs a new capture
before it can prove this comparison under the `2.0` manifest.

In the example, the replay adds only `db/V2__type.sql` at target `2`, after the
same earlier migrations. It contains one supported statement.

```sql
ALTER TABLE money ALTER COLUMN amount TYPE text;
```

```sh
kgmaker impact --workspace after/workspace.json --before-workspace before/workspace.json \
  --scope production --format json @backend/db/V2__type.sql
```

The report compares the schema fingerprints. When the same active physical
column and unchanged typed JPA attribute are bound on both sides, a compatible
old type and conflicting new type yield one `RECHECK`. In this example,
`public.money.amount` changes from `numeric(12,2)` to `text` against the Java
`BigDecimal` attribute `Money.amount`. Its evidence path links the precise
migration operation, the column identity and the persistent attribute. A
missing or mismatched context, ambiguous realm or unsupported change yields
an unresolved frontier. An identical supported capture has no change or affected
entries. An explicit HTTP mapping on the requested path takes precedence.

This comparison is read-only and `PARTIAL`. It uses captured compiler and
migration evidence. Runtime execution stays `NOT_OBSERVED`. Deployment and
payload compatibility stay `UNKNOWN`, and data availability is unassessed.
Multi-operation migrations and broader dependency traversal remain outside this
scope. [Change 390](changes/390_reportScopedFlywayTypeImpact.md).

## Workspace manifest

```json
{
  "schema_version": 1,
  "workspace_id": "exposure",
  "repositories": [
    {"id":"backend","role":"backend","path":"../backend","flyway":{"database_id":"client-db","stream_id":"main","target":"latest"}},
    {"id":"frontend","role":"frontend","path":"../frontend"},
    {"id":"tests","role":"automated-tests","path":"../tests"}
  ],
  "services": [{
    "id":"exposure-api","backend_repo":"backend","frontend_repos":["frontend"],"test_repos":["tests"],
    "contract":{"repo_id":"backend","path":"contracts/exposure.json"},
    "consumer_path_prefix":"/api","provider_path_prefix":""
  }]
}
```

Paths are relative to the manifest. Duplicate IDs, overlapping or symlink roots
and invalid references are rejected. Optional repository revision and expected_remote
checks never switch branches or fetch remote state. Globally qualified IDs are
`repo:<escaped-repo>:<escaped-local-ID>`; source keys are `@repo/path`, while citations
carry explicit repo_id and the repository-relative path. Original single-root IDs
are unchanged. Preparation compares inventories before/after reading and refuses
a mixed snapshot. Adding/removing a checkout or editing the manifest invalidates
the workspace baseline. Release/deployment compatibility remains unknown without
explicit release mapping; no deployment is inferred from matching names or paths.

An optional `release_mapping` is a schema-v1, content-bound contract:

```json
{
  "release_mapping": {
    "schema_version": 1,
    "mappings": [{
      "id": "shared-to-backend",
      "producer": {
        "repo_id": "shared",
        "manifest_path": ".kgmaker/builds/shared-release/manifest.json",
        "context_id": "shared:main"
      },
      "consumer": {
        "repo_id": "backend",
        "context_id": "compiler-context-id"
      },
      "output_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    }]
  }
}
```

The manifest path is relative to the producer checkout. `kgmaker scan
--workspace kgmaker.workspace.json --root coordinator` validates the complete
BuildManifest, its execution-bound output and the consumer compiler snapshot
without starting a build or worker. Exactly one regular-file output and one
regular-file ordered classpath entry must have the declared hash. Directory
artifacts are rejected because the existing JVM directory hash covers compiled
classes rather than every resource byte. Missing, stale, conflicting, duplicate
or unsupported-kind matches stay `PARTIAL` with a `RELEASE_*` diagnostic and
create no `supplies_classpath` edge. GAV, artifact filename and class name are ignored.
This proves byte identity for the analyzed producer/consumer contexts; it does
not prove that either release is deployed.

scan/build/update/status/query/impact/docs and all feature subcommands accept
`--workspace`. Workspace graph writes go only to the coordinator. Workspace docs
renders the federated graph; Confluence checks remain per-repository. Feature
commands retain the workspace binding of their packet and reject a different
manifest supplied later. Plain query never includes proposal nodes.

Before replacing the authoritative graph, a workspace write checks Flyway
contents and then the checkout source inventories. It rechecks metadata
observed for the manifest, checkout routes and selected Flyway inputs.
When a migration directory changes, it checks the entries that the active
plans may use. An ordinary file outside those plans can be added in an
existing or a new nested directory during the write. An observed input change returns exit 3 and preserves the prior graph revision
and view bytes. Retry the original command after the inputs settle.
[Publication scope](stage-content-cache.md#workspace-publication) ·
[Change note](changes/268_guardWorkspaceFinalPublication.md).

After the last checkout's ordinary inventory read, the coordinator
revalidates metadata observed in all checkouts. On drift it uses the
existing inventory rules, rereading changed and new candidates in the
affected checkout. A single additional conditional pass covers changes
that overlap this read. The final metadata comparison can confirm the
lexically eligible names in changed directories before a final metadata
check across all checkouts. A changed input or a need for more reads returns exit 3 and
preserves the previous graph revision and views.
[Publication scope](stage-content-cache.md#workspace-publication) ·
[Change note](changes/271_guardWorkspaceCheckoutSourceSweep.md).

For a stable edit that changes evidenced Flyway graph data in a declared
repository, `status` returns exit 2 without writing the disk cache. Run
`update` to refresh the affected repository and reuse eligible caches of
independent repositories.

```bash
kgmaker status --workspace ./kgmaker.workspace.json --root ./coordinator
kgmaker update --workspace ./kgmaker.workspace.json --root ./coordinator
```

Supported cross-repo linkage is deliberately narrow: OpenAPI JSON response fields,
literal GET fetch/axios/request calls under explicit service and prefix mappings,
single-response JSX field displays with literal data-testid, Playwright declarations
and field assertions, JUnit/REST-Assured HTTP/body patterns, and imported helpers.
Field/display/assertion mappings are INFERRED unless explicit extraction proves
the relationship. Multiple service candidates, unsupported fetch options, dynamic
selectors and complex mappings are unresolved. Literal/comment examples do not
become calls. A request-only test is relevant but is not field assertion coverage.
No static test node implies runtime PASS or sufficient business-rule coverage.

Optional `generated_clients` service entries have repo_id, path, metadata_path and
consumers. The cited generation metadata must contain an exact source_contract
`{repo_id,path,sha256}` and generated_files list. A stale contract hash breaks the
link. Generated code is not independent evidence of the original contract.

## Positive availability proofs

InputRequirement optionally contains `availability_proof`. Its result must match
the deterministic checker exactly, including usability and verification_scope.
No LLM confidence, DTO declaration, schema existence or fuzzy search proves data
availability. Version 1 implements three explicit proof categories:

| Kind | Required evidence | Result |
|---|---|---|
| OBSERVED_VALUE_PATH | Fresh supplied populated observation, fully EXTRACTED value path, current source hashes, approved exact business mapping | AVAILABLE/FIT if metadata/type/freshness and dependencies are supported; otherwise PARTIAL/UNASSESSED or rejected |
| CLOSED_CONTRACT_ABSENCE | Validated JSON-pointer citation to a closed object schema, absent property | CONFIRMED_MISSING only in that exact contract version/pointer |
| APPROVED_MISSING | Explicit approved structured decision with input ID and exact limited scope, human-decision citation | CONFIRMED_MISSING only in the declared decision scope |

Observation proof fields: kind, source_entity_id, target_entity_id,
observation_evidence_id, mapping_decision_id. The target must be a source_id of the
input. Evidence must be cited by that input. Its JSON-pointer value is an object:

```json
{
  "schema_version":1,"kind":"SUPPLIED_DATA_OBSERVATION",
  "entity_id":"data_field:Account.kt:Account.balance",
  "scope":"sandbox / explicitly supplied dataset only","value":100.0,
  "key_values":{"accountId":1},
  "source_hashes":{"Account.kt":"actual-current-byte-sha256"},
  "collected_at":"2026-10-12T07:00:00Z","max_age_seconds":3600,
  "metadata":{"definition":"...","data_type":"Double","freshness":"PT1H"}
}
```

The metadata object uses InputRequirement's explicit metadata contract. AVAILABLE
requires every required metadata value to be known and matched, a compatible
parsed/runtime type and supported ISO PT hours/minutes/seconds freshness. Omitted
metadata yields PARTIAL; contradictions are rejected. max_age_seconds cannot weaken
the requested freshness. Explicit required identifier keys must have populated
key_values. Supported nonnegative/positive/nonempty quality rules are checked
against the value; arbitrary free-text quality policies remain partial.
All value-path source hashes must match current packet
sources. Additional unobserved calculation dependencies prevent AVAILABLE.
The observation is supplied evidence, **not independently authenticated production
data or a deployment snapshot**. Its collection/source scope is part of the claim.

Business approval uses the existing revise workflow. The approved answer is JSON:
`{"input_id":"...","entity_id":"...","metadata":{all exact requested metadata}}`.
It must match the input definition; a bare “yes”, unapproved answer or different
mapping is insufficient. Approval remains declared provenance, not authenticated
identity. Expired observations are STALE even without source changes; historical
reports clearly label prior availability as invalid for the present.

Contract absence proof fields: kind, evidence_id, field. The cited object must have
additionalProperties=false and an explicit properties object. Approved missing
proof fields: kind, decision_id, scope; answer JSON is
`{"input_id":"...","scope":"...","confirmed_missing":true}`. Neither category
proves missing data throughout an organization.

DataRequirementSet may provide `evidence_references` (id/path/location/quote or
value, plus repo_id for workspace). The command computes hashes and delegates
citations to the usual validator. Inputs can carry availability_proof but not a
chosen availability result. `data-check` classifies supported proofs, leaves
unsupported claims UNKNOWN/pending and separates confirmed scoped delivery gaps
from business ambiguities and tool coverage. Normal validate/apply/report still
owns lifecycle, receipts and proposal isolation.

## Verified coverage and boundaries

Offline tests use three synthetic Git checkout directories (no network), manually
specified V1/V2/V10 schema expectations, matching path/name collision fixtures,
frontend display/assertion syntax inventories and stale SQL fixtures. Compiler-bound
backend→frontend value consumers require the explicit inspection and generation
provenance described in [change125](changes/125_backendFrontendValueFlow.md) and
[the value-flow workflow](backend-frontend-value-flow.md); SOURCE_ONLY field-name
matches do not establish those paths. They cover fake
citations/mapping approvals, incomplete metadata, stale observations and source
drift, cache reuse, coherent snapshot rejection, scoped absence, and single-root
compatibility. There is no claim of complete SQL grammar, full TypeScript/JVM
interprocedural analysis, arbitrary UI frameworks, runtime instrumentation,
automatic business equivalence or live deployment verification.

Flyway references verified during implementation:
- https://documentation.red-gate.com/flyway/flyway-concepts/migrations/versioned-migrations
- https://documentation.red-gate.com/flyway/flyway-concepts/migrations/repeatable-migrations
- https://documentation.red-gate.com/flyway/flyway-concepts/migrations/baseline-migrations
