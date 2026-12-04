# Kotlin/JVM concurrency and execution

## Classify execution
Synchronous describes when the caller observes completion; asynchronous describes
decoupled completion. Blocking occupies a thread while waiting; suspending need
not. Concurrent operations overlap, parallel operations execute simultaneously.
A suspend function may still block. Document actual call paths and dispatchers,
not only signatures. Prefer sequential logic when no independent overlap is needed.
Measure before adding parallelism. Bound concurrency by downstream capacity.

## Memory model and shared state
Identify every shared mutable object (singleton beans, companion objects, caches,
collections, builders, callbacks, lazy initialization, mutable DTOs, entity state).
Identify invariant, linearization point, readers/writers and publication mechanism.
Java Memory Model: safe publication and happens-before matter independently of
atomicity. Kotlin val is a read-only reference, not deep immutability; read-only
collection interface may wrap mutable state. Defensive copies must include nested
mutable state. Volatile provides visibility/order of individual access, not
atomic read-modify-write, check-then-act or multi-field invariants.

Prefer immutable state with atomic replacement, thread confinement/ownership,
or narrow critical sections. AtomicInteger/Long for simple atomic operations;
AtomicReference with immutable snapshots and CAS for compound updates, with
side-effect-free retry functions. Consider ABA/versioning where identity can recur.
ConcurrentHashMap compute/merge provide per-key atomicity under documented
semantics, not cross-key invariants; do not perform slow I/O in map callbacks.
Snapshot iteration semantics must match requirements. Avoid mutable values shared
through concurrent containers.

For blocking JVM critical sections use synchronized or ReentrantLock with
try/finally, optionally timed acquisition when justified. Establish lock order,
avoid nested locks, external callbacks and remote I/O under locks. Do not hold
thread-affine locks across suspension or dispatcher switches. Coroutine Mutex
is non-reentrant and suspending; use withLock, bound critical section, avoid
unnecessary suspension inside it. A semaphore limits concurrency, not mutual
exclusion unless capacity is one and ownership is correct. Lock scope must
match shared state; instance locks do not protect other instances or pods.
For state machine updates consider single-owner channel/consumer; specify bounded
mailbox, ordering, overflow, completion, cancellation, recovery and shutdown.
A limitedParallelism(1) dispatcher does not serialize an entire suspending
operation; coroutines may interleave at suspension points.

## Coroutines
Prefer structured concurrency with explicit owner scope and cancellation.
Use coroutineScope and async/await for independent concurrent child results;
launch for owned work without a result, never untracked fire-and-forget for
durable operations. supervisorScope/SupervisorJob only when failures should
be isolated; handle errors explicitly. Avoid GlobalScope and unmanaged scopes.
Application-owned background jobs need lifecycle-bound scope, cancellation and
join/drain at shutdown. Do not swallow CancellationException in broad catches
or runCatching; rethrow unless intentionally handling cancellation at the boundary.
Use withTimeout and explicit client/socket/DB timeouts; coroutine cancellation
does not necessarily interrupt blocking calls. CPU loops cooperate with
ensureActive/yield where appropriate. NonCancellable only for short necessary
cleanup; no indefinite work.

Dispatchers.Default for CPU work, IO or dedicated bounded execution for blocking
I/O where justified; blocking I/O remains blocking. Avoid runBlocking on event
loops, request processing and coroutine paths; use only explicit sync bridges
where suitable. Verify context propagation (MDC, security, trace, tenant);
thread locals do not follow arbitrary coroutine migration. Use supported context
bridges, not leaking mutable thread-local state. Flow is normally sequential;
buffer, flowOn, flatMapMerge and sharing alter concurrency/lifecycle. StateFlow
conflates state, not reliable event delivery; SharedFlow/Channel are not durable
queues. Check replay, subscribers, ordering, cancellation, buffer capacity,
overflow/drop semantics and resource cleanup. Use explicit idempotency for
effects retried after cancellation or timeout.

## Java futures, executors and virtual threads
For CompletableFuture choose explicit executor for blocking or isolated work;
common pool is not an unlimited I/O pool. Distinguish thenApply vs thenCompose,
sync vs Async continuations; handle failures/timeouts and cancellation explicitly.
Cancellation of a future does not guarantee interruption of underlying work.
Avoid waiting on children in an exhausted executor. Set bounded queue,
capacity/rejection policy and metrics; avoid unbounded task creation.
Virtual threads can make blocking I/O cheaper (JDK 21+ where supported), not
CPU work faster or DB connections unlimited. Validate actual JDK/version pinning
behavior, native calls, thread-local overhead and scheduler/lifecycle behavior.
Use semaphores or resource pools to limit external concurrency; do not pool
virtual threads merely to cap concurrency. No automatic migration to virtual
threads, Reactor or coroutines without a workload/compatibility rationale.

Official references (verify version): https://kotlinlang.org/docs/shared-mutable-state-and-concurrency.html
https://kotlinlang.org/docs/coroutines-guide.html
https://docs.oracle.com/en/java/javase/21/core/virtual-threads.html
