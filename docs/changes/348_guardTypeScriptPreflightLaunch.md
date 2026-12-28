# Guard TypeScript launcher observations across project preflight

2026-12-28. [T003-S10-W01](../tasks/T003-S10-01-stageContentCache.md), steps
1 and 3–5, scoped AC01–AC04. Base `97d9c59cdf6d56ae15ca75b9fdf4648617a04bc5`
with tree `865a6bfbbbf02b75ec59cfd407a84e7258e823d6`.

The TypeScript worker completed project preflight before inspection captured
its launcher inputs. An input change after preflight could become the baseline
for analysis and publication. `inspection.inspect_frontend` now captures the
existing launcher witness before handshake and passes it to
`extraction_cache.InspectionStages`. The stage's existing freshness guard
checks observed inputs before analysis and through publication. It retains
observations for incomplete closures. Command arguments, graph and cache
formats, and the JVM inspection path remain compatible. Persistent replay
remains disabled under [#116](https://github.com/p-rum/kgmaker/issues/116).

The existing command still runs explicit TypeScript analysis. A detected
launcher change returns `STALE` with exit 3.

```bash
kgmaker inspect frontend --root ./ui --tsconfig tsconfig.json
```

Cloud ran the Linux fixture against the pinned Node 24.22.3 and TypeScript
5.7.3 distribution. The fixture changes `LD_LIBRARY_PATH` to an empty temporary
directory after the real project response. It checks the CLI result, graph
revision, JSON/Markdown/Mermaid bytes and mtimes, and cleanup. The steady case
publishes a resolved call with `BYPASS`.

- RED, raw exit 1, 1 FAIL / 1 PASS / 0 SKIP on test-only tree
  `9ea9242a9acd7dc8577594f367c5292f194630d0`. The drift case ran project
  and analysis and returned exit 0. The steady control passed.
- GREEN, raw exit 0, 6 PASS / 0 SKIP on product and test tree
  `6d8b3dd4309ca949183dd05332bf944c552d43ed`. The drift case stopped after
  preflight with exit 3 and preserved the published generation.
- The full stage-cache unit module on the corrected source passed 113 tests
  with zero skips, raw exit 0. The targeted result overlaps two of these tests.
- Indexed diff check passed. The full standard suite, native JVM tests,
  Windows, customer targets and hosted CI were not run for this correction.

```bash
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export KGMAKER_REQUIRE_WORKERS=1
python -B -m pytest -q -rs -p no:cacheprovider --tb=short \
  tests/test_stage_content_cache_actual.py -k actual_typescript_binds_launcher_across_preflight
python -B -m pytest -q -rs -p no:cacheprovider --tb=short \
  tests/test_stage_content_cache.py tests/test_stage_content_cache_actual.py \
  -k 'incomplete_node_launch or actual_typescript'
python -B -m pytest -q -rs -p no:cacheprovider --tb=short tests/test_stage_content_cache.py
```

## Integration after the S08 ledger merge, 2026-12-28

Main `b4fdee5ab695995ff82b77ffef1fee6f1570e767` merged #322.
The sole conflict was the changelog index. The integration keeps both
ledger updates and the numbered records in descending order. All production,
test and configuration bytes match the previously published PR head.

On that exact predecessor tree the whole standard Cloud suite had 3757
passes, 1470 skips, one expected failure and raw exit 0. This later
documentation-only join passed 176 targeted checks with zero skips, raw
exit 0 and a clean indexed diff check.


## Integration after graph publication and the incident ledger, 2026-12-28

T003-S10-W01 steps 1 and 3–5, scoped AC01–AC04. Integrated published
head `7458fb76e2485fe92dbbe84bba1ab9265f9d033f` (tree
`12f9f2b63e7608db73c6d2f7536c8025a796bd44`) with main
`fe1193b5d85b5310eaa25a89ed01ebd925d2b4e7` (tree
`5afbf49aee524b5e868a27330b075e2004a8436e`) after #320. The merge was
clean. The two production files and the native test exactly match the
published head.

- Whole standard Cloud suite on the exact combined tree
  `3ae2df5fe050bff19b47abc54ba18311de1c62ba` passed 3817 tests with
  1470 skips and 1 XFAIL. Raw pytest exit 0.
  It ran on Python 3.13.18 with pytest 8.3.4 and the required Markdown parser.
  Optional worker and platform cases reported skips in the standard suite.
- The six focused checks on the same tree passed with zero skips and raw
  exit 0. The native TypeScript worker used Node 24.22.3 and TypeScript 5.7.3.
  The drift case returned exit 3 before analysis and preserved the last
  graph generation and Markdown and Mermaid views.
- The #332 and #334 ledger merges advanced main through
  `53ea0688f5a55f7b1ec57d5788428df6663c5dd9` to
  `cbc81210ab12634d80c812c30bc8b19d50ae4c83` (tree
  `77954a5087345fd98d1edbbcbc64214665ed6170`). Both changed documentation
  only. The final rejoin's only conflict was the changelog index. The
  resolution keeps 349, 348, 347, 337, 334, 333 and 332 in descending order.
  The accepted S05, S08 and T061-S02 rows match current main. Every path
  outside `docs/` matches the whole-suite tree. On this rejoin (tree
  `e68ed313340eed983e3b9174b4054542f5ea5bde`), 176 cache and completion cases
  and both native TypeScript preflight cases passed with zero skips, each
  run with raw exit 0.

```bash
PYTHONPATH=src KGMAKER_REQUIRE_MARKDOWN_PARSER=1 python -B -m pytest -q -rs -p no:cacheprovider
PYTHONPATH=src python -B -m pytest -q -rs -p no:cacheprovider \
  tests/test_stage_content_cache.py tests/test_completion.py tests/test_completion_handoff.py
KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src python -B -m pytest -q -rs -p no:cacheprovider \
  tests/test_stage_content_cache_actual.py -k actual_typescript_binds_launcher_across_preflight
```

The dedicated native JVM suite, Windows, customer targets and hosted CI on
this integrated candidate are `NOT_RUN`. W01-AC01 remains `PARTIAL` and
persistent replay remains disabled under #116.

## Verified merge, 2026-12-28

[#333](https://github.com/p-rum/kgmaker/pull/333) merged as
`95936172841f67548bdc702f0c619a3cf5cfe804`. Ordered parents
`cbc81210ab12634d80c812c30bc8b19d50ae4c83` and
`e721a64ed0c61632ffa046ffc4fd05b892d046a4` produce the reviewed tree
`2a8d48877dab98786935dee3bb51439bdcbab48d`. Whole standard evidence was
3,817 passes, 1,470 skips and one expected failure, raw exit 0. The final
focused and real TypeScript selections passed 176 and two tests respectively
without skips. W01-AC01 remains PARTIAL. [T045 review](https://github.com/p-rum/kgmaker/pull/333#pullrequestreview-6525111699)
