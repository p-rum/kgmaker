# Implementation task registry

Use [AGENTS.md](../../AGENTS.md) for numbering and review. All entries describe
specifications. Check [delivery by step](../production-analysis-progress.md) and
[acceptance evidence](../acceptance-inventory.md) separately. A published task,
agent profile or merged PR cannot certify all production variants.

Preserve each published ID and revise its specification in place. Use the independent
change-note sequence for implementation records. Keep target-project runtime
identifiers separate. T049-S08 supersedes historical self-use instructions.
T045 revision 3 covers usefulness, consistency and reuse. GitHub CI is supplemental
under the merge policy, subject to mandatory server checks.

The [real-project audit handoff](48_completeImplementationHandoff.md#real-project-audit-handoff)
lists the 2026-12-21 priorities, shared fixtures and acceptance checks.
T003-S10-W04/W05 and T003-S11-W03/W05/W06/W07 are now revision 2 under
their existing work package IDs. The other revised entries appear below.

## Principal tasks

| ID | Specification | Recorded revision |
|---|---|---|
| T001 | [Feature analysis](1_featureAnalysis.md) | See specification |
| T002 | [Build aware inspection](2_buildAwareInspection.md) | See specification |
| T003 | [Finish production analysis](3_finishProductionAnalysis.md) | See specification |
| T004 | [Add high level project views](4_addHighLevelProjectViews.md) | See specification |
| T045 | [Add code review agent](45_addCodeReviewAgent.md) | 3 |
| T046 | [Add templates tests and traceability](46_addTemplatesTestsAndTraceability.md) | 7 |
| T047 | [Add reliable incremental context](47_addReliableIncrementalContext.md) | 2 |
| T048 | [Complete implementation handoff](48_completeImplementationHandoff.md) | 2 |
| T049 | [Separate target agents](49_separateTargetAgents.md) | 2 |
| T050 | [Add target project skills](50_addTargetProjectSkills.md) | 2 |
| T051 | [Connect project workflows](51_connectProjectWorkflows.md) | 2 |
| T052 | [Add completion orchestrator](52_addCompletionOrchestrator.md) | 3 |
| T053 | [Manage project installation](53_manageProjectInstallation.md) | 1 |
| T054 | [Add Excel migration](54_addExcelMigration.md) | 2 |
| T055 | [Automate Excel migration](55_automateExcelMigration.md) | 1 |
| T056 | [Extract Excel behavior](56_extractExcelBehavior.md) | 1 |
| T057 | [Add FX architecture skill](57_addFxArchitectureSkill.md) | 1 |
| T058 | [Add task analysis skill](58_addTaskAnalysisSkill.md) | 1 |
| T059 | [Add Kotlin concurrency skill](59_addKotlinConcurrencySkill.md) | 1 |
| T060 | [Add adaptive analysis skills](60_addAdaptiveAnalysisSkills.md) | 2 |
| T061 | [Connect release evidence](61_connectReleaseEvidence.md) | 1 |

## High-level project views — T004

T005–T044 retain their original file naming convention and share T004's contracts.
Check the precise supported variants of upstream dependencies before starting work.

| ID | Specification | Dependencies | Revision |
|---|---|---|---|
| T005 | [Add view model](T-005_add-view-model.md) | T004 contract | See specification |
| T006 | [Select service contexts](T-006_select-service-contexts.md) | T005; T003-S02 | 2 |
| T007 | [Define service ownership](T-007_define-service-ownership.md) | T005 | See specification |
| T008 | [Project service inventory](T-008_project-service-inventory.md) | T006, T007 | 2 |
| T009 | [Propagate view evidence](T-009_propagate-view-evidence.md) | T005, T006; T003-S07-W08 | See specification |
| T010 | [Catalog HTTP providers](T-010_catalog-http-providers.md) | T008, T009 | See specification |
| T011 | [Catalog HTTP consumers](T-011_catalog-http-consumers.md) | T008, T009; T003-S07-W06 | See specification |
| T012 | [Catalog Kafka interfaces](T-012_catalog-kafka-interfaces.md) | T008, T009; T003-S07-W04 | See specification |
| T013 | [Attach interface contracts](T-013_attach-interface-contracts.md) | T010, T011, T012 | See specification |
| T014 | [Bind remote interfaces](T-014_bind-remote-interfaces.md) | T013; T003-S07-W07 | See specification |
| T015 | [Project data resources](T-015_project-data-resources.md) | T008, T009; T003-S06 | See specification |
| T016 | [Aggregate service topology](T-016_aggregate-service-topology.md) | T014, T015 | See specification |
| T017 | [Filter topology scope](T-017_filter-topology-scope.md) | T016 | See specification |
| T018 | [Explain view elements](T-018_explain-view-elements.md) | T009, T016; optional T017 | See specification |
| T019 | [Add architecture JSON CLI](T-019_add-architecture-json-cli.md) | T010, T011, T012, T013, T017, T018 | See specification |
| T020 | [Render interface Markdown](T-020_render-interface-markdown.md) | T013, T019 | See specification |
| T021 | [Render topology Mermaid](T-021_render-topology-mermaid.md) | T017, T019; T003-S07-W09 | See specification |
| T022 | [Render topology Markdown](T-022_render-topology-markdown.md) | T018, T021 | See specification |
| T023 | [Define business process model](T-023_define-business-process-model.md) | T005, T009 | See specification |
| T024 | [Discover process triggers](T-024_discover-process-triggers.md) | T008, T023 | See specification |
| T025 | [Build local process path](T-025_build-local-process-path.md) | T023, T024; T003-S04 | See specification |
| T026 | [Collapse business steps](T-026_collapse-business-steps.md) | T025 | See specification |
| T027 | [Cross HTTP process boundary](T-027_cross-http-process-boundary.md) | T014, T025 | See specification |
| T028 | [Cross async process boundary](T-028_cross-async-process-boundary.md) | T012, T014, T025 | See specification |
| T029 | [Project process failures](T-029_project-process-failures.md) | T025, T028; T003-S07-W05 | See specification |
| T030 | [Prepare process label packet](T-030_prepare-process-label-packet.md) | T024, T026 | See specification |
| T031 | [Validate process annotations](T-031_validate-process-annotations.md) | T023, T030 | See specification |
| T032 | [Persist process review](T-032_persist-process-review.md) | T031 | [Revision 3 read amendment](T-032_persist-process-review.md#revision-3--read-a-recorded-decision-head) |
| T033 | [Catalog business processes](T-033_catalog-business-processes.md) | T024, T032 | See specification |
| T034 | [Add process CLI](T-034_add-process-cli.md) | T027, T028, T029, T030, T031, T032, T033. Read-only subset T019, T023–T025 | See specification |
| T035 | [Render business process Mermaid](T-035_render-business-process-mermaid.md) | T026, T027, T028, T029, T034 | See specification |
| T036 | [Render business process report](T-036_render-business-process-report.md) | T033, T035 | See specification |
| T037 | [Invalidate derived views](T-037_invalidate-derived-views.md) | T018, T032, T033 | See specification |
| T038 | [Publish view artifacts atomically](T-038_publish-view-artifacts-atomically.md) | T022, T036, T037 | See specification |
| T039 | [Diff architecture and processes](T-039_diff-architecture-and-processes.md) | T032, T037, T038 | [Revision 2 review comparison](T-039_diff-architecture-and-processes.md#revision-2--compare-effective-process-review-labels) |
| T040 | [Add agent process instructions](T-040_add-agent-process-instructions.md) | T034, T036 | See specification |
| T041 | [Verify architecture acceptance](T-041_verify-architecture-acceptance.md) | T020, T021, T022, T038 | See specification |
| T042 | [Verify process acceptance](T-042_verify-process-acceptance.md) | T035, T036, T038, T040 | See specification |
| T043 | [Bound view performance](T-043_bound-view-performance.md) | T017, T025, T037 | 2 |
| T044 | [Document high level capabilities](T-044_document-high-level-capabilities.md) | T039, T040, T041, T042, T043 | See specification |

## T003 work packages

S01 covers ongoing acceptance maintenance and S02 the shared provider.
The following 60 packages retain their T003-Sxx-Wyy identity and milestone-based
filenames. Use one branch and PR per package. Check [development profiles](../../.codex/agents/README.md)
and hand off the PR to the T045 reviewer.

| ID | Specification |
|---|---|
| T003-S03-W01 | [External toolchain selection](T003-S03-01-externalToolchainSelection.md) |
| T003-S03-W02 | [Gradle custom variants](T003-S03-02-gradleCustomVariants.md) |
| T003-S03-W03 | [Gradle included builds](T003-S03-03-gradleIncludedBuilds.md) |
| T003-S03-W04 | [Kotlin compiler options](T003-S03-04-kotlinCompilerOptions.md) |
| T003-S03-W05 | [Cross repo artifact mapping](T003-S03-05-crossRepoArtifactMapping.md) |
| T003-S04-W01 | [K2 analysis API backend](T003-S04-01-k2AnalysisApiBackend.md) |
| T003-S04-W02 | [Default body source mapping](T003-S04-02-defaultBodySourceMapping.md) |
| T003-S04-W03 | [Coroutine source mapping](T003-S04-03-coroutineSourceMapping.md) |
| T003-S04-W04 | [Dependency dispatch hierarchy](T003-S04-04-dependencyDispatchHierarchy.md) |
| T003-S04-W05 | [JVM golden acceptance corpus](T003-S04-05-jvmGoldenAcceptanceCorpus.md) |
| T003-S05-W01 | [Dynamic Spring imports](T003-S05-01-dynamicSpringImports.md) |
| T003-S05-W02 | [Spring registrars factories](T003-S05-02-springRegistrarsFactories.md) |
| T003-S05-W03 | [Spring condition matrix](T003-S05-03-springConditionMatrix.md) |
| T003-S05-W04 | [Spring proxy async semantics](T003-S05-04-springProxyAsyncSemantics.md) |
| T003-S06-W01 | [Kotlin JPA access](T003-S06-01-kotlinJpaAccess.md) |
| T003-S06-W02 | [JPA inherited attributes](T003-S06-02-jpaInheritedAttributes.md) |
| T003-S06-W03 | [ORM XML overrides](T003-S06-03-ormXmlOverrides.md) |
| T003-S06-W04 | [Multi datasource realms](T003-S06-04-multiDatasourceRealms.md) |
| T003-S06-W05 | [JPQL HQL grammar](T003-S06-05-jpqlHqlGrammar.md) |
| T003-S06-W06 | [Named query containers](T003-S06-06-namedQueryContainers.md) |
| T003-S06-W07 | [Criteria specification Querydsl](T003-S06-07-criteriaSpecificationQuerydsl.md) |
| T003-S06-W08 | [Schema compatibility](T003-S06-08-schemaCompatibility.md) |
| T003-S07-W01 | [Argument parameter flow](T003-S07-01-argumentParameterFlow.md) |
| T003-S07-W02 | [Return consumer flow](T003-S07-02-returnConsumerFlow.md) |
| T003-S07-W03 | [Field and mapping flow](T003-S07-03-fieldAndMappingFlow.md) |
| T003-S07-W04 | [Kafka binding identity](T003-S07-04-kafkaBindingIdentity.md) |
| T003-S07-W05 | [Kafka retry DLT](T003-S07-05-kafkaRetryDlt.md) |
| T003-S07-W06 | [HTTP client execution](T003-S07-06-httpClientExecution.md) |
| T003-S07-W07 | [Cross service contract mapping](T003-S07-07-crossServiceContractMapping.md) |
| T003-S07-W08 | [Evidence ranking](T003-S07-08-evidenceRanking.md) |
| T003-S07-W09 | [Unified flow views](T003-S07-09-unifiedFlowViews.md) |
| T003-S08-W01 | [Typescript project references](T003-S08-01-typescriptProjectReferences.md) |
| T003-S08-W02 | [Tsconfig paths exclude](T003-S08-02-tsconfigPathsExclude.md) |
| T003-S08-W03 | [Typescript callbacks generics](T003-S08-03-typescriptCallbacksGenerics.md) |
| T003-S08-W04 | [Versioned UI events](T003-S08-04-versionedUiEvents.md) |
| T003-S08-W05 | [Backend frontend value flow](T003-S08-05-backendFrontendValueFlow.md) |
| T003-S09-W01 | [XLSX advanced references](T003-S09-01-xlsxAdvancedReferences.md) |
| T003-S09-W02 | [Binary XLS diagnostics](T003-S09-02-binaryXlsDiagnostics.md) |
| T003-S09-W03 | [Template dialect expansion](T003-S09-03-templateDialectExpansion.md) |
| T003-S09-W04 | [Approved methodology conflicts](T003-S09-04-approvedMethodologyConflicts.md) |
| T003-S09-W05 | [Complete analysis report](T003-S09-05-completeAnalysisReport.md) |
| T003-S10-W01 | [Stage content cache](T003-S10-01-stageContentCache.md) |
| T003-S10-W02 | [Reverse dependency indexes](T003-S10-02-reverseDependencyIndexes.md) |
| T003-S10-W03 | [Negative lookup invalidation](T003-S10-03-negativeLookupInvalidation.md) |
| T003-S10-W04 | [Filesystem mutation equivalence](T003-S10-04-filesystemMutationEquivalence.md) |
| T003-S10-W05 | [Selective feature revise](T003-S10-05-selectiveFeatureRevise.md) |
| T003-S10-W06 | [Cache corruption concurrency](T003-S10-06-cacheCorruptionConcurrency.md) |
| T003-S11-W01 | [Worker clean install](T003-S11-01-workerCleanInstall.md) |
| T003-S11-W02 | [Build exporter packaging](T003-S11-02-buildExporterPackaging.md) |
| T003-S11-W03 | [Windows no admin install](T003-S11-03-windowsNoAdminInstall.md) |
| T003-S11-W04 | [Mandatory worker CI](T003-S11-04-mandatoryWorkerCi.md) |
| T003-S11-W05 | [Benchmark corpus](T003-S11-05-benchmarkCorpus.md) |
| T003-S11-W06 | [Regression budgets](T003-S11-06-regressionBudgets.md) |
| T003-S11-W07 | [Full end to end acceptance](T003-S11-07-fullEndToEndAcceptance.md) |
| T003-S11-W08 | [Release documentation](T003-S11-08-releaseDocumentation.md) |
| T003-S12-W01 | [Live Confluence connector](T003-S12-01-liveConfluenceConnector.md) |
| T003-S13-W01 | [Runtime trace producer](T003-S13-01-runtimeTraceProducer.md) |
| T003-S13-W02 | [Runtime RTA import](T003-S13-02-runtimeRtaImport.md) |
| T003-S13-W03 | [Runtime value flow](T003-S13-03-runtimeValueFlow.md) |
| T003-S13-W04 | [Runtime async reflection](T003-S13-04-runtimeAsyncReflection.md) |

## Legacy milestones

| Original aliases in order | Canonical steps in order |
|---|---|
| A–G | T001-S01–S07 (analysis, flow, artifacts, incremental updates, Confluence, Flyway, multiple repositories) |
| M0–M6 | T002-S01–S07 (pilot, build, dispatch, Spring, persistence, workflow, runtime) |
| P0 | T003-S01, S04, S11 |
| P1 | T003-S02, S03 |
| P2–P7 | T003-S03–S08 respectively |
| P8 | T003-S07, S08, S11 |
| P9 | T003-S02, S10, S11 |
| P10 | T003-S13 |

P aliases map topics only. Historical CL/JV/BL/DB/IN/TS/RK/FLOW/EV/BC results
do not establish current acceptance. Qualify local aliases with the task ID,
for example `T001-FA-14` or `T002-CG-01`. Preserve existing test names.
