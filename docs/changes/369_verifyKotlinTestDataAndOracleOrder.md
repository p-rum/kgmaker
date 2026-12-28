# Change 369 — Verify changed Kotlin test data and reordered oracle rows

- Date: 2026-12-28
- Scope: `T003-S11-W05-AC05`. Verification is PARTIAL.
- Tested KGMAKER main: `e48abad433bc595465ff1b9acfed0d25d7cc6891` (merge #351),
  tree `ee6b05d4ac290d9ab9a66a7509dfe3f934699059`.

[Change 366](366_verifyPinnedKotlinCorpusResets.md) verified the pristine
Kotlin MVC resets and pin refusal. This follow-up isolates one changed
test input and a deliberately reordered copy of the observed result list.

## Exact source and frozen labels

- [Kotlin Petclinic pin](https://github.com/spring-petclinic/spring-petclinic-kotlin/tree/c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae):
  commit `c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`, Git tree
  `9ca83ee0d10f5f4235261241d61ddafd9fc787c9`. All 108 tracked paths,
  modes and blobs in the disposable extract matched the exact pin.
  Pristine manifest SHA-256
  `28cfdf16286de3bf5bfcd0b9154112a8ab59d64f13805be068faf9b67c2a69c8`.
- Exact offline-built and installed KGMAKER wheel SHA-256
  `f1a2537165c5f5313b01fa317fd2b1708d111ef5fb9a37e19395aeeb8184593d`,
  Python 3.13.18, SOURCE_ONLY. The product commands had a Git-only PATH.
- The [manual Kotlin oracle](../validation/t047-s16-frozenOracle.md#query-2--ownerrepositoryfindbylastname)
  supplied the required production labels `O-D0` (`OwnerRepository.kt:44`,
  `findByLastName`) and `O-C1` (`OwnerController.kt:71`, `processFindForm`,
  with the syntax caller at line 73). The explicit test label is
  `OwnerRepositoryTest.kt:12`, `shouldFindOwnersByLastName`. The scoped
  oracle, frozen before the run, had SHA-256
  `85335863ea2d771f6eb32e84c57ee112c00717ce04b863c726a5727d1b323589`.

## Changed test data

The sole mutation on the disposable target changed `"Daviss"` to `"DavisX"`
at line 16 of
`src/test/kotlin/org/springframework/samples/petclinic/owner/OwnerRepositoryTest.kt`.
The original Git blob was `5c984d300d1ccd24da38621fb14608768d586f16`.
The file SHA-256 changed from
`fb90f0c23a4c0fd5a5d9cccf1f130005ff49430b95bff9a6fa97b4141cc463e2` to
`2121dfec0b5b7b1a656f3592641510f7fa82523955f1be1074bbca397071c3f9`.
One byte changed, and all other tracked paths and modes matched the pin.

```sh
python -m kgmaker scan --root "$TARGET"
python -m kgmaker status --root "$TARGET"
python -m kgmaker check --root "$TARGET"
python -m kgmaker query --root "$TARGET" --scope production --limit 5 OwnerRepository.findByLastName
python -m kgmaker query --root "$TARGET" --scope test --limit 10 OwnerRepository.findByLastName
# Apply the one-byte variant to the disposable test source and check it before update.
python -m kgmaker status --root "$TARGET"
python -m kgmaker update --root "$TARGET"
# Repeat status, check and both scoped queries.
```

Pristine commands exited 0. Before the explicit update, `status` exited 2,
reported exactly the one changed test path, and preserved the saved graph.
The update and all subsequent commands exited 0. Exactly one captured
file hash changed. The `shouldFindOwnersByLastName` declaration retained its
identity, `test` scope and `executable_code` role. Its result stayed `text_only`.

The production query stdout matched byte for byte before and after the edit,
SHA-256 `37d28023cdc368b7b8db036d19f913d7af853dc7a97acfeda5567f938eb107fc`.
`O-D0` and `O-C1` stayed in positions one and two, with no test path in the
production output. Explicit-test query stdout also matched byte for byte,
SHA-256 `b98d9605cd3cb0950c6165004853b30c8f94223597d6401daf59c80126883480`.
Target tests, builds and the JVM were unused.

## Deliberate membership-oracle order control

The existing `query_nodes` API supplied five observed production rows.
Reversing a separate in-memory copy changed their sequence and preserved
both required labels under the same membership check. Removing `O-C1`
from that reversed copy made the check report exactly `O-C1` missing.
This verifies reordered results at the required-label membership
boundary. The verified property is membership of the required labels. Combined
Angular/REST binding, compiler coverage and corpus performance remain open.
