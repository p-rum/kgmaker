# Verify the pinned Angular compiler caller and corpus matrix

2026-12-28. [T003-S11-W05 revision 2 and AC05](../tasks/T003-S11-05-benchmarkCorpus.md#revision-2--independent-fixtures-and-ground-truth).
The [earlier no-dependency run](371_verifyAngularNoDependencyCompilerBoundary.md)
left the owner-list call unresolved. This run uses the same pinned
[Angular source](https://github.com/spring-petclinic/spring-petclinic-angular/tree/6e7439f6e2b8969f7535d7ac86a2b4ba811e731b),
Git tree `a7d5d5688a782b44f233f13c6c77ae9feafba6be`, and its committed lockfile.
Node 24.22.3 and npm 11.19.1 installed 419 lockfile entries including all 30 direct
dependencies in a disposable copy. The explicit installation disabled lifecycle
scripts and used the public npm registry through the Cloud proxy. Its raw exit was
0. The execution wrapper separately returned 1 after the independent installed
lockfile comparison reported 419 matching entries and 30 direct dependencies.

The recorded compiler run uses the exact shipped KGMAKER source and worker inputs
from [#361](https://github.com/p-rum/kgmaker/pull/361),
`e39c3944dfb75f1f7737c0e941b4e8b50bf2b04a` /
`f45268823c9b710d8172f75f107c8d9f6e201446`. The pinned worker used TypeScript
5.7.3. Compiler and read-only commands ran in a Linux network namespace exposing
only loopback. The source and compiler impact reports matched the hand-written
eight direct importers and 14 affected files. The line-48 call in
`src/app/owners/owner-list/owner-list.component.ts` resolved to
`OwnerService.searchOwners`. The impact and callers outputs agreed on the
target, caller, call site and both evidence IDs. The 340 tracked files and
installed lockfile retained their bytes, modes and modification times.

The capture is `BUILD_IMPORT` / `CONTENT_VERIFIED` with `PARTIAL` coverage.
The worker logged 631 diagnostics, including one `TS5103` for the target's
TypeScript 6.0 configuration and one `UNSUPPORTED_UI_FRAMEWORK`. It recorded
zero `TS2307` missing-module diagnostics. The call result is static compiler
evidence. The [paired REST catalogue](370_verifyPairedAngularRESTCatalogue.md)
reports 38 provider declarations and an unavailable consumer binding.
The [Kotlin 2.5/2.1 boundary](373_verifyPinnedKotlinK2CompilerBoundary.md)
covers the distinct Kotlin MVC pin.

```sh
(cd "$TARGET" && npm ci --ignore-scripts --no-audit --no-fund)
kgmaker scan --root "$TARGET" --no-docs
kgmaker impact --root "$TARGET" --scope production --format json src/app/owners/owner.service.ts
kgmaker inspect frontend --root "$TARGET" --worker-home "$WORKERS" --tsconfig src/tsconfig.app.json --ui-framework angular
kgmaker impact --root "$TARGET" --scope production --format json src/app/owners/owner.service.ts
kgmaker callgraph callers --root "$TARGET" --scope production --symbol "$SYMBOL_ID" --format json
```

All five KGMAKER commands and the offline wrapper exited 0 with empty command
stderr. The caller symbol is the matching compiler support's `target_id`.
Read-only index fingerprints matched before and after the impact and caller queries.
The initial incomplete worker distribution reported `TOOLCHAIN_UNAVAILABLE`
with exit 3. The final run included all three tracked TypeScript helper files
and checked their Git object IDs.

| Receipt | SHA-256 |
|---|---|
| Source-only impact JSON | `2df86915f5f21d7a8f4daa94c86e140d05cad113231931e645bd7fd1c3ba5c6e` |
| Exact main compiler inspection JSON | `ee36b3ddf6562da9e589f3781ed6653e660d708b7f6be9333df36c7ab673c196` |
| Compiler impact JSON | `a192b9ae190558b01e0fdb5c78ede9a2698b50a1c913cfa5a2580cb910bd4085` |
| Callers JSON | `28762bc731dde80229efa94a7589edd3c2aec45a9b64284c7ff1969753c8aa0b` |
| Canonical exact-main receipt | `e1eb1812606d31e0c21a915f2f92e37d090ec563ed8a6531be31de8f025bbc7e` |

## Corpus matrix

| Fixture | Source-only ground truth | Compiler boundary |
|---|---|---|
| Angular Petclinic | Two pristine resets, eight required direct importers, 14 affected files. Removing one required importer fails the oracle. [Change 365](365_verifyPinnedAngularCorpusOmission.md) | [No target dependencies](371_verifyAngularNoDependencyCompilerBoundary.md) produced an unresolved caller. The installed run above resolves the selected line-48 caller. |
| REST Petclinic | Two pristine resets preserve ten manual owner operations. The paired workspace has 38 provider declarations and zero typed consumers. [Change 367](367_verifyPinnedRESTOwnerDeclarations.md) · [Change 370](370_verifyPairedAngularRESTCatalogue.md) | The observed binding is unavailable. The pair was assessed in source-only mode. |
| Kotlin MVC Petclinic | Two pristine resets preserve the owner and controller labels and the explicit test result. Pin refusal, changed test data and reordered results are checked. [Change 366](366_verifyPinnedKotlinCorpusResets.md) · [Change 369](369_verifyKotlinTestDataAndOracleOrder.md) | Declared Kotlin 2.5.0 is rejected before launch. The real K2 2.1.10 probe is strictly partial and leaves the controller caller unverified. [Change 373](373_verifyPinnedKotlinK2CompilerBoundary.md) |
| Spring Kafka | Two pristine resets reproduce the five frozen production KafkaTemplate declarations. [Change 368](368_verifyPinnedSpringKafkaCorpus.md) | This fixture was assessed in source-only mode. Compiler and runtime coverage were not run for this fixture. |

The supported required-field comparison uses a different, explicitly bound
Java and TypeScript fixture. It reports static impact and records its unresolved
cases in [Change 377](377_reportScopedOpenApiRequiredFieldImpact.md).

### Reproduce the reset and mutation controls

Create a new disposable target for each reset from the selected local checkout
and exact pin listed in the [corpus manifest](../validation/t003-s11-w05-corpus.json).
Use the verified checkout as `CHECKOUT`, and take `PIN` and `EXPECTED_TREE`
from the same manifest entry.

```bash
(
  set -euo pipefail
  test "$(git -C "$CHECKOUT" rev-parse "$PIN^{commit}")" = "$PIN"
  test "$(git -C "$CHECKOUT" rev-parse "$PIN^{tree}")" = "$EXPECTED_TREE"
  mkdir "$TARGET"
  git -C "$CHECKOUT" -c tar.umask=0022 archive "$PIN" |
    tar --same-permissions -xf - -C "$TARGET"
)
```

Compare every tracked path, blob and mode against the pinned tree before
running the fixture commands. On a third independently verified Angular
copy, scan and record the pristine result before moving the required component
to a fresh directory outside the target. Then run the update and impact
commands from [Change 365](365_verifyPinnedAngularCorpusOmission.md).

```bash
(
  set -eu
  owner_add="$TARGET/src/app/owners/owner-add/owner-add.component.ts"
  test ! -L "$owner_add"
  test "$(git hash-object "$owner_add")" = 6d09b5838e6228065a6624bf08cdf9f524df51c8
  test -d "$HOLDOUT"
  target_real=$(realpath "$TARGET")
  holdout_real=$(realpath "$HOLDOUT")
  case "$holdout_real/" in
    "$target_real/"*) exit 2 ;;
  esac
  held="$HOLDOUT/owner-add.component.ts"
  test ! -e "$held"
  test ! -L "$held"
  mv -n -- "$owner_add" "$held"
  test ! -e "$owner_add"
)
```

Use a separate verified Kotlin MVC target for the one-byte test-data control.
Follow the status, update and comparison sequence in
[Change 369](369_verifyKotlinTestDataAndOracleOrder.md).

```sh
python - "$TARGET" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys

target = Path(sys.argv[1])
path = target / "src/test/kotlin/org/springframework/samples/petclinic/owner/OwnerRepositoryTest.kt"
original = path.read_bytes()
assert sha256(original).hexdigest() == "fb90f0c23a4c0fd5a5d9cccf1f130005ff49430b95bff9a6fa97b4141cc463e2"
assert original.count(b'"Daviss"') == 1
changed = original.replace(b'"Daviss"', b'"DavisX"')
assert sha256(changed).hexdigest() == "2121dfec0b5b7b1a656f3592641510f7fa82523955f1be1074bbca397071c3f9"
path.write_bytes(changed)
PY
```

A missing required manual label fails the case. Distractors are retained in the
manifest for comparison and receive no required-label credit.

### Acceptance evidence

- **AC01.** The corpus manifest links the exact pin, oracle, resource data and
  named unsupported cases for each fixture. [Kotlin resource receipts](372_measureKotlinMVCSourceOnlyResources.md)
  · [Remaining standalone receipts](374_measureRemainingPinnedCorpusResources.md)
  · [Paired resource receipts](376_measurePairedAngularRESTResources.md).
- **AC02.** The accepted source and worker inputs match #361. The real scan,
  inspection, impact and caller reads exercise the existing graph and store.
- **AC03.** The deliberate missing importer, mismatch pins, Kotlin version gate
  and Angular dependency alternatives preserve separate confidence and scope.
- **AC04.** The manifest and linked receipts record setup, tool versions,
  outcomes and explicitly unrun boundaries.
- **AC05.** The fixture matrix and the exact-main reproduction above cover the
  supported caller and the stated unsupported-case controls.

These results apply to the pinned W05 corpus. The W06 performance budgets are
specified under [W06](../tasks/T003-S11-06-regressionBudgets.md).

The documented Angular omission recipe was replayed on an independent
pristine extract. The required sets changed from eight to seven direct importers
and 14 to 13 affected paths. The Kotlin recipe produced the exact one-byte
variant from the pinned test source. Both recipe checks exited 0. The guarded
reset refused the wrong tree, and the omission recipe refused a mismatched
source, an occupied holdout and a holdout inside the target. Each negative
case preserved its existing inputs.

The standard suite on the shipped #361 source recorded 3,856 passes,
1,493 skips and one expected XFAIL, raw exit 0. This record matches every
Git entry outside `docs/` to that shipped tree. The separate completion
selection performs the exact inventory checks on this documentation. Its
16 cases passed without skips. The isolated 154-item plan updated only the
W05 verification and the W05 blocker descriptions in W06 and T047-S13.
W05 delivery is in progress until its actual merge is recorded.
