# LSEG RTDS integration playbook

## Establish actual integration
Inspect existing client and dependency versions. Confirm on-prem RTDS service/ADS endpoints, protocol (EMA/ETA Java, WebSocket or other), service name, login/authentication, TLS/network, dictionary acquisition, market price domain, supported RICs, entitlement/DACS constraints, provider redundancy, conflation, throughput and reconnect behavior. Do not substitute cloud RTO authentication or endpoints for on-prem RTDS. Use existing client when suitable. Never assume a field ID, service name, sequence guarantee or entitlement from examples.

Official entry points for verification against installed SDK:
- https://developers.lseg.com/en/api-catalog/real-time-opnsrc/rt-sdk-java
- https://github.com/Refinitiv/Real-Time-SDK
- https://developers.lseg.com/en/article-catalog

## EMA Java path (only if confirmed)
Check version-matched OmmConsumerConfig, OmmConsumer, OmmConsumerClient, ReqMsg, registerClient/unregister, dispatch model and lifecycle. Configure service and item/RIC, request streaming market price data and required fields/views only where supported. Verify dictionary field mapping, types, scaling and blanks using actual service dictionary; avoid guessed FIDs. Keep callbacks bounded; copy required data before crossing asynchronous boundaries, verify SDK object lifetime and threading restrictions. Use ordered bounded processing with explicit overflow/backpressure or controlled resynchronization; never silently drop updates required for state reconstruction.

## State machine
Maintain per-instrument state: awaiting refresh, ready, suspect, closed/recovering. Assemble multipart refresh to completion as supported by protocol; honor clear-cache and stream/data state. Merge partial Update messages, distinguish absent field from explicit blank, never invent a missing bid/ask. Status/login/service updates may invalidate cached quotes. On reconnect/failover verify refresh and recovery behavior for actual SDK and service; do not publish from unvalidated cache. Handle sequence only if the provider documents its scope, wrap and gaps. Capture source and receive time, quality, source epoch and available sequence. Separate unchanged prices from connection/market health.

## HA
RTDS upstream warm standby (if supported by chosen SDK and configured infrastructure) is distinct from application pod failover. Compare active/passive acquisition with fenced producer identity versus active/active with verified deduplication semantics. Kubernetes lease alone does not prevent stale writers; enforce fencing at publishing boundary, validate epoch downstream, handle fencing errors by stopping old producer. Rebuild required subscriptions from durable desired state and prevent old generation events overwriting new state. Measure recovery gap; do not claim lossless failover unless proven. Consider SDK batching/views and source limits using measured load.

## Implementation handoff
Provide adapter module, connection and subscription lifecycle, typed config, event mapping, quality state machine, leader/fencing strategy, monitoring, local simulator and tests. Verify against installed Java SDK and actual dictionary; document unsupported assumptions. No actual RTDS connection or credential handling during analysis unless explicitly authorized. Check redistribution entitlement for raw data and derived rates before enabling consumer access.

For ranked three-host / three-port topology and mandatory first-stage audit, read [RTDS resilience](rtds-resilience.md). Native Preferred Host is documented for Java RTSDK 2.3.1.L1 (EMA/ETA 3.9.1.L1); verify the resolved artifact and matching documentation. Do not assume a single preferred channel expresses a complete host hierarchy.
