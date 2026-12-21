# T003-S07-W04 — Kafka binding identity

- Work package ID: `T003-S07-W04`
- Milestone: `T003-S07`
- Revision: 2
- Date: 2026-11-03
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Revision 2 baseline: PR #51 merged on main at `ef3ab4050289aafd557caa5414c594698da006ea`, replacing draft stack 0797. Keep revision 1 configuration evidence separate.
- Depends on: T003-S05-W03 and T003-S07-W01. Shared requirements `T003-R01–R10`.
- Revision 2 uses the merged argument proof from T003-S07-W01 and T024's pinned Spring Kafka 3.3.2 fixture.
- Parent acceptance: `T003-AC07`.

## Goal

Map producer and consumer bindings, topics, clusters, service realms and payloads from supported configuration.

## Scope and contracts

- Primary files: `src/kgmaker/domain.py, src/kgmaker/framework.py, src/kgmaker/workspace.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Check the existing source and tests directly under AGENTS.md. Record the supported matrix and failing acceptance cases. Use isolated targets for product tests.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. two clusters sharing a topic, profile override and dynamic topic.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: two clusters sharing a topic, profile override and dynamic topic.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S07-W04-AC01:** Require matching cluster, topic, contract and release. Keep dynamic values unresolved.
- **T003-S07-W04-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S07-W04-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S07-W04-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s07-04-kafka-binding-identity`.
- Open a separate PR against the verified target. Link this file, `T003-S07`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks, current documentation, verification in isolated targets under AGENTS.md and documented limitations.


## Revision 2 — code bindings and subscriptions

This specification extends configuration-only revision 1. Its UNPROVEN code
bindings lack groups, listener and send IDs and regex subscriptions required by
T012-AC02. Use `feat/t003-s07-04-kafka-code-bindings` in a separate PR from
PR #51 and T012. This revision alone cannot establish T012 acceptance.

### Contracts

- `T003-S07-W04-R01` Keep schema 1 and kafka-binding-2 readable. The additive
  kafka-binding-3 format separates declared configuration, compiler facts,
  framework inference and runtime. Configuration alone remains UNPROVEN.
- `T003-S07-W04-R02` Read groups only from the exact property
  `spring.cloud.stream.bindings.<binding>.group` through the existing bounded
  resolver with profile precedence, privacy and content checks. Preserve value,
  status, origin, exact key and input provenance. Missing, dynamic or sensitive
  values remain UNKNOWN. Never infer a group from names or consumer counts.
- `T003-S07-W04-R03` Require the exact typed method annotation
  `org.springframework.kafka.annotation.KafkaListener` for FRAMEWORK_DERIVED
  facts. Preserve original method and listener ID, explicit optional annotation
  ID, nonempty groupId, topics array or topicPattern, context, path, SHA, range,
  owner, name, descriptor and scope. Match canonical node, compiler metadata
  and source_files. Reject unresolved, compiler-error, foreign type, scope or hash
  claims. Never infer groups from idIsGroup, containerFactory or defaults.
  Repeatable and meta annotations, SpEL and dynamic registration remain UNKNOWN.
- `T003-S07-W04-R04` Manifest schema 2 may select an existing listener or producer
  site via code_ref. Verify origin, selected context, source hash and range,
  scope, ownership and topic and group agreement. Never join by name or topic
  alone. Schema 1 stays UNPROVEN. A literal listener without a configuration
  join retains UNKNOWN broker realm regardless of bootstrap URL.
- `T003-S07-W04-R05` Require a real Javac call site matching the dependency
  KafkaOperations or KafkaTemplate.send contract with a typed literal topic in
  validated argument IR. Retain call ID, source, hash, range, context and symbol
  evidence. NewTopic, ProducerRecord construction, wrappers, unsupported overloads
  and Kotlin producers cannot establish publisher execution.
- `T003-S07-W04-R06` Use graph and workspace identity conventions. Bind the broker
  realm, original listener, selector and group. Separate groups and realms.
  Context and content identify revisions without replacing original IDs.
  Keep REGEX candidates without topic expansion or exact delivery claims.
- `T003-S07-W04-R07` Reuse model, store, workspace, evidence, Kafka resolver,
  metadata and IR. Resolve placeholders only from captured properties under the
  same privacy rules. No parallel store, parser, broker or registry client,
  Spring startup, implicit build, installation, network or availability proof.

### Implementation

6. `T003-S07-W04-S06` Update specification, registry and change note. Record
   analysis, plan, verified contracts and a real failing case under AGENTS.md.
7. `T003-S07-W04-S07` Add a versioned listener and send adapter for raw annotations
   and Javac IR with explicit UNKNOWN and evidence and context guards.
8. `T003-S07-W04-S08` Integrate version 3 groups, schema 2 references, verified
   joins and subscription identities through existing Kafka and workspace paths.
9. `T003-S07-W04-S09` Run API fixtures, negatives, focused and full checks.
   Document evidence and request independent review on the exact pair after PR #51.

### Acceptance

- `T003-S07-W04-AC05` Exercise real Java and supported Kotlin captures with arrays,
  two explicit groups, optional listener ID and regex. Preserve origins and realms.
  Fake qualified names, errors and backends lacking annotations remain UNKNOWN.
- `T003-S07-W04-AC06` Check schema 1 regressions, schema 2 exact references,
  context, SHA, scope, ownership and subscription. Reject foreign, stale, malformed
  and configuration-only proof. Test profile overrides, sensitive or unresolved
  groups and alias-chain privacy.
- `T003-S07-W04-AC07` Both worker backends use Javac JavaFrontend for static
  literal sends. Keep unsupported wrappers, NewTopic, ProducerRecord and Kotlin
  UNKNOWN. Regex cannot establish an exact topic.
- `T003-S07-W04-AC08` Source and configuration edits invalidate proof offline.
  Preserve inputs, last valid generation, content hashes and v1/v2/v3 reads.
- `T003-S07-W04-AC09` Document the verified subset in README, guides, matrices
  and note. Require upstream approval before T012 and verify its AC01–05 separately.

Use process-triggers API fixtures with Spring Kafka 3.3.2 and Spring 6.2.2 JAR,
POM and license hashes. Run compiler tests explicitly without launching a broker,
Spring application or application code. Start with a real failure and positive
and negative cases. Follow integration tests with one locked strict full run,
required tools, --maxfail=1 and immutable input receipt. Require AC01–09 before
merge. Missing fixtures cannot pass. Follow T045 for supplemental CI.

### Actual input limits

Java listeners use Javac in both backends. Kotlin K1 supplies annotations. The
pinned K2 backend reports K2_SOURCE_MODEL_PARTIAL without annotations, leaving
listener evidence UNKNOWN. No source parsing fallback. Support Java producers
only for `send(String,Object)` with a direct ASCII literal topic. Exclude named
constants, escapes, Kotlin bodies, wrappers, ProducerRecord and NewTopic.
Worker extensions require separate work.
