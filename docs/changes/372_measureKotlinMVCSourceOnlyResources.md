# Change 372 — Measure Kotlin MVC source-only resources

- Date: 2026-12-28
- Scope: `T003-S11-W05`, `T003-S11-W05-AC04` and `T003-S11-W05-AC05`.
  Delivery stays IN_PROGRESS and verification stays PARTIAL.
- Documentation base: `a5cc7ed78fa3eb660b609ed8ffd9f903a0751a19`.

## Exact inputs and procedure

[Kotlin MVC](https://github.com/spring-petclinic/spring-petclinic-kotlin/tree/c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae)
commit `c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`, tree
`9ca83ee0d10f5f4235261241d61ddafd9fc787c9`, was materialized
twice from its GitHub tree. Each isolated target matched all 108 tracked
paths by bytes and modes and started without a saved index.

The independent rerun used the exact product from
[#354](https://github.com/p-rum/kgmaker/pull/354),
`f4542dc23e1a01e04762bce0f775567e09cbbbba`, tree
`e1355e132066f6a05a2340db6352bd4c0c6230bf`. All 178 package
input paths were verified. The offline-built and installed wheel SHA-256 was
`1b0e0e4cf6b28be2272aa72ef4cea2f6640f4e05e8988488c6de7c65176a8e4f`.

Cloud Environment ran Linux 6.18.64 x86_64 on AMD EPYC 7763, affinity CPUs 0–4,
a four-CPU cgroup quota and a 16 GiB cgroup memory limit. The targets were
in tmpfs, with neither Git metadata nor saved KGMAKER state at the start.
The interpreter was Python 3.12.14, Git was 2.56.1 and Git was the only
executable on the command PATH. The locale was C.UTF-8 and the two
`PYTHONHASHSEED` settings were 21 and 22. Cold denotes
the missing index. The rerun left OS caches as is. Initial wheel setup
hit the full default temporary filesystem before measurement. Moving TMPDIR
to the private tmpfs allowed the wheel build and the complete rerun.

```sh
python -B -m kgmaker scan --root "$TARGET"
python -B -m kgmaker query --root "$TARGET" --scope production --limit 5 OwnerRepository.findByLastName
```

Each reset ran one scan followed by five reads of its saved index.
[Change 307's process measurement](307_validateUnchangedLocalQueries.md#actual-pinned-installed-wheel-measurements)
was applied using `perf_counter_ns` from launch through exit and Linux `wait4`
for peak RSS in KiB. Each query ran in a fresh process. The table retains
every sample in order. All stderr streams were empty.

| Reset seed | Command | Exit | Elapsed ns | Peak RSS KiB |
| --- | --- | ---: | ---: | ---: |
| 21 | Scan | 0 | 1186133730 | 62916 |
| 21 | Query 1 | 0 | 592883821 | 55736 |
| 21 | Query 2 | 0 | 603546080 | 55732 |
| 21 | Query 3 | 0 | 590637458 | 55728 |
| 21 | Query 4 | 0 | 537680043 | 55740 |
| 21 | Query 5 | 0 | 515260180 | 55728 |
| 22 | Scan | 0 | 1116501077 | 63032 |
| 22 | Query 1 | 0 | 747836066 | 55648 |
| 22 | Query 2 | 0 | 537059098 | 55736 |
| 22 | Query 3 | 0 | 424711214 | 55732 |
| 22 | Query 4 | 0 | 554713002 | 55736 |
| 22 | Query 5 | 0 | 458200824 | 55564 |

## Observed index and read fences

Both scan outputs were identical. Each `.kgmaker/graph.json` was 1,026,538
bytes, schema v2, with 70 indexed files, 421 nodes (237 production, 130
test and 54 unknown), 430 edges and 430 evidence rows. Each stored context
was SOURCE_ONLY with PARTIAL coverage. All tracked target files matched the
pin through scan. Every read preserved the tracked sources and the saved
index, with unchanged hashes, modes, nanosecond mtime and sizes for all
112 regular files in each indexed target.

All ten query stdout streams matched each other and the exact production
[Change 369](369_verifyKotlinTestDataAndOracleOrder.md) stdout SHA-256
`37d28023cdc368b7b8db036d19f913d7af853dc7a97acfeda5567f938eb107fc`. Five rows
retained the [frozen labels](../validation/t047-s16-frozenOracle.md#query-2--ownerrepositoryfindbylastname)
`O-D0` at rank 1 and `O-C1` at rank 2. The controller remained
`SYNTAX_CANDIDATE`. Production results contained no test path.

## Evidence and remaining work

The complete independent receipt is the `independent_rerun.evidence` object
under the Kotlin MVC observation in the
[corpus manifest](../validation/t003-s11-w05-corpus.json). Its original
4,158-byte JSON can be recovered by encoding it as UTF-8 with sorted keys,
compact separators and one trailing LF. The expected SHA-256 is
`5dd94016fb0d8cf9005f09feb8c645cf9d688e1cb147680d4678707dcb0df48f`.

The same manifest retains the earlier measurement separately on
[#353](https://github.com/p-rum/kgmaker/pull/353) `a7b24d824fe13cbb5a588047b45c40875abf38b2`
with Python 3.13.18 and its own installed wheel. It recorded 12 zero exits
and the same production stdout digest and index counts. The earlier capture
recorded raw receipt SHA-256
`97a751f1f477196ea4761bb9fcc5e062eb04ed6eb3c2ab223435bf8f07de30c3`.
The temporary artifact was lost on executor reset. The earlier fields are
transcribed observations, independent of the recoverable rerun receipt.

PASS for both index resets, all 12 processes, the fixed stdout checks and
the source and index fences in the independent rerun. Target dependencies,
build, tests and application runtime were unused. Compiler workers and the
W06 reference-host, latency target and percentile checks were NOT_RUN.
W05 resource measurement remains open for Angular, REST, the paired
Angular/REST workspace and Spring Kafka. The compiler matrix remains open.

The [progress record](../production-analysis-progress.md) and
[acceptance inventory](../acceptance-inventory.md) link this receipt.
Cloud verification on the exact joined tree ran `python -m pytest -q -p
no:cacheprovider tests/test_completion.py` with JUnit output. All 16 planner
tests passed. The full product suite was NOT_RUN for this documentation change.
The receipt uses the existing commands and corpus schema.
