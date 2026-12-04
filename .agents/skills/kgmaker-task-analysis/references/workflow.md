# Task analysis workflow

## 1. Scope and evidence
Read the exact request, supplied attachments and target-project instructions. Preserve
existing business behavior unless explicitly changed. Classify intent: investigation,
feature, bug, refactor, integration, greenfield or mixed; choose depth based on risk.
Inspect kgmaker status/query/memory recall and directed impact where relevant, then
verify actual code, configuration, migrations, tests, contracts, docs and ADRs.
For multiple repos use supplied workspace and pinned baselines consistently.
Distinguish source fact, inference, user statement, proposed decision and observed
runtime proof. Missing toolchain or data is UNKNOWN/NOT_RUN, not an absence proof.
No unauthorized builds, live calls, credentials, migrations or source changes.

## 2. Discovery loop
Create stable requirement and question references using existing project conventions.
Ask only questions that cannot be answered from authorized evidence; prioritize
business semantics, external contracts, nonfunctional limits, ownership and decisions
that change architecture. Ask a small batch, then record the actual response and
its implications before asking again. Never repeat an answered question unless new
evidence conflicts or the answer is explicitly revised. For each question retain
wording, response (verbatim or explicitly faithful summary), answer source/date or
turn reference when known, status, linked requirement/decision and revision history.
A user's answer may confirm desired behavior but does not prove current runtime state.
Do not invent an answer or approval. Keep partial answers and split remaining gaps.
"I don't know", deferred, declined and silence are not resolution. Create a discovery
item for each unresolved needed fact, with explicit blocking edges; an unknown answer
always produces such an item even if only a narrow decision is blocked. If the item
can be resolved by authorized local research, do so and retain original response
alongside new evidence. If user cannot answer, do not loop; document the task and
continue independent work. A conflicting answer triggers a new clarification or
discovery item, retaining both versions. Do not expose credentials in artifacts.

## 3. Existing feature runtime
Use the installed kgmaker-feature-analysis skill and its candidate template.
The runtime currently supports requirements, questions (OPEN/ANSWERED, blocking),
alternatives, proposals, evidence and pending work; do not add unsupported fields.
Use stable actual IDs; project document identifiers are not runtime analysis IDs.
Map unknown questions to OPEN/blocking and concrete pending work via the supported
contract; retain literal unknown response in the standalone journal even if runtime
answer semantics cannot represent it safely. Use feature revise only with real
resolving answers for existing question IDs and the actual current applied packet.
An answers file has {"answers":[{"question_id":"actual-id","decision_id":"actual-decision-id","answer":"actual response","revision":1,"approval_status":"UNAPPROVED"}]}.
Use APPROVED only for explicit approval of that exact decision, UNKNOWN if unclear;
increment decision revision for changed responses. Never fabricate an answer to
satisfy revise. Re-read new packet and re-evaluate; validate/apply/report only in
authorized analysis scope. Keep report and journal linked; the journal provides
additional presentation detail, not a second authoritative graph or runtime store.

## 4. Alternatives and recommendation
Compare genuine options, including reuse/minimal change or no change when relevant,
not straw alternatives. State design, compatibility, dependencies, security,
reliability, performance, data correctness, operational complexity, migration,
effort and reversibility where material. Explicitly label advantages and
disadvantages, unknowns, disqualifying constraints and evidence. Use the same
decision criteria across options. Do not invent quantitative costs. Record why a
single feasible option remains if applicable. Give conditional recommendation if
a blocker can change the choice; state what evidence would change it. Do not treat
recommendation as selection. Keep the chosen option and approval provenance separate.

## 5. Handoff and independent packages
Propose packages only if useful or requested. Partition by testable outcome and
dependency boundary, not arbitrary file count. Each can be implemented and reviewed
separately after declared prerequisites; avoid overlapping writes to the same
contract unless explicitly sequenced. Include integration and migration ordering,
compatibility, rollback, documentation, tests, acceptance and exclusions. Shared
contracts precede consumers; include vertical slice and deferred extensions when
appropriate. Discovery work is not implementation. Each blocker has an explicit
affected package/decision edge and completion evidence; unblock only with evidence.
Check for cycles and orphan dependencies. A blocked analysis may still contain
READY packages; a READY recommendation is not authorization to start coding.
Use existing task workflow (greenfield, existing-feature, bugfix) if durable
implementation is authorized, inspecting workflow list/show and task context.
Use architect analysis/plan artifacts as supported; record blocked status if the
relevant scope is blocked, and do not advance to implementation on a blocked plan.
A standalone analysis needs no fake implementation/test/review workflow. Host
agents can perform roles sequentially; no new runtime command is required.
