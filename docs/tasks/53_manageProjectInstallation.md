# T053 — Upgrade and uninstall target project integrations

- Task ID: T053
- Revision: 1
- Date: 2026-11-24
- Status: SPECIFICATION
- Baseline: `edb65e57ca4de1743c810689c78e069cd86b2b41`
- Depends on: init and T050 skills. Follow the T049-S06 migration design. Host profiles and Git authorization remain separate.

## Scope

- T053-R01. Share one Python template inventory between init and upgrade. Record installed content fingerprints in a versioned `.kgmaker/install-manifest.json`.
- T053-R02. Use `kgmaker upgrade [--root PATH] [--dry-run] [--force]` to synchronize with the installed distribution, adding new outputs and retiring old ones. Modified files block the entire plan unless forced. Install the Python package separately.
- T053-R03. With the same options, `kgmaker uninstall` removes managed outputs, owned ignore rules and **all of `.kgmaker/`, including user notes, configuration and history**. Preserve unrelated files and rules elsewhere.
- T053-R04. Without a manifest, match known historical fingerprints. Filenames alone are insufficient. Reject unknown versions, corrupt manifests, unsafe paths and unresolved conflicts before writing. Restore original files on caught publication errors.

Use `cli.py`, `installation.py`, historical fingerprints, `skills.py` and `artifact_templates.defaults`. Preserve the graph, store and distributed instruction content. Exclude global package removal, application or toolchain execution, deletion of user exports outside `.kgmaker`, host reload and concurrent installation edits.

## Steps and acceptance

### T053-S01 — Inventory and ownership

- Depends on: T050-S01.

T053-AC01. Record ownership during init, preserve unrelated files and retain content and modification times on repeat runs.

### T053-S02 — Upgrade

- Depends on: T053-S01.

T053-AC02. Simulate a distribution change across agents, hooks, skills, references and templates. Cover missing and retired paths and legacy migration.

### T053-S03 — Uninstall

- Depends on: T053-S01.

T053-AC03. Remove the integration and its data idempotently. Preserve the application and unrelated instructions, skills and ignore rules.

### T053-S04 — Failures and distribution

- Depends on: T053-S02 and T053-S03.

T053-AC04. Check that dry runs, conflicts, invalid manifests, symlinks and publication errors leave files unchanged. Exercise the CLI from another working directory and `upgrade` from an installed wheel built from a [complete Git archive](../compiler-inspection.md). See [distribution verification](../changes/283_buildWheelFromCurrentSources.md).

## Migration and completion

Match exact historical fingerprints in legacy projects. Unknown or modified integrations require manual reconciliation or explicit force. Preserve existing files and editable template pairs during ordinary `init`.

Include focused regressions, examples, an English change note, README, capability guide, status matrix, acceptance inventory and a reviewable PR. Recovery from process interruption or power loss during publication and live host reload remain outside the guarantees.
