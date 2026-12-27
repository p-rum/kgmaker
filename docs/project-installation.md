# Install, upgrade and remove a project integration

Install the Python distribution first. Run these commands in the **target project**.
Use `--root PATH` to select another existing directory. Restart the host after changes.

```sh
kgmaker init
kgmaker upgrade --dry-run
kgmaker upgrade
```

`init` creates missing integration files and records ownership in
`.kgmaker/install-manifest.json`. Schema 1 records the distribution version, hashes,
preserved files and the exact ignore rules added. Keep this manifest when copying
an installation. Repeating ordinary initialization preserves existing files and
timestamps. Template pairs have additional protection even with `init --force`.

`upgrade` uses the installed package to refresh managed agents, hooks, instructions,
Junie commands, skills, references, templates and ignore entries. It adds missing
files and removes recognized retired ones. It preserves graph data, analysis history
and local notes. Neither the Python environment nor the project is built or updated
by this operation. Resume a profiled task with [`kgmaker task status TASK_ID`](project-workflows.md#resume-one-current-task); `task show` remains the raw stored document.

## Resolve conflicts

Read WRITE, REMOVE and PRESERVE as a plan. A conflict stops the whole plan with
exit 2, including dry runs. Merge local edits manually or use `--force` only to
discard edits to managed files. The manifest protects files previously preserved
as foreign. Force cannot repair an invalid manifest, unsafe paths or a modified
managed ignore block.

Without a manifest, recognition uses known content fingerprints (including the
legacy baseline `edb65e5`) and exact ignore lines. An unknown file at a known path
can conflict. **Legacy force can replace or delete local instructions**, including
`.github/copilot-instructions.md`. Review a dry run and back up first.

## Uninstall

```sh
kgmaker uninstall --dry-run
kgmaker uninstall
```

**Back up everything needed from `.kgmaker/` before uninstalling.** Removal includes
that entire directory, even custom templates, notes, caches, configuration, tasks
and history. Edited managed integrations outside it block ordinary removal.
Unrelated agents, source files, exports outside the managed area and user ignore
rules survive. The Python package stays installed. Repeating removal is safe.

The Python entry points are `kgmaker.cli.init(root, force=False)` and
`kgmaker.installation.run(root, command, force=False, dry_run=False)` for upgrade
or uninstall. The latter returns 0 on success and 2 for conflicts, invalid inputs
or I/O errors. Managed paths reject symlinks and unexpected file types.
See [installation tests](../tests/test_installation.py).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/project-installation.md)
