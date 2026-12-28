# Verify topology cache replay after an OpenAPI required-name edit

Task T047-S09, using the existing T037 cache and the pinned
checkout-to-orders HTTP fixture. T047-AC09 remains PARTIAL.

The native regression captures a typed TypeScript POST mapping, then
removes `id` from the selected OpenAPI request's top-level required names.
With the earlier release pins the public topology has an unresolved HTTP
boundary. Supplying the earlier expected topology fingerprint returns
`EXPECTED_FINGERPRINT_MISMATCH` with exit 3 and preserves the cache bytes
and modification time. After explicit re-pinning to the changed raw
contract bytes, canonical capture has the new required-name fingerprint.
The same typed caller and mapped provider return, and fresh cached output
matches uncached output. Runtime availability and payload compatibility
are reported as `UNKNOWN`. The test restores the controlled fixture inputs.

This verifies whole-topology cache revalidation for one static local
route. Dependency traversal, mutation-driven impact propagation,
Kafka and Flyway cases, and other stored views retain separate scope.

## Local verification

- Actual #342 main is `20e4d8399defa2e9708113b378f6a5aa947e2958`, tree
  `f861f1077d22dd231c566cb38df22ee9459eae35`. The pre-note overlay
  `9620f7189ff6f79da25d7640aa5928c76eba143f` adds the final Change355
  receipt to test tree `ef986a9f5cc9f9d4b1c17ff77afe426cdd432aa1`.
  Complete tracked source, test, worker, configuration and README parity
  outside `docs/` has SHA-256
  `5b3e88536dda3efbc124699b6906b7064db5183d5b035f0d14ede52a198047c7`.
- Standard Cloud Python 3.13.18 and pytest 8.3.4 with Markdown required.
  `python -B -m pytest -q -rs -p no:cacheprovider` returned raw 0 with
  3,845 PASS, 1,490 SKIP and 1 XFAIL in 716.75s. JUnit has 5,336 cases
  and zero errors or failures. JUnit SHA-256
  `1d2aca3062559fb30fa7bd3f2514640b0e878f2903260b9a1eadb5d0fd10ab99`,
  stdout SHA-256
  `374b2281242072d1d4737a79c422cd560bb1ff5fa6b36c004b930020a833a5e9`.
- `tests/test_cross_service_contract_mapping.py::test_native_typescript_required_membership_revalidates_topology_cache`
  separately exercised the optional-worker case with
  `KGMAKER_REQUIRE_WORKERS=1`, Temurin 21.0.6+7, Node 24.22.3 and
  TypeScript 5.7.3. Native K1 worker SHA-256
  `bf00273fa3f9ab617fae6885f43eef87a90e3fce2d59b45647f3e3128ac93a23`.
  It returned raw 0 with 1 PASS, 0 SKIP in 37.85s. JUnit SHA-256
  `e3f9698b25770e12213c90af24a8a4ef34a0c91c3a6cfa958b96f6e960d908de`,
  stdout SHA-256
  `092fe10b02216f7baa11d24e8434c8099164ec13ff321b7ef69c36a3a26f8bbf`.
- Windows and the hosted matrix for this slice are NOT_RUN.
