# Reuse selected paths in graph projection

2026-12-28. T047-S18, T047-R18 and T047-AC18.

The accepted starting point is commit `3e2b043d2355f50807a7b38d398c15834a39d2ea`,
tree `2ad4af197ab5c8c3d3f3ccb80869096ce7bf2321`. The current source-only
candidate has tree `c78390985b36706c11a515112ae6d57fdae6464f`, exactly the
accepted tree plus the single projection change.

`views.project` now builds the selected node paths once. The existing
file and diagnostic filters share that set. Files keep their existing
dictionary traversal order, and diagnostic filtering retains its existing
scope, context and omitted-path checks. The change is confined to
`src/kgmaker/views.py`. The existing validated-read proof, file and
configuration checks, and final generation guard govern the read.
The change preserves graph output, command arguments, configuration and saved
index formats. Find the existing query usage in the [CLI reference](../cli-reference.md)
and [README](../../README.md).

```sh
kgmaker query KafkaTemplate --limit 6
kgmaker query KafkaTemplate --limit 6 --read-timings
```

The measured W06 reference series on the #364 package returned 30 matching
queries after three warm-ups. Its nearest-rank p95 was 2.188538014 seconds
against the declared 2-second budget. The raw reference receipt has SHA256
`eda6f2e968cf0453a8ae56db160635013be2af6d28b32c7af87212a2663af8e4`.
A separate baseline cProfile diagnostic attributed 2,423,470 calls to the
membership generator at `views.py:1084`. The candidate diagnostic produced
the same output and recorded zero calls to that generator. The diagnostic
receipt has SHA256
`c65276795a23268302f5fdb237708e22a0b124d520e1a2af9fd941fcbac1ff6b`.
The separated candidate series was frozen before sampling against the same
reference host and the explicit new wheel and launcher. The candidate
reference record SHA256 is
`ab1e6c3ab4a086aea661bb37c09e6b1d1f4897c8ed2601dd653e38971c01dfb3`.
Both launchers used the EPYC 7763 host with a four-CPU quota, 16 GiB,
tmpfs and CPython 3.13.18. The console launcher fingerprint is the only
changed field in the host descriptor. The observed competing loads are
recorded with both series.

Three warm-ups and 30 measured candidate query processes exited 0 with
empty stderr and no timeouts. Every stdout matched the independently
indexed oracle and the baseline. Both source/index fences matched.
The candidate p50 was 1.672254895 seconds and nearest-rank p95 was
2.068949285 seconds, with two measured requests over 2 seconds and
182,696 KiB peak RSS. The separate timing companion reported
`VALIDATED_SOURCE_READ` and zero extractions. Its graph load and ranking
stages took 0.72850 and 0.25309 seconds. Both nearest-rank p95 values
exceed the 2-second W06 threshold, so both W06 timing outcomes are FAIL.
The candidate raw receipt SHA256 is
`ba3ebc59fe45b4c1c96225f40e9c787bac798bc0c2a39a42693c814a0b7e4a95`.

A third predeclared series measured a separate candidate that also cached
navigation path filtering. All 33 processes exited 0 with matching stdout
and source/index fences. Its nearest-rank p95 was 2.655380169 seconds
and its median was 2.0852079895 seconds, so the 2-second W06 gate returned
FAIL. The raw receipt SHA256 is
`98325ce9114ae534aa1e6618ece01891c51bec7e4a8e9d75840db16eb8b3b121`.
That navigation change and its regression test were excluded from this
revision. The three recorded latency outcomes are a limited comparison of
separate runs on the same host with the observed loads in their receipts.
W06 performance verification remains open.

## Cloud checks recorded on the source-only candidate

- Focused freshness, scope, context and ranking suites recorded 318 passes
  and four optional JVM/TypeScript skips in the base environment.
  JUnit SHA256 `d4d046c200323c913ae397e2cf162477c11223700405f31d6a247776912d0688`.
  The four skipped cases passed in a separate pinned Java/TypeScript run,
  with four passes, zero skips and raw/wrapper exit 0. JUnit SHA256
  `72109871451f559dc52ad7ce9f908f6cd69d9a19baa10dcf8bf3eb3fcdc87306`.
  The isolated run used javac 21.0.6, the K1 worker, Node 24.22.3 and
  TypeScript 5.7.3 through the selected worker home.
- All four scans and queries on the small independent graphs exited 0.
  Query stdout is byte-identical across launchers, both reads validate
  freshness with zero extractions, and the inputs and indexes match
  their before-read fences. Receipt SHA256
  `0d03cc4bff2930c6d4203c53f110e4f21db8179868e49738d288e65c1e196e9e`.
- Each candidate scan, status and query on the independently built pinned
  Kafka graphs exited 0. Both regular query outputs match the original
  full-oracle SHA256
  `be0c82c8a901c840c1fadc0f12b5692faf05702741fb2867a56aafae56c4fc7e`
  (2,440 bytes), with `VALIDATED_SOURCE_READ`, zero extractions, and exact
  source and index fences. The 868 tracked inputs include two local
  symlinks. Receipt SHA256
  `86ee0f234509da7c8f59c41890e083a8bd6325003999771b6c03be7be20909f7`.
- The offline candidate wheel has SHA256
  `f4add4e5776ae80c812d3a42489e656e9c7130616f3873bafe4026e91c451888`.
  All 144 Python payloads under `kgmaker/` match its isolated source tree.
- The initial cross-engine diagnostic query against the historical base
  index hit the 60-second timeout after the base query exited 0. The wrapper
  log SHA256 is
  `a2f88d6ea854b6fb0ff729c433d35d73133be25b9e9df79dcc40cea901c80993`.
  Engine fingerprints include the package source. The candidate then
  generated its own indexes and passed the independent replay above.
- `git diff --cached --check` PASS on the frozen one-file source change.
  The initial ordinary suite on the exact accepted #364 tree plus this
  patch exited 1 after 3,856 passes, 4 failures, 1,497 skips and 1 expected
  failure. All four failed rendering checks reported `FileNotFoundError`
  while launching `node`. They had reached the renderer harness invocation.
  That first historical attempt remains recorded as FAIL. The JUnit SHA256 is
  `e2da4d6e592040b1b260053c9904bd25d9572bb19da99e2a5a23ba0146e6d856`.
  A prior prospective run with an additional independent test was
  interrupted after 869 passes and 346 skips (pytest exit 2). Its partial
  receipt is separate from the exact current release-track suite.
- The isolated #364 control reproduced the same four missing-Node failures
  with raw exit 1. Its JUnit SHA256 is
  `b0936ce259503481364f1e77dad207176225ba09877fd685d85ea73a87e138a2`.
  Node 24.22.3, the lock-matched Mermaid 11.4.1/jsdom 26.0.0 runtime and
  Markdown-it 3.0.0 then ran all four checks successfully on #364 and on
  the exact source-only candidate. Both runs exited 0. Baseline JUnit
  SHA256 `25cecc70525e3a592dbaf77805f2b049d9ee121e2a768a4343b293dbdac093a1`,
  candidate JUnit SHA256
  `6dba75a416f0dfb0fd6dc0a8e826804ea5b48270482a59bc845300b68e400436`.
- The second ordinary Cloud suite supplied the pinned renderer and
  passed the four renderer checks. It exited 1 after 3,856 passes,
  2 failures, 1,499 skips and 1 expected failure. The failing tests start
  a fresh Python CLI for verification policy and task status. The
  `task status` subprocess resolved an older installed CLI, and the
  policy subprocess gave empty stdout. The unbound CLI help confirmed
  that the older install lacks `task status` and the required policy
  argument. Its diagnostic SHA256 is
  `846d7d74e1763172ba725b394429f20767f935d3d3dbbb201ce95ead35accdbb`.
  The second attempt also skipped 12 checks that require normal POSIX
  permission enforcement. Its JUnit
  SHA256 is
  `fa1ba883c742bd08644ef3ea56dbc7d24eb22e5c0cd1f4083652eb9d135df5f4`.
- Both failing subprocess checks passed on #364 and on the source-only
  candidate once child imports used the exact source path and checks ran
  under the ordinary nonroot user. The preflight confirmed the source
  package and both CLI entrypoints from an unrelated directory. Baseline
  JUnit SHA256 `343dcaabd6aa244ef8ff45aeb6ad985185da05a75eae43dfc4588e9db4ab7dbd`,
  candidate JUnit SHA256
  `d660a009ce623ec7e55c8c0f1f36c3bf84e59c48a6f1f68df3c8e17b338af7b8`.
- The third ordinary Cloud attempt used the correct source with a user
  namespace that accidentally retained effective capabilities. That allowed
  actual reads of mode-000 fixtures despite the nonroot user ID. It was
  interrupted after 988 passes, 12 failures and 366 skips. Pytest exited 2.
  The partial JUnit SHA256 is
  `7a4ef12b2ba43809fdc201484a0e22b8cdf7dafcb1849cc9ba3f3be4ec723418`.
  Two Flyway controls reproduced the permission assertions with capabilities
  retained, then both passed after the runner dropped its capabilities.
  Those JUnit SHA256 values are
  `7d04e4f2a715f226314797c04baa262e058b425e0e963ecf2fb2337cd214c197` and
  `360e86450cfb5d2526b0e453bc040a726c959a1f7e667b52d529959a2cfce525`.
- The final ordinary Cloud run uses the exact candidate source and pinned
  renderer under the nonroot user with no capabilities after loopback setup.
  Preflight verified denied file and directory reads at mode 000. All 18
  previously affected checks passed with zero skips before the whole suite
  started. Preflight JUnit SHA256
  `9606fb8750e6a1e6da8fba6ad9616875cf6894a8b699a6a2580038ab4612bf5d`.
  The complete ordinary invocation ran all 5,358 cases. Pytest exited 1
  with 3,868 passes, 1,483 skips, one expected failure and six setup errors
  in the installed-worker test class. The class failed while bootstrapping
  pip in its second environment. JUnit SHA256
  `1865913016f8a4871c1fc399f68882bc24e62fedacd4a9d56d5f1fd8f48c1246`.
- The same setup separately reproduced `[Errno 28] No space left on
  device` from the nested pip installer after available tmpfs fell from
  242,581,504 to 2,191,360 bytes. The untruncated output SHA256 is
  `ee9664a6be1a38b13d2fc9a5a866196e178b557eaee049d1650341e99d03c1ba`.
  After reclaiming completed scratch space, a run of the same six tests
  on the identical source and toolchain passed two tests and skipped four
  for the same unavailable JVM or TypeScript prerequisites seen earlier.
  Pytest exited 0. The Cloud command session recorded wrapper status 1
  after pytest wrote its verdict and the tracked source fence matched.
  The wrapper status cause is unverified. Supplemental JUnit SHA256
  `ac0f273741311c1f70a19717d017b1d854fc89a2ebc60cfaa1ea7e087ee2f9d5`.
- The independent T045 reviewer accepted complete named source-bound
  coverage with ENOSPC recovery for the scoped ordinary gate. Across
  the two executions, replacing only the six setup errors with their
  supplemental outcomes gives 3,870 passes, 1,487 skips and one expected
  failure. The original complete invocation remains recorded as pytest
  raw exit 1. The source and test entries remained byte- and mode-identical
  in both attempts. Named comparison SHA256
  `4907e2b20ec33cdde3d44996133c22240e79f82695608de2e39f168aa999b86f`.
- The isolated completion planner ran with 4 and 32 job slots on the
  accepted and candidate inventory fixtures. Each comparison covered 154
  items and preserved dependencies, statuses, actions and dispatch order.
  The shared T047 specification fingerprint changed for S01 through S19
  when the S18 evidence link was added.

## Remaining verification

Independent final review and merge gates are pending. Optional worker
coverage is recorded separately above. Hosted GitHub Actions evidence
is `NOT_RUN` for this local candidate. W06 performance verification
remains pending.
