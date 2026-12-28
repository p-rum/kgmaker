# Change 376 — Measure paired Angular and REST resources

- Date: 2026-12-28
- Scope: [T003-S11-W05-AC05](../tasks/T003-S11-05-benchmarkCorpus.md#revision-2--independent-fixtures-and-ground-truth). W05 remains PARTIAL.
- Tested KGMAKER: [merge #354](https://github.com/p-rum/kgmaker/pull/354), `f4542dc23e1a01e04762bce0f775567e09cbbbba`, tree `e1355e132066f6a05a2340db6352bd4c0c6230bf`.
- Documentation base: `dbe0a143e5a5c7c8b9da60b36013f14297957b8e`.

This receipt measures the paired workspace catalogue from
[Change 370](370_verifyPairedAngularRESTCatalogue.md). The separate
[standalone measurements](374_measureRemainingPinnedCorpusResources.md)
retain their evidence.

## Verified inputs and method

Two temporary, independent workspace copies each used the exact signed
Angular and REST pins. Their trees matched `a7d5d5688a782b44f233f13c6c77ae9feafba6be`
and `de888513debfd09deb97914e418758af63078ea4`. The Git objects and all 493 source
files matched the original bytes and modes, and both repositories were
clean before each scan. The declared two-repository manifest SHA-256 was
`ccb81f1ee5fe34fa0c69d5a01b290da8ec2a961ef9489736a509c4c5c678a2a4`.

CPython 3.12.14 used the offline-built and installed wheel
`1b0e0e4cf6b28be2272aa72ef4cea2f6640f4e05e8988488c6de7c65176a8e4f`. Each process was timed from launch
through exit with a monotonic timer. A separate lean launcher recorded
its resident memory before spawn and the child peak RSS from Linux
`wait4`. The two independent no-index resets ran on the recorded Cloud
host with a 4-CPU quota and 16 GiB memory limit. Host caches remained
enabled. No target dependencies, build, worker or application run was
needed.

```sh
python -B -m kgmaker scan --root "$PAIR/angular" --no-docs
python -B -m kgmaker scan --root "$PAIR/rest" --no-docs
python -B -m kgmaker architecture interfaces --root "$PAIR" --workspace "$PAIR/workspace.json" --scope production --catalog http-providers --capture-local --format json
python -B -m kgmaker architecture interfaces --root "$PAIR" --workspace "$PAIR/workspace.json" --scope production --catalog http-consumers --capture-local --format json
```

Each reset ran five alternating provider and consumer rounds in fresh
processes. All 24 commands exited 0 with empty stderr.

| Operation | Samples | Duration seconds | Peak RSS KiB |
| --- | ---: | ---: | ---: |
| Angular scan | 2 | 2.371–2.833 | 38,708–38,744 |
| REST scan | 2 | 2.505–2.942 | 88,148–89,292 |
| Paired provider catalogue | 10 | 5.819–6.932 | 81,680–83,728 |
| Paired consumer catalogue | 10 | 5.963–7.001 | 81,576–83,764 |

## Read fences and coverage

The source-only indexes held 1,165,796 Angular bytes (233 indexed files,
549 nodes and 507 edges) and 3,017,504 REST bytes (133 files, 1,018 nodes
and 1,343 edges). All 498 files outside Git metadata preserved hash, mode,
size and nanosecond mtime during every catalogue read. The ten provider
outputs matched each other and reproduced 38 REST contract declarations
including all ten frozen owner operations, with no handlers and UNKNOWN
runtime and deployment. The ten consumer outputs matched each other and
reported zero HTTP interfaces and `HTTP_CONSUMER_FACTS_UNAVAILABLE`.

The [canonical raw record](../validation/t003-s11-w05-corpus.json) has
SHA-256 `7bd1dd6983441364874d24ab84369437a27369815188a8a0d38110a2c521dc4e`. The remaining compiler matrix and separate W06
reference-host budgets retain their existing status.
