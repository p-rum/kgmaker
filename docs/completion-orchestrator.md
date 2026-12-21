# Completion planning

The CLI reads a structured repository inventory and linked specifications.
Use a separate inventory fixture. [T049-S08](changes/169_removeRepositorySelfUse.md)
disabled use of this workflow for KGMAKER development. Do not initialize this
checkout or call the planner against it.

## Plan and hand off work

The host supplies the worktree and agent identities. Preview the handoff before
using `--apply`. Choose one apply command.

```bash
kgmaker completion plan --root /tmp/completion-fixture --jobs 3
kgmaker task list --root /path/to/item-worktree
kgmaker task show "$KGMAKER_TASK_ID" --root /path/to/item-worktree
kgmaker completion handoff "$KGMAKER_TASK_ID" --root /path/to/item-worktree
kgmaker completion handoff "$KGMAKER_TASK_ID" --root /path/to/item-worktree --apply
kgmaker completion handoff "$KGMAKER_TASK_ID" --root /path/to/item-worktree --apply --token-budget 12000
kgmaker completion attribute "$KGMAKER_TASK_ID" "$ARTIFACT_ID" --actor "$HOST_AGENT_ID" --root /path/to/item-worktree
```

`plan` runs offline without a graph. `--jobs` accepts 1–32 and defaults to 1.
The JSON contains an inventory fingerprint, items keyed by ID and a bounded
dispatch list. Check delivery, verification, blockers, owner, specification
fingerprint, dependencies and PRs. A dispatch candidate does not launch a worker.

Handoff JSON containing a role packet is canonical and its wrapper is counted
against the initial role budget. The wrapper's top-level estimator and
token_estimate count its actual bytes (separate from the nested role packet's
estimate). Preview or apply the exact packet; only pass
the `packet` member once to the specialist. Its digest-named inventory and
Markdown are local audit files, not additional model input. Required budget
failure occurs before phase CAS. Source binding is checked at CAS and again at
publication; external mutation after a successful CAS can still interrupt the
separate packet publication rather than supply stale role evidence.

The planner reads `docs/production-analysis-progress.md`. Each linked item row
has six fields after the ID. Keep IDs unique, links inside docs/tasks and status
tokens intact. Use `- Depends on:` in specifications. A single nonempty
`- Verified dependencies:` line can require MERGED and VERIFIED_IN_SCOPE for
a subset of direct dependencies. A known FAIL blocks downstream work even
transitively. Inspect conditional dependencies for the requested variant.

Attribution records which host agent supplied an artifact. Confirm the current
task and artifact IDs before recording it. Host review, execution, Git operations
and publication remain separate. See [planner source](../src/kgmaker/completion.py)
and [project workflows](project-workflows.md).

<a id="záznam-implementační-epizody"></a>

## Record an implementation episode

In an isolated target, scan before editing without a Confluence export. After
the work and checks, run `kgmaker memory capture --base BASE --validation LABEL=STATUS`
with the actual base and outcome. Capture recomputes the local projection, checks
original bytes and shares a publication lock with semantic apply. A changed
artifact can return 2. A busy lock returns 3. Retry after the competing operation
finishes. Publish an updated graph separately. Historical episodes remain intact.
[Projection verification](changes/202_alignMemoryCaptureProjection.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/completion-orchestrator.md)
