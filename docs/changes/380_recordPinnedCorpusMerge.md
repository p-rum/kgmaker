# Record the pinned W05 corpus merge

2026-12-28. T003-S11-W05 revision 2 and W05-AC05.

Pull request #362 merged at 12:36:57 UTC as
`5562973eb23662df1b747693006600dfb197a714`, with tree
`159452c65035c2a6a1865c90ce7a7648151bae2c`. Its ordered parents are the
accepted base `e39c3944dfb75f1f7737c0e941b4e8b50bf2b04a` and the
reviewed head `03bbdb5ab40748ea231a7335fef5715e71294606`.
The reviewed head and merged tree match. [Pull request #362](https://github.com/p-rum/kgmaker/pull/362).

The independent T045 project disposition was APPROVE on that exact pair
and tree, carried by a GitHub COMMENTED review. A separate steelman
review also approved the scope of the consolidation.
[Exact-head T045 review](https://github.com/p-rum/kgmaker/pull/362#pullrequestreview-6530423862).

The shipped consolidation verifies the bounded four-pin corpus and its
required reset, omission, resource and named compiler controls. It keeps
the exact Angular compiler caller separate from the missing-dependency
result, the Kotlin compiler and coverage boundaries, the unavailable
REST consumer and Spring Kafka source-only results. W05 delivery is
`MERGED` and its grade is `VERIFIED_IN_SCOPE` for that measured corpus.
[Evidence, commands and limitations](378_verifyPinnedAngularCompilerCaller.md).

This receipt updates the existing task ledger. W06 can now follow the
completed W05 dependency when this ledger update lands. W06 still
needs its own reference-host and regression-budget verification.
T047-S13 remains gated by W06 and T047-S12.

## Ledger verification

The ledger rejoin used actual main `922a6ac019cb0ab83970e26d4cc6ac268feb74dd`, tree
`406cdaf6f67e91f37d4d145404f21c1c618b1e12`, after #363. All 638 Git
entries outside `docs/`, including the root README and every test,
match that base in path, mode and blob.

Cloud CPython 3.13.18 and pytest 8.3.4 ran 16 completion tests with
raw exit 0 and zero failures, errors or skips. The isolated read-only
planner compared 154 items. It changed only W05, W06 and T047-S13.
W05 now has action `none`. W06 loses its W05 blocker and enters slot
6 with 32 jobs. With four jobs, dispatch moves from
`[T003-S11-W05, T003-S13-W03, T003-S13-W04, T039]` to
`[T003-S13-W03, T003-S13-W04, T039, T041]`. T047-S13 remains blocked
by W06 and T047-S12. Dependencies and all other item records match
the base.
