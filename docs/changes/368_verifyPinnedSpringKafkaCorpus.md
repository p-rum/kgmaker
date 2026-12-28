# Change 368 — Verify the pinned Spring Kafka corpus

2026-12-28 · `T003-S11-W05` / `T003-S11-W05-AC05` · PARTIAL.

The [corpus manifest](../validation/t003-s11-w05-corpus.json) records the four
public pins, expected sets and observed SOURCE_ONLY results. This note adds
the Spring Kafka reset and query receipt to [Angular](365_verifyPinnedAngularCorpusOmission.md),
[Kotlin MVC](366_verifyPinnedKotlinCorpusResets.md) and
[REST](367_verifyPinnedRESTOwnerDeclarations.md). The cases use the existing
CLI under [W05](../tasks/T003-S11-05-benchmarkCorpus.md#revision-2--independent-fixtures-and-ground-truth).

## Exact inputs

Two clean, separate Cloud targets each reset to [Spring Kafka](https://github.com/spring-projects/spring-kafka/tree/5c9c927e187f432025df3b7158e7d02559c8b866)
`5c9c927e187f432025df3b7158e7d02559c8b866`, tree
`85ec85b4352d0c25923c80290467f476021dcf73`. Both matched all 868
tracked paths and raw Git bytes and modes, including 858 regular paths,
eight executable paths and two relative directory symlinks confined within
the checkout. The canonical source manifest SHA-256 was
`23a00c7bfc656996db967a83cfed1f43d5dd9caa9d865b53ce8d7704c488a4da` for both.

The initial raw-byte preflight caught CRLF checkout conversion in
`samples/sample-08/gradlew.bat` and `samples/sample-09/gradlew.bat`.
Local scratch Git attributes suppressed those two conversions in the final
resets and preserved the official tracked attributes, blobs and modes.

Python 3.13.18 used the offline-built and installed [#348](https://github.com/p-rum/kgmaker/pull/348)
wheel, SHA-256 `0e1d949d714d091e6f91e0567f9206c8d015e1c12ec85d26d755a644474a411f`.
Product `992f8b7f7abe2cb2f0c8ceb39f2fa2815e79d04f`, tree
`f918a2081699289d87ab2ca9755f219312e612df`, has identical non-documentation
paths and modes to actual base [#351](https://github.com/p-rum/kgmaker/pull/351)
`e48abad433bc595465ff1b9acfed0d25d7cc6891`, tree `ee6b05d4ac290d9ab9a66a7509dfe3f934699059`.

## Existing CLI and frozen labels

```sh
python -m kgmaker scan --root "$TARGET"
python -m kgmaker query --root "$TARGET" --scope production --limit 5 KafkaTemplate
python -m kgmaker check --root "$TARGET"
```

All six commands exited 0 with empty stderr. The outputs matched byte for
byte across `PYTHONHASHSEED` values 21 and 22. Scan indexed 684 files and 13,820 relationships.
The query stdout SHA-256 was
`17cea54b6b1bbdb324f370f006c677adb2159480de91231515ea66e607c856cd`.
Checks reported 11,594 nodes. The two graph files differed only in
`generated_at`. Each saved graph and generated documentation stayed
byte-identical through its reads.

The [manual oracle](../validation/t047-s16-frozenOracle.md#query-1--kafkatemplate)
fixed the expected declaration, constructors, direct caller locations and
distractors before the runs. All five scored results were the exact
`KafkaTemplate.java` declarations `K-D0` through `K-D4` at lines 99, 160,
173, 188 and 214, with the type first. Documentation examples appeared
only among lower-ranked diagnostic ties. Production output excluded test
suggestions. The five direct caller locations `K-C1` through `K-C5`
were checked in the source. These are manual source observations and the
query output carries declaration evidence.

Toolchain execution, a combined REST/Angular consumer binding, the
changed-test-data and distinct reordered-result controls, and corpus-wide
performance measurements remain unverified in this receipt. [W06](../tasks/T003-S11-06-regressionBudgets.md)
retains its W05 dependency.
