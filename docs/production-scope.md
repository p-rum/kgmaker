# Production scope and evidence

Inspect classification before relying on search results. The following example
uses a target repository. The scan writes a graph. Run the final migration
command only when upgrading a legacy index.

```bash
kgmaker project inspect --root . --format json
kgmaker project classify --root . --explain --format json
kgmaker scan --root .
kgmaker query process --root . --scope production
kgmaker graph view --root . --scope production --view calls --format json
kgmaker graph rank --root . --profile execution --explain
kgmaker coverage report --root . --format json
kgmaker graph migrate --root .
```

Project inspection and classification read files offline. Graph views, ranking
and coverage can use a valid compiler index or fall back to syntax. Check
`analysis_source` and freshness (MISSING_INDEX, STALE or FRESH). A SOURCE_ONLY
report can be PARTIAL with exit 0. Invalid input returns 2, a mixed snapshot 3
and unsatisfied strict coverage 4.

## Classification

Scope, role, origin, build membership and classification evidence are independent.
For example, a Kotlin bean factory is executable code. A configuration property
does not establish execution. Conventional application and test paths provide
fallbacks. Fixtures have a separate scope. Unknown files stay outside production.
Use `--scope all` to examine the inventory.

Both test proposal discovery (`testgen`) and workflow context suggestions use
classified executable test scope for candidate test sources. Conventional JVM
`*Test`/`*Tests` filenames and test or integration-test source directories are
recognized by the classifier; production `TestHelper` is not a test solely
because of its name. Test fixtures, production and unknown scopes are excluded
from these suggestions. Framework identity and module evidence are discovered
separately by [testgen](delivery-workflow.md#regression-tests).

Save overrides in `.kgmaker/classification.json`. Paths match files or directory
prefixes. Later rules override the axes they specify. Include a reason and keep
paths inside the root without symlinks.

```json
{
  "schema_version": 1,
  "overrides": [
    {"path":"custom/backend","scope":"production","reason":"Project-owned application root"},
    {"path":"custom/client","scope":"production","origin":"generated","reason":"Generated application API client"}
  ]
}
```

Pass an explicit source model with `kgmaker project classify --model source-sets.json`.

```json
{
  "source_sets": [
    {"module":"api","id":"main","scope":"production","roots":["custom/backend"]},
    {"module":"api","id":"integrationTest","scope":"test","roots":["custom/it"]},
    {"module":"client","id":"main","scope":"production","roots":["custom/client"],"generated":true}
  ]
}
```

Use `files` for exact inputs. Conflicting memberships without variant selection
produce unknown scope. A suspicious test in a production set can carry
`BUILD_SCOPE_CONFLICT`. A supplied model is SUPPLIED_MODEL_UNVERIFIED and cannot
establish an effective classpath or TypeScript program.

## Ranking and migration

[Ranking](evidence-ranking.md) separates execution from impact. Legacy calls,
type references and containment alone contribute no execution score. A compiler
call site can make an enum method relevant. Syntax candidates remain candidates
regardless of confidence. Classification changes affect contexts, feature
fingerprints, workspace reuse and semantic packet validity. Migration preserves
unambiguous IDs and reports unknown legacy scope and freshness. Duplicate IDs
are rejected. See [project scope](project-scope.md) and [compiler inspection](compiler-inspection.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/production-scope.md)
