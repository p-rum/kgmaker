# Separate the model payload from local evidence inventory

Date: 2026-12-21.

- Task: [T047-S17](../tasks/47_addReliableIncrementalContext.md#t047-s17--separate-audit-inventory-from-the-model-budget), T047-R17 / T047-AC17.
- Base: `b1803e7927bacf482b6c88270498451b0deea30d`. Direct prerequisites [S14](300_canonicalNativeGraphOrder.md) and [S16](301_recordContextRankingMergeReceipt.md) are merged and verified in scope.
- Delivery: PR_OPEN candidate [#287](https://github.com/p-rum/kgmaker/pull/287); independent review and merge remain separate.
- Exact product tested: local `7149864fd3aee7f1be5204897a37b778d111e258`, actual published product `fb24c77f369d245d3d08e5fc9f063a498dabf083`, identical tree `87aac79bf00e1c59eea7b3007fa30d1578e0d8be`. This note/evidence is separate from the tested source and tests.

## Problem and scope

The independently frozen S16 oracle and measured pinned production queries
([Change299](299_unifyContextRanking.md), [current S16 measurements](../validation/t047-s16-integratedRankingEvidence.json))
showed that the complete mandatory local metadata exceeded an 8,000-token request:
761,793 estimated tokens in Spring Kafka and 31,906 in Kotlin MVC Petclinic;
zero optional excerpts in either. The host also had instructions to read the
full packet and candidate template. These are measured S16 artifacts and old
size estimates, not a captured historical model invocation.

S17 changes feature preparation, serialization and task-context allocation, not
the shared S16 ranking scores, compiler workers, semantic patch format,
runtime/data availability logic or graph fingerprint schema.

## Implementation and compatibility

- `model_payload.py` owns one canonical JSON renderer and
  `utf8-json-ceil4-v1`: ceil(final UTF-8 bytes including LF / 4), with the
  estimate's own digits counted. The feature packet schema-v1 still owns the
  complete local manifest and graph/evidence IDs, contexts, coverage, ranking,
  pending work, candidate template and revisions. Its additive split
  `payload_version: 1`, `inventory_digest` and `payload_digest` bind both views
  to the same snapshot/revision; the existing packet identity covers all
  fields except itself. The audit excludes model excerpts, budget and split
  fields from its digest. The model body excludes the transport packet ID,
  its own digest and CLI status from its digest. The entire actual delivered
  envelope, including those excluded transport fields, is counted.
- `feature.prepare` uses the full S16 rank internally; reserves exact request,
  answers, instructions, actionable unresolved dataflow/artifact/documentation
  risks and pending investigation, context limitations and supported safeguard
  records (otherwise explicit UNKNOWN), then source-cited definition, caller
  and test leads. Diagnostic details on exact/linked/selected source paths are
  retained; unrelated repetitive dataflow/artifact gaps are grouped by
  reason/code counts with full local entries available for targeted retrieval. Optional supporting text fills only uncovered ranges if it
  fits; partial files do not imply complete source coverage. Local detailed
  omitted-source messages remain available but are not duplicated into the
  model. Sensitive paths and credential-looking config lines are suppressed;
  redacted line numbers are explicit.
- `feature_context.py` reuses graph ranking, pinned source hashes and existing
  JVM masking, balanced delimiter and test framework helpers. For the actual
  Kafka source-only graph, there was no supported/syntax caller hit to any
  exact declaration. The fallback accepts only a ranked Java subclass with
  a unique exact owner, compatible package/explicit import and actual
  explicit first-statement super invocation, quoting both class declaration
  and constructor call. No synthetic graph edge or score, no overload,
  dispatch/runtime claim. Existing test caller witnesses or narrow
  source-only annotated JVM test-body syntax (exact owner, typed field or
  construction) support a separate test role. Bare Kotlin field use requires
  an unshadowed typed field and an immediate test body; unrelated receiver,
  comments/strings, ambiguous owner, wrong package and local/parameter shadow
  are declined. Exact owner/annotations, typed receiver and test import/field
  source lines are required citations when available at the minimum budget.
- New `feature payload --analysis ID` reopens the verified current bounded
  envelope read-only. Prepare/revise deliver that canonical stdout as the sole
  initial model input, not a second large pending list. Old packet and receipt
  inspection/report paths retain the old identity and never rewrite them.
  Legacy packets without a split need a new explicit prepare to obtain a
  bounded model payload. Digest checks are integrity checks, not signatures.
  Host instructions, CLI reference, README and feature/workflow guides
  describe mechanical local candidate-template population and individual
  on-demand evidence retrieval outside the initial budget.
- Task context preserves full pre-truncation role candidates in a
  content-addressed local inventory, bound to the selected graph/snapshot
  and checked by receipt readers. The exact role JSON remains the existing
  workflow packet ID owner. Required request, workflow instructions,
  validations, warnings, accepted paths, safeguards, approval, verification
  and lineage cannot be dropped; optional role lists are trimmed with counts.
  Markdown is human audit only. Completion handoff counts its canonical
  wrapper with its own exact estimator/estimate, captures the exact next packet before CAS, binds advancement to
  the captured source fingerprint, and publishes captured bytes rather than
  re-allocating after phase advance.
- A mandatory underflow returns the computed minimum and missing categories,
  without writing packet/history/cache/template or advancing a phase.
  Snapshot/source changes fail closed. Existing multi-file publication is not
  a cross-process transaction: external source mutation after successful
  phase CAS can still interrupt separate role-packet publication rather than
  produce stale evidence. No added target builds, database, network calls or
  compiler contexts. Existing S07/S08 traversal and runtime safeguard
  extraction are not implemented by S17; unsupported safeguards remain UNKNOWN.

## Verification

Independent frozen-oracle acceptance uses scope `all` for positive production
plus separately scoped tests (the old S16 production-scope quantitative count
is not a same-scope S17 count). Production scope continues to report
outside-requested-scope test suggestions; full local inventory remains available.
The two external Git pins are:
- Kotlin MVC Petclinic: `c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`; exact query `OwnerRepository.findByLastName`.
- Spring Kafka: `5c9c927e187f432025df3b7158e7d02559c8b866`; exact query `KafkaTemplate`.

Build from an immutable detached product tree with the prepared local Python
environment (no new dependencies), install the built wheel in an empty venv,
then use fresh local pinned target clones:

```bash
python -m pip wheel --no-deps --no-build-isolation -w /tmp/wheel .
/tmp/wheel-venv/bin/pip install --no-deps --no-index /tmp/wheel/kgmaker-*.whl
# Write exactly the query into s17-requirement.txt in each disposable target.
for budget in 8000 64000; do
  /tmp/wheel-venv/bin/kgmaker feature prepare --root "$TARGET" --scope all \
    --requirement s17-requirement.txt --id "s17-$budget" --token-budget "$budget" > "$OUT/$budget.json"
done
/tmp/wheel-venv/bin/kgmaker feature payload --root "$TARGET" --analysis s17-8000 > "$OUT/8000-reopen.json"
cmp "$OUT/8000.json" "$OUT/8000-reopen.json"
# Independent stdlib verifier reads the exact captured stdout and local source/artifact bytes.
```

Preliminary results, **not final certification**: the first source-only smoke
succeeded at 8k on both pins, before explicit redacted-line metadata. The
preliminary installed wheel on `55884863` fit both pins, but independent
review found missing safe bare Kotlin test usage, nested receiver ambiguity,
missing mandatory typed receiver/annotation proof and the disconnected
diagnostic inventory exceeding the bound. All were corrected in the current
product with focused public regression tests. The preliminary full command
without an inherited absolute PYTHONPATH reported 3,371 PASS / 1,444 SKIP /
1 XFAIL / 11 FAIL (nine CLI subprocess failures and two superseded small-budget
contract tests); a corrected focused invocation with explicit absolute
PYTHONPATH and updated required-context assertions passed 210 / 1 SKIP.
The final full and installed checks below, rather than these earlier
commands, establish current evidence.


### Final exact product results

Wheel `kgmaker-0.1.0-py3-none-any.whl`, SHA-256
`60cdee33215057f395b592e496c0595003f6872e71718e28b2c8189eee5ee187`;
installed import resolved to the isolated venv site-packages, not checkout
PYTHONPATH. The full pinned artifact-derived record includes exact rendered
SHA-256, inventory and payload digests, source hashes and role ranges, full local
counts, and one independently checked omitted local evidence reference per
case: [model-payload evidence](../validation/t047-s17-modelPayloadEvidence.json).
Both targets use only content-verified SOURCE_ONLY contexts; no compiler
context was manufactured or target application/test executed.

| Target, budget | Actual UTF-8 bytes | Estimated tokens / minimum | Local packet bytes / canonical audit bytes | Complete / omitted-or-partial sources |
|---|---:|---:|---:|---:|
| Petclinic, 8,000 | 31,853 | 7,964 / 2,567 | 281,915 / 221,091 | 12 / 91 |
| Petclinic, 64,000 | 125,924 | 31,481 / 2,567 | 374,345 / 216,916 | 55 / 48 |
| Kafka, 8,000 | 31,832 | 7,958 / 2,286 | 7,497,226 / 6,821,382 | 8 / 809 |
| Kafka, 64,000 | 255,732 | 63,933 / 2,287 | 7,720,035 / 6,818,770 | 32 / 785 |

The minimum estimate differs by one for Kafka's two analysis ID lengths. Both
8k reopen commands are byte-identical to actual prepare stdout, independently
counted including LF. The local inventory at both budgets contains 103 sources,
421 allowed graph IDs and 351 evidence inventory rows for Petclinic; 817 sources,
11,594 IDs and 10,908 evidence rows for Kafka (scope all, not S16 production).

| Role, both budgets | Petclinic selected / eligible (excerpts) | Kafka selected / eligible (excerpts) |
|---|---:|---:|
| Definition | 1 / 1 (2) | 2 / 8 (2) |
| Caller | 1 / 1 (2) | 1 / 1 (2) |
| Test | 1 / 4 (3) | 1 / 39 (3) |

Dropped role candidates are explicitly lower ranked or have no verified
source-role excerpt. Petclinic keeps seven related actionable dataflow
diagnostics in the model and 21 other diagnostics as grouped counts; Kafka's
19 disconnected parser diagnostics are grouped (all detailed entries remain
local). The public 240-disconnected-diagnostic regression retained all three
selected roles at 8k (minimum 1,507 vs the preliminary unbounded-diagnostics
minimum 12,856). The required role identities
and all cited ranges are identical between 8k and 64k. A stdlib checker with no
KGMAKER import computed canonical digests and measured delivered raw bytes;
it independently checked every source range against actual pinned file bytes,
hashes, source graph IDs and target IDs, explicit config redaction line
positions, complete-file coverage and omitted local evidence addressability.
The frozen pre-S16 oracle was not relabelled. Petclinic cites owner interface
line 33 plus JPQL/read-only method lines 41–49; the controller typed field 42
and actual route/call 70–76; test framework import 4, typed field 9 and test
method/calls/assertions 11–18. Kafka cites the implementation class 96–104
and constructor 160–166; the direct-super source lead 34 and 48–51 in
RoutingKafkaTemplate; actual Jupiter import 46, test declaration 144–145 and
test construction/assertions 155–169 in KafkaTemplateTests. These are static
leads, not resolved runtime/coverage claims.

| Exact check | Result |
|---|---|
| `PYTHONPATH="$PWD/src" <prepared-python> -m pytest -q` on detached immutable product; optional native bundles absent | PASS: 3,385 passed / 1,444 skipped / 1 expected xfail (243.21 s), exit 0 |
| Installed wheel, four fresh pinned scope-all prepares at 8k/64k, two 8k payload reopens, independent final-byte/inventory/source-oracle checks | PASS: four prepare / two reopen / two byte-identity comparisons; all exact role/source and binding checks |
| Focused public S17 feature/context/hand-off/gap tests after corrections | PASS: 155 passed; final relevant-risk focused slice 6 passed. Included tiny budget read-only failure, exact fit/one short, Unicode/escaping, supported mandatory guard and risk, 240 real disconnected diagnostic candidates, missing source, edited audit/payload, legacy packet and receipt mismatch, exact canonical handoff wrapper and nested/other receiver negatives. |
| Actual installed-wheel legacy read | PASS: both preserved S16 production packets inspected with `feature.load_packet`; `feature.model_payload` rejected legacy bounded delivery (exit/code 3), exact original bytes unchanged. Petclinic SHA-256 `ef506afbe84213e01d7b49ea7de5e1afd69eea106df218f3a21486a863b832e3`, Kafka `00cbec3e109e92e3deba9e7b2f2db390692985da8dee747fc4575b68588d9d06`. |
| Evidence-only progress/inventory validation | PASS: 16 isolated inventory/planner fixture tests (`PYTHONPATH="$PWD/src" <prepared-python> -m pytest -q tests/test_completion.py`); evidence JSON/link/diff checks pass and src/tests unchanged from exact tested tree. |
| Native supplementary direct fixture checks | PASS: 3 passed / 0 skipped, exit 0 (411.97 s); actual javac ranking CLI fixture and same-line/adjacent-line Java runtime data-check authority/receipt tests. Existing prepared worker/JDK21 only; exact command below. |

Supplementary real-worker command on the same immutable source used the
previously prepared S16 worker assets (worker source unchanged from base),
Temurin JDK 21.0.6+7, actual K1 worker JAR SHA-256
`021584a2c6b14626d8af4a6907aed1837dc7c8ee51da1d9ad56c3326b87e0e3b`:

```bash
JAVA_HOME=<prepared-JDK21> PATH="<prepared-JDK21>/bin:$PATH" \
  KGMAKER_WORKERS_HOME=<prepared-S16-worker-home> KGMAKER_REQUIRE_WORKERS=1 \
  PYTHONPATH="$PWD/src" <prepared-python> -m pytest -q -rs \
  tests/test_evidence_ranking.py::test_actual_javac_ranking_fixture_and_public_cli \
  tests/test_runtime_value_presence.py::test_actual_java_value_presence_affects_only_matching_live_data_check
```

The latter runs two explicit synthetic fixture variants, same-line and
adjacent-line. These are product regression tests of preserved context /
receipt / live data-check authority, not execution of either pinned external
target. No new worker dependencies were fetched.

Observational Kafka final prepare took about 141 s (8k) and 145 s (64k)
when run concurrently with other checks; reopen about 69 s. These are not
controlled performance measurements or S18/W06 acceptance; this step favors
source-safe preflight and leaves fast reads to S18. No broad native/hosted CI
certification is claimed. #285/#284 compiler-worker hosted checks were still
pending when recording this candidate. On the exact product's hosted Test run
50735151964 at 05:33 UTC, all eight non-compiler jobs passed
(windows-user-install, Gradle-export, rendering, unittest 3.11/3.12/3.13,
Excel Ubuntu/Windows); compiler-workers and PR Review Agent run 50735152054
were pending at that checkpoint.

Historical CI: #282 and #283 compiler-worker heads completed with exactly the
five previously recorded #280 native failures (1,452 PASS / 1 SKIP each), later
corrected by #285 and integrated into #284. #286 doc-only Gradle job
156546351252 failed during curl prerequisite download (HTTP 429 retries) before
a product test executed. This is infrastructure-unverified, not evidence of
a new product regression.


## Actual merge receipt — 2026-12-21

The [independent T045 verdict](https://github.com/p-rum/kgmaker/pull/287#pullrequestreview-6435333130)
approved exact base `b1803e7927bacf482b6c88270498451b0deea30d` and head
`8209d71459ee07456b445fe238aa27ad14fff453`. It was published as COMMENT
because GitHub disallows formal own-PR approval. The review recorded 166
PASS, 1 SKIP and 18 subtests, verified full/native test results and the
actual four installed-wheel payloads, both reopened 8k outputs, binding
digests, source citations, legacy read and fail-closed cases.

Actual [PR #287](https://github.com/p-rum/kgmaker/pull/287) merged as
`fe593b9cb2fbb44988f1b2fae84cb58863c4ced5`; its tree
`c62f6119265af71204ed4dea25d4f0b764182bf2` equals the approved head.
Only documentary evidence differs from the tested integrated product.
Historical hosted Python 3.12 job 156553560709 failed exactly two old
budget-contract tests (3381 PASS, 1443 SKIP, 1 expected XFAIL); both were
corrected and independently rerun. On the corrected product all eight
non-compiler [Test jobs](https://github.com/p-rum/kgmaker/actions/runs/50735151964)
and [PR Review Agent Test Status](https://github.com/p-rum/kgmaker/actions/runs/50735152054)
passed. Broader compiler-worker and final documentation-head CI remained
pending at review; no overall CI PASS is claimed.

[Change303](303_recordModelPayloadMergeReceipt.md) records the separate
T048-S09 integration checkpoint. The actual merged S17 satisfies scoped
T047-AC17 on current evidence; previous limits, unsupported guard cases,
source-only provenance and S18/W06 performance exclusions remain unchanged.
