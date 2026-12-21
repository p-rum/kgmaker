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

<a id="aktuální-ověření-před-dokončením-t047-s11"></a>

### Verification before completion

This policy defaults to off. Read the journal revision with `kgmaker trace show
--format json` before updating it. Run the test plan in test or review. Completion
checks the latest started v2 record for this exact task revision and iteration.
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
Preserve the task identity. A recorded decision cannot establish runtime data
availability. See [project workflows](project-workflows.md) and
[compiler inspection](compiler-inspection.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/delivery-workflow.md)
