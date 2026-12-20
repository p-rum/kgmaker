# T003-S07-W07 — Cross service contract mapping

- Work package ID: `T003-S07-W07`
- Milestone: `T003-S07`
- Revision: 2
- Date: 2026-11-05
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Revision 2 baseline: main `deb3691c23de19064a9e9c0484cf6a62ab295592` and approved draft stack T013 `f43c9e08096887ca216df4a4d1ebceee1ca0e98e` including T012 `8f76e5e` and common context roles `a65c195`. Verify full readiness separately. T014 consumes W07 downstream.
- Depends on: T003-S03-W05, T003-S07-W04 and T003-S07-W06; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC07`.

## Goal

Connect HTTP and Kafka services through explicit service, contract and release mappings only.

## Scope and contracts

- Primary files: `src/kgmaker/workspace.py, src/kgmaker/domain.py, src/kgmaker/dataflow.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. multiple contract versions and identical URLs in distinct service realms.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: multiple contract versions and identical URLs in distinct service realms.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S07-W07-AC01:** Require compatible explicit mapping for remote transitions and keep them distinct from JVM calls.
- **T003-S07-W07-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S07-W07-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S07-W07-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s07-07-cross-service-contract-mapping`.
- Open a separate PR against the verified target. Link this file, `T003-S07`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.

## Revision 2 — remote contract mapping specification

Retain AC01–04 and reuse S03-W05, S07-W04 and S07-W06 producers with the explicit
T012/T013 stack. Exclude T014 projection, payload resolution and runtime discovery.

### Manifest

Keep release_mapping v1 for build output to classpath content. It does not assert
API or deployment compatibility. Optional remote_mapping accepts exactly
schema_version 1 and bounded releases, compatibilities and mappings lists.
Reject unknown keys, duplicate IDs and invalid types, references or enum values.

- Each release contains exactly id, service_id, interface_id, context_id, scope,
  release and contract. Require an existing service, variant, selected qualified
  context and concrete supported scope excluding all. Contract contains repo_id,
  path, lowercase raw sha256 and pointer. Match HTTP to the T013 operation_pointer.
  Kafka accepts the empty root pointer or an already captured schema reference.
  Never resolve new external $ref values. Releases are nonsecret declarations.
- Each compatibility contains id, source_release_id, target_release_id and
  assertion. Version 1 accepts DECLARED_OPERATION_COMPATIBILITY only. Bind both
  complete release records directionally. No wildcards, semver ranges or general
  payload equivalence.
- Each mapping contains id, transport, source_release_id, target_release_id and
  compatibility_id. Accept HTTP or KAFKA. A null compatibility_id requires exact
  contract SHA, pointer and release selector equality. Differences require an
  explicit compatibility for the exact ordered pair. URLs, hosts, DTO names,
  short types, coordinates, filenames and candidate order cannot substitute.

HTTP connects CONSUMER to PROVIDED or PROVIDER. Kafka connects PRODUCER to
CONSUMER. Require distinct explicit service realms and preserve all candidates.

### Capture and resolution

`capture_remote_mapping_inputs(workspace, graph, *, scope="production", selected_contexts=None, source_coverage=None)`
performs bounded explicit I/O. Run canonical HTTP provider, consumer and Kafka
projections, saved-source and private-index replay and T013 contract attachment
here only. Do not start workers, builds or models or create contexts, stores
or caches. Coverage cannot replace canonical proof.

`resolve_remote_mappings(workspace, graph, interfaces, *, captured, scope, selected_contexts=None)`
is pure. Match supplied protocol-specific ViewDocuments against canonical captures.
No upstream projection, attachment, source validator or filesystem read. Use the
full graph for integrity and selected inventory for eligibility. Verify manifest,
capture, canonical nodes, raw symbols, sites, edge and proof tuples, context,
scope, path, SHA, range, captured freshness, contract authority, pointer, revision
and release pair. Never promote a claim using only a public hash, version,
private LATEST or unselected context.

Return schema_version, rule_version, input_hash, bindings, diagnostics and
coverage. Preserve source, target candidates, mapping, release, contract and
evidence references, scope, context and reasons. A single supported declared
candidate may be RESOLVED. Multiple candidates remain AMBIGUOUS and none
UNRESOLVED. Never add JVM dispatch, calls or process CFG continuation.

Capture v1 contains exactly schema_version, rule_version, workspace_id,
workspace_manifest_sha256, workspace_fingerprint, graph_fingerprint, selection,
remote_declarations, contract_capture, canonical_interfaces, diagnostics and
capture_id. Selection contains scope, normalized selected_contexts and
source_coverage_fingerprint. Fingerprint declarative workspace without private
or absolute repository roots and the entire graph except generation timestamps.
Serialize canonical attached HTTP provider, HTTP consumer and Kafka documents
in that order. Summarize T013 using source_capture_id, repository and path,
raw and source hashes, status, indexed flag, bounded pointers and declarations.
Omit raw JSON examples, descriptions, private indexes, secret properties and bodies.

Hash the envelope excluding capture_id itself. Require exact provenance and
selection. Normalize unordered collections through the model while preserving
ordered occurrences and variants. A trusted local capture authorizes resolution.
The digest checks consistency only. Test independent alteration of workspace,
graph, selection and interfaces. Replacement of all inputs lies outside this guarantee.

### Evidence limits

RESOLVED denotes static mapping only. Separate HTTP request, response, execution
intent and runtime from asynchronous Kafka delivery. Even an unsubscribed request
may map to an operation. Without a versioned typed producer, payload references
and compatibility remain UNKNOWN. Kafka requires explicit broker realm, exact
topic, contract, release and origin proof. Keep groups separate. Regex, dynamic
and configuration-only records cannot establish code or delivery. Preserve
UNKNOWN or NOT_OBSERVED runtime, deployment and availability.

Reject malformed data before publication. Localize missing, stale or unsupported
proof as UNRESOLVED or UNKNOWN without invalidating independent sources. A partial
catalog cannot prove absence. Bound depth, cycles, shared occurrences and fan-out
before copying. Retain omitted IDs, counts and incomplete candidate status.
Never expose raw payloads, properties, credentials or sensitive URLs. Preserve
inputs, store and legacy workspace and graph reads without automatic binding.
Include rule and capture identities in existing cache conventions.

### Acceptance matrix

Start with failing public tests on hand-labeled services, operations and releases.
Reuse W04/W06 Java and K1 fixtures in one queued capture. Avoid a new native
build where existing typed contracts suffice.

| Criterion | Required checks |
|---|---|
| AC01 | Explicit HTTP and Kafka mappings, original references, distinct execution and async semantics, no JVM calls |
| AC02 | Legacy graphs 1–3, absent mapping, unchanged artifact mapping, versions, containers, round trip, qualification and cache |
| AC03 | Duplicate URLs, contract versions, wrong release, hash or pointer, correct and incorrect paired compatibility, multiple targets |
| AC03 | Foreign nodes, symbols, sites, edges, evidence, contexts, scopes, paths, hashes and ranges. Include unselected newer data, configuration, regex, dynamic values, unsupported cases, cold HTTP and Kafka realm and group differences |
| AC03 | Symlinks, size limits, races, references, secrets, no implicit operations, deep, shared or cyclic structures, fan-out, omissions and unchanged state on errors |
| AC04 | Exact backend, rule, API and fixture matrix with actual failing, focused and full results under AGENTS.md. Keep T014, payload and runtime scope separate |

Require independent source review, passing real focused tests on frozen inputs,
a queued lock and prepared toolchain before full validation. Apply T045 CI policy.
Ordinary HTTP clients without T013 generated-client binding carry manifest
EXPECTATION only. Known HTTP method and path must match the operation pointer.
Require current T013 target binding. Kotlin K1/K2 typed HTTP bodies remain UNKNOWN.

### Rule v2 freshness

The actual Kafka catalog can have RESOLVED nodes with VERIFIED_STATIC code,
a current selected context and bound contract but UNKNOWN aggregate freshness.
Only Kafka may retain UNKNOWN under remote-contract-mapping-2 when trusted
canonical replay and all original context, code, contract, broker, topic and
group guards succeed. Reject STALE and unproven code or contracts. HTTP requires
CURRENT. Preserve source_interface_freshness and target_interface_freshness exactly.
Require fresh explicit capture for rule version 2 without upgrading old v1 hashes.
T014 and T016 must preserve this uncertainty.

Apply the same exception only to canonical declares_kafka_interface from
`service:<release.service_id>` to the exact variant with UNKNOWN freshness,
no ambiguity, staleness or contradiction and all other guards satisfied.
Preserve the UNRESOLVED summary. Missing or different edges cannot qualify.
Each release identifies one variant and transport. Reject HTTP and Kafka reuse
of a release ID with REMOTE_TRANSPORT_CONFLICT before capture or materialization.
