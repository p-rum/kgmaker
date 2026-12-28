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

## Scoped file impact

Run `kgmaker scan` on a target once to establish a readable index, then inspect
incoming file dependencies without updating the store:

```bash
kgmaker impact --root . --scope production src/app/owners/owner.service.ts
kgmaker impact --root . --scope production --format json src/app/owners/owner.service.ts
kgmaker impact --root . --scope production --context CONTEXT_ID --format json src/app/owners/owner.service.ts
kgmaker impact --root . --workspace workspace.json --scope production --format json @frontend/src/app/owners/owner.service.ts
```

The legacy default remains `--scope all`. Local file impact reads a current
structural scan in memory, retains only validated saved compiler contexts and
selects scope/variant before traversing incoming edges. It does not rerun an
inspection, build or application, replay Flyway, or change the index. Workspace
file impact uses exact repo-qualified source keys and the workspace snapshot.
It does not infer a cross-repository contract from matching filenames.

JSON includes `changed_files`, `scope`, `context_id`, `impacted` and
`diagnostics`. Each impacted path has its shortest `hops` and separate
`supports` records with dependency direction (`source_path` consumes
`target_path`), IDs, source location, evidence kind and exact evidence/context
refs. To count direct importers compare supports having `relation: "import"`
and `target_path` equal to the changed path; transitive paths and compiler
aliases/calls are separate. A compiler alias may reference a declaration through
an intermediate re-export, not necessarily a direct module import. A declared
compiler call agrees with the existing `callgraph callers` identities and does
not assert runtime execution. Dispatch candidates remain candidates. The older
non-JS/TS name-based call candidates remain explicitly labelled; unbound JS/TS
receiver names do not establish consumer edges.

Relative `./`/`../` imports match one exact indexed path, extension or directory
index in the same scope. Root escapes, case mismatches, missing paths and
ambiguous extension/index matches do not create links. Bare JS/TS specifiers
are not matched by basename; every bare specifier records a source-pattern
boundary (package or alias), even when its spelling resembles no local file.
Selected current compiler alias and call evidence may support a configured
import instead. Literal import tokens are recognized in code, not comments,
ordinary strings, regex literal bodies or opaque template literals (including
interpolation). In explicit `.jsx` and `.tsx` sources, markup and attributes
are opaque; skipped JSX expressions and unsupported lexical boundaries report
source-only gaps. JSX in ordinary `.js` through a project-specific transpiler
requires compiler inspection. Ambiguous slash expressions after a closing
brace can suppress the remaining source line with an explicit diagnostic.
Export-default expressions, recognized control/ASI boundaries and ordinary
expression-start operators preserve these lexical distinctions. Member names
after ordinary and optional-chain access are not contextual keywords.
Computed module arguments and member methods named `require` are not literal
imports. These bounded lexical patterns are not a full language parser or
compiler module resolver; contextual syntax and dynamic expressions need
compiler inspection. Source-pattern gaps remain diagnostics separate from
actual selected compiler coverage. Without a current compiler context,
source import facts remain available and a coverage gap is reported. Multiple
active variants require `--context`; explicitly stale/unknown selections fail
rather than silently use another context. Unresolved calls and incomplete
static dispatch are diagnostic boundaries, not incoming consumer edges. There
is no claim of complete runtime reachability or cross-contract propagation.

`impact --entity ID --include-data-flow` and `impact --evidence-only --format json
FILE` retain their directional and saved-evidence contracts.
The latter is for saved dependency revalidation, not this current navigation
report. See [change 297](changes/297_resolveScopedFileImpact.md). The saved
positive and bounded negative-lookup history of a local graph write may
additionally appear as `last_publication` in the JSON report. Unresolved
compiler lookup rechecks are historical input/caller witnesses, not new
incoming consumer edges; the history has no authority to establish current
facts or selectively validate a feature packet. See [generation-bound local
invalidation](stage-content-cache.md#generation-bound-local-invalidation).

### Compare a required-property change in a bound OpenAPI request

Prepare two local workspace manifests for the earlier and later inputs, each
with its own current stored JVM and TypeScript inspections. Pin each explicit
HTTP release to the SHA-256 of that side's contract and its operation pointer.
Use one declared W07 mapping from a typed TypeScript caller to the selected
JVM handler. Both releases in each workspace must refer to the same contract
file, operation and declared release. Keep the two manifests' workspace and
mapping identities, release labels and compiler source occurrences the same.

```bash
kgmaker impact --workspace after/workspace.json --before-workspace before/workspace.json \
  --scope production --format json @server/openapi.json
```

The report compares the normalized top-level required names of one OpenAPI
3.0 request schema. On a change, `change` includes the old and new versioned
fingerprints and both JSON pointers. `affected` names the handler and the
TypeScript caller, with `RECHECK`, source locations and the explicit evidence
path. `captures` cites the independent before and after authority, including
their raw contract hashes and evidence IDs. An unchanged fingerprint produces
no rechecks. Stale pins, unsupported schemas, or ambiguous and incomplete
bindings leave an `unresolved_frontier` and produce no rechecks.

The comparison is read-only and stays `PARTIAL`. Rechecks are static
capture findings. Runtime execution, payload compatibility and deployment
remain unproven. Ordinary file impact, general dependency traversal and
architecture diff keep their existing contracts.
[Change 377](changes/377_reportScopedOpenApiRequiredFieldImpact.md).

## Ranking and migration

[Ranking](evidence-ranking.md) separates execution from impact. Legacy calls,
type references and containment alone contribute no execution score. A compiler
call site can make an enum method relevant. Syntax candidates remain candidates
regardless of confidence. Classification changes affect contexts, feature
fingerprints, workspace reuse and semantic packet validity. Migration preserves
unambiguous IDs and reports unknown legacy scope and freshness. Duplicate IDs
are rejected. See [project scope](project-scope.md) and [compiler inspection](compiler-inspection.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/production-scope.md)
