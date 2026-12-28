# 377 Report required-field impact for a bound OpenAPI request

- Date: 2026-12-28.
- Task: [T047-S09 / T047-R09 / T047-AC09](../tasks/47_addReliableIncrementalContext.md#t047-s09--fingerprint-kontraktů-a-vysvětlitelná-hranice-dopadu).
- Accepted base: `06070e06d0b4baff4dfa43b1ff1733821a0762ee` (tree `b6fc406f4b620242b9bf536373fe5e705f83e678`).
- Delivery: local candidate at the focused verification checkpoint. T047-AC09 remains PARTIAL.

## Behavior

Existing file impact follows imports, compiler aliases and calls. The new
explicit comparison pairs two independently validated local workspaces for
one production HTTP mapping on the requested OpenAPI operation. It reuses the
existing T013 capture and attachment and the T014/W07 mapping. Both sides
need current compiler occurrences, matching scope and operation, and their
own exact raw release pins. The selected Java handler and TypeScript call
must have matching verified source bytes and locators across the two
captures. Their capture-specific IDs and evidence remain distinct.

```bash
kgmaker impact --workspace after/workspace.json --before-workspace before/workspace.json \
  --scope production --format json @server/openapi.json
```

A normalized change in top-level required names emits the old and new
versioned fingerprints and two static `RECHECK` targets. The evidence path
links the operation, selected handler and explicit mapping to the typed call.
Missing or ambiguous proof yields an unresolved frontier without rechecks.
The comparison reads the two local inputs and does not publish an index or
refresh compiler evidence. Existing ordinary local, workspace and
saved-evidence invocation contracts remain compatible.

The report stays PARTIAL. The selected static boundary supplies no runtime
execution, deployment, payload compatibility or release equivalence. General
dependency traversal and cycles, other stored views, Kafka and Flyway changes,
and broader provider discovery remain open. See the [CLI guide](../production-scope.md#compare-a-required-property-change-in-a-bound-openapi-request).

## Verification

- RED on accepted `1edc3fb5f4c169505db51cc232347a0352b1a446` with the added
  native test. The two compiler fixtures captured successfully and ordinary
  CLI parsing rejected the comparison flag with code 2. Pytest exited 1
  with 48 passed and the one new failing case.
- PASS on staged source/test tree `9d2fbaa782ffdc3e632cde362215901963d3594b`.
  `PYTHONPATH=src python -m pytest -q tests/test_impact_boundaries.py tests/test_t013_attach_interface_contracts.py`
  completed with exit 0, 56 passed and zero skips. JUnit SHA-256
  `5b8daeb9df8ce2a816c4cfd7269cd654f1275f1220fe49c1f6e86bfe9997d710`.
  This used actual Temurin/Javac 21.0.6 and the locked TypeScript 5.7.3
  worker under Node 24.22.3. The controls include unchanged required names,
  stale pins and explicit re-pinning, a same-route replica and ambiguity,
  unsupported OpenAPI 3.1 fingerprinting, the existing manifest/provider
  snapshot mismatch guard, invalid CLI combinations and current ordinary
  file impact. Both workspace inputs and saved inspections were fenced for
  read-only comparison.
- PASS on the independent Cloud standard run on the same source/test tree
  `9d2fbaa782ffdc3e632cde362215901963d3594b`. The usual
  `PYTHONPATH=src python -m pytest -q -p no:cacheprovider` run with a private
  JUnit path and pytest temporary directory exited 0 (wrapper 0).
  CPython 3.13 recorded 3856 passed, 1493 skipped and 1 expected xfail
  with no failures or errors in 949.40 seconds. JUnit SHA-256
  `62cc4141c451e0dcc8501727246cdac082255d4b603d3e99accd6b366a5a414a`.
  All 634 non-documentation Git paths match the documentation candidate.
  Independent T045 review remains the release gate.
