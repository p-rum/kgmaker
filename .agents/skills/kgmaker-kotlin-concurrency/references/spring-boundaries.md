# Spring Boot and distributed boundaries

## Spring execution
Inspect singleton beans and scopes; Spring singleton scope is not thread safety.
MVC usually uses blocking request threads (or configured virtual threads);
WebFlux uses nonblocking processing and event loops. Verify actual stack and
client implementations, not dependency presence. Do not block event loops with
JDBC, JPA, blocking SDK calls, sleep, join or runBlocking. If mixing stacks,
isolate unavoidable blocking calls with bounded execution and preserve required
transaction semantics; moving a call does not turn it into nonblocking I/O.
Choose MVC/JDBC, coroutine bridges, WebFlux/R2DBC or virtual threads based on
existing architecture and measured need, not fashion.

@Async requires actual interception in proxy mode (check self-invocation,
visibility, proxyability, Kotlin final classes and all-open configuration).
Verify @EnableAsync, executor selection/qualifier, queue capacity, rejection,
exception handling for void versus returned future, context propagation,
timeouts, cancellation and shutdown. Do not assume @Async supports suspend
signatures; verify version-specific contract or choose a supported alternative.
An async task starts independently of caller transaction; do not assume commit
has occurred. @Scheduled semantics depend on scheduler and fixedDelay/fixedRate/
cron; check overlap, repeat schedules, async delegation, timezone, missed jobs,
exceptions and multiple replicas. Local scheduler lock is not distributed.
Use named executors where isolation is needed; size pools against DB/HTTP/Kafka
capacity. Avoid deadlock caused by nested submissions/waits.

## Transactions and persistence
Imperative PlatformTransactionManager transactions are usually thread-bound;
do not assume they follow new threads, @Async, arbitrary coroutine dispatchers
or child jobs. Verify proxy interception, self-invocation, rollback rules,
propagation, isolation and actual manager. Keep blocking JDBC/JPA unit of work
on its valid transaction boundary, not parallel operations over one EntityManager
or connection. Hibernate Session/EntityManager are not thread-safe; do not pass
managed entities or lazy state to async jobs; pass immutable IDs/data and reload
in a separate transaction as required. Verify context, flush and commit timing.
Reactive transactions use Reactor Context rather than thread-local binding;
check ReactiveTransactionManager, subscription and supported coroutine integration.
For suspending reactive work consider TransactionalOperator.executeAndAwait or
Flow.transactional with the actual supported version. Do not mix managers or
assume parallel statements on one connection are safe.
Use optimistic versioning for conflict detection, pessimistic row locks for
short critical transactions, unique constraints and atomic SQL updates for
invariants. Retry entire appropriate transaction on serialization/deadlock
conflict with bounded backoff; avoid retrying external non-idempotent effects.
Check lock order, isolation anomalies, lost updates, write skew, phantom reads,
long transactions and pool exhaustion (including REQUIRES_NEW).
Database commit, Kafka send, HTTP and file writes are not one atomic operation.
Use transactional outbox/idempotent consumers where warranted; afterCommit
callbacks alone are not durable. Handle commit-before-ack failure and stale
requests explicitly.

## Kafka and callbacks
Kafka ordering is partition-scoped; use appropriate business key. Consumer
instances are not generally thread-safe: verify listener concurrency, container
ownership and actual Spring Kafka version. Do not hand off consumer operations
to arbitrary workers. Concurrent listener invocations may share one bean;
protect shared state or keep it stateless. Async handoff must preserve required
partition/key order and avoid committing offsets before durable completion.
Verify supported async acknowledgment/return-type behavior, retry/DLT,
rebalance, pause/resume, max poll interval and shutdown/drain semantics.
Kafka exactly-once has a bounded Kafka transaction scope; it does not make
external database/files/HTTP effects exactly once. Use stable IDs and idempotence.
SDK callback thread/dispatch model and object lifetime must be verified; copy
required data before asynchronous transfer when SDK requires it. Bound queues,
handle overload visibly and resync if dropped updates compromise state.

## Multiple pods
JVM locks, AtomicReference, Mutex, local queues and caches do not coordinate
replicas. Map invariant to DB transaction/unique constraint, broker partition
ownership or distributed lease with enforced fencing. A lease without fencing
allows an old paused owner to resume. Validate epoch at side-effect boundary,
reject stale writers, handle partition reassignment and crash/retry. Do not
claim global exactly-once or global ordering without proven protocol. Use durable
job claiming for scheduled work and explicit idempotency/recovery. Cache refresh
does not guarantee simultaneous activation across pods; pin configuration version
to work and reject stale publication. Document liveness/availability trade-offs.

Official references (verify installed version):
https://docs.spring.io/spring-framework/reference/integration/scheduling.html
https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/tx-decl-explained.html
https://docs.spring.io/spring-framework/reference/languages/kotlin/coroutines.html
https://docs.spring.io/spring-boot/reference/features/task-execution-and-scheduling.html
https://docs.spring.io/spring-kafka/reference/kafka/thread-safety.html
