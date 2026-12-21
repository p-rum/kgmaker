# T003-S10-W02 — Reverse dependency indexes

- Work package ID: `T003-S10-W02`
- Milestone: `T003-S10`
- Revision: 1
- Date: 2026-10-16
- Status: SPECIFICATION. This document describes the target behavior and does not certify delivery.
- Baseline: `8ac80ca30f6f680539deb7fb3590519d3a5c1460`. Check the current target branch and open PRs before starting.
- Depends on: T003-S10-W01; shared requirements `T003-R01–R10`.
- Parent acceptance: `T003-AC10`.

## Goal

Index callers, schema and contract evidence and feature conclusions for selective invalidation.

## Scope and contracts

- Primary files: `src/kgmaker/store.py, src/kgmaker/graph_provider.py, src/kgmaker/feature.py`.
- Reuse the model, store, provider, workspace and evidence layers. Keep a single catalog and entity identity.
- Preserve SOURCE_ONLY behavior and atomic publication of a valid generation. Never start a build, installation, migration or application implicitly.
- Report incomplete evidence as PARTIAL or UNKNOWN with a reason. Confidence cannot substitute for missing proof.
- Update the README, capability guides, CLI examples, delivery and acceptance matrices with every public change.

## Implementation steps

1. Verify the current contract directly in source and isolated target tests under AGENTS.md. Record the exact support matrix and failing acceptance cases.
2. Extend the existing model and versioned protocol only as needed. Document migration and compatibility with v1/v2/v3.
3. Implement the supported path and specific diagnostics. Preserve state on invalid input, timeout and cancellation.
4. Add a realistic fixture and a negative or ambiguous variant covering the following cases. signature, schema and contract changes with an independent module.
5. Record actual results in the acceptance inventory, `docs/production-analysis-progress.md` and a new English `docs/changes/<N>_<shortName>.md`.

## Required tests

- Required coverage: signature, schema and contract changes with an independent module.
- Run focused tests followed by `python3 -m pytest -q`. Worker and build tasks also require tests with the real toolchain.
- Run `git diff --check`. Verify no implicit processes offline and no store mutation on error.
- Report unavailable mandatory tools as FAIL, BLOCKED or SKIP according to the matrix. Record exact commands, outcomes and unrun checks in the change note.

## Acceptance criteria

- **T003-S10-W02-AC01:** Invalidate exactly the evidenced dependents with an auditable reason.
- **T003-S10-W02-AC02:** Existing supported inputs and graph/store schemas remain readable or have an explicitly tested migration.
- **T003-S10-W02-AC03:** Negative and ambiguous cases cannot imply stronger evidence or availability than their inputs support.
- **T003-S10-W02-AC04:** Link specific tests, fixtures and versions from the status matrix. Limit verification to the demonstrated scope.

## Revoking semantic support

For T047-S03 test a local v3 relation with two independent citations. Losing one
retains the relation and remaining proof identity. Losing both revokes it. Check
raw hashes, single-citation compatibility, retries and rejection of older patches
after a subsequent write or revocation. Prepare the packet before normal graph
refresh. This covers part of W02-AC01.
[T047-S03](47_addReliableIncrementalContext.md#t047-s03--odvolání-podpory-a-zachování-sdílených-entit) ·
[CLI evidence](../changes/287_supportIndependentSemanticCitations.md).

## Local graph publication

All checks below cover parts of W02-AC01. For steps 3 and 4, local scan, build,
update and hook-context must recheck ordinary text and the Flyway plan before
replacing graph.json. Compare metadata before and after both reads. Preserve the
previous generation when drift is observed. In tests/test_graph_publication_concurrency.py
change sources after Flyway validation and migrations or configuration during
source reads. [Scope](../stage-content-cache.md#lokální-zápis-grafu) ·
[Change](../changes/263_guardLocalSourcePublication.md).

- Change OpenAPI while another source is being read, add a supported file or
  turn an excluded or marked output into ordinary source during final reads.
  Exit 3 preserves the graph revision and view bytes. Excluded outputs alone
  permit publication. Repeat with stable inputs.
  [Verification](../changes/284_guardLateOrdinarySourceSelection.md).
- Deny enumeration at an active migration root or subdirectory. Update returns
  3 and hook-context skips refresh. Both preserve the generation. Restore access,
  verify a new generation and test empty readable input, missing locations,
  relative project paths and repository-relative diagnostics.
  [Scope](../stage-content-cache.md#nedostupný-migrační-adresář-flyway) ·
  [Checks](../changes/264_guardActiveFlywayInventory.md).
- Keep confirmed changed and deleted source paths under the previous JVM context
  ID, even with simultaneous JAR changes. JAR-only drift and unconfirmed absence
  preserve previous diagnostics. [Scope](../stage-content-cache.md#historická-změna-jvm-zdrojů) ·
  [Checks](../changes/276_preserveHistoricalJvmSourceDrift.md).
- Retain RECHECK for direct and transitive callers in the supported previous raw
  JVM context. Distinguish exact IDs within a path. Keep independent contexts
  unchanged. Missing locators, unsupported edges and inconsistent evidence cannot
  establish a reason. Late drift preserves the graph.
  [Scope](../stage-content-cache.md#historické-důvody-volání-jvm) ·
  [Checks](../changes/279_preserveHistoricalJvmCallerRechecks.md).
- Test historical RECHECK for a Flyway constraint when bytes change in the same
  versioned migration creating its table. Require readable prior ownership,
  the same separate constraint operation and full replay with stable local
  configuration. Test retries, cold runs, late changes, legacy operation IDs,
  moving table creation and changes in search_path. Include repeated CRLF edits
  with a prior raw fingerprint and a possible change in creation statement order.
  Compare with a cold case lacking that evidence.
  [Scope](../stage-content-cache.md#historické-důvody-vlastněných-omezení-flyway) ·
  [Checks](../changes/282_preserveHistoricalFlywayOwnerRechecks.md).

## Qualifying a local publication against the previous generation

For steps 2–4, compare the same exact former graph generation's read-only
positive reasons against a real local source publication. Test a Javac signature
change through direct and transitive callers, a captured Flyway schema change,
OpenAPI registration and direct/inherited applied receipt citations, with an
independent compiler context and independent receipt. Check the old proof is
withdrawn, schema/contract replay is fresh, historical reasons are bound to the
former saved graph hash and the replacement logical graph fingerprint, and
independent proof and receipt bytes are retained. Include raw-only cited text
outside the structural index, source with no other raw witness, unchanged
retry, malformed optional historical metadata, and late source drift with
atomic rollback. Exercise actual K1/K2 peer publication and native frontend
publication where these writers use the same gate. Do not claim positive reasons
for unresolved lookups, unqualified inputs or independent contexts.

The optional event is store history, excluded from ordinary graph identity.
It does not mark a prior feature packet current. The graph may preserve the
latest historical event across later writes without positive transitions.
[Contract](../stage-content-cache.md#generation-bound-local-invalidation) · [merged implementation and exact verification](../changes/308_qualifyLocalDependencyPublication.md#actual-w02-merge-receipt) · [actual evidence](../validation/t003-s10-w02-localPublicationEvidence.json) · [canonical merge checkpoint](../changes/309_recordSelectivePublicationMergeReceipt.md).

## Historical local members of composite foreign keys

For steps 2–4 test RECHECK when an earlier operation creating a required local
column changes. Require full local versioned replay, exact table ownership,
both ordered sides of the key and actual operation targets in one snapshot.
Allow replay-assigned constraint names. Include an identically named column
outside the table, a legacy graph and unchanged read outputs. Partial W02-AC01
and T047-S03. [Evidence](../changes/291_indexLocalForeignKeyMembers.md).

## Flyway and workspace reads

For steps 3 and 4 check the following cases.

- Align local publication and live selection. An inaccessible optional configuration
  can still allow structural reads when Flyway is inactive and no local replay
  was captured. Otherwise diagnose denied configuration or unreadable active
  directories without replacing the graph. Test actual removal, missing versus
  unreadable or unsupported stored generations and shared graph and packet replay.
  [Scope](../stage-content-cache.md#místní-čtení-s-volitelnou-konfigurací-flyway) ·
  [Change](../changes/267_alignLocalFlywayReaders.md).
- Interleave Flyway and source reads in both orders after view replacement during
  `update --workspace`. Manifest changes, checkout replacement or additions to
  the active migration plan must return 3 and preserve bytes and revision.
  Unselected files can be added successfully. Preserve independent repositories
  and compare stable retries with cold runs.
  [Scope](../stage-content-cache.md#závěrečná-kontrola-zápisu-workspace) ·
  [Checks](../changes/268_guardWorkspaceFinalPublication.md).
- Deny a selected SQL file after enumeration. Report a relative path, keep local
  and workspace generations intact and check normal selection after recovery.
  [Contract](../stage-content-cache.md#nečitelný-migrační-soubor-flyway) ·
  [Change](../changes/269_diagnoseUnreadableFlywayFile.md).
- Change an earlier checkout during reads of a later checkout. Exit 3 preserves
  the graph revision and view bytes. Test permitted excluded reports, repeated
  drift during conditional report checks, hidden and generated additions during
  final enumeration and stable retry equivalence to a cold run.
  [Scope](../stage-content-cache.md#závěrečná-kontrola-zápisu-workspace) ·
  [Checks](../changes/271_guardWorkspaceCheckoutSourceSweep.md).

## Branch, PR and definition of done

- Use a separate branch for this package only. Suggested name: `feat/t003-s10-02-reverse-dependency-indexes`.
- Open a separate PR against the verified target. Link this file, `T003-S10`, parent acceptance and the new change note. Do not merge without explicit instruction.
- Completion requires the bounded contract, passing mandatory checks in isolated targets under AGENTS.md, current documentation and documented limitations.
