---
name: kgmaker-fx-architecture
description: >-
  Analyze, design and plan implementation of bank FX rate sheets, real-time LSEG RTDS integrations, daily fixings, configurable pricing and multi-pod distribution. Use for requirements discovery, architecture, integration design and implementation planning.
---

# FX architecture workflow

Follow target project instructions and ADRs. Preserve existing behavior unless explicitly changed. Never commit, push, deploy, access production or execute live integrations without explicit permission. Do not send corporate code, credentials or market data outside authorized environments.

## 1. Reconnaissance

Use kgmaker-context and kgmaker-feature-analysis where installed. Check `kgmaker status`, query relevant terms, recall previous decisions, inspect actual source, tests, build files, local documentation and ADRs. Verify command syntax with `--help`. Distinguish source evidence, inference, runtime evidence and unknowns. Never refresh or run a build merely to inspect existing evidence. Use bounded source search if KGMAKER is unavailable. Reuse existing RTDS client, configuration model, database and infrastructure where appropriate.

## 2. Discovery loop

Read `references/discovery.md`. Maintain a decision ledger: ID, question, evidence, status (CONFIRMED/ASSUMED/OPEN/BLOCKING), options, impact, owner. Do not ask answered questions. Ask a small prioritized batch of questions in the user's language; explain why each matters and give options when useful. Start with questions that change architecture, not cosmetic parameters. After each response update the ledger and ask remaining consequential questions. If an answer is unknown, provide conditional designs and mark assumptions; never pretend the decision is confirmed. Do not block preliminary architecture on minor missing details. Before final implementation instructions explicitly identify unresolved safety-critical business semantics; do not implement those assumptions as production defaults.

## 3. Design

Read `references/architecture.md` and `references/lseg-rtds.md` for source-specific behavior. Separate acquisition, source dependencies, calculation, publication and distribution. Compare the simplest correct architecture with a distributed alternative; quantify throughput and latency from supplied measurements, not invented figures. Select a design based on evidence. Do not mandate Kafka Streams, microservices or a particular lock library without justification. Preserve source-specific event atomicity. Use a single logical publisher per sheet, immutable snapshots, versioned configuration, durable idempotency and reliable distribution.

## 4. Output

Produce: requirements and decision ledger; AS-IS/TO-BE with source evidence; source-to-sheet matrix; C4/container and sequence diagrams (normal, configuration activation, failover); domain model and calculation rules; API/event contracts; schema/migrations; HA and failure matrix; capacity estimates and tradeoffs; licensing/security questions; ADRs; small dependency-ordered implementation tasks with concrete files or proposed modules, non-goals, acceptance criteria, tests, migration and rollback; traceability from each requirement to tasks/tests. Mark proposed entities TO_BE. Use actual KGMAKER feature packet contracts and existing workflow if available, never fabricate IDs/hashes or evidence. Use feature revise for actual user answers. Analysis alone never authorizes application changes.

## 5. Review gate

Read architecture checklist. Verify no silent mixing of source snapshots or configuration versions; no stale writer or duplicate sheet on retry; no lost triggers on crash; correct bid/ask arithmetic and reference units; reproducible provenance; no exposure of unentitled data. Explicitly label NOT_RUN checks. Only proceed with implementation when requested, respecting target project workflow and user scope.

## 6. Incremental delivery (mandatory)
Default to a first vertical slice for exactly one RTDS-backed sheet. First perform a source-backed RTDS integration audit and deliver its findings before proposing changes. Read `references/rtds-resilience.md`. Preserve the existing client unless evidence justifies changes. Sequence: audit and endpoint policy; reliable quote state; one-sheet calculation and configuration API; atomic publication and required distribution; multi-pod fault tests. Do not implement CNB, generic adapter frameworks, multi-sheet routing or additional deployments in this slice unless explicitly requested. Keep stable source/instrument and sheet identifiers and separate acquisition from pure calculation and publication so later sources and sheets can be introduced incrementally. Compare a modular application with Kafka Streams only when measurements justify the latter. Document extension seams and deferred work. Never require future functionality to complete the first sheet.
