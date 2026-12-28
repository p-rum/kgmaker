# Change 371 — Verify the Angular compiler boundary without target dependencies

- Date: 2026-12-28
- Scope `T003-S11-W05-AC05`. Verification remains PARTIAL.
- Tested KGMAKER main `a7b24d824fe13cbb5a588047b45c40875abf38b2` (merge #353),
  tree `ead8ee4a65838e1f7fa7e06ef0b7bba36a4d6092`.

## Verified inputs

- [Angular Petclinic pin](https://github.com/spring-petclinic/spring-petclinic-angular/tree/6e7439f6e2b8969f7535d7ac86a2b4ba811e731b)
  with Git tree `a7d5d5688a782b44f233f13c6c77ae9feafba6be`. All 340 tracked files
  matched their Git blob and mode before and after the probe. The ordered
  tracked manifest SHA-256 was
  `ab88a5a2ac97c2fd55439ac0bbacaf08325307e8d940a2a1527cb6f295b79e21`.
- The isolated target and its ancestors had no `node_modules`. The
  TypeScript worker alone used its exact offline lockfile package.
  TypeScript was 5.7.3 and Node was 24.22.3. No target dependencies
  were installed and no target app, build or tests were run.
- The installed offline-built KGMAKER wheel SHA-256 was
  `a0c75890ce2e32b11e33c084c5c4dadeda4b9dc9b3ab22084c5b4a9d37ad5e42`.
  The exact tracked `worker.cjs` blob was
  `18a38eed18667e3c2d0a63388597afd611b7bc6a`
  with SHA-256 `6a2193f59b406129c17fc0fa84768a78d916bcc2b00e0dd49de4cd3b0beed88e`.
  The compiler JavaScript SHA-256 was
  `0fba5508ecbe50cd00a45f132a76582fb22a4ec55769fd3d794fd0e026f9fb67`
  and the Node binary SHA-256 was
  `acbe4b8d9153b841ed0697cbfc4f93e767386620edb745ab9358306c0a6f31aa`.

## Observed behavior

Run the [Change 297 sequence](297_resolveScopedFileImpact.md#reproduce-and-accept-t047-ac15-on-the-audit-fixture)
through its second production impact query against the exact pristine target.

```bash
kgmaker scan --root "$TARGET" --no-docs
kgmaker impact --root "$TARGET" --scope production --format json src/app/owners/owner.service.ts
kgmaker inspect frontend --root "$TARGET" --tsconfig src/tsconfig.app.json --ui-framework angular
kgmaker impact --root "$TARGET" --scope production --format json src/app/owners/owner.service.ts
```

All four commands and the Cloud verification wrapper returned 0.

- Both impact reports match the unchanged, hand-written eight-importer
  oracle. Each reports 14 production paths and zero test paths. The
  source-only report carries `COMPILER_CONTEXT_UNAVAILABLE`.
- The real frontend compiler inspection reported `PARTIAL` with
  1,426 diagnostics. The production context was `BUILD_IMPORT` and
  `CONTENT_VERIFIED`. It reported 143 `TS2307` missing-module
  diagnostics, including `@angular/core`, one `TS5103` for the
  configured `ignoreDeprecations: "6.0"`, and one
  `UNSUPPORTED_UI_FRAMEWORK` for Angular. The target declares
  TypeScript 6.0.3 and the worker lock selects 5.7.3.
- At `src/app/owners/owner-list/owner-list.component.ts:48`, the saved
  call site was `UNRESOLVED` with reason `DYNAMIC_ANY` and a null
  declared target. The current impact report contains zero validated
  call supports for that line. The caller command requires an exact
  supported target ID and was not run for this probe.

Raw JSON SHA-256 values were
`2df86915f5f21d7a8f4daa94c86e140d05cad113231931e645bd7fd1c3ba5c6e` (source impact),
`3396038638992e131a4c7f8b0822cf44955df641e239071eb425104e005cf878` (inspection), and
`4c48e4aeae4674683ce0e1eeada22c60352a2cba784608895a3fb224d6c5c44e` (post-inspection impact).

The earlier exact caller in Change 297 used the fixture's lockfile
dependencies with install scripts disabled. The paired source-only
catalogue and its unavailable consumer binding are recorded separately
in [Change 370](370_verifyPairedAngularRESTCatalogue.md). The remaining
compiler and unsupported-case matrix, and the corpus timing, memory,
size and coverage measurements, stay open.
