# Distinguish bounded original indexes from invalid documents

Date: 2026-12-21.

- Requirement: [T043-S06](../tasks/T-043_bound-view-performance.md#t043-s06--distinguish-index-limits-from-invalid-input), T043-R01 / T043-AC07.
- Initial reproduction base: `b1803e7927bacf482b6c88270498451b0deea30d`.
- Integrated base: `15d452248c2cc8cfdcc04df8f09bfba5e8c107bb` (actual merged [S17 receipt](303_recordModelPayloadMergeReceipt.md)).
- Delivery: PR_OPEN candidate [#289](https://github.com/p-rum/kgmaker/pull/289); final independent review and merge remain separate.
- Exact integrated product tested: local `ec694fdacd5c04761e50a8c657c6b432deba7606`, published `fb850dbd272c87bb22b9753ca3ecd93e1e35222b`, identical tree `c8983231bc094ad953fbeccedbebd9a9164abf2a`. This note and the evidence-only documentation are separate from that product.

## Problem and correction

The pinned [Angular Petclinic checkout](https://github.com/spring-petclinic/spring-petclinic-angular/tree/6e7439f6e2b8969f7535d7ac86a2b4ba811e731b)
used in [S15](297_resolveScopedFileImpact.md) yielded a valid 38,702,086-byte
schema-3 index on the current runner. The exact audit size of 38,219,721 bytes
was reproduced with an independently constructed valid, empty schema-3
index and whitespace padding, not a claim that the historical index bytes
are identical. Both are over the existing 32,000,000-byte cap. On the initial
base, the shared architecture preflight caught its own typed
`ArchitectureCLIError` (a `ValueError`) and returned
`ORIGINAL_INDEX_INVALID`: the user got advice to repair a non-corrupt index.

- [architecture_cli.py](../../src/kgmaker/architecture_cli.py): keep separately
  typed input errors from the bounded reader before graph shape validation.
  Only malformed/invalid documents map to `ORIGINAL_INDEX_INVALID`.
  Missing index remains `ORIGINAL_INDEX_REQUIRED`; the distinct structural
  bound `REMOTE_INPUT_LIMIT` also remains an input limit rather than
  corruption. No cap increase. The original index byte-limit diagnostic
  includes the manifest-validated repository ID, observed and allowed byte
  counts, and a fixed safe action. Oversized regular input is rejected on
  the initial stat before allocating index bytes; a growing file reads
  at most limit + 1 byte and reports the observed size. Validated documents
  are released before the next repository. The generic explicit-snapshot
  error code and exit policy are unchanged.
- Independent first product review exposed a race: atomic replacement of
  the original path while its old descriptor remained unchanged could
  start capture against a newly oversized index. The correction rechecks
  the same confined path after reading, compares regular-file status,
  device, inode, size, mtime, ctime and observed byte count against the
  opened descriptor, and returns `INPUT_CHANGED_DURING_READ` (3) for a
  changed, missing, nonregular or no-longer-confined path. Existing
  growth-over-byte-limit rejection (2) takes precedence. This is a bounded
  single-file read check, not a claim of an atomic multi-repository capture.
- [process_cli.py](../../src/kgmaker/process_cli.py): audited both local
  process list and render callers of the shared preflight. Propagate safe
  typed diagnostic details without changing other process diagnostics.
  Architecture interfaces and topology already use the same preflight.
- No source capture, worker, index/cache write, or partial stdout follows
  a preflight failure. A successful catalog does not upgrade missing
  consumer facts to resolved, even when provider files load. No graph
  schema, snapshot, output rendering, scope, evidence, worker or flags
  changed; no migration is necessary. CLI help/reference signatures and
  examples remain valid; README, architecture and process guides now
  describe the shared error.

Example on a disposable target with a manifest repository named `angular`:

```sh
kgmaker architecture interfaces --catalog http-consumers --capture-local --workspace workspace.json
```

For the exact audit-sized valid original, raw exit 2, no stdout; stderr
(JSON also in Markdown/Mermaid mode):

```json
{"code":"INPUT_LIMIT","exit_code":2,"repo_id":"angular","observed_bytes":38219721,"allowed_bytes":32000000,"next_action":"Prepare a smaller valid original index explicitly, preserving the required inventory; capture-local never builds or truncates indexes."}
```

## Executed verification (Linux x86_64, Python 3.12.16)

All targets were disposable, with the original KGMAKER checkout never indexed.
Exact absolute product `PYTHONPATH` was used for pytest, and no
`PYTHONPATH` for the separately installed wheel CLI. No target code or
worker was launched implicitly.

| Check | Outcome |
|---|---|
| Initial red on exact reproduction base | 18 FAIL / 19 PASS (shape, byte limit, growth and actual-size assertions), raw exit 1. Later structural-bound tests added. |
| Initial corrected focused matrix | 41 PASS / 0 SKIP, raw exit 0. |
| Atomic replacement/removal/directory mutation regressions before correction | 12 FAIL / 0 PASS (all four local callers reached the capture spy), raw exit 1. |
| All corrected focused matrix | 53 PASS / 0 SKIP, raw exit 0. |
| Exact integrated scoped T019, T043, T034, T039, T038 architecture export, T014 | 264 PASS / 2 SKIP, raw exit 0 (49.62 s). SKIP: pinned Spring trigger API/POM absent; Mermaid 11.4.1/jsdom renderer absent. No renderer/trigger/worker changes. |
| Independent correction review | Original concrete replacement probe and 16-case public second-repo mutation matrix (replace, remove, directory, symlink × interfaces, topology, process list/render) PASS: typed conflict, zero capture, no leaked path or unrelated writes. Final exact T045 review is separate. |
| Full exact integrated product | 3,438 PASS / 1,444 SKIP / 1 expected XFAIL, raw exit 0 (466.35 s). |
| Built and installed exact product wheel (no dependency downloads) | PASS, raw exit 0; wheel SHA-256 `dc06f338310ca4c73b43b8db88c5c56816a63365aa3f2eb222fdafe8a9b8846b`. Installed architecture/process modules verified byte-identical to published product. |
| Installed CLI pinned and generated specimens | 11 candidate observations passed; 10 baseline comparison observations retained. See below. |
| Evidence-head planner regressions (`tests/test_completion.py tests/test_completion_handoff.py`) | 63 PASS, raw exit 0 (5.55 s). Planner checks, not product acceptance. |
| `git diff --check` | PASS. |

Scratch raw log SHA-256 receipts from the exact product: full
`dc880561d861b912dd4e22bd5e78ebfaa86fe5a9e1b49ac1ee7057ec7761ece7`,
scoped `8c32362cb6b864ebc9c12bb14c0fc08a9377b0701c9362fb2e6c99fa47993303`.

Reproduction of scoped tests on the exact product in an isolated checkout:

```sh
PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -rs \
  tests/test_t019_add_architecture_json_cli.py \
  tests/test_t043_bound_view_performance.py \
  tests/test_t034_add_process_cli.py \
  tests/test_t039_diff_architecture_and_processes.py \
  tests/test_t038_publish_architecture_export.py \
  tests/test_t014_bind_remote_interfaces.py
PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q
git diff --check
```

T043-AC07 / affected AC04–05: the [T019 regression](../../tests/test_t019_add_architecture_json_cli.py)
checks that each failure in the second repository has the correct code and
exit, empty stdout, zero capture calls, unchanged prior outputs/source/index
files except for the test's deliberate mutation, and a safe diagnostic.
Cases include missing file, malformed/duplicate JSON, invalid graph shape,
structural bound, oversized file, both growth outcomes (under and above cap),
atomic replace/remove/directory, keyboard interruption and cancellation
marker appearing during preflight. The byte-limit spy verifies zero initial
index bytes read over the cap and only cap + 1 on growth. The
[T043 regression](../../tests/test_t043_bound_view_performance.py) generates
31,999,999 / 32,000,000 / 32,000,001 / 38,219,721-byte specimens on demand;
valid provider catalog remains available at base, and the unobserved
consumer facts remain incomplete. The accepted sizes return byte-identical
consumer catalog output. The full T043 scale, CFG, bounded diagnostic,
flow annex and rendering-budget tests in the scoped suite are retained
(AC01–06 regressions, not a new full parent-criterion claim).

## Real pinned and synthetic installed-wheel evidence

[Recorded measurements and specimen hashes](../validation/t043-s06-indexLimitEvidence.json)
contain all observations with exits, output hash/size, diagnostics, peak
RSS and wall time. The actual copied Angular index and exact generated
audit-sized document were both accepted by the installed
`KnowledgeGraph.from_dict(json.loads(raw))` model reader
(schema 3, 3,543 nodes/5,753 edges and 0 nodes/edges, respectively).
The bound applies before that validation or source capture. Actual index SHA-256
`25beaa922ddef295d834fa3055c69bbc91ee072b506f6794e4cd16c00f30a53c`;
exact-size synthetic SHA-256
`34e4d354344f448f8a417282de7e68d1052e2fff9011f8eba1c5aa932acf1be8`.
Neither index was edited by CLI invocations.

| Input | Baseline raw exit / result | Corrected installed wheel |
|---|---|---|
| 38,702,086 bytes actual Angular graph | 2 / `ORIGINAL_INDEX_INVALID` | All four shared callers: 2 / `INPUT_LIMIT`, angular, 38,702,086 / 32,000,000, empty stdout. |
| 38,219,721 bytes exact padded valid model | 2 / `ORIGINAL_INDEX_INVALID` | All four shared callers: 2 / `INPUT_LIMIT`, angular, 38,219,721 / 32,000,000, empty stdout. |
| 31,999,999 and 32,000,000 bytes accepted fixture | Exact-cap baseline 0 | Both 0, same 5,915-byte output SHA-256 `0d0758a7756078ffe296f42fe7e8b656041a36653f56fd61f3f76eba2c86d077`, partial consumer inventory. |
| 32,000,001 bytes | 2 / `ORIGINAL_INDEX_INVALID` | 2 / `INPUT_LIMIT`, client, 32,000,001 / 32,000,000, empty stdout. |

All observed installed-wheel target files remained unchanged; the targeted
mutation tests separately compared previous artifacts and source/index files.
On the same runner the initial source-to-source oversized comparison measured
24,116–24,288 KiB baseline peak RSS and 24,124–24,148 KiB corrected peak
RSS (pre-review product); accepted exact cap 116,424 vs 116,452 KiB RSS,
same output. The integrated installed-wheel observations of actual/exact
oversized documents measured 19,552–20,056 KiB peak RSS versus 24,136–24,532
KiB baseline source; exact cap measured 113,244 KiB vs 116,688 KiB.
The separate plus-one observation was 38,108 KiB both. These are individual
cold observations, not a workload SLA or proof of improved memory or
performance; source checkout and wheel startup differ and the child process
high-water RSS can reflect its launcher. The unchanged byte ceiling,
initial size rejection and bounded growth checks establish the actual bound.

## Limits and remaining work

No larger cap, successful catalog generation for the above-limit pinned
Angular graph, compiler/worker coverage extension, renderer compatibility
expansion, Windows promise, runtime/data availability claim, or S18/W06
performance verdict. Replacement tests exercise POSIX file semantics;
platforms that prohibit deleting/replacing an open file are explicitly
skipped for those mutations. The independent review and merge receipt will
bind the final exact base/head. Optional broad native/renderer tests were
not run locally with unavailable tools; neither this PR nor historical
CI pending checks are reported as a universal pass. T043's earlier
aggregate output-budget/rendering/structural gaps retain their prior status.

Time-bound CI context at this checkpoint: [S16 #284 Test run](https://github.com/p-rum/kgmaker/actions/runs/50731018500) completed all nine jobs successfully (compiler job 156544681643: 1,457 PASS / 1 SKIP). The #285 corrective merge is already documented in Change303; #286 Gradle HTTP 429 prerequisite failure was infrastructure, with broad compiler pending, and the final #287 broad compiler check was pending. These historical statuses do not establish CI success for #289.


## Actual merge receipt

Observed 2026-12-21 05:54:27 UTC: [PR #289](https://github.com/p-rum/kgmaker/pull/289)
merged to main as `faf6a72ee015ad392745f0688f02221461f8aedd`. Fetched
main confirms exact parents `15d452248c2cc8cfdcc04df8f09bfba5e8c107bb` and
`8bffda06fd7c6837e654b6143224e6973313eafa`, and tree
`e6c2c1074c6fef97d962d6b380cbe890bc2bd26f` identical to the approved
head. The actual GitHub review submitted 2026-12-21 05:54:06 UTC
(review ID `PRR_kwDOUyD9Wc8AAAABf5U8BQ`) records independent T045
APPROVE for that exact base, head and tree, published as COMMENT because
formal own-PR approval was unavailable. It records the corrected atomic
replacement race, independent 16 mutation cases, 125 focused and 63
planner checks, the exact product 3,438 full PASS / 1,444 SKIP / 1
expected XFAIL and 264 scoped PASS / 2 SKIP, and the 21 actual pinned
and synthetic installed-wheel/baseline observations. Source tested at
`fb850dbd272c87bb22b9753ca3ecd93e1e35222b` / tree
`c8983231bc094ad953fbeccedbebd9a9164abf2a` is unchanged in the
approved evidence-only head. Candidate PR Review Agent Test Status
run 50737602311 passed; final Test/evidence CI was pending at review.
These exact scope limits remain; no new CI, broader renderer/compiler,
oversized-catalog or W06 claim is made by this receipt.

The canonical [step inventory](../production-analysis-progress.md#atomické-položky)
now records T043-S06 MERGED/VERIFIED_IN_SCOPE and
[T043-AC07](../acceptance-inventory.md#real-project-audit-criteria)
binds the verified boundaries to the merged revision. Older T043 parent
criteria remain PARTIAL. This receipt changes only documentation, not
the preceding product or tests.

The receipt-only planner comparison used `kgmaker.completion.plan(root, jobs=32)`
on isolated copies of the task specifications and inventory, without
dispatch or indexing the development checkout. PASS: T043-S06 changes
from PR_OPEN/VERIFIED_IN_SCOPE, resume/in dispatch, to
MERGED/VERIFIED_IN_SCOPE, action none/not dispatched. Dependencies and
T047-S18's original PLANNED/NOT_RUN state were identical in this separate
receipt check. Serialized plan SHA-256 before
`8acd5075226ccf294284ccedbf0060e6f26846d580f0376bde7381af9673e308`,
after `5ffb9ca77e9711774c00cf0fc90ee4035f5e93993d46b7f4565d0e24d18d9498`.
