# Inspection cache and change impact

<a id="použití"></a>

## Read the stage result

Repeat inspection against the same target and toolchain. The PATH and locale
examples assume local POSIX tools and ASCII paths.

```bash
kgmaker inspect code --root ./service --repo-id service --module core --source-set main --scope production
kgmaker inspect code --root ./service --repo-id service --module core --source-set main --scope production
kgmaker inspect frontend --root ./ui --repo-id ui --module app --source-set main --scope production --tsconfig tsconfig.json

PATH="./tools:$PATH" kgmaker inspect frontend --root ./ui --tsconfig tsconfig.json

LC_ALL=C kgmaker inspect code --root ./service
```

Inspect `cache.version` (extraction-stages-1) and `cache.stages`. A saved
candidate does not guarantee replay. Explicit inspection still performs worker
handshake, analysis and projection. BYPASS reasons include UNVERIFIED_REPLAY,
INCOMPLETE_INPUT_CLOSURE and CACHE_SIZE_LIMIT. An incomplete closure still
requires live validation. See [cache costs](changes/262_skipDiscardedCacheWork.md).

<a id="klíč-a-kontrola-odvozených-údajů"></a>

<a id="store-kompatibilita-a-limity"></a>

## Inputs and publication

The key binds the actual root, repository, module, source set, variant, scope,
configuration, selected build and source inputs, discovery results, classpath,
bytecode, worker distribution, launcher, platform, extractor code and upstream
results. Display names alone cannot authorize reuse. JVM inputs include ct.sym
and locale settings. Linux checks include launcher configuration, observed native
libraries and loader environment. A change during inspection can return STALE
(exit 3). See [launcher checks](changes/252_bindJvmLaunchConfiguration.md) and
[verification library](changes/257_bindLinuxJdkVerifyLibrary.md).

<a id="lokální-zápis-grafu"></a>

### Local graph publication

Scan and update check source snapshots before writing. A concurrent change can
invalidate publication. Inspect status and resolve the input problem before
retrying. Keep the last valid graph for diagnosis.

```bash
kgmaker status --root ./service
kgmaker check --root ./service
```

<a id="historická-změna-jvm-zdrojů"></a>

<a id="historické-důvody-volání-jvm"></a>

### Historical JVM changes

A refreshed local graph can retain changed or deleted source paths from an older
compiler context. A historical caller needs rechecking against the selected current
context. A historical diagnostic cannot establish a current call.
[Source drift](changes/276_preserveHistoricalJvmSourceDrift.md) ·
[Caller checks](changes/279_preserveHistoricalJvmCallerRechecks.md)

<a id="místní-čtení-s-volitelnou-konfigurací-flyway"></a>

<a id="historické-důvody-vlastněných-omezení-flyway"></a>

<a id="nedostupný-migrační-adresář-flyway"></a>

<a id="nečitelný-migrační-soubor-flyway"></a>

### Flyway ownership

An unchanged declaration can need RECHECK when the migration creating its table
changes. Confirm that the complete replay still establishes both owner and
constraint. Unreadable migration files, inaccessible directories and configuration
changes require fresh validation. Never treat a failed read as proof of absence.
Check explicit and implicit workspace inputs as well as local sources.
[Ownership](changes/282_preserveHistoricalFlywayOwnerRechecks.md) ·
[Local publication](changes/241_guardLocalFlywayScanPublication.md)

<a id="závěrečná-kontrola-zápisu-workspace"></a>

### Workspace publication

Recheck captured sources and migration inputs across repositories before writing.
A changed input invalidates the combined result. Resolve the drift and repeat the
operation with the same workspace selection. See [workspace proofs](flyway-workspace-proofs.md),
[explicit inputs](changes/248_bindExplicitWorkspaceFlywayInputs.md),
[implicit inputs](changes/249_bindImplicitWorkspaceFlywayInputs.md) and
[source validation](changes/254_guardWorkspaceSourcePublication.md).

<a id="selektivní-dopad-změn"></a>

## Selective change impact

Use evidence-only impact to inspect stored dependencies without rebuilding.
Supply repository-relative paths. Distinguish a direct change from downstream
rechecks and unsupported dependencies.

```bash
kgmaker impact --root ./service --evidence-only --format json \
  src/main/java/Api.java src/main/resources/db/migration/V1__schema.sql openapi.json
```

For a composite foreign key, inspect each local member as well as the owning
migration. Keep the distinction between schema evidence and live data.

```sh
kgmaker impact --root ./service --evidence-only --format json \
  src/main/resources/db/migration/V2__second_local.sql
```

See [local members](changes/291_indexLocalForeignKeyMembers.md) and
[reverse indexes](changes/145_buildReverseDependencyIndexes.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/stage-content-cache.md)
