# Change 374 — Measure the remaining pinned corpus resources

- Date: 2026-12-28
- Scope: [T003-S11-W05-AC05](../tasks/T003-S11-05-benchmarkCorpus.md#revision-2--independent-fixtures-and-ground-truth). W05 remains PARTIAL.
- Documentation base: `363ab03d9afea1bc43d46628e96ef4659abc677d`.
- Measured products: `f4542dc23e1a01e04762bce0f775567e09cbbbba` for REST and Spring Kafka, and `a5cc7ed78fa3eb660b609ed8ffd9f903a0751a19` for Angular. Their package inputs match through the documentation-only integrations preceding this receipt.

The four standalone source-only cases now have per-process resource observations. The
[Kotlin MVC measurements](372_measureKotlinMVCSourceOnlyResources.md) are
unchanged. This receipt adds the other three to the existing
[corpus manifest](../validation/t003-s11-w05-corpus.json).

## Method

The exact Angular, REST and Spring Kafka audit pins were checked against 340,
153 and 868 tracked paths respectively. The Kafka source includes two
confined directory symlinks. Each case used two independent temporary
source materializations without a saved index. Each read started a fresh
KGMAKER process with the index already present. The host OS caches stayed
enabled. No target build, dependency installation or application run
occurred.

Every sample records end-to-end monotonic time through process exit and
Linux `wait4` peak RSS. The receipts identify the builds, installed wheels,
CPython, Git, host, CPU quota, memory limit and filesystem. Each reset's
source and index files were compared after every read by hash, mode,
size and nanosecond mtime.

| Case and operation | Samples | Elapsed seconds | Peak RSS KiB |
| --- | ---: | ---: | ---: |
| Angular scan | 2 | 2.270–2.426 | 45,544 |
| Angular production impact | 10 | 1.917–2.804 | 43,556–43,684 |
| REST scan | 2 | 2.479–2.716 | 88,136–88,408 |
| REST provider catalogue | 10 | 3.296–4.306 | 58,828–59,000 |
| REST consumer catalogue | 10 | 3.223–3.835 | 58,780–59,012 |
| Spring Kafka scan, lean launcher | 2 | 70.874–72.547 | 219,148–219,964 |
| Spring Kafka production query, lean launcher | 10 | 1.615–2.215 | 177,604–177,860 |

All 46 commands in the table exited 0 with empty stderr. The earlier
Kafka run also recorded 12 successful raw commands. A separate control
using the same `/usr/bin/true` child confirmed that the parent process's
RSS before exec can affect Linux's reported child high-water mark. The
lean-launcher Kafka repeat checked 9,380–9,384 KiB before each child spawn
and retained the original Kafka observations separately. The first
Angular harness reported exit 1 after successful commands because it
required cross-reset byte equality of the time-stamped index. The final
run verified equal public graph fingerprints and checked each reset's
index byte for byte across its reads. The initial REST audit reader
looked for a nonexistent output key. The final check uses exact HTTP
interface nodes and the original routes.

## Reproduced coverage

| Case | Index bytes | Files | Nodes | Edges | Repeated oracle |
| --- | ---: | ---: | ---: | ---: | --- |
| Angular | 1,165,796 | 233 | 549 | 507 | Eight direct importers, 14 affected production paths and zero test paths. |
| REST | 3,017,504 | 133 | 1,018 | 1,343 | 38 provider interfaces, ten frozen owner contract declarations and zero consumer interfaces. |
| Spring Kafka | 33,088,049 | 684 | 11,594 | 13,820 | Five exact ranked `KafkaTemplate` declarations with matching frozen stdout. |

The REST consumer catalogue retained `HTTP_CONSUMER_FACTS_UNAVAILABLE`.
The Angular and Kafka result sets matched their previous source-only
oracles. Static counts measure source coverage. Paired Angular/REST
workspace timing, RSS, index size and coverage remain open. The separate compiler
matrix and the [W06 reference-host budgets](../tasks/T003-S11-06-regressionBudgets.md)
retain their existing status.
