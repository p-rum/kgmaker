# Record the required-property topology cache merge

2026-12-28. T047-S09, T047-AC09 and the existing T037 cache.
T047-S09 remains `IN_PROGRESS` and T047-AC09 remains `PARTIAL`.

[#343](https://github.com/p-rum/kgmaker/pull/343) merged at 06:41:25 UTC
as `6dcfe1ea6a3cb4ea65a8910f3d0720256fb6778f`. Its ordered parents are
`20e4d8399defa2e9708113b378f6a5aa947e2958` and
`c50d867761db2d7d3680b8ba1b430a0c857a71d1`. The latter was the reviewed
head and its exact tree is `5b431175ced25c2c371575818b3c8c297933aa6a`.
The independent T045 project disposition was APPROVE, recorded on GitHub
as COMMENTED. [Independent review](https://github.com/p-rum/kgmaker/pull/343#pullrequestreview-6526834798).

The merge verifies whole-topology cache replay for one static
checkout-to-orders HTTP route. The regression changes the selected
request's top-level required names and checks the unresolved boundary
under the earlier raw release pins. Supplying the earlier expected
view fingerprint returns exit 3 and preserves the cache. Explicitly
pinning the changed raw contract restores the mapping and gives matching
cached and uncached output. Runtime availability and payload compatibility
are `UNKNOWN`. Mutation-driven impact propagation, dependency traversal,
Kafka and Flyway cases and other stored views remain pending.

The admitted Cloud evidence recorded 3,845 PASS, 1,490 SKIP and one
expected XFAIL with raw exit 0 on the product-equivalent standard tree.
The required-worker regression also passed separately with raw exit 0.
The exact reviewed tree passed 92 final planner and cache tests with raw
exit 0. [Recorded commands and digests](356_replayRequiredPropertyTopologyCache.md).

## Ledger verification

The documentation update is based on actual main
`f7bb6547d72911b07de5b015e32b7879b905fc95`, tree
`3035413a052da749f91ab9ed6eea16430039db01`.

Cloud Python 3.13.18 and pytest 8.3.4 ran 16 completion tests with raw
exit 0. The isolated inventory comparison loaded 154 rows and preserved
dependencies, actions, blockers and dispatch. Only T047-S09 evidence
and pull request references changed. The planner roster SHA-256 is
`dc2e53559db5a1be5c70576d4406f8e3936a0dff0741c559c333ec30009eb902`.
