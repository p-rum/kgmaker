# Discovery checklist

Ask only unresolved questions, ordered by architectural impact. First establish existing contracts and confirmed business behavior.

| Area | Questions |
|---|---|
| Consumers | Which sheets exist, who consumes them, format, delivery SLA, validity, historical lookup, live versus official rates? |
| Sources | RTDS service names, SDK/protocol/version, existing client, other providers, push/poll/fixing, permissions, source calendars, expected frequency, correction behavior? |
| Dependencies | For each sheet which source/instrument is allowed, required or optional? Are fallback, mixing or derived rates permitted? Which input updates cause evaluation versus publication? |
| Prices | RIC meaning and orientation, BID/ASK/MID/reference, quotation units, conversion paths, formula precedence, rounding and numerical precision? |
| Margins | Percent/BPS/absolute or other methodology, BID/ASK direction, per-sheet and per-instrument overrides, tiering, order of operations? |
| Triggers | Threshold baseline (last published market or priced rate), per-side metric, equality, debounce, min interval, schedules, configuration changes, recovery, force publish? |
| Time | Effective date/time, business calendar, timezone, stale data, max skew, scheduled cutoff, source corrections, validity and expiration? |
| Availability | Number of pods, source failover, acceptable data gap, RTO/RPO, outage policies, Kafka/DB availability and recovery? |
| Load | Instrument count, ticks/s peak and average, number of sheets, fan-out, expected publications, historical retention, charts, storage budget? |
| Configuration | All business policies via API, ownership and authorization, draft/validation/activation, effective time, audit, direct activation by authorized user (no second approver unless requested)? |
| Distribution | Topic keys/contracts, file formats and destinations, delivery order, retries, duplicate handling, channel failure, licensing/entitlements? |
| Environment | Kotlin/Spring versions, existing modules, PostgreSQL/Flyway, Kafka, Kubernetes, observability, secret management, network restrictions, supported dependencies? |

Maintain a source-to-sheet matrix including source type, allowed instruments, validity, trigger, pricing and distribution. Do not infer fallback solely because two sources contain the same currency.

## RTDS-first interview
First inspect existing configuration and dependencies; ask only remaining questions in small batches. Establish whether three ports per host are equivalent ADS instances, independent services, different protocols or capacity partitions; whether each port can serve all required RICs; preferred port order versus load balancing; allowed simultaneous connections and probe limits; SDK artifact/version and service/dictionary equivalence; whether failback from B to A is required (proposed yes); maximum emergency dwell/detection delay and recovery stability window; whether readiness means transport, login, directory/service or complete required item refresh; whether partial service outage triggers host migration; whether standby connections to C are forbidden; what happens during total outage; target RTO/RPO and licensing. Never ask for secrets. Record exact approved endpoint selection policy and test it.
