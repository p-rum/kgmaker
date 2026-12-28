# Record the incident regression merge

2026-12-28 · [T061-S02, T061-AC03 and T061-AC04](../tasks/61_connectReleaseEvidence.md#t061-s02--link-an-incident-to-a-regression-and-a-follow-up)
· [T052-S01 and T052-AC01](../tasks/52_addCompletionOrchestrator.md)

[PR #319](https://github.com/p-rum/kgmaker/pull/319) merged into `main` at
00:12:51 UTC. The [delivery inventory](../production-analysis-progress.md#atomické-položky)
and [acceptance matrix](../acceptance-inventory.md#real-project-audit-criteria)
now record the merge. They retain `VERIFIED_IN_SCOPE` for the incident and
regression workflow checks documented in [Change 333](333_traceIncidentRegressions.md).

| Revision | Commit |
|---|---|
| PR base | `3eee721a8e9e63f3b70e045f841a51bba70b258c` |
| PR head | `4bc9cc0958fbc20c57013e5b8b7dc4d603d9efbc` |
| Actual merge and inspected main | `97d9c59cdf6d56ae15ca75b9fdf4648617a04bc5` |
| Merged file tree | `865a6bfbbbf02b75ec59cfd407a84e7258e823d6` |

The [final PR Test run](https://github.com/p-rum/kgmaker/actions/runs/52144431128)
completed all nine jobs successfully. Its [CPython 3.12 job](https://github.com/p-rum/kgmaker/actions/runs/52144431128/job/161260119326)
checked out synthetic merge `27dc8db5837274bffa4b6d9a056660c8150c86cd` with
the same parents and file tree as the actual merge. It recorded 3,758 PASS,
1,467 SKIP and one expected XFAIL. GitHub review submissions inspected for
#319 refer to earlier heads.

## Ledger verification

The existing [planner](../completion-orchestrator.md) reads this delivery
field. The current [incident CLI and examples](../delivery-workflow.md#incident-follow-up)
apply to the recorded workflow.

- PASS in the GitHub connector for the merge SHA, base branch, ordered
  parents and exact synthetic test tree.
- PASS with an isolated Cloud copy of the complete 154-row inventory.
  T061-S02 changes from `resume` to `none`. Its T046-S06 and T061-S01
  delivery dependencies remain satisfied. The planner retains every
  declared dependency edge and leaves its isolated input bytes intact.
- PASS with `python -B -m pytest -q -p no:cacheprovider
  tests/test_completion.py tests/test_completion_handoff.py` in Cloud.
  The before and after runs each recorded 63 passes, zero skips and raw exit 0.
- PASS for the four-file indexed diff check against the actual main base.
- NOT_RUN for a new full suite, native replay, current installed-wheel replay
  and W07. The incident tests carry their recorded fixture and receipt scope.
  Production deployment and incident resolution have separate evidence.

## Integration after the S08 ledger merge, 2026-12-28

Main `b4fdee5ab695995ff82b77ffef1fee6f1570e767` merged #322. Its tree
matches the isolated comparison above. The only conflict was the changelog
index. Records 347, 337, 333 and 332 remain in descending order. The
completion and handoff suite passed 63 tests with zero skips and raw exit 0
on the combination. T047-S09 stays eligible and the planner retires T061-S02.

## Integration after the atomic generation merge, 2026-12-28

Main `fe1193b5d85b5310eaa25a89ed01ebd925d2b4e7` merged #320. The
changelog and inventories joined cleanly. The candidate changes four ledger
and change-record files relative to this main, preserving its graph
publication sources and tests. The isolated completion and handoff suite
passed 63 tests with zero skips and raw exit 0. The indexed diff check passed.
