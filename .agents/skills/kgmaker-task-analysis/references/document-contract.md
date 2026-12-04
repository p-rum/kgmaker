# Standalone Markdown analysis contract

Use project templates/naming conventions if available. A report can be a single
Markdown file with linked per-package documents where needed. Keep actual task IDs
from project governance; local Q/D/P labels are document-scoped only. Avoid copying
secrets, personal or restricted data; note any redaction. Include revision, date
when known, original request reference, baselines, analysis scope and overall
readiness (READY, PARTIALLY_BLOCKED, BLOCKED) independent of approval status.

## Required sections
1. Original task (verbatim except declared redactions), scope and non-goals.
2. Summary, business goal, success criteria and readiness.
3. Requirements: stable IDs, functional/nonfunctional, source and status.
4. AS-IS: components, flows, contracts, behavior to preserve, source citations
   (repo/ref/path/line where available), actual evidence layer and limitations.
5. Discovery journal: every asked question and actual answer including unknown,
   partial, declined or unanswered; response provenance and changes over revisions.
   Also record derived information and its effects on requirements. Distinguish
   user-provided claims from verified code facts and assumptions.
6. Options: each viable alternative has explicit Advantages and Disadvantages,
   impact, risk, prerequisites, effort and evidence. Same criteria for each.
   Explain infeasible options or why no second feasible option exists.
7. Recommendation and decision log: rationale, conditions, rejected options,
   status PROPOSED/SELECTED/APPROVED (only explicit evidence for latter).
8. TO-BE: design, contracts, data and control flow, concurrency, error handling,
   operational impact, compatibility and rollout/rollback as applicable.
9. Impact and risks: affected repos/modules/API/data/consumers/tests/docs;
   unknown locations are explicitly unknown, not invented.
10. Blocking discovery tasks: each unknown needing resolution, with concrete
    investigation and dependencies. Include separate unresolved nonblocking
    observations if applicable. No unknown answer may be silently dropped.
11. Optional recommended implementation packages with dependency DAG and readiness.
12. Acceptance, test strategy, traceability and residual verification gaps.

## Question journal example (synthetic)
| ID | Requirement | Question | Actual answer | Source/revision | Status | Impact |
|---|---|---|---|---|---|---|
| Q01 | R01 | Is duplicate delivery allowed? | No | user round 1 | CONFIRMED | D01 |
| Q02 | R02 | What is retention? | I don't know | user round 1 | UNKNOWN_BLOCKING | DISC01 |
| Q03 | R03 | Is there an existing consumer? | Yes, name unknown | user round 2 | PARTIAL | DISC02 |

For each discovery task provide ID, question/requirement refs, unknown fact,
why it matters, owner role/TBD, authorized information source or investigation
steps, expected evidence, measurable acceptance, explicit blocks, current
status and resolution history. Example DISC01: obtain retention policy from
data owner and verify against storage constraints; acceptance = documented
retention period and owner decision; blocks D02 and P03. No guessed period.

## Implementation package template
- Identity/title and readiness (READY/BLOCKED/DEFERRED).
- Goal and linked requirements/selected decision.
- Dependencies (package and discovery IDs), blockers, explicit exclusions.
- Concrete change scope, affected modules/contracts and proposed implementation.
- Compatibility, migrations/rollout/rollback and operational risks.
- Independent test plan with positive, negative, boundary and regression cases
  where applicable; acceptance criteria with observable expected outcome.
- Documentation changes, handoff outputs and Definition of Done.
- Estimates only with stated basis; otherwise qualitative or unknown.
A package may depend on earlier packages and still be independently deliverable.
Avoid requiring simultaneous untracked changes in other repositories.

## Final quality gate (host instruction, not a runtime validator)
Check requirement -> option/decision -> package -> acceptance/test links.
Every question has actual response or explicit unanswered status; every unknown
answer has a blocking discovery item tied to affected scope; every open necessary
fact is covered. No contradictions, fake approvals, hidden assumptions, invented
evidence or dependency cycles. Each viable option includes both pros and cons.
If recommendation depends on unknown facts, mark it conditional. Distinguish
analysis completeness, implementation readiness and actual test status. Record
review findings and correct or explicitly leave gaps; do not call review independent
unless a separate reviewer actually reviewed the artifact.
