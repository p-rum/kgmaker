# RTDS-first resilience audit and implementation playbook

## Scope and evidence
One sheet first. In the actual target project inspect build/dependency resolution, EMA/ETA configuration and effective overrides, client lifecycle, callback/dispatch/threading, service/dictionary/RIC mapping, existing reconnect behavior, Kubernetes deployment, publisher and monitoring. Record each finding with severity, code/config path and line, failure scenario, proposed fix, evidence status and test. Check actual resolved version; no production probes, SDK upgrades, external data transfer or deployment without permission. Distinguish documented SDK behavior from local runtime evidence. Verify against installed Java SDK docs/examples.

Official references:
- https://developers.lseg.com/en/article-catalog/article/introduction-to-the-real-time-sdk-preferred-host-feature
- https://developers.lseg.com/en/article-catalog/article/the-mechanics-of-ema-connection-and-item-recovery
- https://developers.lseg.com/en/article-catalog/article/resiliency-in-real-time-feed-applications
- https://github.com/Refinitiv/Real-Time-SDK

## Required topology and policy
Confirmed for the motivating use case: A is most preferred; B is primary fallback; C is emergency only while neither A nor B is available. Three usable ports per host. Do not hardcode names or port numbers. Model host tiers independently from endpoint preference; validate unique endpoint IDs and ranks, nonempty ports, allowed service and transport, positive timeouts and bounded retries. Confirm port equivalence and whether all ports are interchangeable; if not, model service-specific eligibility. Proposed default pending confirmation: try eligible A endpoints before B, then C; return C→B if B becomes ready even when A is down; return C→A or B→A when A is ready; avoid moving between healthy same-tier ports unless configured. C must not remain active solely because A is down if B is ready. Do not define availability as TCP reachability alone. Distinguish UNKNOWN, DOWN, CONNECTING, SERVICE_READY, DATA_READY, SUSPECT; use explicit bounded attempts so an unresponsive A cannot starve B/C. Confirm detection, readiness and hysteresis SLA; emergency use ends as soon as the approved readiness gate passes, not after an arbitrary long cooldown.

Illustrative configuration, not EMA XML or actual ports:
```yaml
rtds:
  hosts:
    - {id: A, priority: 1, endpoints: [A1, A2, A3]}
    - {id: B, priority: 2, endpoints: [B1, B2, B3]}
    - {id: C, priority: 3, endpoints: [C1, C2, C3], emergencyOnly: true}
  policy:
    failback: HIGHEST_READY_HOST
    endpointSelection: ORDERED # confirm equivalent ports
    readiness: REQUIRED_ITEMS_READY # confirm business policy
    # connect/login/service/refresh timeouts, probe interval, stability window,
    # retry backoff/jitter, max parallel probes and emergency dwell alert are explicit settings
```

## SDK-native first, orchestration only for gaps
ChannelSet handles connection recovery across channels; ordinary round-robin is not strict priority failback. Preferred Host can target a preferred channel or warm standby group with timer or explicit trigger (Java RTSDK 2.3.1.L1 / EMA/ETA 3.9.1.L1 per LSEG article). Verify exact Java configuration and API signatures, including EnablePreferredHostOptions, PreferredChannelName, PHDetectionTimeInterval/Schedule, WarmStandbyChannelSet and fallbackPreferredHost availability in the resolved version. One preferred channel does not establish host-level A/B/C priority or C→B recovery; test nine-endpoint topology. Evaluate native ChannelSet, Preferred Host, Warm Standby groups and dynamic preferred options only if supported and permitted by infrastructure. Warm Standby is not guaranteed supported or equivalent across all ports. Do not run competing application reconnect loops and SDK auto recovery. If SDK cannot enforce contract, introduce a small serialized host policy controller over SDK sessions: select highest eligible ready host, bounded probes, candidate preparation, generation-fenced cutover, retire old session. Keep current valid feed during candidate preparation when allowed; if parallel sessions prohibited, explicitly document break-before-make gap. Do not claim seamless or lossless cutover. Probe with approved rate and service login/refresh semantics; TCP checks alone insufficient. Decide owner of recovery, cancellation, timeout, backoff and close/unregister. Verify SDK object ownership and thread safety. Do not recreate sessions on each tick.

## Runtime state and correctness
Track active endpoint, candidate endpoint, generation, connection/login/directory/service/dictionary/item readiness, per-host failure timestamps and reason. Distinguish transport health from item health and quiet markets. Require valid complete refresh per mandatory instrument after reconnect as applicable; merge partial updates within generation only; handle multipart refresh, clear-cache, explicit blanks, status suspect/closed, service down, login rejection, permission errors, dictionary mismatch, sequence gap where supported, out-of-order callbacks and delayed old refresh. Prevent cross-host field mixing; atomically switch source generation and snapshot, reject late events from retired session; publish invalidation/status when necessary. Do not silently drop deltas under pressure; bound buffers and resync on overflow. Avoid using stale or partially initialized quotes to publish sheets. Preserve last published sheet subject to configured validity/outage policy; do not silently relabel stale quotes as fresh. Record endpoint and generation as provenance. No assumption that same RIC from different hosts is equivalent without service validation.

## Multi-pod coordination
Keep upstream redundancy separate from application redundancy. Prefer one logical publishing acquisition owner with durable fencing if duplicate subscriptions are undesirable. Lease alone insufficient: use stable Kafka transactional producer identity per ownership scope or proven equivalent fencing and downstream epoch acceptance; read_committed where needed. On ownership loss stop callbacks/publication and relinquish session. Test paused stale leader, network partition, rolling deployment and concurrent config change. A standby pod must not start emergency connections just because it has no local state; define ownership and standby connection permissions. Durable desired subscriptions and generation-aware state recovery. Configuration API changes version topology and activation; validate candidate, reconcile and roll back safely without overwriting user configuration. Limit secrets to references; mask endpoints where required.

## Observability and failure scenarios
Metrics: active host/port/tier, emergency dwell, attempts by endpoint/reason, readiness times, failover/failback durations, disconnected/suspect items, last valid refresh, quote age, callback backlog/overflow, subscription count, rejected old generations, publication lag, ownership transitions. Alert for emergency use and prolonged outage, repeated switching, no valid required data, rejected login/service/entitlements. Use bounded cardinality, no credentials or unauthorized raw prices in logs. Provide operator runbook and safe rollback.

## Acceptance matrix (simulator first, then authorized staging)
- Cold start all available selects A; A1 down uses another eligible A port before B (if equivalent); all A ports fail selects B; only C ready selects C.
- Active A port fails with another A port ready; entire A fails; B fails while A unavailable; all hosts down (bounded retries, no fabricated publication).
- C active, only B recovers: return B without waiting for A; C active, A recovers: return A; B active, A recovers: return A; both recover simultaneously: prefer A if ready under confirmed arbitration window.
- A TCP up but login rejected/service unavailable/required refresh incomplete: do not cut over from valid B/C; candidate times out and old feed remains when permitted. A flaps: bounded churn, documented hysteresis, emergency recovery not indefinitely delayed.
- Late callbacks from old endpoint, partial/multipart refresh, field blanks, service suspect, duplicate and reordered updates; no cross-generation contamination or premature publication.
- SDK recovery and policy controller race, probe cancellation, timeout, exhausted endpoints, shutdown/restart, resource leak and bounded queues; measure recovery and time in emergency mode.
- Pod crash during connection/cutover, stale leader resumes, Kafka unavailable, DB unavailable, rolling restart, topology activation while recovering; one authoritative publisher and no duplicate official sheet.
- Assert no unnecessary C connection attempts when A/B ready according to approved policy; test whether standby/probes to C are permitted separately.
- Capture actual dependency version, simulator evidence, real test output and NOT_RUN staging checks; never claim nine-endpoint compliance from config syntax alone.
