# TypeScript configuration and freshness

The TypeScript compiler interprets extends, baseUrl, paths, include, exclude,
project references and options. Exclusion limits root discovery. An imported file
can still be an input. Inspection emits no JavaScript and starts no package manager.

## Snapshot and offline validation

The worker captures absolute input paths and SHA-256 hashes in `project.input_files`.
`project.input_discovery` records file, directory and realpath observations, directory
entries and symlink targets, plus package manifests and lockfile presence along
selected configuration ancestors. TypeScript handles glob matching. The provider
rechecks these observations offline under `typescript-input-discovery-1`.

Changing a previously missing dependency can invalidate the context. Membership
changes in a visited directory may trigger conservative reinspection. Unrelated
configurations and unused excluded content need not change the result.
Keep compiler inputs outside `.kgmaker/`. Preflight and analysis must agree, and
publication rechecks inputs. Malformed or mixed snapshots cannot replace the last
valid graph. Limits include 20,000 positive files and 100,000 directory entries.

## Reinspect a stale project

```sh
kgmaker inspect frontend --root ./frontend --tsconfig tsconfig.app.json
kgmaker status --root ./frontend

```

Use the explicit command reported for the selected context. Status does not
rebuild. See [historical verification](changes/45_scopeTypeScriptConfigFreshness.md)
and [callback resolution](typescript-callbacks.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/typescript-freshness.md)
