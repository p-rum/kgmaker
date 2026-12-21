# Java field mapping

`field-mapping-1` projects Javac source evidence. Field reads and writes have
source occurrences. A `maps_to` edge links field declarations through a supported
assignment. The identity belongs to declarations, not individual objects.

| Pattern | Evidence boundary |
|---|---|
| Direct assignment and local alias | Requires a compiler binding and captured source |
| Getter, helper and setter | Requires actual bodies, direct parameter bindings and closed dispatch |
| Generated Java mapper | Inspect captured generated source. An annotation alone is insufficient |
| Branch | Preserve the guard. Do not merge differing definitions into one certain result |
| Arrays, compound assignments, reflection, loops, recursion and arbitrary transforms | Unsupported cases remain unknown |

This projection adds no equivalent Kotlin, TypeScript or bytecode proof. Helper
depth is limited to 16, structural nesting to 64, expression steps to 50,000 and
provenance locators to 256. Look for FIELD_MAPPING_LIMIT or a localized unknown
diagnostic when evidence is incomplete.

## Follow a field

Use the actual field ID from the stored graph after matching the query result.

```bash
kgmaker inspect code --root app --classpath /absolute/path/dependency.jar
kgmaker query 'publicName' --root app
kgmaker impact --root app --entity '<compiler-field-id-from-query>' --include-data-flow --format json
```

Inspect `field_mapping_bindings` for source locations, guards, owner method and
DIRECT_ASSIGNMENT. Business equivalence and availability remain UNKNOWN and
runtime execution remains NOT_OBSERVED. See [verification](changes/124_fieldAndMappingFlow.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/field-mapping.md)
