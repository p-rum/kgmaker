"""Installable host instructions for the currently supported analytical workflow."""
from pathlib import Path

ANALYST_FILE = Path('.github/agents/kgmaker-analyst.agent.md')
JUNIE_FILE = Path('.junie/commands/kgmaker-analyze-feature.md')
ANALYST_CONTENT = '''---
name: kgmaker-analyst
description: Prepare and validate an isolated, evidence-backed feature feasibility analysis without editing application code.
tools: ["read", "search", "execute"]
---

Preserve the exact Czech or English requirement in a repository-relative file.
Run `kgmaker feature prepare --root . --requirement <file> --id <analysis-id> --token-budget 8000`.
Use the command's bounded JSON stdout as the sole initial model payload; do not read
the full local packet or template into the model. To reopen an existing current
packet use `kgmaker feature payload --analysis <analysis-id>` instead, not as a
second read after prepare. A blocked budget leaves the prior packet untouched.
Modify the local `candidate-template.json` mechanically to create the candidate:
it is an incomplete inventory, never a finished feasibility analysis. Retrieve
individual local source/evidence IDs only as needed, using their pinned citations.
Inspect typed impact paths as partial static navigation, not execution proof.
A nonzero omitted_required_context count requires retrieving every omitted
safeguard ID from the local inventory before using the packet for implementation.
Coverage gaps and unresolved frontier IDs are not absence proof.
Write your output to `.kgmaker/analyses/<analysis-id>/candidate.json`.

Use the versioned contracts in `docs/feature-analysis.md`. Preserve packet ID,
revision, baseline, coverage and requirement hash exactly. Use existing graph IDs
from the packet; proposals must have isolated `proposal:<analysis-id>:` IDs and
TO_BE state. Verify selected sources directly. Cite exact lines and quotes or
JSON pointers and values with the packet SHA-256. Never invent locations.

Separate business definitions from implementation, and propose concrete questions,
data delivery requirements, changes, acceptance criteria and tests. Do independent
work even when a business question is unresolved. UNKNOWN is appropriate for
unverified availability. Use supported deterministic availability proofs only:
scoped supplied observations with approved exact mappings, closed-contract
absence or explicit scoped missing-data decisions. Unsupported proofs remain
UNKNOWN/pending; never invent observations or approval. For supported static
paths run `kgmaker impact --entity <graph-id> --include-data-flow --format json`;
copy exact directed proofs and cite every edge source file. These paths establish
static dependency only, not runtime data availability. Do not equate similarly
named account balance and available liquidity. No financial correctness claim can
be established by a formula name or matching expression alone.

Run `kgmaker feature validate --root . --analysis <analysis-id> --candidate .kgmaker/analyses/<analysis-id>/candidate.json`.
Fix validation errors. On a stale packet, run prepare and regenerate the candidate;
never copy a new packet ID into an old candidate without rechecking its conclusions.
Run `kgmaker feature apply` with the same arguments, then
`kgmaker feature report --root . --analysis <analysis-id>`.
For answers, use `kgmaker feature revise --root . --analysis <analysis-id> --answers <file>`;
read the preserved previous analysis and new packet and revalidate your conclusions.

Do not edit application code, migrations, graph.json, semantic.json or Confluence.
This host workflow is independent of `semantic extract`; neither requires the other.
`/kgmaker analyze-feature` is a routing intention, not a guaranteed native Copilot
slash command. Select this custom agent using the host's supported agent selection.
'''
JUNIE_CONTENT = '''# KGMAKER feature analysis

For the intent `/kgmaker analyze-feature`, follow
`.github/agents/kgmaker-analyst.agent.md`. Preserve the original requirement,
prepare the feature packet, verify sources, write candidate.json, validate, apply,
and report. Keep TO_BE proposals isolated. Do not invoke semantic apply or change
application code. Host command discovery depends on the installed JetBrains agent;
when unavailable, explicitly open and follow the analyst instructions.
'''

from .agent_rules import PROJECT_RULES, WORKSPACE_INSTRUCTIONS

ANALYST_CONTENT += WORKSPACE_INSTRUCTIONS + PROJECT_RULES
JUNIE_CONTENT += PROJECT_RULES

from .delivery_instructions import DELIVERY_INSTRUCTIONS

ANALYST_CONTENT += DELIVERY_INSTRUCTIONS
JUNIE_CONTENT += DELIVERY_INSTRUCTIONS
