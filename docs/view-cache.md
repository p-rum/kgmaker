# Derived view cache

`get_or_build_view` stores one versioned ViewDocument. Supply complete workspace
and graph snapshots, every rule version, scope and context selection. Even a
previously missing provider can change the result. A miss rebuilds the whole
view. The example assumes you have captured the inputs and defined the builder.

```python
from pathlib import Path

from kgmaker.view_cache import get_or_build_view

view = get_or_build_view(
    Path(".kgmaker/views/topology.json"),
    workspace=workspace_snapshot,
    graph=graph_snapshot,
    rules={"topology": "service-topology-view-1", "ownership": "service-ownership-1"},
    scope="production",
    context_selection=selection,
    expected_baseline_fingerprint=expected_baseline_fingerprint,
    builder=lambda: build_topology(workspace_snapshot, graph_snapshot, selection),
)
```

Derive the expected fingerprint from the same current inputs. Dependencies are
rechecked after building and immediately before publication, including nested
mutations. Invalid or incompatible cached data is a miss. A failed builder
leaves the previous artifact intact.

Use `prepare_view`, `prepare_snapshot_view` or the topology helper to validate
a result before writing. Preparation creates no file. Publishing a hit does
not rewrite it.

```python
from kgmaker.service_topology import prepare_service_topology_cache

pending = prepare_service_topology_cache(captured, Path(".kgmaker/views/topology.json"))
validate_consumer_requirements(pending.document)
view = pending.publish()  # Explicit commit after consumer validation succeeds.
```

Read process reviews separately and supply current annotations if the result
depends on approvals. Revalidation can invalidate a view. The cache conveys
no approval or additional confidence.

## Topology CLI

Caching requires an explicit option.

```sh
kgmaker architecture topology --capture-snapshot topology-inputs.json \
  --view-cache .kgmaker/views/topology.json
```

Use a dedicated regular file without symbolic links or hard links. For local
capture inside a repository use `.kgmaker/views/`. Keep capture inputs, selectors,
workspace and cancellation files separate. The CLI validates the output, writes
and flushes stdout and publishes only on success. A strict failure (4) leaves
the cache unchanged. Atomic replacement can fail after stdout was written,
so check the exit code (2 on publication failure).
See [verification](changes/121_invalidateDerivedViews.md).

Local capture with `--expected-fingerprint` rejects a different current
topology with exit 3 and preserves the previous cache. For an explicit
HTTP mapping, changed OpenAPI content can leave the edge unresolved when
the declared release hashes still refer to the earlier bytes. Verify the
new contract and update those declarations explicitly. The next matching
capture rebuilds the whole topology cache and agrees with uncached replay.
[Scoped native regression](tasks/47_addReliableIncrementalContext.md#t047-s09--fingerprint-kontraktů-a-vysvětlitelná-hranice-dopadu).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/view-cache.md)
