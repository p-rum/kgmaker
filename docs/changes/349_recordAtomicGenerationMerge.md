# Record the atomic graph generation merge

2026-12-28. [T047-S05](../tasks/47_addReliableIncrementalContext.md) and
T047-AC05. [#320](https://github.com/p-rum/kgmaker/pull/320) merged into main
as `fe1193b5d85b5310eaa25a89ed01ebd925d2b4e7`. The ordered parents are
`b4fdee5ab695995ff82b77ffef1fee6f1570e767` and
`d5a25338026e84ab8174a3598c1c1abf603c4b5e`. The observed merge tree is
`5afbf49aee524b5e868a27330b075e2004a8436e`, matching the independently
reviewed head. [T045 review](https://github.com/p-rum/kgmaker/pull/320#pullrequestreview-6524932659)

The inventory records `MERGED/VERIFIED_IN_SCOPE` for the local graph and
Confluence publication behavior in [Change 334](334_preserveGraphGenerations.md).
The power-loss limitation in T047-AC05 still applies. The ledger edit only
changes these delivery records and the change-record index. It has no new
command, API, product source, test or graph schema changes.

The merge proof includes the prior source-identical full Cloud run with 3,817
passes, 1,468 skips, one expected failure and raw exit 0. Pinned K1/K2 cases
both passed, and the fresh exact integration passed 99 tests with zero skips
and raw exit 0. The optional current hosted compiler and review results were
unverified at merge. The prior source-identical Test run completed all nine
jobs successfully.

- PASS for the 63 completion and handoff tests on both the base and candidate
  in Cloud, zero skips and raw exit 0 on each.
- PASS for the isolated 154-row planner comparison. It preserves all
  dependency edges and blockers. Only T047-S05 changes action, from `resume`
  to `none`. T047-S09 was already eligible and moves into the dispatch list.
- PASS for the indexed diff check on the candidate. A repeat of the native
  acceptance and deployment checks is outside this ledger change.

## Integration after the incident ledger merge, 2026-12-28

Main `53ea0688f5a55f7b1ec57d5788428df6663c5dd9` merged #332. The only
conflict was the changelog index. Records 349, 347, 337, 334, 333 and 332
remain in descending order. Both accepted ledger updates are preserved.

The current isolated comparison again preserves all 154 tasks, dependencies
and blockers. T047-S05 alone changes from `resume` to `none`. T061-S02
stays retired. The dispatch keeps T047-S09 and adds T003-S11-W05. The
current base and candidate each passed 63 completion and handoff tests
with zero skips and raw exit 0. The indexed diff check passed.
