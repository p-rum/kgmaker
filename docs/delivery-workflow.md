# Templates, test proposals and delivery traceability

## Project templates

`kgmaker init` and `kgmaker template init` preserve existing files in
`.kgmaker/templates/`. Keep the project templates under version control.
Available kinds cover requirements, analyses, implementation tasks, test cases,
data, code and filenames. Pair a JSON manifest with a text template.

```json
{
  "schema_version": 1,
  "id": "businessRequest",
  "kind": "requirement",
  "revision": 1,
  "description": "Business requirement",
  "variables": ["title", "body"],
  "content": "business-request.txt"
}
```

For example, put `{"title":"Exposure","body":"Calculate exposure"}` in vars.json.
For generated filenames put `{"id":"REQ1","slug":"exposure","extension":"md"}`
in names.json. Choose one render command.

```bash
kgmaker template list

kgmaker template render --kind requirement --variables vars.json --output-dir requirements --filename exposure.md

kgmaker template render --kind requirement --variables vars.json --filename-variables names.json --output-dir requirements
```

## Regression tests

Select an existing entity ID, path or unambiguous text. Optionally select an
analysis, workspace or compiler context. No implementation diff is required.

```bash
kgmaker testgen prepare --id exposure-tests --target src/calculator.py --scope all --framework unittest

```

Framework discovery is independent of the selected production subject. `testgen`
uses the graph's test scope (not just filenames). It uses same-module evidence:
nearest `pom.xml`, `build.gradle[.kts]`, `package.json`, `pyproject.toml` or
`pytest.ini`; for Java/Kotlin, the conventional module prefix before `src/<source-set>/` is
also considered. Where both sources have explicit build memberships, the
module membership is used. A workspace repository is never substituted for
another repository. Tests in fixtures or production scope do not establish
framework selection.

For Java/Kotlin tests in conventional test directories (`src/test`,
`src/integrationTest`) or recognized `*Test.kt`, `*Tests.java` paths, it recognizes
JUnit imports and fully qualified test annotations. For example:

```bash
kgmaker testgen prepare --id owners --target src/main/kotlin/OwnerRepository.kt --scope production
```

A discovered Jupiter test has `framework: "junit"` (the existing proposal
family), and a `framework_evidence` row containing `variant: "junit-jupiter"`,
`path`, `sha256`, `line` and `quote` (for example the actual import
`import org.junit.jupiter.api.Test`). The selected subject stays the production
entity; test paths are evidence leads, not proof of coverage. Candidates can
cite only current sources included in the packet, using the existing citation
contract. No runtime, compilation or assertion evidence is inferred. Other
JUnit variants use the same family; choose the appropriate test conventions
from the variant evidence. A genuine tie between supported framework families
requires an explicit `--framework`; no detected or chosen framework blocks only
code proposals, not cases or synthetic data. Python and `.test.ts`/`.spec.ts`
framework discovery retain their existing proposal families.

This discovery is bounded source inspection, not an effective Maven/Gradle
model. Unclassified/custom source sets need explicit classification and module
ownership evidence; inherited parent build configuration, aliases not present
in source, dynamic dependencies and unsupported frameworks may require manual
verification. Framework discovery masks nested Kotlin block comments, ordinary
Java comments and string/literal contents, including Kotlin string templates.
It recognizes compact import statements after a semicolon and whitespace or
comments around dots in qualified import and annotation names, retaining the
original source quote and its starting line.
Unclosed or unsupported lexical constructs (such as Java Unicode escape
preprocessing) do not supply framework evidence. Build/configuration matches
are dependency leads, not installed-toolchain checks. No target build is run.

The host writes candidate.json using the current packet. Substitute real
identifiers and test code in this example. Use synthetic data.

```json
{
  "schema_version": 1,
  "suite_id": "exposure-tests",
  "packet_id": "<z packetu>",
  "cases": [{
    "id": "positive",
    "title": "Recalculate positive input",
    "target_ids": ["<packet.target.id>"],
    "requirement_refs": [],
    "category": "characterization",
    "preconditions": "Modul lze importovat",
    "steps": ["Zavolat funkci se vstupem 2"],
    "expected": {
      "text": "The result is 4",
      "basis": "CODE_CHARACTERIZATION",
      "citations": [{"path":"src/calculator.py","sha256":"<hash>","start":1,"end":2,"quote":"return value * 2"}]
    },
    "dataset_ids": ["numbers"]
  }],
  "datasets": [{
    "id": "numbers",
    "purpose": "Positive input and zero",
    "schema": {"type":"array","items":{"type":"integer"}},
    "data": [2,0],
    "negative": false,
    "expected_violations": [],
    "citations": [{"path":"src/calculator.py","sha256":"<hash>","start":1,"end":2,"quote":"return value * 2"}],
    "foreign_keys": []
  }],
  "files": [{"path":"tests/test_generated.py","content":"<test code>","case_ids":["positive"]}],
  "questions": []
}
```

Test packets use the versioned canonical graph fingerprint described in the
[feature guide](feature-analysis.md#graph-fingerprint-compatibility). An old
packet stays readable but validation reports a fingerprint-version change; use
`testgen prepare` with the original target/selection to obtain a new revision,
then regenerate the candidate. Existing approvals are not rebound automatically.

Validate before applying. Inspect exported code before explicitly running
the project's test runner. Export alone supplies no execution evidence.

```bash
kgmaker testgen validate --id exposure-tests --candidate candidate.json
kgmaker testgen apply --id exposure-tests --candidate candidate.json
kgmaker testgen report --id exposure-tests --format markdown
kgmaker testgen export --id exposure-tests --data-dir tests/fixtures/kgmaker --data-format json

python -m unittest discover -s tests
```

## Traceability

Replace angle-bracket placeholders with actual IDs and returned `ref:` keys.
The actor is a local declaration. Sync captures a specific revision. Recheck
links and approvals after changes.

```bash
kgmaker trace identity --actor alice --kind human
kgmaker trace register --kind requirement --id REQ-1 --revision 1 --path requirements/exposure.md

kgmaker trace decide --subject <requirement-ref> --action requested --reason 'Requested by product owner'
kgmaker trace sync-analysis --id exposure
kgmaker trace sync-task --id <runtime-task-id>
kgmaker trace sync-testgen --id exposure-tests
kgmaker trace link --source <analysis-ref> --target <requirement-ref> --relation analyzes
kgmaker trace link --source <task-ref> --target <analysis-ref> --relation implements
kgmaker trace capture-change --task <runtime-task-id> --base <base-ref> --head <commit-ref>
kgmaker trace link --source <test-suite-ref> --target <change-ref> --relation verifies
kgmaker trace show <requirement-ref> --format markdown
kgmaker trace check
```

## Verification and optional policy

For strict local independent review, see [the separate opt-in review binding and policy](project-workflows.md#independent-review-of-the-actual-change). New JVM verification records use v4 with a content-bound runner-owned `plan.json`; legacy records remain readable. The stricter command matching uses those plan bytes, never free-text test declarations.

<a id="dokumentace-skutečného-testovacího-běhu"></a>

### Record a test run

Prepare a Maven or Gradle project, exporter and dependencies. Use a single Git
checkout with a commit and an existing task. Combining `--workspace` and
`--record-verification` returns INVALID_INPUT before execution. Use
`verification.reference` for REF below. Inspect `verification.result` separately
from build status. PASS requires a successful process and at least one executed
case in supported Surefire or Gradle JUnit XML. An empty set cannot pass.
A skipped-only run is SKIP. A process/report contradiction is ERROR.
Use a single testsuite root with consistent counts and direct cases.

The test_run entry links the exact task revision via `verifies`. It binds the
observed executable, command, report hashes, Git HEAD and declared build inputs
including POSIX mode bits. CURRENT requires a matching checkout, HEAD, inventory
and reports. Changes can produce STALE. Incomplete evidence can yield UNKNOWN.
Collection visits at most 20,000 entries and stores up to 100 reports of 4 MiB
each. External dependencies remain outside this single-checkout guarantee.

Build execution requires an explicitly authorized plan. These examples illustrate
separate operations. Replace 1 with the current policy revision and use real project inputs.

```bash
kgmaker project build-plan --root /repo --phase test --offline --output /tmp/plan.json
kgmaker project build-run --plan /tmp/plan.json --record-verification TASK_ID
kgmaker trace show REF --root /repo --format json
```

### Explicit Angular/Vitest npm capture

The opt-in [`npm-plan-1`](schemas/npm-plan-v1.schema.json) adapter supports a
single local POSIX Git checkout and Angular project with the `@angular/build:unit-test` builder, Vitest 5.x, lockfile v3 and
already installed dependencies. Specify a named script whose value is exactly
`ng test --no-watch --no-progress`, with no matching pre/post lifecycle hooks,
and one or more repository-relative `.spec.ts` paths. Custom selection/reporter
options, npm workspaces, project npmrc, arbitrary npm scripts and other Vitest
runners or non-POSIX platforms are not supported. Prepare Node/npm and
dependencies independently; planning does not execute a script, install or
download dependencies. The
expected exact Node version must be supplied. For example:

```bash
kgmaker project build-plan --root /repo --build-system npm --phase test \
  --script test:ci --test-file src/app/owner.service.spec.ts \
  --node-version v24.24.0 --offline --output /tmp/npm-plan.json --request-approval
# Review the returned plan, lifecycle entries, tool/input digests, selection and argv.
# Copy the returned consent_reference into REF; a local human must decide.
kgmaker trace decide --root /repo --subject REF --action approved --reason 'Exact plan reviewed'
kgmaker project build-run --root /repo --plan /tmp/npm-plan.json \
  --consent-reference REF --record-verification TASK_ID
kgmaker trace show TASK_ID --root /repo --format json
```

Each separately approved plan is single-use. Denial, revocation, changed
source/dependencies/tool identity or a mismatched plan prevents launch. The
runner copies the bound input/dependency inventory into a fresh private run
directory; recognized generated root `.angular` output is excluded, not copied
or treated as evidence. The approved npm test command uses Angular JSON
reporter flags and a new runner-owned report destination. The exact plan
also shows both Node/npm `--version` probes, each bounded to 10 seconds and 256
bytes of stdout. Every launch checks the current consent while holding the
existing journal writer lock through process creation, and rechecks external
Node/npm executable and npm distribution identities immediately before each
launch. The lock is released for
execution; a revocation between launches blocks all later launches, and a
revocation during a launch's execution prevents current verification. Probes
and the script share POSIX group cleanup; a probe error or lingering child
prevents script launch, and no partial version output is retained. The environment
uses private npm config/cache/home/temp paths and npm offline mode.
`LOCAL_TRUSTED` is **not a security sandbox**, and the local trace approval is a
declared human decision, not authenticated identity.

The runner checks the bounded report's selection, timestamps, individual case
identities/outcomes and aggregate counts (including consistent, nonzero
selected suite counts) against the process result. A valid executed nonempty green run can yield RUNNER_CAPTURED / PASS / CURRENT; absent,
malformed, inconsistent, cancelled or timed-out evidence cannot. Only the raw
report digest and a bounded redacted receipt (hashed case identities and
outcomes, no failure text or raw test names) are retained; stdout/stderr are
discarded. The v3 test-run entry binds the plan, consent, Git HEAD, source and
dependency inventories, tool identities and private receipt digest, and is
rechecked on read. Editing inputs or revoking consent after execution prevents
current verification. Selection is explicit and incomplete coverage of the
task's latest current architect plan's required test files cannot satisfy
required verification before done. Superseded plan artifacts remain in history
but do not impose obsolete required test paths on an amended request.
The result proves just the recorded local test selection, not the whole
repository or deployability. Imported reports and agent declarations remain
separate provenance; they are never promoted to runner-captured evidence.
For an independently produced report, use the existing file-bound registration
(`kgmaker trace register --kind test_run --id external-vitest --revision 1
--path reports/test-summary.json`); it stays IMPORTED.

<a id="aktuální-ověření-před-dokončením-t047-s11"></a>

### Verification before completion

This policy defaults to off. Read the journal revision with `kgmaker trace show
--format json` before updating it. Run the test plan in test or review. Completion
checks the latest started v2 (JVM) or v3 (npm/Vitest) record for this exact task
revision and iteration.
It must be RUNNER_CAPTURED, PASS and CURRENT. Ties require a new unambiguous run.
Returning to implementation starts a new iteration even at the same HEAD.
An import, an agent declaration or a historical v1 record cannot satisfy this
gate. Check `workflow_status` and `verification_summary` separately. Subsequent
edits can stale evidence without rewriting historical completion.

```bash
kgmaker trace policy --verification-before-done on --expected-revision 1
kgmaker project build-run --plan /tmp/plan.json --record-verification TASK_ID
kgmaker trace show TASK_ID --format json
```

```bash

kgmaker trace policy --before-implement on --before-done on
kgmaker trace decide --subject <current-plan-ref> --action approved --reason 'Plan reviewed'
kgmaker trace decide --subject <task-request-ref> --action approved --reason 'Request approved'
kgmaker trace decide --subject <current-review-ref> --action approved --reason 'Review accepted'
kgmaker trace policy --before-implement off --before-done off
```

Only approve work after reviewing the current subject. A review request for
changes requires a new implementation and verification on the affected content.
For a changed requirement, [amend the active task](project-workflows.md#amend-a-requirement-in-place)
rather than changing its original request or starting over. After amendment,
`trace sync-task` registers the effective revision and its superseded request
chain. Approval gates use the current requirement and eligible plan/review
references; older approvals remain in the journal and appear superseded,
not eligible. Verification runs linked to the former task reference cannot
verify the amended task even if source bytes remain unchanged. For such a
receipt, trace JSON keeps its source `freshness`, sets
`request_revision_status: SUPERSEDED` and `stale: true`; Markdown labels the
superseded request separately from source freshness. Captured Git changes
on amended tasks also bind the current request and task reference; capturing
the same diff after an amendment does not inherit a former approval.

Preserve the task identity. A recorded decision cannot establish runtime data
availability. See [project workflows](project-workflows.md) and
[compiler inspection](compiler-inspection.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/delivery-workflow.md)

## Application release handoff

The target application's handoff is a read-only observation, not KGMAKER's own
release and not production deployment. Start with a current reviewed task.
Take its exact digest from `kgmaker task status TASK_ID --format json`
(`task_revision`); use the current request reference from `kgmaker trace show
TASK_ID --format json`. Provide explicit JSON files in the target checkout;
these are local data, never executed. In
[release bindings](../examples/workflows/release-bindings.json), list local
repository aliases, their paths relative to the manifest, exact base and
observed HEAD commit hashes. The special `local` alias must be the exact
task checkout and match its base. In
[release decisions](../examples/workflows/release-decisions.json), use current
linked source references (exact current task/requirement/artifact or matched local registered document) and declared public owner aliases. Historical task/plan references cannot source a current release decision. The examples have
synthetic placeholders, not actual release authorization.

Allowed input version is 1. Compatibility areas API, SCHEMA, MESSAGE each
need a status (UNCHANGED, COMPATIBLE, COORDINATED or UNKNOWN). Consumers
need NONE (only permitted for the local task with no other consumer), COMPATIBLE,
COORDINATED or UNKNOWN. Migration status NONE, REVERSIBLE, IRREVERSIBLE
or UNKNOWN must agree with ordered steps. Rollout and rollback/forward fix
require complete ordered steps/action and owner/source on each. An irreversible
migration requires FORWARD_FIX, not an invented rollback. Observation needs
signal, threshold, window_seconds (1 to 2592000) and owner/source. Missing
declarations are unresolved. Unknown additional properties and versions
are rejected, rather than silently copied.

```bash
kgmaker release preview --task TASK_ID --expected-revision TASK_SHA256 \
  --target staging --bindings .kgmaker/workflow/releases/bindings.json \
  --decisions .kgmaker/workflow/releases/decisions.json
kgmaker release export --task TASK_ID --expected-revision TASK_SHA256 \
  --target staging --bindings .kgmaker/workflow/releases/bindings.json \
  --decisions .kgmaker/workflow/releases/decisions.json --format markdown \
  --output .kgmaker/workflow/releases/staging-v1.md
# Omit --decisions to request an explicitly blocked draft; choose a fresh name.
kgmaker release export --task TASK_ID --expected-revision TASK_SHA256 \
  --target staging --bindings .kgmaker/workflow/releases/bindings.json \
  --output .kgmaker/workflow/releases/blocked.json
```

The versioned [public schema](schemas/release-handoff-v1.schema.json) is closed
at every object boundary; JSON and Markdown render the same snapshot with
the same SHA-256 digest (calculated from the canonical object excluding its
`snapshot_sha256`). Public classifications OBSERVED, DECLARED, STALE and
UNRESOLVED preserve source reference identities, historical context and test
coverage gaps without turning a proposal into execution. The required-command
links use actual bound runner receipts; declared validations are separately
labeled. Exact linked test-suite case identities are declared NOT_RUN; only genuine captured runner evidence provides execution counts. Raw command lines, report/log contents, source text, repository paths
and finding summaries are omitted. Sensitive path/credential-shaped values
are redacted; still provide only deliberately public sanitized rollout text
and actor aliases. A digest is not identity authentication, and a declared
compatibility or roll-forward plan is not a verified compatibility test.

Exit 0 = READY, 4 = BLOCKED (document still renderable/exportable), 3 = revision,
existing-output or observation conflict, 2 = invalid input or CLI usage. Readiness is distinct from task phase and deployment (always
UNKNOWN). Legacy unbound reviews cannot certify the release. S07 reviews cover
one local repo: explicit other consumer repos can be observed if clean; changed
external repos and actively linked external evidence remain blocked until an
independent supported handoff covers that scope. Linked feature apply receipts
can be observed, but graph revalidation is explicitly a coverage gap; no new
graph/compiler/test run is implied.

Preview does not write or run a command beyond confined local Git metadata
reads. Publication is explicit under `.kgmaker/workflow/releases/`, a new
regular .json or .md file directly in this directory. The exporter checks
inputs twice, renders one bounded object, stages it, and checks inputs again
before atomic no-clobber publication using POSIX confined directory
descriptors. Identical retries do not modify the existing file; a different
snapshot or edited output requires a new filename. Symlinks and path escape
are not supported; unsupported publication platforms fail closed. No task,
journal, Git, model, network, test, build, migration, monitoring or deployment
operation follows from the export. External writers are not serialized by the
local checks. Catchable publication interruption removes only the still-owned staged inode and bytes; abrupt process or power loss is not certified.

## Incident follow-up

Use an explicitly sanitized local observation to preserve an exact earlier
release and later corrective evidence without changing either released task or
its prior verdict. [Input schema v1](schemas/incident-input-v1.schema.json) and
the synthetic [observation](../examples/workflows/incident-observation.json),
[follow-up](../examples/workflows/incident-followup.json) and optional
[deployment-reference](../examples/workflows/incident-deployment-reference.json)
examples show closed data shapes; replace every illustrative ID/digest with the
actual local reference. Supply a stable incident ID, exact release digest,
environment alias, start/end UTC observation window, bounded symptom, source
and owner alias. A cause is null, HYPOTHESIS or CONFIRMED_LOCAL. The latter
requires an explicit local human identity, not a model's conclusion. Do not
include raw production logs, credentials, personal details, or raw reports.
Credential-shaped, control-bearing and absolute-path annotations are refused;
the bounded checks are not a universal secret detector.

Prepare an exact release export first, including its local task, requirement,
plan and checkout identity. A canonical JSON or Markdown export for the same
digest is one immutable local snapshot. Preview, import and lookup label
the supplied release `LOCAL_DECLARED_HISTORICAL`. The digest checks content
integrity only. The recorded readiness and changed paths are declarations
about that snapshot. They do not authenticate the exporter, establish
current readiness or confirm deployment.

The checkout must match the recorded root and Git directory. Both original
commits must be present locally with the recorded tree fingerprints, even
when HEAD has advanced. A replacement checkout missing either commit cannot
adopt the history. An identical clone at the same path with both objects
remains indistinguishable. A shallow or pruned history can make the chain
unavailable. The local Git metadata checks disable transport and replacement
objects. They never fetch missing history.

Preview is read-only. Explicit import
uses the existing lineage journal revision (inspect `kgmaker trace show --format json`)
and configured actor alias. Identical accepted input retries are idempotent even
with the original expected revision; conflicting content under a stable ID,
competing new revisions and ambiguous/malformed evidence are rejected. The
first accepted incident (or a local deployment-reference confirmation)
retains the public release object in versioned document references; removing
the output file does not erase it. No task mutation or new store.

```bash
kgmaker incident preview --input .kgmaker/workflow/incident.json --release .kgmaker/workflow/releases/staging-v1.json
kgmaker incident import --input .kgmaker/workflow/incident.json --release .kgmaker/workflow/releases/staging-v1.json --expected-revision JOURNAL_REVISION
# If this exact digest is already retained, --release can be omitted.
# Optional, explicit human confirmation of a local deployment reference:
kgmaker incident deployment-confirm --input .kgmaker/workflow/deployment-reference.json --expected-revision JOURNAL_REVISION
kgmaker incident cases --run FAILING_RECEIPT_REF
kgmaker incident cases --run PASSING_RECEIPT_REF
kgmaker incident followup-preview --input .kgmaker/workflow/followup.json
kgmaker incident link --input .kgmaker/workflow/followup.json --expected-revision JOURNAL_REVISION
kgmaker incident show --incident INCIDENT_ID
kgmaker incident show --test REGRESSION_REFERENCE
```

Deployment remains UNKNOWN unless an observation names an exact locally
human-confirmed reference for the same release and environment; then the
projection describes only LOCALLY_CONFIRMED_REFERENCE. It is not proof of
production execution, and the original release's deployment remains UNKNOWN.
A revoked reference returns to UNKNOWN. Use existing explicit local human
`kgmaker trace decide --subject INCIDENT_REF --action approved --reason ... --expected-revision JOURNAL_REVISION`
to indicate incident resolution (or reject/revoke to leave it OPEN), separately
from regression coverage. Local identity is a declaration, not authentication.

Create the corrective task explicitly and plan the exact regression test path.
Capture the failure after the observation window and a later passing run on
changed inputs through the existing approved runner workflow; the incident
commands never execute it. The exact runtime case ID, captured test path and
source revision must agree. Aggregate counts, an agent's passed validation,
a generated test proposal ID, another task/selection, or an opaque receipt
cannot verify the fix. Supported historical case receipts are npm/Vitest v3
sanitized case identities and JVM v4 conventional per-class simple Java JUnit
identities with a matching captured `src/test/java` file. Parameterized, nested,
generated, non-conventional or legacy JVM case identities are unsupported,
not guessed. Only the exact latest eligible current task/plan/iteration receipt
and normalized command can show VERIFIED_REGRESSION. Historical reproduction
integrity, consent as of execution, retained reports and source bytes are
checked independently of present source freshness. New edits, tampered/missing
retained evidence, a newer failing/opaque/partial receipt or changed current
consent make the lesson stale or unverified without rewriting its history.

Lookup by either incident or test returns the original release digest and
requirement, corrective task, exact test revision, stored failing/passing
references, current coverage and outstanding follow-up. Coverage and resolution
are independent. A related task's bounded context recalls the sanitized lesson
only in the same exact local checkout by direct task association or affected
path/plan scope. Only the latest active completed architect plan supplies
current paths. A later incomplete plan withdraws earlier scope. The corrective
test must be listed under `tests` in that plan. A release path can suggest a
lesson only if a completed local implementation artifact for the same task
revision also names it. A linked corrective plan supplies its own historical
paths. Superseded plans cannot authorize new links. No raw assertions,
reports, source or cause evidence is copied into that prompt.

Exit 0 = success or read-only projection; 4 = blocked non-current follow-up
candidate (no new record), 3 = revision, immutable ID or observation conflict,
2 = invalid or unsupported input/evidence. An incomplete failure/pass pair is
invalid; a historical linked incident may still report OPEN and STALE with
exit 0. No automatic task creation, release, migration, monitoring integration,
Git write, network, model invocation or deployment.
