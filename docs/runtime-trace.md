# Explicit runtime capture

The [Java SDK](../tooling/runtime/java/org/kgmaker/runtime/RuntimeTrace.java)
supports explicit, instrumented JDK 21 execution on POSIX. Compile it with
the application. It is separate from the wheel. Only `runtime produce` starts
the supplied command. Run trusted applications only. The runner cannot undo side
effects or isolate daemons that create their own sessions.

<a id="spuštění"></a>

## Prepare a context

Select a stored compiler context with matching build ID, source snapshot, symbols
and configuration digest. Set `config_fingerprint` in the relevant version 1
manifest context before import. Use 64 lowercase SHA-256 digits for the declared
nonsecret configuration. Example context fragment

```json
{
  "id": "root:main",
  "config_fingerprint": "c3516db82491fcad01be61b4de37706d372452cd15fb93fb22452dc285ab1662"
}
```

Import and inspect the selected build. Imported exports retain
SUPPLIED_EXPORT_UNVERIFIED trust. The service and version are declarations.

```sh
kgmaker project build-import --root PROJECT --manifest /path/to/configured-manifest.json
kgmaker inspect code --root PROJECT --build-id BUILD_ID --context root:main
```

Compile the instrumented application as part of the build whose outputs you
inspect. If compilation changes captured inputs, refresh the build and context.

```sh
javac --release 21 -d PROJECT/classes \
  tooling/runtime/java/org/kgmaker/runtime/RuntimeTrace.java \
  PROJECT/src/main/java/example/TraceApplication.java
```

## Produce and import

Substitute real context, build, configuration and symbol IDs. Arguments following
`--` are passed directly. The child receives `KGMAKER_RUNTIME_TRACE=1`. Call
`trace.writeTo(System.out)` explicitly. Reserve stdout for the protocol object.

```sh
kgmaker runtime produce --root PROJECT --context CONTEXT_ID --runtime-id run-1 \
  --build-id BUILD_ID --config-fingerprint CONFIG_FINGERPRINT \
  --service-id orders --service-version 1.2.3 --timeout 120 \
  --cancel-file .kgmaker/runtime/cancel --output .kgmaker/runtime/trace.json \
  -- java -cp classes example.TraceApplication MAIN_ID FACTORY_ID TYPE_ID CONDITION_ID HANDLER_ID
kgmaker runtime import --root PROJECT --manifest PROJECT/.kgmaker/runtime/trace.json
```

Omitting output writes JSON to stdout. File output must be a safe JSON path under
`.kgmaker/runtime/` outside captured inputs. The producer checks cancellation and
snapshot consistency before publication. Import validates the envelope separately
and rechecks sources, worker and applicable compiler inputs before store replacement.

## Protocol

The producer emits facts, status and diagnostics. Partial or unknown results need
diagnostics. The SDK reports PARTIAL with INSTRUMENTED_SCOPE_ONLY. A completed
callback, non-null factory result, condition outcome or handler insertion proves
only the observed operation. Do not infer bean registration or complete coverage.
Use nonsecret identifiers and route templates. Even hashed paths can be identifiable.
Do not include raw arguments, values, exception text or application logs.

<a id="synchronní-dispatch-java-rozhraní"></a>

## Interface dispatch

Instrument the concrete implementation at the supported synchronous call site.

```java
public int greet() {
    trace.observeInterfaceDispatch(this);
    return 1;
}
```

Use the [interface fixture contract](changes/182_bindRuntimeInterfaceDispatch.md)
and the actual compiler identities.

```bash
kgmaker runtime produce --root PROJECT --context CONTEXT_ID --runtime-id run-interface \
  --build-id BUILD_ID --config-fingerprint CONFIG_FINGERPRINT --service-id orders \
  --service-version 1.2.3 --output .kgmaker/runtime/interface.json \
  -- java -cp classes example.DispatchApplication
kgmaker runtime import --root PROJECT --manifest PROJECT/.kgmaker/runtime/interface.json
```

## Java executor handoff (T003-S13-W04)

Use the SDK wrapper with a direct Java method reference. Place the entry
marker in that method. Compile the SDK and the fixture with the selected
JDK 21 application outputs. A different Java thread must reach the marker
inside the wrapper's submitted action. An inline execution or a submission
that has not entered by publication leaves an incomplete observation.

```java
static void submit(Executor executor) {
    trace.execute(executor, Example::work);
}

static void work() {
    trace.observeExecutorStart();
}
```

Use the existing explicit producer and offline import. The run and selected
compiler context must match the captured sources, bytecode, build and
configuration. The typed fact binds both exact SDK instructions and the
declared Runnable argument's Java method reference. A second eligible
instruction, another target or a foreign field fails validation.

```sh
kgmaker runtime produce --root PROJECT --context CONTEXT_ID --runtime-id executor-run \
  --build-id BUILD_ID --config-fingerprint CONFIG_FINGERPRINT --service-id executor-fixture \
  --service-version 1 --output .kgmaker/runtime/executor.json \
  -- java -cp classes fixture.ExecutorApplication worker
kgmaker runtime import --root PROJECT --manifest PROJECT/.kgmaker/runtime/executor.json
kgmaker flow render --root PROJECT --scope production --context CONTEXT_ID \
  --entry SUBMISSION_METHOD_ID --view process --format json
```

`RuntimeManifest` v5 carries the typed `executor_handoff` fact and the run
start. Existing closed v1–v4 formats have no slot for both physical hooks
and the captured task-entry association. The older `async` flag supplies
no such evidence. Identical handoff observations within one run share
one evidence ID. Preserve the JVM worker and compiler inputs for replay.
The process reader checks the saved run and service identity and re-derives
both selected endpoints from those physical hooks and the method reference.
Replay accepts the exact generated record fields.

The process view keeps the `JAVA_EXECUTOR` block's static `SEPARATE`,
`NOT_OBSERVED` and `UNKNOWN` fields. Its separate `executor_handoffs` JSON
records show the admitted runs and evidence. Other branches remain visible.
The marker establishes entry within the submitted action. Task completion,
global scheduling order and runtime availability stay unknown.

The [scoped fixture and verification](changes/379_recordJavaExecutorHandoffs.md)
cover Java reference callbacks under a JDK 21 executor. Other executor forms,
coroutines, events and reflection remain open.

<a id="přítomnost-hodnoty-po-přímém-přiřazení-v-javě"></a>

## Value presence

The bounded Java case records presence immediately after a direct assignment.

```java
private static final RuntimeTrace TRACE = new RuntimeTrace();

static void copyStatus() {
    Target.status = Source.status;
    TRACE.observeValuePresence(Source.status, Target.status);
}
```

Use the instrumented fixture with its matching context.

```sh
FIXTURE_ONLY_VALUE=demo kgmaker runtime produce --root PROJECT --context CONTEXT_ID \
  --runtime-id presence-and-calls --build-id BUILD_ID \
  --config-fingerprint CONFIG_FINGERPRINT --service-id presence-fixture \
  --service-version 1 --output .kgmaker/runtime/presence.json \
  --cancel-file .kgmaker/runtime/cancel \
  -- java -cp classes fixture.ValuePresenceApplication combined-present MAIN_ID COPY_ID PLAIN_ID
kgmaker runtime import --root PROJECT --manifest PROJECT/.kgmaker/runtime/presence.json
```

Presence applies to that observation. It cannot establish business correctness or
availability in another environment. See [data-check](feature-analysis.md#runtime-presence-in-data-check).

<a id="opakovaný-import-a-navigace"></a>

## Replay and navigation

```bash
kgmaker runtime import --root PROJECT --manifest PROJECT/.kgmaker/runtime/trace.json
kgmaker callgraph callees --root PROJECT --context CONTEXT_ID --symbol CALLER_ID
kgmaker callgraph path --root PROJECT --context CONTEXT_ID --from CALLER_ID --to TARGET_ID
```

Keep observed edges separate from static paths and candidate dispatch.
See [import evidence](changes/151_preserveRuntimeObservationEvidence.md) and
[publication checks](changes/163_revalidateRuntimeImportPublication.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/runtime-trace.md)
