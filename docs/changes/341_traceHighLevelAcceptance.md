# Trace high-level view acceptance to current evidence

2026-12-27. [T044](../tasks/T-044_document-high-level-capabilities.md) steps
S03 and S05, scoped AC02. Base
`3eee721a8e9e63f3b70e045f841a51bba70b258c`.

The [AC02 crosswalk](../acceptance-inventory.md#t044-ac02--t004-requirement-traceability)
links all ten parent requirement and acceptance pairs to implementation tasks,
scoped verification records and remaining coverage. The T044 row in the
[delivery ledger](../production-analysis-progress.md#atomické-položky) links
to it. The crosswalk reflects the merged local W02 and W03 invalidation
records, the merged HTTP and Kafka fixture, and the separate original-index
diagnostic receipt.

Cloud structural validation of the crosswalk checked the ten pairs and task
assignments against the parent matrix, all 40 task registration paths, local
anchors and the named regression definitions behind the cited evidence. Indexed
`git diff --check` passed. This change alters only documentation. Existing
verification retains the revision and scope in each record. Product tests,
the published-example smoke matrix and aggregate T044 acceptance are
`NOT_RUN` for this change.

## Current coverage after the scoped contract merge, 2026-12-28

The crosswalk on actual main `cc5ef4c2c6bb08a6519f65a75840bfdc03c03c94`
records the scoped merges of Kafka resources in #325, effective review
comparison in #330 and OpenAPI required-property membership in #335.
The remaining-coverage column preserves the wider acceptance gaps.

Cloud standard tests on product-identical tree
`7e068d7f6964e8b9f2163833b4bb21c736a9a928` finished with 3,841 passes,
1,472 skips, one expected XFAIL and raw exit 0. The later crosswalk and
receipt edits affect documentation. The full published-example smoke
matrix and aggregate T044 acceptance remain open.
