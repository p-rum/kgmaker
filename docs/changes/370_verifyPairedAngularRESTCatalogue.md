# Change 370 — Verify the paired Angular and REST catalogue

2026-12-28 · `T003-S11-W05` / `T003-S11-W05-AC05` · PARTIAL.

The [corpus manifest](../validation/t003-s11-w05-corpus.json) now records a
joint SOURCE_ONLY catalogue from the existing Angular and REST pins. This
covers the [workspace input in the audit handoff](../tasks/48_completeImplementationHandoff.md#real-project-audit-handoff)
and preserves the separate [Angular omission](365_verifyPinnedAngularCorpusOmission.md)
and [standalone REST](367_verifyPinnedRESTOwnerDeclarations.md) results.
Kotlin MVC uses its own specimen.

## Exact inputs

Two independent paired resets used [Angular](https://github.com/spring-petclinic/spring-petclinic-angular/tree/6e7439f6e2b8969f7535d7ac86a2b4ba811e731b)
`6e7439f6e2b8969f7535d7ac86a2b4ba811e731b`, tree
`a7d5d5688a782b44f233f13c6c77ae9feafba6be`, and [REST](https://github.com/spring-petclinic/spring-petclinic-rest/tree/476026ae8bc519b197bc70d55f936b3c6449972d)
`476026ae8bc519b197bc70d55f936b3c6449972d`, tree
`de888513debfd09deb97914e418758af63078ea4`. Both pairs verified the exact
signed commits, all 340 Angular regular files, and all 153 REST files
including six executable paths. The two raw tracked source rosters matched
for each repository. The paired manifest outside both checkouts declared
separate frontend and backend IDs, pinned revisions and ownership of the
two source roots. The manifest selected the original REST
`src/main/resources/openapi.yml` and had SHA-256
`50a4cc1bb21240b42f0be0e28efc16f1883526894e6956b84e60c5524b6b9c29`.

Python 3.13.18 used the offline-built and installed KGMAKER wheel SHA-256
`7ff14d2e7121ec994ffeec449412a94079b143193177b5921da83ef22ce7cbfb` from
actual [#352](https://github.com/p-rum/kgmaker/pull/352)
`3f82f54d32fcea261e46ea71daf03738a156ba94`, tree
`d52a1e41d945f2a4f4994b9637f1fd7cc9c757e6`. The current documentation base
[#353](https://github.com/p-rum/kgmaker/pull/353)
`a7b24d824fe13cbb5a588047b45c40875abf38b2`, tree `ead8ee4a65838e1f7fa7e06ef0b7bba36a4d6092`,
differs only in five documentation paths.

## Existing CLI and observed scope

```sh
python -m kgmaker scan --root "$PAIR/angular" --no-docs
python -m kgmaker scan --root "$PAIR/rest" --no-docs
python -m kgmaker architecture interfaces --root "$PAIR" --workspace "$PAIR/workspace.json" \
  --scope production --catalog http-providers --capture-local --format json
python -m kgmaker architecture interfaces --root "$PAIR" --workspace "$PAIR/workspace.json" \
  --scope production --catalog http-consumers --capture-local --format json
```

All eight commands exited 0 with empty stderr. Outputs were byte-identical across
the corresponding runs with `PYTHONHASHSEED` values 21 and 22. Git was the only
executable on the command PATH. Neither target had dependencies installed or
a build or native worker run. The reads preserved all 498 workspace files
outside Git metadata, including the tracked sources, manifest and saved
indexes. Both complete original indexes fit the existing limits
with 1,165,796 Angular bytes and 3,017,504 REST bytes.

- The provider catalogue reproduced all 38 REST YAML declarations including
  the ten frozen owner operations, with four non-owner comparisons kept
  outside the owner set. They had `CONTRACT_DECLARATION` / `CONTRACT_ONLY`
  evidence, absent handlers and UNKNOWN runtime and deployment. The exact
  REST YAML hash is the source `contract_fingerprint`. Typed owner attachments
  are UNKNOWN with null attachment hashes and operation pointers. Provider
  stdout SHA-256 was
  `ac10df452e54b8d0703d9ea682bbee1bc50a930a5212cc87d970addebe93a8e4`.
- The consumer catalogue covered the same paired workspace and returned
  zero interfaces, UNKNOWN coverage and `HTTP_CONSUMER_FACTS_UNAVAILABLE`.
  Consumer stdout SHA-256 was
  `cccf6bb63f0176733c97c455737a29d4a2a9d99191e375c416092fe213c3c5fd`.
  The unavailable consumer boundary persists when both repositories are present.

The initial provider command succeeded. The first verification wrapper stopped
after comparing the typed attachment’s null hash with the YAML source hash.
It also used canonical route parameters where the frozen oracle listed the
source parameter names. The final two pristine runs checked `contract_fingerprint`
and `original_route` against the source oracle and verified the typed fields
separately. This receipt covers paired catalogue capture and the unavailable
consumer boundary. Compiler matrix and corpus performance remain open.
