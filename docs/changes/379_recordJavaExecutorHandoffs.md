# Change 379 — Record explicit Java executor handoffs

- Date: 2026-12-28
- Scope: `T003-S13-W04`, `T003-S13-W04-AC01` through `T003-S13-W04-AC04`.
  W04 remains IN_PROGRESS / PARTIAL.
- Accepted base: `5562973eb23662df1b747693006600dfb197a714`. The complete standard run used
  the verified #361 baseline plus the six W04 executable paths. This
  candidate has exact non-documentation tree parity with that run.
  Initial native work used the preceding #359 merge `06070e06d0b4baff4dfa43b1ff1733821a0762ee`.

The explicit Java SDK wrapper submits a Runnable through the supplied executor.
It associates a validated task-entry marker with that submission only when
the wrapper runs on another Java thread. Pending submissions, inline
callbacks and ambiguous markers leave incomplete evidence. The recorder
limits in-flight handoffs and recorded facts and publishes through its
existing explicit snapshot. It retains neither arguments nor thread IDs.

`RuntimeManifest` v5 binds a handoff to the run, compiler context, build,
configuration and captured inputs. The offline resolver requires unique
execution-bound physical SDK instructions on both frame lines, selected
Java source and the direct method reference at the compiler-proved Runnable
argument. Existing closed v1–v4 formats cannot represent that association.
The v1 `async` flag by itself supplies no typed executor evidence. Repeated
facts for the same locations in a run share one proof. Graph/store formats
v1–v3 retain their existing reader behavior and need no migration.

`runtime import` publishes a separate `runtime_executor_handoff` relationship.
In `flow render --view process`, the static `JAVA_EXECUTOR` block remains
`SEPARATE`, `NOT_OBSERVED` and `UNKNOWN`. Its optional `executor_handoffs`
record references the observed run. During public replay the reader re-derives
the selected endpoints and reference IDs through the same resolver and checks
the run and service identity. It checks the closed generated record shape
before using the evidence. Other branches and control-flow edges remain
separate. The marker demonstrates the task entry. Completion,
deployment, global scheduling order and runtime availability remain outside
the observation.

The [runtime guide](../runtime-trace.md#java-executor-handoff-t003-s13-w04)
shows the explicit commands, and the
[native fixture](../../tests/fixtures/runtime-trace/ExecutorApplication.java)
covers one task, overlapping tasks, inline execution and an unentered
submission. [The acceptance record](../acceptance-inventory.md#t003-s13-w04--explicit-java-executor-handoff)
links the selected Java/Javac 21, JVM worker, closed protocol and static
boundaries to the scoped results. Other executor forms, coroutine/event
capture, reflection and Windows remain open.

## Cloud verification

Actual scoped fixture toolchain: Temurin Java/Javac 21.0.6+7 and pinned
JVM worker `021584a2c6b14626d8af4a6907aed1837dc7c8ee51da1d9ad56c3326b87e0e3b`.
Tests used designated disposable target directories and explicit capture.
The native legacy runtime and Spring async checks use their existing fixtures.

Exact focused native tree: `650e595111448d0d3d21d295b32c1f0f3dcfaec6`.
Cloud ran CPython 3.13.18 and pytest 8.3.4 with selected Java/Javac 21 and the required pinned JVM
worker. The following selection returned **24 PASS**, with zero failures,
errors or skips, 91 cases deselected and a process exit of 0. It covers the
existing v1 flag behavior, v2 capture/import and v3 Java interface dispatch,
plus two static Spring async process fixtures. Value-specific v4 cases were
outside this focused selection.

```sh
python3 -m pytest -q -p no:cacheprovider \
  tests/test_runtime_executor_handoff.py tests/test_runtime_trace_producer.py \
  tests/test_spring_proxy_async.py \
  -k 'executor or jdk21_interface_dispatch_binds or v2_runtime_requires_callable or v2_import_rejects or capture_status_is_preserved or runtime_import_retains_same_edge or process_stops_at_async_boundary or process_expands_async_self_invocation'
```

The Cloud run also supplied private JUnit and test temporary paths. Its
JUnit SHA-256 is `ab9847dfb7aaab6659ed1ab835a7b5551877735fbf958ef1eeb3e635971fdb22`.

On tree `d45af5d1f44cd91cca594617d51c6063f0e22181`, the negative control
showed that v5 previously accepted a typed observation with `NO_FACTS`.
The isolated test returned one failure and exit 1. Its JUnit SHA-256 is
`4ee2afc8bbe895342813dcf0cb6aa64c3341458e1638fdd653bf22ee8f7168d5`.
Tree `4d87719f24a17ccd37b1d0e73abd168adfac933f` similarly recorded one
failure and exit 1 when the process reader admitted a changed stored target
with the original task reference. Its JUnit SHA-256 is
`e4960c45a232de0df62f0349acdf76999739a2865fb765148f416c23e6260030`.

The direct saved-record control on tree
`072695c7db725c0b27e9b092815af2fb9009bbfe` used the valid real fixture record
and a local copy with one neutral unknown field. Its expected failure
returned exit 1, with JUnit SHA-256
`c4c0e6ce87a32930d30f450e63d893897eaec7d6fd6ab2ba28ca2cc54a3ab068`.

The final native cases reject those incompatibilities, a generic-only v5
manifest, and saved records missing the run start or service ID, preserving
the graph and capture. The public flow still projects the valid observation
with its original run, source and physical sites.

The three runtime guide commands also ran on the combined source tree
`0f4a0cbbfdaf6a9bc8ffeeb0611676f11a0b8486`, with the fixture's exact root,
compiler identity and entry substituted. All three commands returned 0
with empty stderr. The public flow retained both static executor boundaries
and one typed handoff. The source/class bytes and modes stayed the same.
Flow replay preserved the stored graph and published manifest. The probe's
flow SHA-256 is `0724c6a8a3aa11ee0c56d9627d18a07bcb7d4d83696e94ab013b561c179fa9ce`.

The complete ordinary Cloud suite ran on `0f4a0cbbfdaf6a9bc8ffeeb0611676f11a0b8486`, the verified
#361 tree plus the six W04 executable paths. It used CPython 3.13.18 and
pytest 8.3.4.

```sh
PYTHONPATH=src python3 -m pytest -q -p no:cacheprovider
```

The runner used private JUnit and test temporary paths. It recorded
**3,856 passes, 1,501 skips and one expected XFAIL**, with no failures or
errors in 831.20 seconds. The pytest process and wrapper both exited 0.
The default Java lookup in this run skipped all eight executor cases.
The separate pinned native run above executed all eight cases.

The standard JUnit SHA-256 is
`74f8fa3e51c2e2355bc9de4a8b2423209a1fb541000f239b8e251721f2b50a2f`.
The standard stdout SHA-256 is
`800c55c46089a15aa4a77373ddd8c6b5551d575ea4462459f3f9ebb7a9522adb`.
All 637 non-documentation Git paths match the documentation candidate.
