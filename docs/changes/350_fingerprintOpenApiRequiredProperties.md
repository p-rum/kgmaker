# Fingerprint required properties of an explicit OpenAPI request object

2026-12-28. [T047-S09 / T047-AC09](../tasks/47_addReliableIncrementalContext.md#t047-s09--fingerprint-kontraktů-a-vysvětlitelná-hranice-dopadu)
partial scope. Main `95936172841f67548bdc702f0c619a3cf5cfe804`, tree
`2a8d48877dab98786935dee3bb51439bdcbab48d`.

Existing T013 attachments have an exact raw-byte and revision witness.
The same witness changes on a reformat, so it cannot identify changes to
required-property membership. `contract_inputs.py` now fingerprints the sorted
set of top-level required names on one directly referenced, same-document
OpenAPI 3.0 JSON object component. `interfaces.py` attaches the versioned
`request_required_properties_fingerprint` to an explicitly selected current
provider request. The original source and release checks, raw revision digest,
operation pointer and declaration provenance retain their authority.

The field contains the rules version and digest. An omitted `required` list
represents the empty set on the supported object shape. Composed or chained
schema roots, external or ambiguous selections, stale inputs and malformed
required lists omit the field. The digest covers the literal `required`
declaration. Property types, constraints and `readOnly` or `writeOnly` flags
leave it unchanged. For example, removing `label` from an order request's
`required` list changes that operation's digest without changing an unrelated
invoice request's digest. Payload compatibility and runtime availability remain
unknown. The additive field needs no index migration.
[Attachment contract and CLI scope](../interface-contracts.md).

## Verification

- **RED**, 1 FAIL / 10 PASS / 0 SKIP, raw exit 1 on test-only tree
  `8f062f2a6ba3a03f83f21f26bbdda0940d126284`. Selected operations kept their identities
  and raw witness behavior. The required-member test stopped at the missing field.
- **GREEN**, 11 PASS / 0 SKIP, raw exit 0 on corrected source and test tree
  `e3e55baeeba9c2caff0f24ca68029a010d6ebac1`. Reformatting and required-list order preserved
  the new fingerprint. A required-member edit changed only the selected
  operation's fingerprint. Unsupported, ambiguous and foreign binding controls
  kept their existing authority.
- **PASS**, 76 / 0 SKIP, raw exit 0 across T013 and T014 with adjacent
  capture privacy and exact release controls. The genuine pinned Javac HTTP
  mapping fixture passed 1 / 0 SKIP, raw exit 0 with Temurin 21.0.6+7 and K1.
- Whole standard Cloud suite on the same corrected source and test tree.
  **PASS**, 3822 passed, 1470 skipped and
  1 XFAIL, raw pytest exit 0. Python 3.13.18, pytest 8.3.4
  and the required Markdown parser were used.
- Indexed diff check passed.

```bash
PYTHONPATH=src python -B -m pytest -q -rs -p no:cacheprovider \
  tests/test_t013_attach_interface_contracts.py \
  -k 'request_required_properties_fingerprint or external_schema_reference or ambiguous_normalized_operation or changed_catalogue_tuple'
PYTHONPATH=src python -B -m pytest -q -rs -p no:cacheprovider \
  tests/test_t013_attach_interface_contracts.py tests/test_t014_bind_remote_interfaces.py \
  tests/test_cross_service_contract_mapping.py::test_public_canonical_capture_and_offline_empty_mapping \
  tests/test_cross_service_contract_mapping.py::test_raw_contract_examples_are_not_exported_in_capture_or_report \
  tests/test_cross_service_contract_mapping.py::test_different_contract_hashes_need_exact_explicit_pair_not_version_labels
KGMAKER_REQUIRE_WORKERS=1 PYTHONPATH=src python -B -m pytest -q -rs -p no:cacheprovider \
  'tests/test_cross_service_contract_mapping.py::test_actual_explicit_http_request_mapping_preserves_unsubscribed_boundary[java]'
KGMAKER_WORKERS_HOME="$PWD/workers" KGMAKER_REQUIRE_MARKDOWN_PARSER=1 PYTHONPATH=src \
env -u KGMAKER_REQUIRE_WORKERS -u KGMAKER_T041_RENDERING_DIR -u KGMAKER_TEST_MAVEN_REPOSITORY \
  python -B -m pytest -q -rs -p no:cacheprovider
```

T047-AC09 remains PARTIAL. Mutation-driven impact paths, compiler-backed
TypeScript dependents, Kafka and Flyway mutation cases and T037 stored-view
integration remain pending. Windows and hosted CI are `NOT_RUN`.

## Integration after #329

Main `6d6ce2dcb7feb33d114b07ca3853be13955351fc` contains [#329](https://github.com/p-rum/kgmaker/pull/329).
The combined tree `1e47acc098d97cf0c97e001a80b93533d6dd4a6a` preserves the three S09
product and test blobs and the merged T032 implementation and tests. The above
RED and original whole result describe the earlier measured tree.

The current combined tree passed 124 focused tests with zero skips, raw
pytest exit 0. This repeated the T013/T014, capture privacy and exact release
selectors above and included `tests/test_t032_persist_process_review.py`.
The pinned Javac HTTP fixture passed 1 test with zero skips, raw exit 0.
The mandatory whole Cloud suite ran from `2026-12-28T02:19:17Z` to `2026-12-28T02:31:17Z`.
It passed with 3827 PASS, 1470 SKIP and 1 XFAIL, raw pytest exit 0.
