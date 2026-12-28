# Correct entity data-flow cycle truncation

T047-S09 / T047-R09 / T047-AC09. The fix was developed on official [#367](https://github.com/p-rum/kgmaker/pull/367)
merge `c782eea071e9f0d2716c99b9f2898b2b4fe3aeef` and tree
`2c4ac7c4552d6af403464fbb7edaf49e5158e0f5`. It was reapplied to the
same two source and test inputs on official [#368](https://github.com/p-rum/kgmaker/pull/368)
merge `b6b6960a69af09a7fd59193bf8d14363bb06a4c5` and tree
`d9e3a1e586abcdf71f3eeebba199a8b99e0058fa`.

The existing entity data-flow walker counted any outgoing edge at the depth
limit as truncation. For `a → b → a` at depth 1, it returned the complete
visible path `[a, b]` with `truncated: true`.

[`impact_paths`](../../src/kgmaker/dataflow.py) now checks whether a supported
edge leads to an existing node the traversal has yet to visit. The same cycle
reports `truncated: false`. Adding `b → c` keeps `[a, b]` as the visible path
and correctly reports `truncated: true`. The [regression](../../tests/test_dataflow.py)
checks the input graph and the exact result under reversed edge order.

The existing `kgmaker impact --entity ENTITY_ID --include-data-flow --format json`
command uses this walker. See the [CLI reference](../cli-reference.md#impact) for
its depth limit. The command, response fields and static evidence model are
compatible with existing callers. The task registry, quick-start command and
separate feature-context limits require no update. Broader contract traversal,
Kafka schema impact, Flyway target impact and stored-view invalidation remain
open. S09 stays `IN_PROGRESS / PARTIAL`.

## Verification

- Expected RED on the #367 product code with the new regression. The closed
  cycle returned the wrong flag after reaching the expected path. The existing
  directional and depth-limit control passed. Pytest recorded 1 failure, 1 pass
  and 7 deselections, raw exit 1 and expected-failure wrapper exit 0. JUnit
  SHA-256 `0d6e07d6ee00ec1f66765c07d9b33f3016d7192d4a1a4463941b59099cf3e0c4`.
- PASS on exact local code/test tree `1c1ecc44f0788a1587c59fc9ff015899c81acb0e`.
  Cloud CPython 3.13.18 ran `tests/test_dataflow.py` and three existing workspace
  controls from `tests/test_workspace.py` covering cross-repository impact,
  the ordinary entity CLI and fixture impact. The focused run recorded 12
  passed and no skips or errors in 1.29 seconds, raw and wrapper exit 0.
  JUnit SHA-256 `9c4060cb075fdc57e866b0ad85204ec628c80af7101510dcf3fe7f955a779e67`.
  No compiler worker was needed for these fixtures.
- An independent public CLI control on the #367-based fix initially exited 1
  with `ENOSPC` before creating its fixture. On the same tree with a private
  `TMPDIR`, `test_impact_cli_json_uses_current_sources` passed with no skips,
  raw and wrapper exit 0. Retry JUnit SHA-256
  `53a2887b62a86150c02067106ddac08b5b81cdeb364eb550ab8a419de332f78b`.
- Expected RED on #368 with only the new regression applied. Tree
  `0badb49ed3471bb0b97f9961a5f43b88ac899601` again returned the wrong flag
  for the expected path. Pytest recorded 1 failure, 1 pass and 7
  deselections, raw exit 1 and expected-failure wrapper exit 0. JUnit
  SHA-256 `cbceb7d29dd6dfd467aa62bf72c5989b5354f67e511a05e263752e5f92ec7459`.
- PASS on #368 with the two code and test leaves, tree
  `a46593e68f8690d605868f74c35081f8fda8dadb`. The previous focused controls
  plus `test_impact_cli_json_uses_current_sources` recorded 13 passed,
  no skips or errors, raw and wrapper exit 0. JUnit SHA-256
  `91eaea89c32a29459f636da10b3cfb296ddadc2aa0113c6657e9dbdad6fbf5f1`.
- PASS for the entire ordinary Cloud suite on the #368-based tree
  `a46593e68f8690d605868f74c35081f8fda8dadb`. It recorded 3,876 passed,
  1,489 skipped and one expected xfail in 813.09 seconds, with no failures
  or errors. Pytest, the wrapper and the tracked source check all exited 0.
  Compared with the accepted #368 JUnit, all 5,365 inherited named outcomes
  were identical. The cycle regression was the sole new outcome and passed.
  JUnit SHA-256
  `327a1f8f265406498d8693e63fbbe2c5f1fa691b449cf3090efea4587bbe2d01`,
  stdout SHA-256
  `6c20173ed64874ed9e9d06b55baeb95102f3d2d9c18ee358564e50275318e442`
  and named comparison SHA-256
  `b023ae41455d7434509e76caa9e2653fb6f832d9ae99339ebea0889e63f04c7f`.
- The isolated cap-free runner moved only six existing installed-worker
  tests to the beginning. It retained every other test in relative order
  with unchanged markers and no deselections. An earlier collection-only
  preflight exited 4 on the expected-order check before running any tests.
  The corrected order puts the new unittest in its normal name-sorted
  position. The final docs candidate retains all tested non-documentation
  paths, modes and Git objects. Independent T045 review remains pending.
