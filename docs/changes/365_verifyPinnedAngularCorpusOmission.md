# Change 365 — Verify the pinned Angular corpus omission

- Date: 2026-12-28
- Scope: `T003-S11-W05`, `T003-S11-W05-AC05`. Verification is PARTIAL.
- Tested KGMAKER main: `a10f1916fdf36fc9918103efccf7f1d972931968` (merge #347),
  tree `7d59c6629a1837b8098f2abea7004ce026de2753`.

[W05](../tasks/T003-S11-05-benchmarkCorpus.md#revision-2--independent-fixtures-and-ground-truth)
requires a stable pinned corpus and a deliberate loss of a required importer.
[Change 297](297_resolveScopedFileImpact.md#reproduce-and-accept-t047-ac15-on-the-audit-fixture)
already records the independent eight-path oracle and the intact Angular result.
This check reused that oracle through the existing local scan, update and impact commands.

## Exact inputs and commands

- [Angular Petclinic pin](https://github.com/spring-petclinic/spring-petclinic-angular/tree/6e7439f6e2b8969f7535d7ac86a2b4ba811e731b):
  commit `6e7439f6e2b8969f7535d7ac86a2b4ba811e731b`, Git tree
  `a7d5d5688a782b44f233f13c6c77ae9feafba6be`. The official GitHub tree
  and blob APIs supplied all 340 files, including binary assets. Cloud
  verified every path, blob hash and Git mode before matching the root.
- Python 3.13.18 and an offline build of the exact KGMAKER wheel, installed
  into a disposable location. Wheel SHA-256
  `e6db176ca7a74931cc390789c89fa48dc598821ed811c0f37e6640491bad222f`.
  The local CLI ran in SOURCE_ONLY mode. Node, npm and the JVM were unused.
- Raw Git roster SHA-256
  `f145eebbeee09f5d4840560247667514f2bafb6216b92dfefb2f5a40c65dc72d`.
  Independently extracted resets A and B and the initial state of the third
  target each matched all 340 paths, modes and blobs. Their checked manifest
  SHA-256 was `ab88a5a2ac97c2fd55439ac0bbacaf08325307e8d940a2a1527cb6f295b79e21`.

```sh
python -m kgmaker scan --root "$TARGET" --no-docs
python -m kgmaker impact --root "$TARGET" --scope production --format json \
  src/app/owners/owner.service.ts
# After removing only the verified owner-add component in the third target:
python -m kgmaker update --root "$TARGET" --no-docs
python -m kgmaker impact --root "$TARGET" --scope production --format json \
  src/app/owners/owner.service.ts
```

The initial setup stopped before the CLI because Git's default archive mode
and the Cloud shell umask changed the extracted file permissions. An independent
mode check established the correction: `git -c tar.umask=0022 archive` and
`tar --same-permissions`. The corrected extraction passed all three full
path, mode and blob checks.

## Observations

- Each pristine scan and impact exited 0. Resets A and B and the intact third
  target produced byte-identical complete impact JSON, SHA-256
  `2df86915f5f21d7a8f4daa94c86e140d05cad113231931e645bd7fd1c3ba5c6e`.
  The reports contained the exact eight direct imports and 14 impacted paths.
  The SHA agrees with the published source-only report in Change 297.
- The third target lost only `src/app/owners/owner-add/owner-add.component.ts`,
  originally blob `6d09b5838e6228065a6624bf08cdf9f524df51c8`, with its
  import at line 24. Update and subsequent impact both exited 0. The terminal
  evidence records 13 impacted paths and the following seven direct importers:

  - `src/app/owners/owner-detail/owner-detail.component.ts`
  - `src/app/owners/owner-edit/owner-edit.component.ts`
  - `src/app/owners/owner-list/owner-list.component.ts`
  - `src/app/pets/pet-add/pet-add.component.ts`
  - `src/app/pets/pet-edit/pet-edit.component.ts`
  - `src/app/visits/visit-add/visit-add.component.ts`
  - `src/app/visits/visit-edit/visit-edit.component.ts`

  The original eight-path oracle rejected the result on
  exactly the deliberately removed path. All remaining 339 files matched
  the original modes and Git blobs. The mutant raw report SHA was unavailable
  after the disposable run.
- All four impact reads preserved the saved graph bytes. The pristine result
  reported `COMPILER_CONTEXT_UNAVAILABLE` and `IMPORT_ALIAS_REQUIRES_COMPILER`.
  The omission also reported `IMPORT_TARGET_UNRESOLVED`. The corrected Cloud
  wrapper exited 0.

The remaining pins, corpus-wide labels, other negative cases, compiler coverage
and performance measurements stay open. [W06](../tasks/T003-S11-06-regressionBudgets.md)
retains its W05 dependency.
