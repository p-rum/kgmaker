# Change 367 — Verify pinned REST owner declarations

- Date: 2026-12-28
- Scope: `T003-S11-W05`, `T003-S11-W05-AC05`. Verification is PARTIAL.
- Tested KGMAKER main: `707b04f02c1cb41f4469598ec39f5ef55b5bb511` (merge #349),
  tree `b7c5366718462dc1887bb5defbc952c8edac495e`.

[W05](../tasks/T003-S11-05-benchmarkCorpus.md#revision-2--independent-fixtures-and-ground-truth)
calls for independent labels on the pinned corpus. This receipt covers the
standalone REST provider declaration catalogue and its consumer boundary.
The Angular omission receipt in [Change 365](365_verifyPinnedAngularCorpusOmission.md)
applies to a separate target.

## Exact inputs and source oracle

- [REST Petclinic pin](https://github.com/spring-petclinic/spring-petclinic-rest/tree/476026ae8bc519b197bc70d55f936b3c6449972d):
  commit `476026ae8bc519b197bc70d55f936b3c6449972d`, tree
  `de888513debfd09deb97914e418758af63078ea4`. All 153 Git blobs and modes
  were checked before the exact tree was reconstructed. Two independent
  clean extracts both matched the tracked manifest SHA-256
  `f632c33d55a00d8dd797a8854faa5c56f7094638af28d417dc646708d561847b`.
  Raw NUL-terminated Git roster SHA-256
  `e4983cb74f3198d3e8d5e98623b93b18a4443da3b8b666090a0ee8db12afcd25`.
- GitHub's file transport returned the German properties resource as 301
  UTF-8 bytes. The deterministic inverse conversion recovered all 299
  original Latin-1 bytes and matched Git blob
  `124bee48b2c863f62b80367890392fb0775efcfd` before staging either target.
- Python 3.13.18 and the offline-built and installed KGMAKER wheel SHA-256
  `aaf7354fdbeaf713bead88cd919c86ef124471680d0bb25ae1897fe14b69ffca`.
  The product commands ran SOURCE_ONLY with Git as the only executable on
  their PATH.

The [OpenAPI YAML](https://github.com/spring-petclinic/spring-petclinic-rest/blob/476026ae8bc519b197bc70d55f936b3c6449972d/src/main/resources/openapi.yml)
(SHA-256 `8f5f0a05211df646c70532153b21f62774dfd3d191fb02445d8a8074ebb1e860`)
and the v1 and v2 Owner controller source supplied this manual oracle.
It was frozen before the CLI runs, SHA-256
`a202ed72d1f1371e4651ff034549ca641337936c628657d805ee358e28e92925`.

| Method | YAML path | Operation | YAML method / controller method line |
|---|---|---|---|
| POST | `/owners` | `addOwner` | 66 / v1:100 |
| GET | `/owners` | `listOwners` | 98 / v1:75 |
| GET | `/v2/owners` | `listOwnersPage` | 140 / v2:33 |
| GET | `/owners/{ownerId}` | `getOwner` | 207 / v1:90 |
| PUT | `/owners/{ownerId}` | `updateOwner` | 260 / v1:111 |
| DELETE | `/owners/{ownerId}` | `deleteOwner` | 309 / v1:128 |
| POST | `/owners/{ownerId}/pets` | `addPetToOwner` | 363 / v1:139 |
| GET | `/owners/{ownerId}/pets/{petId}` | `getOwnersPet` | 412 / v1:189 |
| PUT | `/owners/{ownerId}/pets/{petId}` | `updateOwnersPet` | 474 / v1:157 |
| POST | `/owners/{ownerId}/pets/{petId}/visits` | `addVisitToOwner` | 529 / v1:174 |

`GET /oops`, `GET /pettypes`, `GET /pets` and `GET /v2/pets` were fixed
non-owner comparison paths. The Owner MockMvc test was a test-source
distractor. Both controllers use a class-level `/api` prefix and implement
generated API interfaces. The YAML operation declarations and overriding
method names provide separate source observations.

## Public commands and observed boundary

Each target had the same single-REST-repository workspace manifest with
explicit source ownership and the original OpenAPI YAML path. The manifest
SHA-256 was `80914cd803a27f247b043c04e626d8dde5ec80c6835e7a38ab558222542adbd5`.

```sh
python -m kgmaker scan --root "$TARGET/rest" --no-docs
python -m kgmaker architecture interfaces --root "$TARGET" \
  --workspace "$TARGET/workspace.json" --scope production \
  --catalog http-providers --capture-local --format json
python -m kgmaker architecture interfaces --root "$TARGET" \
  --workspace "$TARGET/workspace.json" --scope production \
  --catalog http-consumers --capture-local --format json
```

- Both scans and all four catalogue commands returned raw exit 0. The
  tracked sources stayed byte- and mode-identical, and each catalogue
  read preserved its saved graph bytes.
- Both provider catalogues were byte-identical, SHA-256
  `5f12aadb1d2599f00a7c302f1268f91d285e721ab7ca331a29fe234fa14132c2`.
  They contained 38 interfaces overall. All ten owner routes matched the
  manual oracle as unresolved `CONTRACT_DECLARATION` / `CONTRACT_ONLY`
  items from the YAML. Each had empty handler IDs and UNKNOWN runtime
  and deployment. The typed attachment reported UNKNOWN with a null
  operation pointer. No endpoint registration came from either Owner
  controller. The four comparison declarations remained outside the
  owner route set.
- Both standalone consumer catalogues were byte-identical, SHA-256
  `f6a04868f0fd5994bd977a8a7eb1759d2de283024e05d3c0d3cbdc5c7118e3a6`.
  They contained zero HTTP interfaces and reported
  `HTTP_CONSUMER_FACTS_UNAVAILABLE`.

Angular pairing, consumer binding, generated-controller inspection, runtime
verification and performance measurements remain outside this receipt.
[W06](../tasks/T003-S11-06-regressionBudgets.md) retains its W05 dependency.
