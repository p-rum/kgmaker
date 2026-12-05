# Review and concurrency verification

## Required audit output
Record actual versions, source/graph freshness, entrypoints and execution context
table (caller, thread/dispatcher, blocking, owner, transaction, context propagation).
For each mutable state/invariant identify readers/writers, lifetime, critical
section, linearization point and scope (coroutine/JVM/pod/database/broker).
Map queues, capacities, ordering, timeouts, retry, cancellation, shutdown and
external effects. Cite concrete source/config paths and lines; distinguish
confirmed defect, plausible risk, unknown and proposed change.
For each finding show a feasible interleaving or failure sequence, consequence,
severity, minimal correction, alternative/trade-off and specific verification.
Do not infer runtime evidence from annotations, graph edges or tests not run.
Preserve existing behavior/ADR; flag unknown business rules rather than assuming.

## Test strategy
Use existing project runner; do not add dependencies without justification.
Use JUnit and deterministic synchronization (CountDownLatch, CyclicBarrier,
controlled fakes, bounded waits) to force an interleaving and verify invariant.
Avoid Thread.sleep as synchronization or probabilistic tests as sole evidence.
Use kotlinx-coroutines-test runTest and controlled TestDispatcher/testScheduler
for virtual-time/cancellation tests; single-thread virtual time does not prove
real multithread safety. Supplement with real multithread executor contention,
repeatable stress and time-bounded tests. Use Reactor StepVerifier/virtual time
when relevant; verify actual context, backpressure, cancel and errors.
Await completion explicitly; never leave background work or test scopes running.
Assert state and externally visible effects, not only call counts.
Use Testcontainers for DB/Kafka behavior if authorized; mocks cannot prove
real isolation, offset handling or distributed fencing. Test multiple independent
instances against shared infrastructure for multi-pod invariants.
Consider jcstress/Lincheck for low-level concurrent algorithms when appropriate;
use matching supported versions, not automatic dependency installation.

## Mandatory scenarios when applicable
- Lost update, check-then-act, visibility and unsafe publication; concurrent
  snapshot update/read, mutable nested values and same/different keys.
- Contention and consistent lock ordering; cancellation/exception in critical
  section; bounded wait; pool/queue exhaustion and rejection.
- Coroutine parent/child failure, supervisor isolation, timeout, cancellation
  during blocking work, shutdown/drain; context propagation across hops.
- @Async proxy/self invocation and executor selection; @Scheduled overlap and
  multiple replicas; transaction rollback and work submitted before commit.
- Concurrent DB writers, optimistic conflict, deadlock retry, isolation,
  transaction boundary crossing and pool exhaustion.
- Kafka duplicate delivery, ordering, asynchronous completion versus offset
  commit, rebalance during work, retry, crash after DB commit before ack.
- Lease expiry, paused old leader resumes, stale fencing token, duplicate
  publication; configuration version changes mid-calculation.
- Slow downstream, overload, backpressure, resource leak and recovery.
- Verify regression behavior and no unrelated architecture changes.

## Observability and acceptance
Measure queue depth, rejection, active threads/tasks, latency percentiles,
connection pool saturation, lock wait, coroutine failures/cancellation, lag,
retries, stale-owner rejection and shutdown drain. Use bounded labels and no
secrets. Capture diagnostic thread dumps/JFR only with authorization; compare
before/after under representative load. Define success as invariant preserved
under specified interleavings, bounded resource usage and documented recovery.
Report PASS/FAIL/SKIP/NOT_RUN with exact commands and scope; no finite test
proves arbitrary thread safety. Independent review requires actual separate
reviewer. An instruction skill is not a runtime static analyzer.
