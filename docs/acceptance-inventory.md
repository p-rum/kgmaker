# Acceptance evidence by revision

Use the [guide index](README.md) for current usage and the [CLI reference](cli-reference.md)
for registered commands. The records below include historical results and limitations
in their original language. A previous PASS covers only the cited revision and scope.
The [English documentation update](changes/293_alignEnglishGuides.md) changes no
product acceptance verdicts.

## Real-project audit criteria

The [2026-12-21 handoff](tasks/48_completeImplementationHandoff.md#real-project-audit-handoff)
extends existing contracts at `ab176ebd`. The following product checks are
planned. Previous results still apply only to their original criteria and
revisions. Keep planner validation separate from product acceptance.
T047-S16 requires T046-AC09 on the current merged owner revision, including
affected AC03 regressions. Its historical delivery alone did not satisfy this
verification gate. The [revision-7 merge receipt](changes/298_recordJvmDiscoveryMergeReceipt.md)
records actual current scoped evidence; S16 must still validate freshness before dispatch.

| Criterion | Owner | Verification | Required evidence |
|---|---|---|---|
| T047-AC03 | [T047-S03](tasks/47_addReliableIncrementalContext.md#t047-s03--odvolání-podpory-a-zachování-sdílených-entit) | VERIFIED_IN_SCOPE | [#296](https://github.com/p-rum/kgmaker/pull/296) MERGED `da88905905a1d15a18cf36907921599dd8654013`, [independent APPROVE](https://github.com/p-rum/kgmaker/pull/296#pullrequestreview-6438324120) on head `97a21456669e7b7f77a18eca2dd8048b801e8f33`, merge tree `2173c5ddeb420c78fe0820be82c26e2ed5d1aed9`; actual base `3e2be6d027bb0a99dea3ce912094c83b6e3fadb9`, published exact tested product `cd902e6c297d911b3985d5fcec6cadd4be89279d` / tree `58d5b4fef15c413bee0190854c2d321a9b743cab`. Independent local semantic complete AND/OR supports, surviving proof IDs/shared contract, idempotent retry, malformed/late packet and source ownership guards; W02/W03 preservation. Current scoped 292 focused, 6 actual native, 2 combined source/Javac, 106 installed and 63 completion PASS / 0 SKIP; byte-identical provisional full 3,620 PASS / 1,446 SKIP / 1 expected XFAIL. [Change316](changes/316_supportGroupedSemanticEvidence.md). Previous W02 singleton/Flyway scope historical, v2 predating mismatch not certified, no S04/W04 or broad native matrix acceptance. [Actual merge receipt](changes/317_recordGroupedSupportMergeReceipt.md). Formal own-PR approval unavailable; independent review verdict COMMENT. Hosted CI queued at merge. |
| T047-AC04 | [T047-S04](tasks/47_addReliableIncrementalContext.md#t047-s04--příchozí-hrany-negative-lookups-a-dirty-closure) | VERIFIED_IN_SCOPE | [#307](https://github.com/p-rum/kgmaker/pull/307) MERGED; Actual merge `7d8a53980738a64f32eb7d644642e47381d0d0a6`, approved head `499b34b1aa1f564ab85e9a37c6daaaf8017d4efd`, merge tree `c8f4a214520e93f33f0fcd41b3ba3b7dab68c992`; actual base `5062aae1d289298f56f95ba2928afbf767eafa78`; local tested product `4bddafbd0c84bdf11aee0774a8b1b2a3fae12f01`, published `5b784049bcacd48e51d2cf8ff3cd3f3b66769e92` / tree `0adf6fca75dd72d2ed6270982abc42be27a4ffff`. Independent T047-AC04 Javac/TypeScript historical negative requests, same-context incoming closure, unchanged caller and explicit native refresh, independent context retention and unique two-repo static OpenAPI contract declaration add/remove. Exact resolver realm/condition/source/contract bytes, guarded publication with PARTIAL unknown boundary; no inferred runtime or arbitrary cross-repo symbol resolution. Shared local W03 applied receipt inventory remains separate and not counted anew. Parent T003-AC10 PARTIAL. Actual current 515 focused PASS / 57 optional SKIP / 1 expected XFAIL, 11 actual native PASS and 63 completion PASS; identical product provisional full 3,689 PASS / 1,453 SKIP / 1 expected XFAIL, native 15 and installed 13 PASS. Actual installed payload byte parity verified. Complete actual/provisional evidence and earlier failures/correction: [Change324](changes/324_qualifyIncomingLookupRechecks.md). [independent T045 APPROVE](https://github.com/p-rum/kgmaker/pull/307#pullrequestreview-6439106124); GitHub review COMMENT, not formal APPROVED. [actual merge receipt](changes/325_recordIncomingLookupMergeReceipt.md). |
| T047-AC05 | [T047-S05](tasks/47_addReliableIncrementalContext.md) | VERIFIED_IN_SCOPE | [#320](https://github.com/p-rum/kgmaker/pull/320) MERGED `fe1193b5` · [Change 334](changes/334_preserveGraphGenerations.md) · [Merge receipt](changes/349_recordAtomicGenerationMerge.md) · Local process locking, generation checks, recovery and read refusal. The follow-up binds Confluence assertions to the code graph and rejects stale evidence after a graph-only refresh. Prepared-output changes keep recovery pending, derived checks verify the final view snapshot, and producer and export verification recheck input inventory and metadata. Power-loss recovery is outside the verified scope. |
| T047-AC06 | [T047-S06](tasks/47_addReliableIncrementalContext.md) | PARTIAL | A native Kotlin K1/K2 fixture compares an explicit published refresh after a declaration deletion with an independent clean capture. Offline update produces a STALE context without a worker. The caller proof, surviving logical declaration and canonical graph are checked separately. It covers one deletion in one source set. [Change 362](changes/362_verifyKotlinPublicationParity.md). The #365 body-only candidate verifies the exact unchanged caller and replacement outgoing call for K1 and K2, with a stale offline context and independent clean-capture parity after explicit refresh. The wider mutation matrix remains open. [Body-only verification](changes/385_verifyKotlinBodyPublicationParity.md). A separate #366 preparation fixture deletes the actual String overload. Both Kotlin backends retain the independent exact control and leave the removed call unresolved after explicit refresh. [Target-deletion verification](changes/389_verifyKotlinTargetDeletionParity.md). For one LF comment, both Kotlin backends verify a shifted native declaration range, stable logical key and callers, offline retirement, and equality with a clean capture. [Comment-range verification](changes/391_verifyKotlinCommentRangeParity.md). |
| T047-AC07 | [T047-S07](tasks/47_addReliableIncrementalContext.md#t047-s07--model-a-omezená-extrakce-serverových-ochran) | VERIFIED_IN_SCOPE | [#309](https://github.com/p-rum/kgmaker/pull/309) MERGED `a9d473b8761595a7ccf80bd2d221bfc48ae3dd17`, approved head `7196cbeef845b17c4e0bce911d8cd2bfce34b16b`, merge tree `0525021e88643ba7739521fde033992f1bb1fb01`, [independent APPROVE](https://github.com/p-rum/kgmaker/pull/309#pullrequestreview-6439293949); exact published current product `5e87be8d292fba926d37c83d29532728232a12f5` / tree `fd6d12960fedfe9b7069733f7bd40bd89c64e04a`; base `bbadeea805119f0e9bc6e0edcd44c81e35b69596`. Bounded current selected compiler evidence, explicitly enabled simple annotation authorization and direct local DTO validation; profiles/disabled/unknown safeguards, exact citations, conditional user mapping, CLIENT-only TS and no invented tenant/data-access enforcement. Owned in-process runtime 3 PASS, exact byte-equivalent default full 3,696 PASS/1,465 SKIP/1 XFAIL; fresh actual native30 and installed30 PASS/0 SKIP and completion63 PASS/0 SKIP in [Change326](changes/326_extractBoundedSafeguardEvidence.md), including historical setup errors and corrected retry. Static assignment is not observed runtime enforcement/security; K2 Kotlin metadata, proxy/filter order and unsupported semantics not certified. [Actual merge receipt](changes/327_recordSafeguardMergeReceipt.md). Formal own-PR approval unavailable; independent review verdict COMMENT. Hosted CI queued at merge. |
| T047-AC08 | [T047-S08](tasks/47_addReliableIncrementalContext.md) | VERIFIED_IN_SCOPE | [#317](https://github.com/p-rum/kgmaker/pull/317) MERGED · [Change 332](changes/332_boundAgentContext.md) · [Merge receipt](changes/337_recordBoundedAgentContextMerge.md) · Static paths, isolated profiles, explicit limits and budgeted safeguard inventory. Execution remains unobserved. |
| T047-AC09 | [T047-S09](tasks/47_addReliableIncrementalContext.md#t047-s09--fingerprint-kontraktů-a-vysvětlitelná-hranice-dopadu) | PARTIAL | The scoped [#335 merge](https://github.com/p-rum/kgmaker/pull/335) at `79ff1b1300cc03d0c4a35704a104c5ffbfdd6e7e` fingerprints top-level required names for a selected OpenAPI 3.0 request and retains the exact capture and release checks. The [#343 merge](https://github.com/p-rum/kgmaker/pull/343) at `6dcfe1ea6a3cb4ea65a8910f3d0720256fb6778f` verifies one route of whole-topology cache replay through a required-name edit, old-pin `UNRESOLVED`, stale exit 3 with cache preservation, and cached and uncached parity after explicit re-pinning. One native before/after OpenAPI request comparison reports exact rechecks for a selected JVM handler and typed TypeScript caller, and leaves incomplete mappings unresolved. A #366-based native regression verifies the unresolved comparison frontier for two independently exact HTTP pairs with different release labels. The comparison preserves both captures and reports an empty affected set. The #366-based ordinary suite matched all 5,360 accepted named outcomes. [Change 386](changes/386_verifyScopedOpenApiReleaseBoundary.md). The #367-based entity data-flow regression checks exact paths and the truncation flag for a closed cycle and a real continuation. [Change 388](changes/388_correctDataFlowCycleTruncation.md). The #370-based Flyway fixture proves a stable physical column, one typed attribute recheck and an exact operation-to-attribute evidence path. A mismatched target context stays unresolved. [Change 390](changes/390_reportScopedFlywayTypeImpact.md). Broader dependency traversal, Kafka impact, other Flyway changes and stored-view invalidation remain pending. [Change 377](changes/377_reportScopedOpenApiRequiredFieldImpact.md). [Change 350](changes/350_fingerprintOpenApiRequiredProperties.md) · [Change 356](changes/356_replayRequiredPropertyTopologyCache.md) · [Merge receipt](changes/360_recordRequiredPropertyTopologyCacheMerge.md). The real K1 comparison verifies numeric-equivalent Flyway targets and exact compiler context binding. [Change 393](changes/393_compareFlywayTargetVersions.md). |
| T047-AC14 | [T047-S14](tasks/47_addReliableIncrementalContext.md#t047-s14--canonical-graph-order-across-processes) | VERIFIED_IN_SCOPE | Pinned Kotlin owners and local fixture: 20 independent seeds, clean rebuild parity, edit/add/delete/move/reset, no mutation on validation; [Change295](changes/295_canonicalGraphOrder.md). Delayed broader native CI FAIL (five concrete failures) reproduced and corrected in [Change300](changes/300_canonicalNativeGraphOrder.md): 5 real React tests, 40 native K1/K2 persistence tests, full Python and pinned installed wheel passed in scope. Corrective [#285](https://github.com/p-rum/kgmaker/pull/285) [approved](https://github.com/p-rum/kgmaker/pull/285#pullrequestreview-6434939473) on `4fe254fbfb65522bbbb616d214fdd303311d0afc`, merged actual `bcb39b5e5e58ee4a91ff95efadb90e4a1d619c39`; no broader native matrix claim. |
| T047-AC15 | [T047-S15](tasks/47_addReliableIncrementalContext.md#t047-s15--resolve-file-impact-with-scoped-evidence) | VERIFIED_IN_SCOPE | Merged `2947beb564ef5c1fbad1a15d6fa00423c02e0226`, approved head `0608f3cf304fb55dc053d3bc0b5cf754c0fb0e0f`. Pinned Angular exact eight production direct importers; current TS 5.7.3 compiler caller at line 48 matches symbol, caller, site and evidence IDs. Scoped resolver/CLI regressions and exact integrated verification in [Change297](changes/297_resolveScopedFileImpact.md); [#282 approval](https://github.com/p-rum/kgmaker/pull/282#pullrequestreview-6434829771). Broader compiler coverage remains PARTIAL; CI pending at merge. |
| T047-AC16 | [T047-S16](tasks/47_addReliableIncrementalContext.md#t047-s16--consistent-source-and-test-selection) | VERIFIED_IN_SCOPE | Merged [#284](https://github.com/p-rum/kgmaker/pull/284) as `3ec515fd12769e8e649fcf17ce7e3fac1eafb13f`, approved head `4bf477f036e521c45a6f9434d35c248dd33c9eb9`; exact integrated product `54e3da59`, tested tree `a75e3b00` on actual base `bcb39b5e`. Frozen oracle, store/context/task Kafka 0.4→1.0, Kotlin Petclinic 0.0/0.2→0.4; feature scoped symbol ranking 1.0/0.4, no 8k optional excerpt fit, S17 separate. Full 3,377 PASS, real native K1/K2 240 PASS and React 5 PASS including prior five CI failures after #285 corrective merge; compiler Java and SOURCE_ONLY Kotlin caller provenance distinguished. [Change299](changes/299_unifyContextRanking.md), [current top IDs/reasons](validation/t047-s16-integratedRankingEvidence.json). [Independent review](https://github.com/p-rum/kgmaker/pull/284#pullrequestreview-6435009195) 89 focused PASS; [merge receipt](changes/301_recordContextRankingMergeReceipt.md). Wider CI not certified. |
| T047-AC17 | [T047-S17](tasks/47_addReliableIncrementalContext.md#t047-s17--separate-audit-inventory-from-the-model-budget) | VERIFIED_IN_SCOPE | Merged [#287](https://github.com/p-rum/kgmaker/pull/287) as `fe593b9cb2fbb44988f1b2fae84cb58863c4ced5`, approved head `8209d71459ee07456b445fe238aa27ad14fff453`; tested product `fb24c77f` / tree `87aac79b`. Installed pinned SOURCE_ONLY scope-all Petclinic 31,853 B / 7,964 estimate and Kafka 31,832 B / 7,958 at 8k, exact cited definition/caller/test; 64k identical required role selections, 8k reopen byte-identical, full local inventory digest and references verified. Full 3,385 PASS/1,444 SKIP/1 XFAIL; supplementary real JVM 3 PASS. [Change302](changes/302_boundModelPayload.md), [pinned evidence](validation/t047-s17-modelPayloadEvidence.json). [Independent review](https://github.com/p-rum/kgmaker/pull/287#pullrequestreview-6435333130) 166 PASS/1 SKIP/18 subtests; [merge receipt](changes/303_recordModelPayloadMergeReceipt.md). Named estimator, not tokenizer; no runtime or S18 claim. |
| T047-AC18 | [T047-S18](tasks/47_addReliableIncrementalContext.md#t047-s18--fast-reads-with-validated-freshness) | VERIFIED_IN_SCOPE | MERGED [#290](https://github.com/p-rum/kgmaker/pull/290), actual merge `3e85406412ae9e84a1ac0436af7e9515b0f5bb0d` and approved head `df0abbaf5375980c7fa9b6dfa02c9934bd7d7b2f`, final tested product `fba7358867c09c51cfdb41a21d0d079559fc91d3` / tree `a8d7a5c3f7a2ddbc145e2ad8cf267cd8224b5f12` on actual base `cd7b6ff6834d07abede394c0dc228af972150730`. Actual pinned production SOURCE_ONLY local query: all 3+30 separate invocations each target zero extraction, ordered stdout bytes equal to independent full computation, no target writes. Final Kafka p50 1.6498 s/p95 1.8970 s, Petclinic p50 0.2895 s/p95 0.5395 s; prior Kafka 2.0288/1.9406 s p95 retained. Shared host, W06 reference unavailable and full W06 not claimed. Source/content/membership/config/engine proof and scoped generation guard; legacy/corrupt conservative fallback; typed race retry once or stale; S14 canonical proof fix. Full 3,487 PASS/1,446 SKIP/1 XFAIL, 377 scoped PASS/3 SKIP all three actual native PASS separately, pinned S14 2 PASS. [Change307](changes/307_validateUnchangedLocalQueries.md), [raw pinned observations](validation/t047-s18-queryReadEvidence.json). [Independent final T045 APPROVE](https://github.com/p-rum/kgmaker/pull/290#pullrequestreview-6435864922), [canonical merge receipt](changes/308_qualifyLocalDependencyPublication.md#actual-s18-merge-receipt). Follow-up [Change383](changes/383_reuseSelectedViewPaths.md) records byte-identical verified reads and the current W06 latency failures (reference p95 2.188538014 s, projection candidate 2.068949285 s, separate navigation candidate 2.655380169 s against the 2 s budget). The #367-based migration follow-up preserves the stored generation for an already supported schema. Both v2 CLI modes retain the exact read proof and zero-extraction query path. [Change 387](changes/387_preserveCurrentGraphReadProof.md). |
| T043-AC07 | [T043-S06](tasks/T-043_bound-view-performance.md#t043-s06--distinguish-index-limits-from-invalid-input) | VERIFIED_IN_SCOPE | MERGED [#289](https://github.com/p-rum/kgmaker/pull/289) as `faf6a72ee015ad392745f0688f02221461f8aedd`, approved head `8bffda06fd7c6837e654b6143224e6973313eafa`, exact product `fb850dbd272c87bb22b9753ca3ecd93e1e35222b` / tree `c8983231bc094ad953fbeccedbebd9a9164abf2a` on actual base `15d45224`. Real pinned 38,702,086-byte Angular and 38,219,721-byte valid padded original both report `INPUT_LIMIT`, both sizes, safe repo ID/action, exit 2, zero capture and no writes. Limit−1/exact byte-identical catalog; consumer facts remain incomplete. Missing/corrupt/structural/growing/replaced/cancel separately tested. 264 scoped PASS/2 SKIP, full 3,438 PASS/1,444 SKIP/1 expected XFAIL (raw exit 0); 11 installed-wheel observations checked against 10 baseline calls; [Change304](changes/304_distinguishOriginalIndexLimits.md) and [measurements](validation/t043-s06-indexLimitEvidence.json). Independent APPROVE and actual merged tree verified in [Change304 receipt](changes/304_distinguishOriginalIndexLimits.md#actual-merge-receipt). |
| T051-AC06 | [T051-S04](tasks/51_connectProjectWorkflows.md#t051-s04--amend-a-requirement-in-place) | VERIFIED_IN_SCOPE | MERGED [#291](https://github.com/p-rum/kgmaker/pull/291), actual merge `f6cbffa594290bac77a2a113dc6c8ed58b475c9c` and approved head `fecfb14bd12ba4087d78910d66c7be66703d5766`; exact product `0ef7fe95e7b5745d1a7d8011be515815aec585e7` / tree `9b9eb9e2de4c47a5eff241934f2bc70ea44bdde0` on base `faf6a72e`. Actual quote boundary 60→30 seconds across same task and append-only source-bearing request history; unrelated rounding answer survives and review-only unanswered policy blocks only the required phase. Positive current earlier evidence retained; stale review, source-current former runner receipt and previous captured-change approval ineligible. Explicit v4 migration/backup, revision CAS, concurrent single winner, duplicate/reversal/stale/failed publication, delayed packetless response, historical packet protection, tampered direct save and closed task/follow-up. Full 3,463 PASS/1,444 SKIP/1 expected XFAIL (raw exit 0); 340 scoped PASS/1 SKIP; installed CLI 83 expected observations including old-source boundary FAIL then corrected PASS. [Change305](changes/305_amendWorkflowRequirements.md), [Change306](changes/306_recordRequirementAmendmentMergeReceipt.md), [wheel observations](validation/t051-s04-requestRevisionEvidence.json). Local declared evidence, not independent external permission; [Independent T045 APPROVE](https://github.com/p-rum/kgmaker/pull/291#pullrequestreview-6435663828) and merge verified. |
| T051-AC07 | [T051-S05](tasks/51_connectProjectWorkflows.md#t051-s05--show-one-current-task-and-next-action) | VERIFIED_IN_SCOPE | Tested integrated product `d4aa4d4a7b99da3827e682926785cb46f263f23f` (tree `e82e81fad998d9c0fb4dd5dc90cab7688d1a35ce`), actual base `add218d4860224e571cedd3656a5bcdeb6a96bdf`, [Change312](changes/312_resumeCurrentTaskStatus.md), [Change313](changes/313_recordTaskStatusMergeReceipt.md), [#298](https://github.com/p-rum/kgmaker/pull/298) actually merged as `afa3e938cbb84e822fbacd5b112faa73a98f79b4`, exact approved head `d5f625b7b2576ae2be1dc462bbd708952132afc4` (tree `e9fd4d66bfdce980d59b9fd2cfcbdf9b96e8f615`); [independent T045 APPROVE](https://github.com/p-rum/kgmaker/pull/298#pullrequestreview-6438029191) recorded as GitHub review COMMENT. Fresh processes: exact sourced local answer and outstanding owner, linked historical/current identities, no implied approval or write, identical next action text/JSON. Shared-gate receipt-deletion regression; actual installed current/stale/no-run terminal reads on existing pinned Angular fixture. Full 3,565 PASS/1,446 SKIP/1 expected XFAIL; final native focus 364 PASS/1 SKIP; installed 7 PASS. No broader graph/compiler freshness or native coverage claim. |
| T051-AC08 | [T051-S06](tasks/51_connectProjectWorkflows.md#t051-s06--recommend-a-proportionate-workflow) | VERIFIED_IN_SCOPE | Actual merge `b5823fd94ce2fbc8c1631900723fcb1046382dce`, approved head `65436f3a8eb20648bd0e3c3d076361765ab355c4`, merge tree `7d7b353081b87a0c68526ea47fdf61ad3b0f1ead`; actual base `de78b1f1fbd7492d0cb9dac7be69d6547ded7141`; exact corrected tested product `61bf4d5c0928b5e7922eaa2875de8ddac145f38c` (tree `22f0de660504528cd04d3154d7e41111cc8bd394`); [PR #304](https://github.com/p-rum/kgmaker/pull/304). Direct local cleanup, bounded defect focus, REST/Flyway/Kafka/cross-module escalation and smallest clarification; mandatory team checks and pinned active task, no implicit transition/run or migration. Corrected stale-stat index write and hidden index flags; exact installed pinned Angular advice unchanged entire target bytes. Full 3,671 PASS/1,446 SKIP/1 expected XFAIL; prepared focus 360 PASS; installed routing and native Maven 1/Angular 6 PASS. Scoped evidence and limitations in [Change320](changes/320_recommendProportionateWorkflow.md), [Change321](changes/321_recordProportionateWorkflowMergeReceipt.md); [independent T045 APPROVE](https://github.com/p-rum/kgmaker/pull/304#pullrequestreview-6438846242) recorded as GitHub review COMMENT; actual merge verified. Product/final hosted CI queued at merge; no complete hosted or broad native matrix PASS. |
| T047-AC19 | [T047-S19](tasks/47_addReliableIncrementalContext.md#t047-s19--captured-npm-and-vitest-runs) | VERIFIED_IN_SCOPE | MERGED [#295](https://github.com/p-rum/kgmaker/pull/295) as `e7dc30467f7b81acc86c151f87923513c06f325c`, [independently approved head](https://github.com/p-rum/kgmaker/pull/295#pullrequestreview-6437785910) `0b1c409af2cdc4212da388c05c321ce4f452c990`, merge tree `e950fa8a750c6d32cce0932a33fab79da23f2afd` on base `b251e8e209a562ed8240b90646ff1b01fbd049ed`; exact tested product `b2c8e5fbd1ef276ff9de00da58729c55deedf206` / tree `1b1301788bad67fdcec2073dbecb84d4e7c75f1e`. Pinned actual Angular installed wheel: six original PASS, seventh decoded query alone FAIL, value-only encoding plus missing-value case 7 PASS, source revision rerun 7 PASS; distinct RUNNER_CAPTURED receipts CURRENT when recorded. Source/test/script/config edits stale, required handoff direct/phase blocked until rerun, optional no-run state UNVERIFIED. Exact scoped/full/native/installed results in [Change310](changes/310_captureApprovedNpmVerification.md) and [sanitized evidence](validation/t047-s19-vitestEvidence.json); actual merge and canonical scope [Change311](changes/311_recordNpmVerificationMergeReceipt.md). No arbitrary npm runner, broad native/hosted matrix or authenticated human identity claim. Independent APPROVE verdict was a GitHub review COMMENT, not formal APPROVED state. |
| T051-AC09 | [T051-S07](tasks/51_connectProjectWorkflows.md#t051-s07--bind-independent-review-to-the-current-diff) | VERIFIED_IN_SCOPE | MERGED [PR #301](https://github.com/p-rum/kgmaker/pull/301) as `c991706216e34393bc61ffb20134b1645bf5fe70`, exact approved head `cd7f435acb513f8764cf7e15e2ff4a183d1015f5` and merge tree `9f5de05844b6baad5547492b41d6e29ac45d4527`; exact published integrated product `1673a760b10eaa3a1d828f8e24c1203e655eff9f`, tree `8f98611a5dd8afbb619365c0d7f4b5508ac822e7`, actual base `a1f49cc4014bb3d050c5df851b6c6044b93423e6`. Optional strict exact local review binding, current actual required command receipts (JVM v4/npm v3), distinct explicit local confirmation, stale/self/borrowed approval and unresolved major findings block, Council dissent retained, legal preview/trace/direct-save agreement and no lazy fetch. Fully tested product/schema/test-identical provisional full 3,637 PASS/1,446 SKIP/1 expected XFAIL; actual focus 297 PASS/3 SKIP, completion 63 PASS; actual native 2 PASS/1 two-JDK SKIP, installed Maven 1 and pinned Angular 6 real PASS with strict independent completion. [Change318](changes/318_bindIndependentReviewToActualChange.md); identity local declared, no authenticated human or broad native/CI claim. [Independent T045 APPROVE](https://github.com/p-rum/kgmaker/pull/301#pullrequestreview-6438520976) recorded as GitHub review COMMENT; actual merged receipt [Change319](changes/319_recordIndependentReviewMergeReceipt.md). Hosted CI queued at merge. |
| T061-AC01 | [T061-S01](tasks/61_connectReleaseEvidence.md#t061-s01--export-a-revision-bound-release-handoff) | VERIFIED_IN_SCOPE | [PR #310](https://github.com/p-rum/kgmaker/pull/310) MERGED, exact published product `7b060573453f6d8f5a6259292005ca9a88f5b413` / tree `d7361f615ac3abb9fb6c8fd2adc0290b1ac1b879` on actual base `1115d3a9dd2ea7acaba5424bb89a3de59dec067d`; closed revision-bound JSON/Markdown same SHA, exact current required runner evidence and declared rollout/consumers/compatibility, immutable retry, deployment UNKNOWN. Actual installed Maven 1 PASS and pinned Angular 6 PASS from exact payload-identical provisional, actual installed read-only byte parity. Full identical product/test/schema provisional 3,721 PASS/1,465 SKIP/1 expected XFAIL; actual focus219 PASS/1 optional SKIP, actual native2 and completion63 PASS. [Change328](changes/328_exportRevisionBoundReleaseHandoff.md). No deployment/hosted CI claim. Actual merged checkpoint [Change329](changes/329_recordReleaseHandoffMergeReceipt.md). |
| T061-AC02 | [T061-S01](tasks/61_connectReleaseEvidence.md#t061-s01--export-a-revision-bound-release-handoff) | VERIFIED_IN_SCOPE | [PR #310](https://github.com/p-rum/kgmaker/pull/310) MERGED; exact corrected product and tests in [Change328](changes/328_exportRevisionBoundReleaseHandoff.md). Missing consumer, irreversible/no rollback plan, declared/skipped required tests, prior plan/review approval or changed ADR BLOCKED; exact suite and current open-findings projection; immutable no-clobber safe POSIX export, interrupted write and concurrent replacement/edit preservation, schema/redaction/path escape rejection; observed actual installed blocked consumer/stale ADR, previous bytes preserved. Release verdict separate from completion/deployment, no unsupported platform or crash/power recovery certification. Actual merged checkpoint [Change329](changes/329_recordReleaseHandoffMergeReceipt.md). |
| T061-AC03 | [T061-S02](tasks/61_connectReleaseEvidence.md#t061-s02--link-an-incident-to-a-regression-and-a-follow-up) | VERIFIED_IN_SCOPE | [#319](https://github.com/p-rum/kgmaker/pull/319) MERGED `97d9c59cdf6d56ae15ca75b9fdf4648617a04bc5` · [Merge receipt](changes/347_recordIncidentRegressionMerge.md) · [Change 333](changes/333_traceIncidentRegressions.md#current-integration-verification) · The current source projection verified the actual offline Surefire failure and repair, incident linkage and separate resolution. No deployment claim. |
| T061-AC04 | [T061-S02](tasks/61_connectReleaseEvidence.md#t061-s02--link-an-incident-to-a-regression-and-a-follow-up) | VERIFIED_IN_SCOPE | [#319](https://github.com/p-rum/kgmaker/pull/319) MERGED `97d9c59cdf6d56ae15ca75b9fdf4648617a04bc5` · [Merge receipt](changes/347_recordIncidentRegressionMerge.md) · [Change 333](changes/333_traceIncidentRegressions.md#current-integration-verification) · The current source projection verified guarded replay, scope, interruption and stale evidence cases. The current installed-wheel rerun and W07 are NOT_RUN. |
| T046-AC09 | [T046-S03](tasks/46_addTemplatesTestsAndTraceability.md#revision-7--jvm-test-discovery) | VERIFIED_IN_SCOPE | Current merged revision `8c6be70a21a058803712124fb28d50a34d6bebc5`, approved head `f61d95302db1c6a86b12b2736a743aab7ad32934`; exact tested product tree `c0b7301e`: pinned Kotlin Petclinic and isolated Java/Kotlin/integration, Python and TypeScript tests; module isolation, framework ambiguity, nested Kotlin and ordinary Java comment/literal boundaries, compact and comment-separated qualified names, stale citations and rejected-selection non-mutation; version-bound graph freshness retained. [Change296](changes/296_discoverJvmTestsByModule.md). Affected AC03 selection regressions passed in scope; 156 scoped and 74 independent final-head PASS. [#281 review](https://github.com/p-rum/kgmaker/pull/281#pullrequestreview-6434707325), [Change298](changes/298_recordJvmDiscoveryMergeReceipt.md). Source-only discovery; no runtime execution or full prior/native variant certification. |
| T003-S10-W04-AC05 | [T003-S10-W04](tasks/T003-S10-04-filesystemMutationEquivalence.md#revision-2--mutation-parity-on-audited-code-paths) | VERIFIED_IN_SCOPE | [#306](https://github.com/p-rum/kgmaker/pull/306) MERGED `11e1480ec661ac243550f37cc584383329eba984`, approved head `10f520eee431a1a3ef7064d6cdad0a45c9dc389a`, [independent APPROVE](https://github.com/p-rum/kgmaker/pull/306#pullrequestreview-6438974925); exact actual product `3730b9bd0ad937b41f6c5b5f2b961b56d9d8139a` / tree `5a1ca09403a858d92373d4e8cf7c60e8f274a81d`, actual base `8e332071ad984c0a7620aed96519ee7300686488`. Ten independent twin mutations normal/shuffled, source-only exact graph plus inbound/outbound coverage, exact W02/W03 packet receipt rechecks, stale metadata and nine cancellation cases; actual TS independent-stage retained and Javac, pinned installed Spring Kafka one-file source-only parity. Current 12 focused, 63 completion, 2 real native PASS; corrected exact-product-equivalent 3683 PASS / 1448 SKIP / 1 expected XFAIL, 5 native and separate installed pinned 1 PASS, 165 wheel payloads identical. No broad runtime or replay/HIT claim. [Change322](changes/322_verifyFilesystemMutationEquivalence.md); [actual merge receipt](changes/323_recordFilesystemMutationMergeReceipt.md). |
| T003-S10-W05-AC05 | [T003-S10-W05](tasks/T003-S10-05-selectiveFeatureRevise.md#revision-2--selective-re-evaluation-after-a-decision) | VERIFIED_IN_SCOPE | [#314](https://github.com/p-rum/kgmaker/pull/314) MERGED `6bbce96bd14beef271acc1e0a3e5f1f500cff75d`, approved head `ebc4edfa5c22d8b6bd62d58dc7a42e2c0762aa0e`, [independent APPROVE](https://github.com/p-rum/kgmaker/pull/314#pullrequestreview-6439541112); tested product `e8faceca0774e0b0d86d9191dd7d3fb09d212379` / tree `cb1825d5370f05b0ea14857a0d3c3b95f098e722`, actual base `162a5771366b1410d1fdcbd8f31ea95bdbe1d8d5`. Bounded selective age/format/joint fixture, six retained / five reopened IDs, independent fresh analysis oracle, exact original receipt and HUMAN_DECISION identity, reword/revoked support/unknown or proposal dependency, stale patch/candidate rejection, current read validation, competing writers and real cancellation/final guard rollback; S05 status retains exact origin without task approval transfer. 65 source focused + 63 completion PASS, 65 installed PASS, 5 real native in corrected union; corrected product-equivalent full 3739 PASS / 1465 SKIP / 1 expected XFAIL, two current actual native PASS; all 170 wheel payloads exact current. [Change330](changes/330_implementSelectiveFeatureRevision.md); [actual merge receipt](changes/331_recordSelectiveFeatureRevisionMergeReceipt.md). |
| T003-S11-W03-AC05 | [T003-S11-W03](tasks/T003-S11-03-windowsNoAdminInstall.md#revision-2--windows-11-pilot-with-prepared-workers) | NOT_RUN | Windows 11 no-admin pilot with prepared workers |
| T003-S11-W05-AC05 | [T003-S11-W05](tasks/T003-S11-05-benchmarkCorpus.md#revision-2--independent-fixtures-and-ground-truth) | VERIFIED_IN_SCOPE | Exact Angular pin: two clean resets yield the same eight source importers. A third verified copy loses one importer and the frozen oracle reports precisely that omission. [Change 365](changes/365_verifyPinnedAngularCorpusOmission.md). The separate Kotlin MVC pin yields identical required symbols across two SOURCE_ONLY resets, with the JUnit method in explicit test scope. Missing and wrong pins are refused before the CLI. [Change 366](changes/366_verifyPinnedKotlinCorpusResets.md). Two pristine REST resets agree on ten manual owner contract declarations, with an explicit unavailable standalone consumer boundary. [Change 367](changes/367_verifyPinnedRESTOwnerDeclarations.md). Two exact Spring Kafka SOURCE_ONLY resets reproduce the five frozen KafkaTemplate declarations in production order. [Change 368](changes/368_verifyPinnedSpringKafkaCorpus.md). [Corpus manifest](validation/t003-s11-w05-corpus.json). The pinned Kotlin variant captures one changed test literal, and reversal of observed rows still satisfies the required-label membership oracle. [Change 369](changes/369_verifyKotlinTestDataAndOracleOrder.md). Two paired Angular/REST SOURCE_ONLY resets reproduce 38 provider declarations and zero typed consumers. [Change 370](changes/370_verifyPairedAngularRESTCatalogue.md). Consumer binding is unavailable. A separate Angular compiler inspection without target dependencies returned PARTIAL with missing-module and configuration diagnostics, preserved the eight direct importers, and found no verified caller at line 48. [Change 371](changes/371_verifyAngularNoDependencyCompilerBoundary.md). Two no-index Kotlin MVC scans and ten matching read-only queries record elapsed time, memory, index size and coverage. [Change 372](changes/372_measureKotlinMVCSourceOnlyResources.md). The complete rerun receipt and earlier observation cover this fixture. The Kotlin pin's declared 2.5.0 compiler request is refused before worker launch. The real 2.1.10 K2 source probe returns strict PARTIAL and leaves O-C1 unverified as a compiler caller. [Change 373](changes/373_verifyPinnedKotlinK2CompilerBoundary.md). The three remaining standalone pinned cases record source-only elapsed time, memory, index size and coverage with unchanged read fences. [Change 374](changes/374_measureRemainingPinnedCorpusResources.md). The bounded compiler matrix records the exact installed Angular caller, the absent-dependency result, the unsupported Kotlin and Angular configurations and the unavailable standalone REST binding. [Change 378](changes/378_verifyPinnedAngularCompilerCaller.md) Two paired resets record cold indexes and warm catalogue time and RSS while retaining the unavailable consumer boundary. [Change 376](changes/376_measurePairedAngularRESTResources.md). [Change 380](changes/380_recordPinnedCorpusMerge.md). |
| T003-S11-W06-AC05 | [T003-S11-W06](tasks/T003-S11-06-regressionBudgets.md#revision-2--end-to-end-read-latency-and-context-quality) | NOT_RUN | Comparable latency and quality metrics |
| T003-S11-W07-AC05 | [T003-S11-W07](tasks/T003-S11-07-fullEndToEndAcceptance.md#revision-2--synthetic-hourly-publication-scenario) | NOT_RUN | Synthetic hourly publication and incident |
| T047-AC20 | [T047-S13](tasks/47_addReliableIncrementalContext.md#additional-acceptance-for-t047-s13) | NOT_RUN | Ten paired historical changes |
| T048-AC11 | [T048-S09](tasks/48_completeImplementationHandoff.md#real-project-audit-handoff) | See [294](changes/294_planRealProjectAudit.md) | Unique owners and dependency-aware handoff |

## T049-S08 — odstranění vlastní integrace, 2026-11-24

Dodání MERGED v [#153](https://github.com/p-rum/kgmaker/pull/153) jako
`7d0beefc40315b9042c47e5b8ed418428907994c`.

| Acceptance | Ověření | Rozsah |
|---|---|---|
| T049-AC13 | VERIFIED_IN_SCOPE | Na integračním stromu s main `47781efd` prošel inventář odstraněných vstupů, 101 TOML profilů, CI bez vlastní indexové brány a kontrola diffu. |
| T049-AC14; T050-R04 | VERIFIED_IN_SCOPE | 202 testů PASS / 0 SKIP na integračním stromu s main `47781efd`, včetně instalace v izolovaných cílech, wheelu a příkladů T040. Všech 20 dříve verzovaných souborů cílových skillů má bajtově shodnou instalovanou šablonu. |

[Přesné kontroly a omezení](changes/169_removeRepositorySelfUse.md).
Historické self-use kroky níže jsou doklady svých revizí, nikoli pokyny k obnově.

## T056 — Funkce a toky dat v Excelu, 2026-11-25

| Kritérium | Ověření | Důkaz |
|---|---|---|
| T056-AC01 | PARTIAL | Syntetický 15listý OOXML sešit dokládá tři zdroje a deklarovanou query tabulku na cestě do výstupu. VBA HTTP a výpočet mají doložené řádky. Reprodukce potlačené cesty má lokální opravu a regresi nepoužitých a skutečně použitých jmen. [Rozsah opravy](changes/184_preserveScopedExcelBehavior.md). |
| T056-AC02 | PARTIAL | `IFERROR`, alternativy VBA, citace a regrese rozsahů, `Format` a `End If` mají doložený rozsah. Lokální oprava výpisu `Worksheet_Change` cituje doložené podmínky a definice z téže procedury a respektuje ukončení vnořených bloků. [Dřívější opravy toku](changes/178_fixExcelBehaviorLineage.md) · [Rozsah opravy](changes/184_preserveScopedExcelBehavior.md). |
| T056-AC03 | PARTIAL | Lokální příprava, report, výchozí redakce, kompatibilita a distribuce skillu mají doklady. Lokální regrese potvrzují filtrování nesouvisejících deklarací, doložený původ vazeb VBA v reportu i packetu a zachování doložených cest z dalších sešitů. Odvození úloh a testů živým Copilotem a produkční sešit mají stav NOT_RUN. [Rozsah opravy](changes/184_preserveScopedExcelBehavior.md). |

[Doklady fixture a distribuce](changes/177_extractExcelBehavior.md) ·
[Reprodukce na `5ff2c08`](changes/183_reconcileExcelCompletionInventory.md).


## T055 — Copilot skill pro migraci Excelu, 2026-11-25

| Kritérium | Ověření | Důkaz |
|---|---|---|
| T055-AC01 | VERIFIED_IN_SCOPE | Výběr dvou skutečných sešitů, omezený packet a úplný seznam subjektů. Kolize názvů zůstává bez vazby. |
| T055-AC02 | VERIFIED_IN_SCOPE | Export Markdown a Jira CSV s vlastním polem, mapování, ochrana před nevalidním kandidátem, změnou sešitu, přepsáním výstupu a výměnou cesty při úklidu. |
| T055-AC03 | VERIFIED_IN_SCOPE | Instalace a upgrade v dočasných cílových projektech, shoda s distribuovanou šablonou a pravidla předání dat. Excel CI se skutečným Java 17 workerem a wheelem, 26 PASS na Linuxu i Windows. Trasování 0 IP spojení, makra se nespustila. Živý Copilot NOT_RUN. [Oprava CI](changes/173_removeRepositorySelfCheck.md). |

Dodání MERGED v [#156](https://github.com/p-rum/kgmaker/pull/156) jako
`3a6b97fc9c44941e68bb390772a5eb13906bf1ff`. Živý Copilot a import do Jira
Cloud zůstávají NOT_RUN.
[Doklady po krocích](changes/172_automateExcelMigration.md) · [Záznam sloučení a ověření](changes/174_reconcileMergedDelivery.md).

## T054 — Excel, Kotlin/JVM a Jira Cloud, 2026-11-25

| Kritérium | Ověření | Důkaz |
|---|---|---|
| T054-AC01 | VERIFIED_IN_SCOPE | Skutečné XLSM, BIFF8 XLS a XLSX, makro přes dva sešity a reference z formulí i přímého VBA. Regrese review pokrývají rozsah Run, lexikální jména, Range alias a názvy listů v Unicode. [Vazba VML tlačítka s `<br></br>` a `<br/>`](changes/176_readVmlLineBreaks.md). |
| T054-AC02 | VERIFIED_IN_SCOPE | Chybové vstupy, zachování souborů a trasování procesů a IP spojení. [Původní bajty a SHA-256 při čtení VML](changes/176_readVmlLineBreaks.md). |
| T054-AC03 | VERIFIED_IN_SCOPE | Kandidát plánu, citace, pokrytí, závislosti, invalidace po změně vstupu a opětovné načtení vazby s více než tisícem důkazů. |
| T054-AC04 | PARTIAL | Ověřené Jira CSV, vlastní pole a reference. Živý import NOT_RUN. |
| T054-AC05 | PARTIAL | Linux wheel s JDK 17, 137 cílených PASS a plná sada s evidovanými SKIP. Následně prošel i [povinný Windows Excel worker a wheel](https://github.com/p-rum/kgmaker/actions/runs/45613808138/job/139203894219) na headu #136 s nezměněnými Excel vstupy. Výsledek platí pro testovaný rozsah. |

Dodání MERGED v [#155](https://github.com/p-rum/kgmaker/pull/155) jako
`782ac6ac0287550084e9afadbd6182756fdd2730`.
[Postup a kontroly po krocích](changes/171_addExcelMigration.md) ·
[Záznam sloučení a ověření](changes/174_reconcileMergedDelivery.md).


## T053 — upgrade a uninstall, 2026-11-24

| Acceptance | Ověření | Důkaz a limit |
|---|---|---|
| T053-AC01 | VERIFIED_IN_SCOPE | Manifest skutečně instalovaných souborů, zachování cizího obsahu, idempotentní init a template páry. [Pravidlo názvů v čisté instalaci](changes/181_useAssignedTaskNames.md). |
| T053-AC02 | VERIFIED_IN_SCOPE | Simulovaná změna distribuce ve všech kategoriích, nové/chybějící/retired výstupy, legacy otisky, zachování grafu a poznámek. [Upgrade instrukcí názvů s manifestem i bez něj](changes/181_useAssignedTaskNames.md). |
| T053-AC03 | VERIFIED_IN_SCOPE | Odstranění integrace a dat, opakovaný uninstall, přesné zachování cizích souborů a ignore bajtů; po review opravené převzetí legacy ignore při init (4 RED → GREEN) |
| T053-AC04 | VERIFIED_IN_SCOPE | Dry-run a konflikty, vadný manifest, symlinky, rollback při I/O chybě, CLI s odděleným cwd/root, `upgrade` z [wheelu sestaveného z úplného Git archivu](compiler-inspection.md#instalace-mimo-checkout), [lokální důkaz](changes/283_buildWheelFromCurrentSources.md). Windows upgrade a uninstall, živý reload hostitelů a crash scénáře NOT_RUN |

Opravená PR větev po review: 133 PASS / 0 SKIP včetně wheelu; [příkazy a distribuce](changes/170_manageProjectInstallation.md).
Dodání MERGED v [#154](https://github.com/p-rum/kgmaker/pull/154) jako
`1e782a119e5ae54d22bfc8d7c22c565ed651815a`. [Záznam sloučení a ověření](changes/174_reconcileMergedDelivery.md).
SPECIFICATION T053 není označení dodání.

## T046-S03/S04 — schéma dalších hodnot, 2026-11-20

T046-AC04 a AC07. Oprava [#91](https://github.com/p-rum/kgmaker/issues/91) má
3 RED na výchozím zdroji a 103 cílených PASS / 0 SKIP po opravě a review.
Objektové `additionalProperties` ověřuje typ, rozsah a vnořenou cestu.
Nepodporovaná omezení zůstávají explicitní. Oprava má scoped
VERIFIED_IN_SCOPE a je [MERGED v #125](https://github.com/p-rum/kgmaker/pull/125).
[Change140](changes/140_validateAdditionalDatasetFields.md).

## T003-S10-W01 — obsahová cache explicitních inspekčních stupňů

Dílčí W01-AC01 a W01-AC03 váže běžné Linux JDK `lib/jvm.cfg` do
obsahového otisku. Test `test_actual_jvm_config_drift_before_replace_preserves_generation`
s reálným JVM workerem ověřuje odstranění i platnou změnu konfigurace
po analýze, veřejný kód 3, zachování předchozích bajtů a časů grafu a
stabilní opakování. W01-AC02 ponechává graf i cache envelope čitelné.
Přesné ověření a meze W01-AC04 uvádí [záznam změny](changes/252_bindJvmLaunchConfiguration.md).
Dílčí W01-AC01 a W01-AC03 také ověřují obsah Linux `lib/libverify.so`.
Nativní test zachová poslední graf i předchozí bajty odvozených výstupů,
když zvolená verifikační knihovna zmizí po nahrazení Mermaid.
[Rozsah a cílené ověření](changes/257_bindLinuxJdkVerifyLibrary.md).
Při neúplném otisku zkoušky s Javacem 21 ověřují odmítnutí změny locale
po analýze a po výměně Mermaid a zachování předchozích výstupů. Stabilní
TypeScript inspekce s neúplným otiskem dál vrací `BYPASS`.
[Ověření neúplného otisku](changes/261_guardIncompleteLaunchInputs.md).
Při neúplném otisku cílené kontroly dokládají vynechání tvorby klíče a
otisků kandidáta při zachované validaci živého výsledku. Skutečný Javac
doložil shodné použití `BYPASS` pro úplné i neúplné zachycení vstupů.
[Ověření rozsahu a nákladů](changes/262_skipDiscardedCacheWork.md).
`test_entry_count_cap_validates_the_retained_prefix_once` dokládá pro
W01-AC02 a AC03 zachování obou kontextů i pořadí vybraných kandidátů.
Zkušební případ s překročením limitu bajtů ověřuje každou kratší sadu
jednou. [Cílené ověření a měření slučování](changes/266_avoidRepeatedCachePrefixValidation.md).
Kontrola `test_actual_jvm_readers_do_not_copy_the_merged_cache` dokládá
zachování platného compiler kontextu pro `status` a `check` při sloučení
bez kopírování celého obalu cache. Obě čtení zachovají uložené výstupy.
[Formát a limity](stage-content-cache.md#store-kompatibilita-a-limity).
[Ověření s Javacem](changes/274_validateMergedCacheWithoutCopy.md).
W01-AC01 zůstává `PARTIAL`. [Persistentní warm HIT](https://github.com/p-rum/kgmaker/issues/116)

Historické dodání [#114](https://github.com/p-rum/kgmaker/pull/114) a regrese baseline [#116](https://github.com/p-rum/kgmaker/issues/116). Dílčí [oprava #119](https://github.com/p-rum/kgmaker/pull/119) má 97 cílených PASS na main po T052 a 8 Spring fail-closed PASS z dřívějšího scope. Oprava s W05 je sloučená v [#127](https://github.com/p-rum/kgmaker/pull/127). Stav je MERGED / PARTIAL, protože návrat výkonového HIT má vlastní acceptance. Viz [výsledek integrace](changes/143_recordCompilerIntegrationMerge.md). Následující tabulka zachovává historickou scoped acceptance `1823ad2` nad main `84f94d4`.
[Kontrakt/API/CLI a limity](stage-content-cache.md), [přesné běhy](changes/133_stageContentCache.md).
Integrační gate 102 targeted PASS /0 SKIP (121.57 s), včetně actual JDK21 K1/K2 a TS5.7.3.

| Acceptance | Konkrétní důkaz | Hranice |
|---|---|---|
| T003-S10-W01-AC01 | `test_public_inspect_cold_warm_skips_actual_stage_functions`, `test_real_input_change_misses_in_public_inspect`; actual Java/Kotlin/TS cold/warm, skutečný classpath/config drift | Celé stages, žádná per-file incremental compiler garance |
| T003-S10-W01-AC02 | `test_legacy_and_unknown_cache_metadata_do_not_change_graph_facts`, `test_public_graph_serialization_cannot_expose_unselected_cache_payload`; graph_provider regrese | Graph v1/v2/v3, interní envelope v1; unknown/corrupt cache je MISS |
| T003-S10-W01-AC03 | `test_hash_rewritten_foreign_or_corrupt_cache_is_rebuilt`, `test_cached_graph_context_is_bound_to_validated_upstream_response`, `test_malformed_cache_key_is_ignored_by_public_provider`, publication-failure/abort/size matrix | Žádná evidence/availability promotion, single-writer exception safety; W06 mimo scope |
| T003-S10-W01-AC04 | README/compiler-inspection/stage-content-cache/change133; jednotlivé skutečné checkpointy a NOT_RUN | Celé S10/T003 PARTIAL, full suite a GH CI NOT_RUN |

Dílčí ověření [#116](https://github.com/p-rum/kgmaker/issues/116) nad
`0dbe9a7` pokrývá AC01/AC03 pro otisk Javac launcheru v JDK 21 na POSIX.
`test_java_launch_capture_binds_exact_locale` a `test_java_launch_capture_binds_ct_sym_contents`
ověřují změny klíče. `test_actual_jvm_locale_drift_preserves_published_generation`
ověřuje odmítnutí po živé analýze a rollback po výměně prvního výstupu.
Samostatné regrese pokrývají alias `java` a spustitelný launcher bez práva
čtení na JDK 21/POSIX.
Ověření s JDK 21 a 22 pokrývá také relativní `PATH` při odlišném pracovním
adresáři workeru.
Regrese s cyklickým odkazem ověřuje `STALE` po Javac analýze i rollback
po nahrazení obsahově odlišného pohledu.
AC02 zachovává graph v1/v2/v3 a interní envelope v1. AC04 vymezuje přesný
rozsah v [change164](changes/164_bindJavaLaunchInputs.md). Oprava byla sloučena v [#149](https://github.com/p-rum/kgmaker/pull/149)
jako `16f2ba8c4d109957edc295feea80db86da7093f1`. W01/AC01 zůstává
PARTIAL a persistentní warm HIT je otevřený.

Dílčí oprava živé inspekce z [#162](https://github.com/p-rum/kgmaker/pull/162)
je MERGED jako `ec95f1ee1c3400cf90e79c45950a4da339a4998a`. Zachovává
otisk při průběžném čtení launcheru a jednou validuje každý živý grafový
stupeň. Testy s Javacem, K1, K2 a TypeScriptem počítají i skutečné worker
operace. Negativní kontroly pokrývají nevhodný živý výstup a závody při
publikaci. W01-AC01 zůstává `PARTIAL` a persistentní warm HIT sleduje
[#116](https://github.com/p-rum/kgmaker/issues/116).
[Přesná evidence a hranice](changes/178_reduceLiveInspectionOverhead.md) ·
[Sloučení a ověření](changes/174_reconcileMergedDelivery.md#t003-s10-w01-a-ac01ac04).

Další dílčí ověření AC01 a AC03 na Linuxu zachycuje `lib/libjli.so`
a `lib/server/libjvm.so`. Regrese porovnávají jejich obsah se skutečným
JDK 21, ověřují neúplný otisk při chybějícím či nečitelném vstupu a po
změně izolované fixture vyžadují `STALE` se zachováním grafu.
[Provedené kontroly a hranice](changes/180_bindLinuxJdkNativeInputs.md).

Dílčí ověření W01-AC03 a W01-AC04 potvrzuje, že relativní `PATH` pro Node
umožní skutečnou inspekci TypeScriptu i při odlišném pracovním adresáři
workeru. `test_actual_typescript_anchors_relative_node_path_before_worker_cwd`
pokrývá absolutní kontrolu, relativní výběr a bajty publikovaných výstupů.
Živá inspekce hlásí `BYPASS/UNVERIFIED_REPLAY`. W01-AC01 zůstává `PARTIAL`.
[Doklad a prostředí](changes/188_anchorTypeScriptNodeLauncher.md).

Další dílčí kontrola W01-AC01 a AC03 na Linuxu váže zděděné bajty
`LD_LIBRARY_PATH` pro JVM a TypeScript pouze do otisku prostředí.
`test_linux_launch_capture_binds_exact_library_search_path` rozlišuje
nepřítomnou, prázdnou a dvě ne-UTF-8 hodnoty. Capture-only regresní test
`test_linux_library_search_path_drift_preserves_generation` vyžaduje `STALE`
se stejným store při změně po analýze i během publikace. W01-AC01 zůstává
`PARTIAL`. [Kontroly a omezení](changes/198_bindLinuxLauncherEnvironment.md).

Dílčí ověření W01-AC01, AC03 a AC04 pro `lib/libjava.so`,
`lib/libjimage.so` a `lib/libzip.so` prověřilo přesné SHA-256 ve
skutečném klíči `worker-analysis` s Temurin JDK 21.0.6+7. Syntetické
regrese pokrývají nedostupné bajty a drift po analýze s `STALE`
a zachováním posledního grafu. Přípravný strom má 87 unit a jeden
nativní PASS bez přeskočení. AC02 používá stejný graph/store formát
a existující regresní testy starších generací. AC01 zůstává `PARTIAL`.
[Příkazy, výsledky a hranice](changes/213_bindObservedJdkLibraries.md) ·
[#116](https://github.com/p-rum/kgmaker/issues/116)

Přípravná oprava nad `6700a655571e6a79c005f92b6f219be647468ee1`
doplňuje W01-AC01, AC03 a AC04 pro `LD_PRELOAD` a `LD_AUDIT`.
`test_linux_launch_capture_binds_exact_loader_environment` ověřuje
přesné bajty prostředí JVM a Node.
`test_linux_loader_environment_drift_preserves_generation` ověřuje
`STALE`, zachování bajtů poslední generace a mtime autoritativního
grafu po analýze i během publikace. Původní zdroj měl 8 FAIL a 5 PASS.
Na přípravném zdroji prošlo 13 cílených a 107 širších offline testů
bez přeskočení. W01-AC01 zůstává `PARTIAL` a explicitní inspekce hlásí
`BYPASS`. [Chování CLI a hranice](stage-content-cache.md#použití).

[#212](https://github.com/p-rum/kgmaker/pull/212) je sloučeno jako
`68f66118503e1e5acfb2d70dc031752b4e0bb36d`. Přímo na merge prošlo 9
cílených testů bez přeskočení s Javacem a TypeScriptem, raw kód 0.
Záznam ověření potvrzuje stejný toolchain před během i po něm. Trvalý
ověřený warm HIT zůstává otevřený v [#116](https://github.com/p-rum/kgmaker/issues/116).
[Přesné vstupy a hranice](changes/228_bindInheritedLinuxLoaderEnvironment.md).

Doplňkové ověření W01-AC04 rozlišuje výchozí release 21 u veřejného
`inspect code` a volbu release 17 v Python API i ve vybrané variantě
build manifestu. Na Temurinu JDK 21.0.6+7 prošly varianty `--manifest`
a import následovaný `--build-id` s exit kódem 0. Inspekce s bytecode
vrátily `PARTIAL` kvůli hranicím mapování na zdroj a zachovaly jeden
vybraný `JAVAC_ATTRIBUTED_SYMBOL` a `BYPASS`. W01-AC01 zůstává `PARTIAL`.
[Příklad CLI](stage-content-cache.md#použití) ·
[Výběr cílové verze Javy](compiler-inspection.md#obsahová-cache-inspekčních-stupňů-t003-s10-w01) ·
[Záznam opravy](changes/239_correctJavaReleaseInspectionDocs.md).

[Merge #224](https://github.com/p-rum/kgmaker/pull/224) `d2f2109beca048c7cb5465c69db55e030d6420d0`. Na zveřejněném headu i přímo na merge skončilo šest kontrol kódem 0. Starý veřejný přepínač `--java-release` skončil očekávaným kódem 2. Veřejný výchozí příkaz doložil release 21, volby `--manifest` a `--build-id` release 17. U všech tří variant zůstaly stupně cache ve stavu `BYPASS / UNVERIFIED_REPLAY`. Úplná sada schváleného headu měla 2 979 PASS, 1 411 SKIP a jeden očekávaný XFAIL s raw kódem 0. Ověření W01-AC04 platí pro doložené příklady. W01 zůstává `PARTIAL` a persistentní warm HIT sleduje otevřené [#116](https://github.com/p-rum/kgmaker/issues/116). [Posudek T045](https://github.com/p-rum/kgmaker/pull/224#issuecomment-7434323889). Obě hostované matice #224 skončily s 9 úspěšnými úlohami, v každém běhu kompilátorů bylo 1 457 PASS a 1 SKIP. PR Review Agent také prošel. První pokus PR matice skončil při vypršení časového limitu stahování K2. Opakované spuštění neúspěšné úlohy na stejném headu prošlo. [PR](https://github.com/p-rum/kgmaker/actions/runs/47494225307) · [Push](https://github.com/p-rum/kgmaker/actions/runs/47494201704).

The T003-S10-W01 follow-up verified the TypeScript preflight launch observation
with Node 24.22.3 and TypeScript 5.7.3 on Linux. An empty directory added to
`LD_LIBRARY_PATH` after preflight returns exit 3 and preserves the graph and views.
A steady launch still publishes resolved evidence with `BYPASS`.
W01-AC01 remains `PARTIAL` pending verified persistent replay.
[#333](https://github.com/p-rum/kgmaker/pull/333) merged as `95936172`. [Change 348](changes/348_guardTypeScriptPreflightLaunch.md).

## T003-S10-W02 — reverse dependency indexy

Čtecí report z [#130](https://github.com/p-rum/kgmaker/pull/130) je MERGED
v `main` jako `0c834c8b2c06ca80d76f1aaf09f6f49b968e8aa3`. Po opravě
nálezu T045 prošlo 44 cílených testů bez přeskočení na JDK 21. Úplná
sada CPython 3.13 má 2 586 PASS, 1 345 SKIP a 1 očekávaný strict XFAIL.
W02-AC01 zůstává PARTIAL. Selektivní publikace do grafu má níže doložený
dílčí rozsah Python API. Plánovač řadí W03 mezi kandidáty až po
doložení W02-AC01 ve stavu `VERIFIED_IN_SCOPE`.
GitHub Actions jsou pro schválený head neověřené. Předchozí běhy a
omezení Excel workeru jsou zachovány v change145.
[Sloučení a ověření](changes/174_reconcileMergedDelivery.md#t003-s10-w02-kroky-35-a-ac01ac04) ·
[Povinně ověřená závislost W03](changes/175_requireVerifiedDependencies.md).
[Zadání](tasks/T003-S10-02-reverseDependencyIndexes.md),
[režim CLI a JSON](stage-content-cache.md#selektivní-dopad-změn) a
[kontroly](changes/145_buildReverseDependencyIndexes.md).

**Current W02 delivery (2026-12-21): MERGED / VERIFIED_IN_SCOPE** for the bounded local positive write. Actual merge `fd48e5dcdead13f8f24b5c9687894c5715b239b7`, approved head `27210a3ff8c2b4745e39450c77e1bbf89a07ccdc`, tree `1697337f062822163cbc9e82e8c08ae5145c17f8`. [#293](https://github.com/p-rum/kgmaker/pull/293) uses actual base `3e85406412ae9e84a1ac0436af7e9515b0f5bb0d`, exact published product `a8eb7fb82a87e78532e8d394b0cc7e9d3d36a208`, tree `89e53e37339018a240e0b300666089a08b2549d8`. Prior PARTIAL statements below describe the dated earlier merged checkpoints, not the verified merged write. The W03 verified W02 dependency is now satisfied; current W03 evidence is recorded in its separate section. [Change308](changes/308_qualifyLocalDependencyPublication.md) · [actual verification](validation/t003-s10-w02-localPublicationEvidence.json) · [Change309 merge receipt](changes/309_recordSelectivePublicationMergeReceipt.md).

| Acceptance | Ověření | Důkaz a hranice |
|---|---|---|
| T003-S10-W02-AC01 | VERIFIED_IN_SCOPE | `test_actual_javac_signature_change_reaches_transitive_callers_without_workers` používá skutečný Javac, řetězec přes dvě metody v témže souboru, oddělenou metodu a nezávislý compiler kontext. `test_actual_javac_line_ending_change_rechecks_proven_caller` při LF↔CRLF ověří přímé i tranzitivní callery, LF i CRLF volající zdroj, přesný lokátor cíle, chybějící a neshodný hash lokátoru, změnu textu a nezávislé volání. `test_schema_dependency_follows_prior_migration_operations` pokrývá CREATE i ALTER. `test_replayed_schema_and_openapi_citation_invalidate_only_proven_dependents` ověřuje Flyway, OpenAPI s CRLF a použitou revizi feature. `test_public_impact_requires_proven_owned_flyway_constraint` ověřuje výběr samostatně deklarovaného omezení pomocí původního `CREATE TABLE`, nezávislou tabulku, původní pořadí operací na stejném řádku, neplatné doklady a zachování uloženého grafu. [Doklady a rozsah](changes/218_recheckOwnedFlywayConstraints.md). [#202](https://github.com/p-rum/kgmaker/pull/202) je sloučeno jako `b9ad22ed558412c017eb35000ac6b6b4a04f7eb1`. Přímé ověření merge má 73 PASS / 0 SKIP a tři nezávislé sondy, vše s raw exit 0. [Doklad sloučení #202](changes/223_recordMergedEvidence.md). `test_public_impact_requires_exact_captured_table_rename` ověřuje čtecí výběr po zachyceném versioned přejmenování vlastní tabulky, přesné pořadí a poslední změny při více příkazech na jednom řádku, kompatibilní starší generaci a odmítnutí neúplného, poškozeného nebo nesouhlasného dokladu. Sloučený [#206](https://github.com/p-rum/kgmaker/pull/206) doplňuje čtecí důvod pro doložené verzované přejmenování vlastní tabulky. Na schváleném headu prošlo s JDK 21 a K1/K2 96 cílených testů bez přeskočení a tři nezávislé sondy, vše s raw exit 0. Přímo na merge prošlo 96 cílených testů bez přeskočení s JDK 21 a K1/K2 a tři historické sondy, vše s raw exit 0. [Doklad sloučení #206](changes/223_recordMergedEvidence.md). Sloučený [#209](https://github.com/p-rum/kgmaker/pull/209) ověřuje vyřazení jednoduchého indexu po `DROP COLUMN` podle doloženého členství sloupce a identity tabulky. Přímo na merge prošlo 108 nativních testů bez přeskočení a tři dřívější sondy s raw kódem 0. Sloučený [#211](https://github.com/p-rum/kgmaker/pull/211) dokládá čtecí dopad na přesný vlastněný index po potvrzené absenci přímo zadané původní migrace tabulky. Na merge prošlo 124 nativních testů bez přeskočení a samostatná veřejná čtecí sonda s raw kódem 0. Sloučený [#219](https://github.com/p-rum/kgmaker/pull/219) uložil do jedné lokální JVM generace dva doložené FK důvody a zachoval doklad vlastnictví indexu z úplného Flyway replaye. Přímo na merge prošlo 56 nativních testů bez přeskočení a čtyři veřejné sondy s Javacem, raw kód 0. Sloučený [#220](https://github.com/p-rum/kgmaker/pull/220) zachoval dílčí Flyway dopad při lokální frontend inspekci. Na merge prošlo 192 nativních testů bez přeskočení s raw kódem 0. Report určuje položky k revalidaci a stav citací. Publikace selektivní invalidace do grafu a revizí má vlastní kroky. Merged positive-write package verifies actual local write: `test_actual_javac_records_historical_callers_only_in_local_publication` compares direct and transitive caller identities with changed Java signature, independent context proof, simultaneous Flyway schema and OpenAPI projection and direct/inherited receipt citations. `test_publication_qualifies_raw_receipts_without_structural_dependency_witnesses` verifies out-of-index .txt and raw-only .md, independent receipt, late drift rollback and unchanged retry/history. Exact historical reasons and outcomes are bound to previous graph SHA and replacement logical fingerprint. 31 actual native PASS, 25 installed PASS, full 3,511 PASS / 1,446 SKIP / 1 expected XFAIL. Selective positive evidence invalidation, not selective compiler/parser execution, global packet freshness, or cross-workspace/negative lookup qualification. |
| T003-S10-W02-AC02 | VERIFIED_IN_SCOPE | `test_legacy_and_unproven_name_matches_never_gain_positive_evidence` ukládá a čte graf v1/v2/v3. JSON režim reportu je aditivní a nevyžaduje migraci. [#209](https://github.com/p-rum/kgmaker/pull/209) a [#211](https://github.com/p-rum/kgmaker/pull/211) ověřují rozdílné klíče workspace cache v4 a v5, zachování původního artefaktu a opakované čtení v5 bez replaye. Veřejný tvar `schema inspect` zůstává stejný. [Rozsah kompatibility](changes/225_retireFlywayColumnIndexes.md). Merged positive-write package retains compatible v1/v2/v3 reads, optional typed store history outside logical graph fingerprint, canonical result and existing views; legacy/corrupt history is ignored, no migration required. Combined S18 proof includes W02 history but not nonsemantic timestamp; full current integration passed without weakening existing tests. |
| T003-S10-W02-AC03 | VERIFIED_IN_SCOPE | `test_actual_javac_tampered_capture_cannot_ground_reverse_impact` odmítá změněný výběr compiler vstupů pod stejným raw ID. `test_actual_javac_malformed_capture_digest_is_ignored_in_public_impact` ověřuje obě uložené mapy otisků. CLI vynechá vazby poškozeného kontextu a zachová vazby druhého skutečného Javac capture. Testy pokrývají také chybný graf v3, nedostupný zdroj, čtyři FIFO vstupy na POSIX, chybné migrační vazby, relativní citaci, lidské rozhodnutí a stabilní CRLF OpenAPI. Smíšené `--workspace --evidence-only` vrací chybu použití před načtením manifestu. Report zachovává bajty store a sám nespouští proces. [#209](https://github.com/p-rum/kgmaker/pull/209) ověřuje návrat celého příkazu při nejednoznačné vazbě indexu téže tabulky a zachování indexu nezávislého vlastníka. Veřejná sonda na [#211](https://github.com/p-rum/kgmaker/pull/211) potvrdila shodu bajtů i mtime poslední platné generace. Merged positive-write package rejects previous compiler/schema/contract proofs relabelled fresh, unqualified source/deletion, and late drift of changed or initially unchanged separately observed receipt inputs; graph/views/receipt bytes roll back. Required history row/hash shape corruption is ignored even with recomputed integrity digest (17 exact red/green variants); digest is not authentication. Newly applied/revised concurrent receipts outside captured set remain live-validated; no stronger authority. |
| T003-S10-W02-AC04 | VERIFIED_IN_SCOPE | README, capability, stavová matice a change145 odlišují skutečný Javac/JDK21 a offline replay/contract fixture od širšího verification scope. T003-S10 zůstává PARTIAL. [Change308](changes/308_qualifyLocalDependencyPublication.md) links exact original/integrated/published SHAs, toolchain versions, red/green and [raw installed measurements](validation/t003-s10-w02-localPublicationEvidence.json). Pinned local SOURCE_ONLY query after W02-enabled second scans 3+30 identical zero-extraction processes each, not a W06 reference-host result. Exact final [independent T045 APPROVE](https://github.com/p-rum/kgmaker/pull/293#pullrequestreview-6435969840) and [actual merge receipt](changes/309_recordSelectivePublicationMergeReceipt.md) now bind this verification to MERGED delivery. |

**Historical checkpoint: T003-S10-W02-AC01 / T047-S03 / T047-AC03 — PARTIAL.** Current independent S03 grouped scope is recorded in [Change316](changes/316_supportGroupedSemanticEvidence.md), and current W02/W03 receipts in [Change309](changes/309_recordSelectivePublicationMergeReceipt.md) / [Change315](changes/315_recordNegativeLookupMergeReceipt.md). Samostatná lokální
sémantická relace v3 zachová hranu i dosavadní identifikátory aktuálních důkazů
po odvolání jednoho ze dvou nezávislých zdrojů v libovolném pořadí. Poslední
zdroj hranu odvolá. Ověření zahrnuje běžné `semantic update`, `semantic apply`,
`semantic validate`, `update` a `status` nad oddělenými cílovými repozitáři.
Test `test_delayed_citation_append_cannot_restore_an_explicitly_removed_relationship`
dokládá odmítnutí opožděného patche se zachováním uloženého artefaktu a pohledů.
Na soukromé přípravě nad `04b016a15519a38f26ea3a97f9b1cb60f4eb1f74` prošlo
88 cílených testů bez přeskočení s kódem 0. Následná příprava nad
`198c6715f91a46316bf21ad2b7b244730370fed7` ověřila 105 cílených testů
bez přeskočení s kódem 0. Změna bajtů indexované citace nebo zachyceného
druhu dříve citované cesty mimo index vrátí kód 2 bez výměny artefaktu
či pohledů. Pokud cestu stabilně zaujal
adresář nebo neindexovatelný soubor, lze původní citaci odvolat i bez
řádku v rozdílu Gitu. Druhá platná citace si zachová identitu. Složené AND skupiny a
souhrnná selektivní invalidace mají vlastní ověření. W03 stále vyžaduje
`VERIFIED_IN_SCOPE`
pro W02-AC01. [Dílčí záznam a přesné kontroly](changes/287_supportIndependentSemanticCitations.md).

Dílčí publikace W02-AC01 a AC03 pokrývá Python API `inspect_jvm` s výhradně
vlastněnými zdroji. Nativní K1/K2 fixture obnovuje jeden modul, odebere
staré compiler důkazy změněného nezávislého modulu a zachová důkaz kontrolního
modulu. Kontroly společné cesty, classpath, smíšené anotace a pozdní změny
pokrývají odmítnutí se zachováním grafu. Kontroly LF↔CRLF mimo zachycené
vstupy ověřují běžnou i izolovanou publikaci. Nativní test
`test_actual_jvm_stale_peer_checks_cfg_and_typed_proof_references` ověřuje
typovaný `STALE` a shodné uložené bajty při neplatném CFG nebo závislosti
framework či runtime důkazu na vyřazovaném kontextu. Celé W02-AC01 zůstává `PARTIAL`.
[Přesné ověření a hranice](changes/185_publishIsolatedJvmContext.md).

`test_actual_jvm_retirement_of_deleted_owned_peer_input` ověřuje totéž po
fyzickém odstranění zachyceného a stále výhradně deklarovaného vstupu.
Nativní K1 a K2 zachovají celý nezávislý důkaz, čtecí report ukáže pouze
doloženého volajícího a návrat souboru během výměny výstupů obnoví předchozí
generaci. Překryv vlastnictví, nedostupná cesta, změna konfigurace nebo
přidání vstupu neposkytnou důkaz odstranění. W02-AC01 zůstává `PARTIAL`.
[Ověření odstranění JVM vstupu](changes/194_retireDeletedCompilerPeer.md).

`test_actual_jvm_retirement_after_mixed_owned_peer_changes` ověřuje na K1 i K2
současné smazání a úpravu zachycených vstupů téhož izolovaného kontextu.
Důvod `STALE` zahrnuje obě cesty, nezávislý kontrolní kontext se zachová a
nová cesta vyvolá odmítnutí. Návrat smazaného souboru nebo změna bajtů
přežívajícího souboru po první výměně výstupu obnoví poslední platnou generaci.
[Ověření kombinované změny](changes/200_retireMixedOwnedCompilerInputs.md).

`test_actual_javac_preserves_fresh_control_during_production_peer_retirement`
ověřuje na JDK 21 zachování nezávislé testovací vrstvy při obnově a vyřazení
produkčních kontextů. Uložené důkazy testovacího modulu zůstanou stejné.
Při pozdní změně LF→CRLF, sdíleném modulu, překryvu compiler důkazů nebo
neúplné identitě kontextu vrátí inspekce `STALE` se zachováním uložených
bajtů a revize CAS. Dílčí běh má 25 PASS bez přeskočení. W02-AC01 zůstává
`PARTIAL`. [Přesné ověření a hranice](changes/205_retainFreshTestContext.md).

`test_actual_javac_preserves_fresh_production_control_during_test_peer_retirement`
pokrývá W02-AC01 a AC03 při obnově a vyřazení dvou testovacích kontextů.
Celá platná produkční vrstva se zachová a čtecí report uvede konkrétní
doloženou cestu a původní compiler kontext. Nativní fixture ověří návrat
bajtů uloženého grafu i revize CAS po pozdní změně LF→CRLF.
`test_actual_javac_rejects_drifting_production_control_during_test_peer_retirement`
pokrývá odmítnutí skutečně změněné produkční kontroly. Ověření čtyř
přípravných případů s Javacem 21 je v záznamu změny. W02-AC01
zůstává `PARTIAL`. [Rozsah a důkazy](changes/209_retainFreshProductionContext.md).

Dílčí W02-AC01 a AC03 ověřují bajtovou změnu dříve doložené migrace
`CREATE TABLE` a přesného posledního `RENAME TO`. Veřejný `impact`
vrací `RECHECK` pro uložené `contains_constraint` ve stejné identitě,
i když normalizované `changed_sources` zůstává prázdné. Cílená sada
má 50 PASS a doprovodné offline testy 31 PASS bez přeskočení.
W02 zůstává `PARTIAL` a W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[Příkaz a meze](stage-content-cache.md#selektivní-dopad-změn) · [Záznam změny](changes/237_recheckRawFlywayOwnerChanges.md).

[Merge #222](https://github.com/p-rum/kgmaker/pull/222) `cd27d81e096feef3325ce0ac5a6b61cfc5685ae7`. Přímo na merge prošlo 127 nativních testů bez přeskočení s raw kódem 0. Pět skutečných diskových scénářů mělo 25 volání veřejného CLI s raw kódem 0. Po změně LF→CRLF se v obou doložených případech vrátil přesný `RECHECK`, normalizované `changed_sources` zůstalo prázdné a čtení zachovalo bajty i mtime. [Posudek T045](https://github.com/p-rum/kgmaker/pull/222#issuecomment-7433307338).

Dílčí W02-AC01 a AC03 ověřují také zápis po čtecím dopadu. Lokální
`scan` a `update` odmítnou kódem 3 pozdní drift migrace nebo nedostupnou
konfiguraci dříve doloženého Flyway. Příkaz `build` ověřuje i syntaktickou
chybu a hodnotu `flyway`, která v TOML netvoří tabulku. Obě mohou vést
k implicitnímu výchozímu plánu, jenž by vynechal dřívější vlastní migraci.
Stabilní opakování zachová doložené vztahy a čitelný výběr plánu je
povolený. W02 zůstává `PARTIAL` a W03
vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[Záznam změny](changes/241_guardLocalFlywayScanPublication.md).

[Merge #226](https://github.com/p-rum/kgmaker/pull/226)
`8720a8e71488532a419352c158a8555735131692` zachovává poslední doloženou
generaci při změně migrace mezi zachycením a zápisem při lokálním
`scan`, `build` a `update`. Dvě nezávislé recenze schválily publikovaný
head `f8e7982b0cc2ca5ff6d69f298cf01f51dcf6d8be`. Jeho úplná sada skončila
raw kódem 0 s 3 016 PASS, 1 411 SKIP a jedním očekávaným XFAIL.
Přímo na merge prošlo bez přeskočení 50 cílených, 23 doprovodných,
127 vybraných nativních a čtyři testy studeného a teplého průchodu, vše
s raw kódem 0. Veřejná disková sonda zachování poslední generace
a čitelné změny konfigurace skončila také raw kódem 0.
Při sloučení prošlo 17 hostovaných úloh. Dvě volitelné úlohy kompilátorů
stále běžely i při kontrole 5. prosince 2026 v 09:06 UTC.
[PR](https://github.com/p-rum/kgmaker/actions/runs/47501118343) ·
[Push](https://github.com/p-rum/kgmaker/actions/runs/47501113518) ·
[Review Agent](https://github.com/p-rum/kgmaker/actions/runs/47501118415).
W02 a W02-AC01 zůstávají `PARTIAL`. W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[Přesné příkazy a původní neúspěšný běh](changes/241_guardLocalFlywayScanPublication.md)
· [Aktualizace inventáře](changes/242_reconcileAcceptedImplementationEvidence.md).

Přípravná oprava W02-AC01 až AC03 pro `hook-context` zachovává poslední
platnou generaci při pozdní změně migrace nebo nedostupné konfiguraci
doloženého lokálního replaye. Hook vrátí `{}` s kódem 0 a diagnostikou na
stderr. Osm cílených testů prošlo bez přeskočení na přípravném zdroji
nad #228. W02-AC01 zůstává `PARTIAL` a podmínka W03 platí.
[Rozsah a výsledky](changes/245_guardFlywayHookPublication.md).

Dílčí W02-AC01 až AC03 pro výslovný workspace ověřují změnu migrace mimo
běžný inventář, shodu teplého a studeného grafu a zachování cache
nezávislého repozitáře. `test_explicit_workspace_flyway_snapshot_uses_one_byte_capture_on_replay`
ověřuje odmítnutí nesouhlasných počátečních bajtů před přijetím workspace
cache. Šest cílených testů prošlo bez přeskočení na přípravném zdrojovém
stromu `29573495a2894c6f3457e0518c7d5fc2222e588a` nad #231.
W02-AC01 zůstává `PARTIAL` a W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[Ověření vstupů a hranice](changes/248_bindExplicitWorkspaceFlywayInputs.md).
Po sloučení výslovné opravy prošlo na revizi `5708988fa89db590bf3ca8d5f8e0c994cce32be1` 36 kontrol workspace a Flyway a 5 doprovodných kontrol bez přeskočení, veřejná disková sonda vrátila raw 0 a W02-AC01 zůstává `PARTIAL`. [Sloučené #233](https://github.com/p-rum/kgmaker/pull/233).

Dílčí příprava W02-AC01 až AC03 pro implicitní workspace Flyway plán
ověřuje shodu teplého a studeného grafu po změně migrace mimo inventář
a zachování poslední generace při driftu. Čtyři případy na výchozím
stromu `a1f7f9f8bfe6f839a0152fdf0cdefe35dec3a2fa` selhaly s raw 1 a po
opravě prošly s raw 0 bez přeskočení. Veřejná sonda doložila stejný klíč
repozitáře bez aktivního replaye před opravou a po ní. W02-AC01 zůstává
`PARTIAL` a W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
Samostatná kompatibilitní sonda po smazání celé výchozí cesty odstranila
starý FK ze zahřáté cache zapsané revizí #233. Klíč zůstal shodný. Stávající
výslovný stream, nulový zápis při `status` a další čtení obnovené cache jsou
ověřené spolu s případem bez výslovného streamu.
[Implicitní vstupy a výsledky](changes/249_bindImplicitWorkspaceFlywayInputs.md).
Přímo po sloučení [#234](https://github.com/p-rum/kgmaker/pull/234) na
`8455529298ec906c93b2a5d41981241776e6ea6e` prošlo 42 kontrol workspace
a Flyway a 20 doprovodných kontrol bez přeskočení, obě diskové sondy
implicitní cache skončily s raw kódem 0.

Dílčí příprava W02-AC01 až AC03 ověřila odmítnutí změny bajtů migrace,
výslovného výběru v manifestu i diagnostiky po odstranění prázdného
umístění po sestavení workspace snapshotu. Stabilní opakování se
shodovalo se studeným scanem včetně stavu `PARTIAL` při chybějícím
umístění. Dvě kontroly diagnostiky na prvním návrhu selhaly s raw 1.
Po zahrnutí diagnostiky do klíče a kontroly zápisu prošlo pět cílených
případů s raw 0 bez přeskočení. W02-AC01 zůstává `PARTIAL` a W03
vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[Meze a doklady](changes/251_guardWorkspaceFlywayPublication.md).

Dílčí W02-AC01 a AC03 pokrývá změnu běžného zdroje workspace po zachycení
snapshotu i po skutečné výměně výstupu Mermaid. Oba případy vrátí kód 3,
zachovají předchozí graf a jeho obsah, vykreslené bajty a platnou položku
cache původního snímku. Stabilní opakování se shoduje se studeným scanem.
Samostatné případy pokrývají zmizení checkoutu či části deklarované cesty,
nesoulad skutečné identity checkoutu, chybu čtení adresáře, náhradu
zdrojového souboru rourou a změnu cíle nebo souboru manifestu během čtení.
W02-AC01 zůstává `PARTIAL` a podmínka pro W03 platí.
[Konkrétní ověření](changes/254_guardWorkspaceSourcePublication.md).

Dílčí lokální oprava W02-AC01 a AC03 kontroluje pozdní úpravu, přidání,
odstranění i změnu LF na CRLF u textových zdrojů po skutečné výměně Mermaid.
`update` vrací kód 3 a `hook-context` vrací `{}` s kódem 0. Oba zachovají
předchozí revizi a bajty všech tří výstupů. Stabilní opakování se shoduje
se studeným scanem a zachová nezávislý zdroj. Dva další případy ověřují
změnu po závěrečné kontrole aktivního Flyway replaye a zachování jeho
platné projekce při opakování. Sedm případů při závěrečném čtení textových
zdrojů ověřuje také odmítnutí úpravy, výměny či odstranění migrace, přidání
migrace ve vnořeném adresáři, nové konfigurace a výchozí aktivace Flyway.
Samostatná testovací fixture používá explicitní umístění mimo strukturální scan.
Další regrese zachovávají dostupnou část scanu se stabilním nepřístupným
adresářem, odmítají ztrátu dříve zachyceného zdroje a rozlišují změnu
odmítnuté symbolické cesty od změny souboru za ní.
Zkouška na hranici limitu zdrojů ověřuje první zápis reportu Confluence.
Pozdní přidání zdrojů v limitu i nad něj zachová předchozí graf, report,
index Confluence a odvozené pohledy.
W02-AC01 zůstává `PARTIAL`.
[Regresní test](../tests/test_graph_publication_concurrency.py) ·
[Rozsah a příkazy](stage-content-cache.md#lokální-zápis-grafu) ·
[Záznam ověření](changes/263_guardLocalSourcePublication.md).

Dílčí W02-AC01 ověřuje pozdní úpravu obsahu a konce řádků OpenAPI během
čtení dalšího zdroje i vznik nového podporovaného souboru. Zkouška
zahrnuje růst množiny zdrojů po odstranění značky reportu nebo po
úpravě dříve nepodporovaného souboru. Zápis zachová předchozí
revizi a pohledy a ověření dokládá úspěšné
opakování. Vynechaný výstup zápis neblokuje. [Záznam](changes/284_guardLateOrdinarySourceSelection.md).

Dílčí W02-AC01 a AC03 pro místní zápis zachovávají v diagnostice starého
JVM kontextu potvrzené změněné a odstraněné cesty. Test
`test_actual_javac_offline_update_retains_historical_source_drift` používá
Javac, ověřuje nezávislou compiler vrstvu, Flyway a OpenAPI a odmítnutí zápisu
při pozdní změně. Nepřístupný vstup ani dříve obecná diagnostika nezískají
nové doklady. Nezávislá sonda rozlišuje samotnou změnu JAR a současnou změnu
JAR a zdroje. Při souběhu diagnostika zaznamená potvrzenou zdrojovou část.
W02-AC01 zůstává `PARTIAL`.
[Historická diagnostika](stage-content-cache.md#historická-změna-jvm-zdrojů) ·
[Záznam ověření](changes/276_preserveHistoricalJvmSourceDrift.md).

Dílčí W02-AC01 až AC04 pokrývá
`test_actual_javac_records_historical_callers_only_in_local_publication`.
Při místním zápisu doloží přímé a tranzitivní `RECHECK` původního JVM
kontextu, vynechá nezávislou metodu se stejnou cestou a zachová samostatný
platný kontext. Kontroly pokrývají zachování předchozí generace při pozdní
změně, chybějící lokátor, neodpovídající historický doklad a starší
nepodporovaný typ hrany. Starší hrana při obnově zanikne a potvrzená cesta
zůstane evidovaná. W02-AC01 zůstává `PARTIAL`.
[Historické důvody volání](stage-content-cache.md#historické-důvody-volání-jvm) ·
[Záznam ověření](changes/279_preserveHistoricalJvmCallerRechecks.md).

Dílčí W02-AC01 až AC04 pokrývá
`test_local_publication_preserves_historical_flyway_owner_recheck`.
Ověřuje historický důvod samostatného omezení po bajtové změně existující
verzované migrace, která stále vytváří jeho tabulku. Test pokrývá
nezávislou tabulku, všechny tři lokální aliasy zápisu, původní řádky,
opakovaný a studený běh a zachování předchozí generace při pozdní změně.
`test_local_flyway_owner_rechecks_require_observed_complete_stable_plan` a
`test_local_flyway_rebuild_ignores_unqualified_historical_owners` ověřují
vynechání důvodu při změně rozsahu a úspěšný zápis se starším čitelným
grafem nebo novou migrací vytvoření tabulky.
`test_local_flyway_recheck_requires_same_current_constraint_declaration`
ověřuje přesun vytvoření omezení po změně `search_path`, přestože
původní migrace má stále stejné bajty.
`test_local_flyway_recheck_uses_captured_owner_bytes_for_successive_crlf_edits`
ověřuje skutečné předchozí raw bajty i studený případ bez dokladu.
`test_local_flyway_recheck_after_owner_statement_moves` ověřuje další
úpravy po posunu pořadí `CREATE TABLE` včetně samotné změny konců řádků.
W02-AC01 zůstává `PARTIAL`.
[Diagnostika a příklad](stage-content-cache.md#historické-důvody-vlastněných-omezení-flyway) ·
[Záznam ověření](changes/282_preserveHistoricalFlywayOwnerRechecks.md).

Pro W02-AC02 a AC03 ověřuje `test_migration_location_inventory_preserves_missing_empty_and_non_directory_behavior`
pořadí migrací a původní diagnostiku pro prázdné, chybějící a neadresářové
umístění. `test_migration_inventory_skips_directory_symlinks_and_rejects_file_symlinks`
ověřuje přeskočení odkazu na adresář a odmítnutí odkazu na soubor.
`test_migration_location_reports_unavailable_directory_from_relative_root`
ověřuje kód 3 s relativní cestou a po obnovení přístupu shodný plán s absolutním
kořenem. `test_local_flyway_unreadable_migration_directory_preserves_generation`
ověřuje nezměněné bajty a revizi pro `update` a `hook-context` na dvou úrovních
adresáře i úspěšné opakování. Veřejná sonda pokrývá obě varianty workspace
a `schema inspect`. W02-AC01 zůstává `PARTIAL`.
[Podporovaný rozsah pro AC04](stage-content-cache.md#nedostupný-migrační-adresář-flyway) ·
[Záznam ověření](changes/264_guardActiveFlywayInventory.md).

Pro W02-AC02 a AC03 ověřuje `test_local_flyway_readers_handle_excluded_symlink`
lokální čtení po publikaci s vynechanou neaktivní konfigurací. Při
odmítnutém aktivním migračním adresáři nebo cestě k volitelné konfiguraci
aktivního Flyway ověřuje kód 2 pro `status` a `check`, diagnostiku a zachování
revize, grafu a pohledů.
`test_local_prepare_ignores_excluded_optional_configuration_when_flyway_is_inactive`
ověřuje běžný vznik feature packetu bez důkazu replaye.
`test_local_feature_snapshot_shares_replay_and_preserves_public_rename_shape`
ověřuje jeden replay a shodu veřejných operací při zachování vazby
přejmenování tabulky uvnitř grafu.
`test_local_prepare_distinguishes_unavailable_and_removed_prior_flyway_activation`
ověřuje odmítnutí packetu při ztrátě předchozí aktivace z `application.properties`
a úspěšnou přípravu po skutečném odstranění konfigurace.
`test_local_prepare_refuses_unavailable_config_with_unreadable_saved_graph`
a `test_local_prepare_distinguishes_invalid_and_absent_saved_graph_for_unavailable_config`
ověřují odmítnutí packetu při nečitelném a nepodporovaném uloženém grafu
a povolení při skutečné absenci generace. Dva případy studeného a teplého replaye
v `test_flyway_replay_stops_before_unstable_migration_capture` ověřují
změnu po zachycení plánu bez předčasného přijetí operace.
W02-AC01 zůstává `PARTIAL`.
[Příkazy a rozsah pro AC04](stage-content-cache.md#místní-čtení-s-volitelnou-konfigurací-flyway) ·
[Záznam změny](changes/267_alignLocalFlywayReaders.md).

Pro W02-AC02 a AC03 ověřuje `test_unreadable_migration_file_reports_relative_path_and_restores_inventory`
diagnostiku vybrané SQL migrace s režimem `000`, původní filtr migračních
souborů a úspěšný výčet po obnovení přístupu.
`test_local_flyway_unreadable_migration_file_preserves_generation` ověřuje
lokální čtení, odmítnutý zápis a přeskočený hook se zachováním revize,
bajtů i časů zápisu grafu a pohledů. Veřejná sonda pokrývá také
`schema inspect` a výslovný i implicitní Flyway ve workspace s migrací
mimo strukturální inventář. W02-AC01 zůstává `PARTIAL`.
[Příkazy a rozsah pro AC04](stage-content-cache.md#nečitelný-migrační-soubor-flyway) ·
[Záznam změny](changes/269_diagnoseUnreadableFlywayFile.md).

Pro W02-AC02 a AC03 ověřuje `test_workspace_final_publication_brackets_flyway_and_sources`
změnu repozitáře `alpha` při závěrečném čtení Flyway, opačné pořadí změny
migrace, změnu manifestu a výměnu checkoutu. Přidání odpovídající migrace
ve vnořeném adresáři, nahrazení neplatného odkazu platnou migrací a
zpřístupnění souboru za nepodporovaným odkazem se odmítne. Běžný soubor mimo plán může přibýt i v novém adresáři. Kód 3
zachová revizi i bajty publikovaných výstupů, nezávislý `beta` zůstane shodný a opakovaný zápis
odpovídá studenému běhu. W02-AC01 zůstává `PARTIAL`.
[Podporovaný rozsah pro AC04](stage-content-cache.md#závěrečná-kontrola-zápisu-workspace) ·
[Záznam ověření](changes/268_guardWorkspaceFinalPublication.md).

Pro W02-AC02 a AC03 ověřuje `test_workspace_source_sweep_brackets_checkouts`
změnu, přidání i odstranění běžného vstupu v `alpha` během finálního
čtení `beta`. Zahrnuje změnu `alpha` během podmíněného dočtení nového
vynechaného reportu v `beta`, úspěšný zápis při pozdním přidání vynechaného výstupu,
nezávislost `beta`, zachování bajtů grafu a pohledů při kódu 3 a shodu
opětovného zápisu se studeným během. W02-AC01 zůstává `PARTIAL`.
[Podporovaný rozsah pro AC04](stage-content-cache.md#závěrečná-kontrola-zápisu-workspace) ·
[Záznam ověření](changes/271_guardWorkspaceCheckoutSourceSweep.md).

`test_explicit_composite_fk_columns_join_historical_migration_operations`
ověřuje uložené sloupce složeného cizího klíče, přesné cesty operací,
zachování uloženého grafu čtecím reportem a nový offline scan. Doplňkové
kontroly ověřují stejnojmenné i jiné sloupce, neúplné zachycení,
přejmenování, novou identitu po opětovném vytvoření a starší grafy.
Kontrola vlastnictví cíle vyžaduje typovaný záznam skutečné migrační
operace. Chybějící nebo neplatný doklad vynechá důvod pro sloupec.
Stávající důvody pro tabulku a view zůstávají dostupné.
W02-AC01 má stav `PARTIAL`. [Ověření sloupců](changes/191_indexNamedForeignKeyColumns.md).

**Historical checkpoint: W02-AC01 / T047-S03 / T047-AC03 — PARTIAL.** Current independent S03 grouped scope is recorded in [Change316](changes/316_supportGroupedSemanticEvidence.md); current W02 and W03 separate scope is unchanged. U úplného lokálního
verzovaného replaye uložené vlastnictví složeného cizího klíče dokládá
místní členy v pořadí. Klíč může použít identitu přidělenou replayem.
`impact --evidence-only` odliší změnu jeho dříve
vytvářející operace od stejně pojmenovaného sloupce v jiné tabulce.
`test_local_composite_fk_members_report_exact_historical_recheck` ověřuje
oba místní členy, odkazovaný člen, studený replay a zachované výstupy
čtecího reportu. Soukromá příprava nad `f8819260f227475d8b4a068e61875aa7800cc067` má 24 cílených PASS,
jeden skutečný Javac caller PASS a jednu kontrolu závislosti W03 PASS.
Všechny proběhly bez přeskočení. W03 stále vyžaduje `VERIFIED_IN_SCOPE`
pro W02-AC01. [Dílčí kontrola a hranice](changes/291_indexLocalForeignKeyMembers.md).

Přípravné ověření čtecího dopadu na aplikovanou analýzu pokrývá přímou
citaci OpenAPI a navazující vstupy stejné revize včetně sdíleného
potomka. Při nezměněných bajtech report použije jeden odečet otisku
a vynechá průchod vazbami. Kontroly pokrývají nezávislou citaci, původní
aplikovanou revizi vedle nového packetu, neplatné vazby a neplatný receipt.
Zachovávají bajty store a revizi CAS. Pro uvedený přípravný strom prošlo
19 cílených a 60 souvisejících testů bez přeskočení. W02-AC01 zůstává
`PARTIAL`. [Příkazy, výsledky a hranice](changes/211_followAppliedInputDependencies.md).

Dílčí W02-AC01 až AC03 pro Flyway `DROP COLUMN` ověřují přesný výběr
vlastněného indexu, zachování nezávislých indexů, přejmenování a novou
inkarnaci. Při neprůhledném nebo starším dokladu stejné tabulky se celý
příkaz vrátí a replay nese `PARTIAL`. Test přechodu z parseru v4 ukládá
platnou cache a ověřuje nový klíč, nové přepočtení a následné načtení.
Výstup `schema inspect` zachovává strukturu objektů. Přípravný běh má
136 PASS bez SKIP a `impact` v testu zachoval bajty a časy store.
W02-AC01 zůstává `PARTIAL` a podmínka W03 platí.
[Příkazy a omezení](changes/225_retireFlywayColumnIndexes.md).

Přípravný čtecí krok W02-AC01 až AC03 dokládá přesný indexový důvod pro
smazanou zadanou migraci vlastní tabulky. Stejnojmenný index jiného schématu,
nedostupná, upravená i pouze tranzitivní cesta a neplatné či chybějící
doklady nový důvod vynechají. Testy uchovávají bajty a časy store i vstupů
a kontrolují veřejnou projekci `schema inspect`. Cílená sada zaznamenala
16 PASS bez SKIP a širší offline výběr 152 PASS bez SKIP. AC04 dokládá
příkazy a hranice v dokumentaci. W02-AC01 zůstává `PARTIAL`.
[Příklad a čtecí hranice](stage-content-cache.md#selektivní-dopad-změn).

Na sloučeném [#211](https://github.com/p-rum/kgmaker/pull/211)
`a80591254ba50a3aeb413f4c0c909130458a8f8b` prošlo 124 nativních testů
bez přeskočení, tři dřívější sondy, veřejná čtecí sonda a přechod
diskové cache v4 → v5, vše s raw kódem 0. Obě GitHub Test matice
schválené revize dokončily všech devět úloh úspěšně. W02-AC01 zůstává
`PARTIAL` a W03 dál vyžaduje `VERIFIED_IN_SCOPE`.
[Dopad smazané migrace vlastní tabulky](changes/227_recheckDeletedFlywayIndexOwners.md).

Sloučená oprava #219 pro lokální JVM zápis W02-AC01 a AC03 zachovává dva přesné
FK důvody a doklad vlastnictví indexu z úplné Flyway projekce. Změna
migračních vstupů mimo strukturální scan a během výměny souborů zachovává
poslední platnou autoritativní generaci. Veřejná inspekce má kontroly
pro běžné konfigurace bez Flyway, nedostupnou konfiguraci vlastního
umístění, čitelné vypnutí i pozdní změnu po první výměně. Ověřené jsou
také chyby XML/TOML a NUL bajty. Cílené sady na soukromém zmrazeném
zdroji mají 36 offline PASS, 31 doplňkových Flyway/CAS PASS a
56 PASS se skutečným Javacem 21.0.6, všechny bez přeskočení. Pět
nejednoznačných vstupů v cílené sondě CLI vrací `STALE` s kódem 3
a zachovává bajty i časy všech tří výstupů. `correctness` a
`steelman` schválily tento soukromý zdrojový strom. Publikovaný
kandidát i přímý běh merge #219 mají 56 nativních PASS / 0 SKIP,
návrat 0. Úplná sada kandidáta má 2 937 PASS / 1 410 SKIP /
1 očekávaný XFAIL, návrat 0. W02-AC01 zůstává `PARTIAL` a W03
vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
Na merge prošly také čtyři veřejné sondy s Javacem. Pět nejednoznačných vstupů vrátilo `STALE` s kódem 3 a výstupy zachovaly bajty i časy.
Pozdější kontrola GitHub Actions doložila 9 z 9 úloh v obou maticích včetně kompilátorů. [PR](https://github.com/p-rum/kgmaker/actions/runs/47474817165) · [Push](https://github.com/p-rum/kgmaker/actions/runs/47474720721).
[Změna 234](changes/234_preserveFlywayJvmPublication.md) ·
[Schválené sloučení #219](https://github.com/p-rum/kgmaker/pull/219).
[Příklad přes veřejné CLI](compiler-inspection.md#flyway-důkaz-při-lokální-jvm-publikaci).

Dílčí frontend oprava W02-AC01 a AC03 zachovává oba přesné Flyway
důvody spolu s platnými Javac a TypeScript důkazy. Úplná projekce
zachovává auditovatelný doklad vlastnictví indexu po smazání původní
migrace. Testy kontrolují `STALE` při pozdní změně surových bajtů a
nejednoznačné konfiguraci dříve doloženého schématu. Cílená sada
má 46 PASS včetně skutečných workerů, doprovodná offline sada
127 PASS, obě bez přeskočení. Tento přípravný doklad vede přesnou
integraci a nezávislé review jako `NOT_RUN`. W02 zůstává `PARTIAL`
a W03 vyžaduje `MERGED/VERIFIED_IN_SCOPE`.
[Frontend příklad](compiler-inspection.md#flyway-důkaz-při-lokální-frontend-publikaci) · [Změna 235](changes/235_preserveFlywayFrontendPublication.md).

Přímo na [merge #220](https://github.com/p-rum/kgmaker/pull/220)
`c9692ed817202028e7ccd28ff4a26d2e12be8712` prošlo 192 nativních
testů bez přeskočení s raw kódem 0. Skutečné `inspect frontend`
zachovalo při následném čtení stejný `RECHECK` a důvody
`foreign_key_references_column` a `foreign_key_to`. Čtecí fáze
zachovaly výstupy i jejich mtime. W02-AC01 zůstává `PARTIAL`
a W03 dál vyžaduje `MERGED/VERIFIED_IN_SCOPE`.

## T003-S10-W03 — bounded complete local negative lookup membership

**2026-12-21: MERGED / VERIFIED_IN_SCOPE** on [#297](https://github.com/p-rum/kgmaker/pull/297).
Actual merge `b08030db3c14daa15cbb217186234537dbe0ef4b`, approved head
`bc18c3c23cffe6a02c0e8a1c35341dd58dfa3ffd`, merge tree `f7efb8e9423e0a01c3f8de083ee7e71512cff4e6`,
with [independent T045 APPROVE](https://github.com/p-rum/kgmaker/pull/297#pullrequestreview-6438170654) recorded as a COMMENT:
formal own-PR approval unavailable. [Actual merge receipt Change315](changes/315_recordNegativeLookupMergeReceipt.md).
Actual base `31236a12caafd9b655553b0eb6a97ac46864b372`, exact tested local
product `e5baeaf6d2a45ccd189f1f58307b95b272f3209c`, published product
`4bc2dcbb4f63683f8e14029c7f3104f3ae793111`, tree
`4e36bd37c3186a702a812b7c32859fe47e687ac0`. The W02 merged verified
dependency is satisfied. [Specification](tasks/T003-S10-03-negativeLookupInvalidation.md),
[capability and CLI](stage-content-cache.md#complete-local-negative-lookup-membership),
[exact evidence and changes](changes/314_qualifyNegativeLookupScope.md).

| Acceptance | Verification | Evidence and limits |
|---|---|---|
| T003-S10-W03-AC01 | VERIFIED_IN_SCOPE | `test_new_source_invalidates_applied_negative_lookup_without_editing_caller` prepares and applies a complete local NOT_FOUND_IN_SCOPE receipt for a missing Python provider, adds a new CRLF provider without caller edits, checks exact public CLI and publication reason on local scan and changed-source hook-context, preserves receipt/caller bytes, and compares cold-full logical fingerprint. Separate receipt with already captured membership unaffected (`test_negative_scope_membership_is_independent_for_applied_receipts`). No fabricated symbol resolution. |
| T003-S10-W03-AC02 | VERIFIED_IN_SCOPE | `test_old_graph_generations_without_negative_history_remain_readable` reads v1/v2/v3 without migration and observes optional historical reasons on the next local publication. `test_malformed_negative_history_is_not_authority_even_with_valid_checksum` rejects six malformed typed history variants. Existing W02 positive witness and graph publication regressions passed; no new model or store. |
| T003-S10-W03-AC03 | VERIFIED_IN_SCOPE | `test_negative_scope_is_membership_not_symbol_resolution` checks duplicate-name providers and unrelated admitted file; `test_negative_scope_does_not_invent_addition_for_old_or_excluded_artifacts`, `test_incomplete_negative_scope_cannot_be_applied`, `test_unavailable_or_ambiguous_historical_binding_never_creates_negative_scope`, and `test_unavailable_negative_inventory_reports_partial_or_leaves_store_unchanged` limit historical proof. `test_final_guard_rolls_back_after_late_source_membership_or_byte_drift` verifies no-op and affected publication rollback with late additions/edits. PARTIAL report; no AVAILABLE claim, implicit process or receipt rewrite. |
| T003-S10-W03-AC04 | VERIFIED_IN_SCOPE | [Test module](../tests/test_negative_lookup_invalidation.py) (25 variants), [Change314](changes/314_qualifyNegativeLookupScope.md), README, [CLI reference](cli-reference.md#impact) and status matrix link exact versions/results. Full default 3,590 PASS / 1,446 SKIP / 1 expected XFAIL on provisional product with all non-documentation tracked product/test entries byte/mode-identical (proof in note); actual current-base focus 259 PASS / 2 optional SKIP, both real compiler query skips rerun PASS, 3 real JDK/TypeScript publication PASS, provisional installed 25 PASS, current completion/handoff 63 PASS. No hosted CI or W06 reference-host PASS claimed. |

Historical W03 checkpoint: the shared local feature inventory membership
slice and its offline invalidation guard are demonstrated by W03; W03 alone
did not cover broader resolver-realm/symbol/contract lookup, explicit
compiler refresh, caller re-resolution, dirty closure or cross-repository
acceptance. The distinct current scoped T047-S04 / T047-AC04 evidence is
recorded in [Change324](changes/324_qualifyIncomingLookupRechecks.md) and the audit table above. Track shared W03
evidence only once. Parent T003-AC10 remains PARTIAL.

## T045 — doplňující automatická kontrola PR

T045-S03 / T045-AC04. Workflow PR Review používá plugin `pytest-cov` a
zachovává návratový kód pytestu po uložení reportu. Requirements Analysis
porovnává base a head SHA z události PR a čte obsah z Git objektů headu.
Lokální smoke ověřuje syntaxi vloženého Pythonu, skutečný Git diff,
odolnost analýzy vůči následné změně checkoutu a zobrazení coverage.
Hostovaný běh na `07c49d1` zaznamenal chybu sběru kvůli chybějícímu
`jsonschema`. Instalace přebírá verzi `4.23.0` z workflow Test.
Hostovaný job na `11c59015675774013fdd8cd9055292a11b045079` vykázal
2 371 PASS, 1 280 SKIP, 84 úspěšných subtestů a report 74 % pokrytí.
[Opravený job](https://github.com/p-rum/kgmaker/actions/runs/44932000190/job/136930443327),
[Change154](changes/154_fixPrReviewPythonAndCoverage.md).

## T052 — completion orchestration 2026-11-19

Dodání `MERGED` ([#120](https://github.com/p-rum/kgmaker/pull/120), [#133](https://github.com/p-rum/kgmaker/pull/133), [#208](https://github.com/p-rum/kgmaker/pull/208), [#225](https://github.com/p-rum/kgmaker/pull/225)), [zadání revize 3](tasks/52_addCompletionOrchestrator.md),
[per-step evidence](changes/134_addCompletionOrchestrator.md).

| Acceptance | Ověření | Důkaz a zbývající krok |
|---|---|---|
| T052-AC01 | VERIFIED_IN_SCOPE | Skutečný inventář, deterministická priorita, přímé a nepřímé FAIL, paralelní kandidáti, cyklus a nulový zápis. Zaměřené testy v change134. Povinně ověřené přímé závislosti mají samostatný [doklad](changes/175_requireVerifiedDependencies.md). Regrese na kopii skutečného inventáře ověřuje osm kanonických vazeb [kroků T046](tasks/46_addTemplatesTestsAndTraceability.md#implementační-kroky). [Záznam změny](changes/277_declareT046CompletionDependencies.md). |
| T052-AC02 | VERIFIED_IN_SCOPE | Handoff ve stávajícím workflow, obnova společného packetu, omezený retry, předání všech findings a race/stale kontroly. Skutečný REQUEST_CHANGES, oprava a dvojí lokální re-review proběhly pro T052 a #125. Oprava dlouhého kontextu v [#133](https://github.com/p-rum/kgmaker/pull/133) má 99 zaměřených testů PASS / 0 SKIP a skutečný opakovaný handoff. Úplná sada měla v dokladu #133 stav NOT_RUN. [Regresní důkazy](changes/148_resumeCompletionPacketBudget.md). [Regrese T051-AC02](changes/167_useCanonicalPacketSourceSnapshot.md) ověřuje shodu hlášené čerstvosti se soubory zahrnutými do grafu. `test_stale_implementation_reissues_current_packet_without_advancing` a `test_source_change_between_implementation_check_and_advance_keeps_task_phase` dokládají návrat aktuálního implementačního packetu při změně HEAD nebo zdrojů i odmítnutí změny během přechodu do testu. Sloučený [#208](https://github.com/p-rum/kgmaker/pull/208) má při přímé kontrole merge 87 cílených průchodů bez přeskočení s raw kódem 0. Skutečné předání #209 vydalo nový paket pro implementaci ve stejné iteraci a po záznamu aktuálního artefaktu přešlo k testům. [Rozsah a regrese](changes/224_refreshStaleImplementationHandoff.md). Regrese po vstupu do testu dokládá omezené opakování, aktuálnost při zápisu packetu, zachování historie a zábranu přímého postupu i po novém testu. Následná regrese dokládá obnovu diagnostiky, přednost zaznamenaného blockeru a finální kontrolu zdrojů při sestavení či načtení packetu. Test na pokračování po úpravě zdroje dokládá zachování původního selhání se shodnou historickou vazbou. [Doklad](changes/240_guardStaleTestImplementation.md). [Na merge #225](https://github.com/p-rum/kgmaker/pull/225) prošlo 103 cílených testů bez přeskočení, raw kód 0. |
| T052-AC03 | VERIFIED_IN_SCOPE | Oddělené correctness/steelman identity a společná revize. T045 ověřil aktuální pár, podmínky, skutečný merge a cílový ref pro [#125](https://github.com/p-rum/kgmaker/pull/125). Lokální identity mají trust LOCAL_DECLARED. |
| T052-AC04 | VERIFIED_IN_SCOPE | Worktree/task checkpoint, kompletní 119položkový plán, W01 s doloženým blokem a dokončený #125. Lokální regrese `memory capture` ověřuje shodnou projekci scanu, skutečné smazání workbooku, neměnnost historie, idempotentní migraci v1 a koordinaci se `semantic apply`. [Dílčí oprava evidence](changes/202_alignMemoryCaptureProjection.md). Širší backlog má vlastní PARTIAL/FAIL stavy. |

T052-AC02 ve sloučeném [#243](https://github.com/p-rum/kgmaker/pull/243) doplňuje
obnovu po ztrátě platného testu ve fázi review a zachování nálezů předchozí
iterace. [Aktuální rozsah a kontroly](changes/258_repairTargetAgentQuality.md).

## T003-S13-W01 — synchronní JDK21/POSIX runtime capture, 2026-11-15

Dodání `MERGED` ([PR101](https://github.com/p-rum/kgmaker/pull/101),
commit `d2507ef465c9b4844830520de68629a3b577c0d2`);
ověření celého milníku `PARTIAL`. [Kontrakt/CLI/limity](runtime-trace.md),
[per-step evidence a historie](changes/122_runtimeTraceProducer.md).
Integrace PR102 zachovává runtime source; 88 runtime testů je součástí společného
běhu 205 PASS / 0 SKIP ([change120](changes/120_namedQueryContainers.md)).

Veřejné předání deklarované konfigurace vybrané varianty BuildManifestu v1
je sloučené v `385943e48d2d2e60cec541f1f0db78beda83de22`.
Skutečný běh Maven 3.9.9 a JDK 21 ověřil vznik v2 trace i odmítnutí
chybějícího, neplatného či cizího digestu před dalším procesem a zápisem.
Ověření W01 zůstává `PARTIAL`. [#148](https://github.com/p-rum/kgmaker/pull/148) · [Záznam ověření](changes/165_forwardBuildConfiguration.md).

| Acceptance | Ověření | Důkaz a limit |
|---|---|---|
| T003-S13-W01-AC01 | VERIFIED_IN_SCOPE (JDK21/POSIX) | `tests/test_runtime_trace_producer.py::test_actual_jdk21_application_observes_all_four_kinds_and_no_values` + `test_actual_jdk21_capture_is_opt_in_and_records_only_executed_branch`: skutečný javac, JVM compiler worker, aplikace a source-bound IDs; povinné identity, žádné raw credentials. `tests/test_graph_provider.py::test_scan_hook_and_feature_retain_compiler_layer_without_processes` a import pod zákazem Popen. Žádný automatický Spring capture ani deployment proof. |
| T003-S13-W01-AC02 | VERIFIED_IN_SCOPE | `tests/test_build_aware.py::BuildAwareContractsTest::test_runtime_import_is_bound_to_context_and_rejects_stale_source`: původní v1. V2 pozitivní roundtrip a `test_v2_import_requires_complete_bound_identity_before_store_mutation`, `test_v2_import_rejects_empty_forged_and_unknown_evidence`. V3 rozlišuje níže popsaný W02 dispatch a graph/store zachovává schema v3. |
| T003-S13-W01-AC03 | VERIFIED_IN_SCOPE (bounded) | `test_invalid_or_incomplete_facts_never_publish`, `test_capture_status_is_preserved_without_availability_claim`, `test_preflight_rejects_before_spawn_and_keeps_artifact`, `test_postflight_detects_mutation_without_publishing`, `test_process_tree_cleanup_preserves_last_artifact`, `test_keyboard_interrupt_cleans_up_process_group`; běžní potomci stejné POSIX skupiny, žádná izolace odpojených daemonů. |
| T003-S13-W01-AC04 | PARTIAL | Nové CLI/capability dokumenty a oddělené kroky v change122 odpovídají skutečným testům. Full suite dle aktuálního pokynu NOT_RUN, GH CI NOT_RUN; celé S13/T003 ani Spring/Windows/RTA/value-flow/async/reflection nejsou ověřeny. |

## T003-S13-W02 — více dokladů stejné pozorované hrany

[Zadání](tasks/T003-S13-02-runtimeRtaImport.md) a
[záznam opravy](changes/151_preserveRuntimeObservationEvidence.md).
Dodání MERGED v [#136](https://github.com/p-rum/kgmaker/pull/136) jako
`5809e84932b1910bfc3f17c72e2a2005283389b1`; ověření W02 zůstává PARTIAL.
Po sloučení prošlo 104 cílených testů bez přeskočení se skutečným JDK 21
a Mavenem. [Záznam sloučení a ověření](changes/174_reconcileMergedDelivery.md).
Dřívější přenos na `main` `34591e2` ověřilo 137 cílených testů bez přeskočení. Na
`31271aa` nad základem `1569d5d` prošlo dalších 88 cílených testů bez
přeskočení se skutečným Mavenem 3.9.9 a JDK/Javac 21. Úplná sada v tomto
ověření nebyla spuštěna. Po spojení s `edb65e5` ověřuje nová regrese také
změny konfigurace a cíle provedené volajícím Python API v průběhu importu.
Dopředný přenos na `782ac6a` zopakoval 173 cílených testů bez přeskočení
se skutečnými JDK 21, Mavenem a workery K1/K2.
Příkazy a přesné revize uvádí [change151](changes/151_preserveRuntimeObservationEvidence.md).

| Acceptance | Ověření | Důkaz a limit |
|---|---|---|
| T003-S13-W02-AC01 | PARTIAL | `test_runtime_import_retains_same_edge_observations_and_v2_variant_identity` ověřuje deduplikaci shodného dokladu stejné hrany, oddělené kontexty a doklady variant služby. Opakování stále projde publikací grafu. Odvození receiver/type ze surových runtime facts má vlastní ověření. |
| T003-S13-W02-AC02 | VERIFIED_IN_SCOPE | Test opakovaného importu ověřuje původní v1 identitu vedle v2 metadat v graph/store v3. `test_runtime_keeps_callable_and_framework_observations_and_legacy_import` ověřuje v1 import i podporované v2 `call` a `framework`. Formáty manifestu v1/v2 a graph/store v3 zůstávají použitelné bez migrace. |
| T003-S13-W02-AC03 | VERIFIED_IN_SCOPE | `test_v2_runtime_requires_callable_endpoints_for_real_jdk21_symbols` odmítne třídu jako volajícího `dispatch` i jako cíl výchozího `call`. `test_real_jdk21_v2_import_publishes_only_admitted_values` ověří původní konfiguraci, volatelný cíl a ID dokladu, i když se mění vstupní objekty Python API. Přímé odmítnutí a `test_real_jdk21_runtime_import_rejects_source_edit_after_validation` zachovají bajty grafu, jeho pohledů i runtime artefaktu. Import nespustí proces. Test statické navigace a W06 pokrývají oddělení cest a souběžné zapisovače. `test_real_jdk21_v2_import_detaches_identity_before_publication` pokrývá změnu vnořeného otisku. |
| T003-S13-W02-AC04 | PARTIAL | Návod, stavová matice a change151 popisují omezenou opravu. Celá T003-AC13 má širší rozsah. |

## T003-S13-W02 — čerstvost při publikaci runtime evidence, 2026-11-23

| Acceptance | Ověření | Důkaz a rozsah |
|---|---|---|
| T003-S13-W02-AC01, AC03 | VERIFIED_IN_SCOPE (publikace importu) | Oprava ověřuje manifest jednou a měnitelné vstupy při každém kroku publikace. Skutečný JDK 21 capture pokrývá změnu zdroje i zachyceného bytecode. Fixture v1 pokrývá změnu workeru. Při odmítnutí zůstanou graf, odvozené pohledy a capture stejné po bajtech a import nespustí proces. [Test a příkazy](changes/163_revalidateRuntimeImportPublication.md). |

## T003-S13-W02 — příjemce a místo volání Java rozhraní

| Acceptance | Ověření | Důkaz a rozsah |
|---|---|---|
| T003-S13-W02-AC01 | VERIFIED_IN_SCOPE | `test_jdk21_interface_dispatch_binds_concrete_receiver_and_call_site` používá dvě skutečné Java implementace, dva vybrané compiler kontexty, CLI capture a offline import. `callgraph callees` ukáže přesný bytecode call site, cílovou metodu a příjemce. Oba statické kandidáty zachovává. |
| T003-S13-W02-AC02, AC03 | VERIFIED_IN_SCOPE | `test_jdk21_interface_dispatch_revalidates_sanitized_fact_offline` pokrývá neplatné údaje, cizí konfiguraci, přidaná pozorování a vydávání v3 factu za v2. `test_jdk21_interface_dispatch_rejects_unlocated_instruction_in_same_caller` ověřuje odmítnutí skutečné konkatenace a lambdy s chybějícím řádkem `INVOKEDYNAMIC` v capture i offline importu se zachováním grafu, pohledů a artefaktu. Další testy ověřují dvě instrukce na témže řádku, zastaralý zdroj před spuštěním a obnovu výstupů po změně bytecode v průběhu publikace. |
| T003-S13-W02-AC04 | PARTIAL | [Change182](changes/182_bindRuntimeInterfaceDispatch.md) zaznamenává baseline a ověření přesného rozsahu. Širší receiver/type kontrakt a T003-AC13 zůstávají PARTIAL. |

## T003-S13-W03 — přítomnost hodnoty po přímém přiřazení

| Acceptance | Ověření | Důkaz a rozsah |
|---|---|---|
| T003-S13-W03-AC01 | PARTIAL | `test_actual_java_value_presence_affects_only_matching_live_data_check` ověřuje čerstvý `PRESENT` mezi dvěma statickými Java `String` poli a schválené mapování. Samostatné Javac varianty ověřují hook na stejném nebo následujícím řádku. Pozorování doloží `PARTIAL/UNASSESSED` pro jeden běh. `ABSENT`, obyčejný call a prošlý vzorek nechají dostupnost `UNKNOWN`. Samostatné kombinované běhy v4 zachovají výsledek čerstvého `PRESENT` i `ABSENT` při doprovodných `call`. Import přidá pouze hodnotový doklad. Nativní `same-line` a `adjacent-line` na skutečném merge #201 doložily čerstvý `PRESENT` po doprovodném `THREW`. Přesné schválené mapování vrací živé `PARTIAL/UNASSESSED` pro jeden běh. |
| T003-S13-W03-AC02, AC03 | PARTIAL | `test_actual_java_value_requires_selected_physical_proof` ověřuje chybějící nebo nejednoznačný fyzický doklad a offline import se zachováním výstupů. Testy v4 pokrývají také jiné příjemce, nesprávná přiřazení, cizí konfiguraci, budoucí čas, zastaralý zdroj a zakázaná pole. Živé čtení znovu ověřuje zdrojovou vazbu, přímočarý bytecode pro přiřazení, fyzické operandy hooku a identifikátory běhu a služby. V1–v3 a graph/store v3 používají existující schémata. `test_actual_java_value_capture_rejects_invalid_companions` prověřuje nepovolené facts, neplatná volání, zastaralý zdroj a poslední platné výstupy. Samostatný v4 se nadále čte. Původní čtečka v4 odmítne nový společný tvar. Oba nativní scénáře #201 zachovávají `THREW` v exportu a do grafu ukládají jeden hodnotový doklad. Stejný cílený běh ověřil odmítnutí neplatných doprovodů a identitu v2. Přípravný test `test_actual_java_value_import_rolls_back_after_first_view` pro AC03 ověřil import v4 po změně zdroje, která nastala po prvním skutečném nahrazení Mermaid výstupu. Import vrátí kód 3, obnoví bajty Mermaid a zachová graf, Markdown i vstupní manifest. Po obnově zdroje vrací opakovaný import stejné ID jediného hodnotového dokladu. Test AC03 `test_actual_java_value_capture_cancels_before_manifest_replace` nastaví signál zrušení po synchronizaci dočasného exportu v4. Příkaz vrátí kód 3, zachová poslední výstupy, jejich metadata i revizi grafu a uklidí dočasný manifest. Po odstranění signálu lze export zopakovat. The real Java 21 fixture also checks the live `data-check` response when source bytes change after a valid runtime presence proof. Both hook positions require stale exit 3, no result or report and unchanged stored outputs. [Scoped read verification](changes/351_verifyLateRuntimeValueRead.md). If the same validated proof expires before the live result is returned, both Java hook positions also require stale exit 3, no candidate or report and byte-identical stored outputs. |
| T003-S13-W03-AC04 | PARTIAL | [Původní ověření](changes/187_bindRuntimeValuePresence.md) a [kontrola následujícího řádku](changes/197_bindAdjacentRuntimeValueHook.md) odkazují na skutečnou fixture a výchozí revize. Rozsah se týká živého čtení `data-check`. [Ověření společného běhu](changes/207_allowRuntimeValueCallCompanions.md) zaznamenává revizi, Javac fixture a nativní kontroly. [#191](https://github.com/p-rum/kgmaker/pull/191) je sloučeno jako `3dc249e`. Přímé ověření tohoto merge mělo 3 PASS / 0 SKIP, raw exit 0. [#201](https://github.com/p-rum/kgmaker/pull/201) je sloučeno jako `8fba8bb`. Přímý běh měl 14 PASS / 0 SKIP, raw exit 0. Samostatný Javac/Java průchod pro obě umístění hooku vrátil raw exit 0. Nativní sada na schváleném headu `99c6610` měla 17 PASS / 0 SKIP. Úplná standardní sada na témž headu měla 2 787 PASS / 1 409 SKIP / 1 očekávaný XFAIL. Oba head běhy měly raw exit 0. Úplná sada přímo na merge má stav NOT_RUN. [Přípravný doklad THREW](changes/217_verifyRuntimeThrewCompanion.md) · [Doklad sloučení #201](changes/223_recordMergedEvidence.md). Samostatný přípravný běh v Cloud Environment nad `8720a8e` měl 1 PASS, 0 SKIP a kód 0. Kontrola citlivosti s odpojenou kontrolou zápisu v oddělené kopii měla jeden očekávaný neúspěch a kód 1. Úplný soubor JUnit širší přípravné sady zaznamenal 17 průchodů bez chyb a přeskočení. Pomocný spouštěč skončil kódem 127 a kód procesu pytest se nedochoval. Samostatná přípravná kontrola po zavedení lokálního aliasu měla 1 PASS, 0 SKIP a kód 0. Dne 5. prosince 2026 měla první publikovaná revize `96e5423` 17 nativních průchodů bez přeskočení a kód 0. Úplná standardní sada měla 3 016 PASS, 1 412 SKIP, jeden očekávaný XFAIL a kód 0. Standardní sada nový test přeskočila kvůli volitelnému JVM workeru. Nativní sada jej ověřila se skutečnými nástroji Java a Javac 21. [Ověření zápisu importu v4](changes/243_verifyRuntimeValueImportRollback.md). [Pozdní zrušení exportu v4](changes/250_verifyLateRuntimeValueCaptureCancellation.md) zaznamenává přípravu nad `8eb8e04` s Javacem 21. Cílený běh měl 1 PASS, 0 SKIP a kód 0. Izolovaná kontrola citlivosti měla 1 FAIL a kód 1. Tentýž test měl 5. prosince 2026 nad archivem připraveného stromu `17e0bc4` po #233 1 PASS, 0 SKIP a kód 0. The separate write-path checks subsequently merged as [#228](https://github.com/p-rum/kgmaker/pull/228) (import rollback) and [#235](https://github.com/p-rum/kgmaker/pull/235) (capture cancellation). [Direct merge evidence and new read coverage](changes/351_verifyLateRuntimeValueRead.md). [Final runtime presence expiry](changes/363_recheckLiveRuntimePresenceExpiry.md) records the real Java 21 same-line and adjacent-line tests, controlled clock transition and exact standard suite. |

## T003-S13-W04 — explicit Java executor handoff

| Acceptance | Verification | Evidence |
|---|---|---|
| T003-S13-W04-AC01 | PARTIAL | The pinned Java executor fixture observes a cross-thread entry through the SDK wrapper. Public process comparison with the saved graph retains separate continuations and the unobserved alternative. |
| T003-S13-W04-AC02 | PARTIAL | Typed RuntimeManifest v5 uses existing graph/store v3 and preserves earlier manifest reads. The scoped runtime regression verifies the supported prior producer and import paths. |
| T003-S13-W04-AC03 | PARTIAL | Inline and pending tasks produce incomplete captures. Foreign or altered task-entry claims fail validation. A repeated observation and the legacy async flag preserve the static boundaries. An inconsistent saved target, missing run time, missing service ID or an unexpected record field leaves the boundary unobserved. |
| T003-S13-W04-AC04 | PARTIAL | [Scope, toolchain and exact checks](changes/379_recordJavaExecutorHandoffs.md) bind the current Java slice. Other executor forms, coroutines, events and reflection retain their own acceptance. |

## T051 — projektové workflows, 2026-11-15

Baseline `6790b0e0a930089924c61c3f8a6b3aef1d44121c`; dodání MERGED
([PR #99](https://github.com/p-rum/kgmaker/pull/99), merge `6eb755ec1d4e777abe8d34dea7bee9477c90692f`, závislost #98 MERGED). [Zadání](tasks/51_connectProjectWorkflows.md),
[change118](changes/118_connectProjectWorkflows.md).

| Acceptance | Ověření | Důkaz a limit |
|---|---|---|
| T051-AC01 | VERIFIED_IN_SCOPE | tests/test_workflow_profiles.py: strict config, duplicate JSON, symlink, null mutation, commands data-only |
| T051-AC02 | VERIFIED_IN_SCOPE | Legacy ID/regrese, v3 immutable snapshot, konfigurace smazána bez změny tasku a role packet. Kontrola čerstvosti ověřuje skutečné XLSX a XLS přes SHA-256 bez parsování a zápisu. [Důkaz](changes/167_useCanonicalPacketSourceSnapshot.md). |
| T051-AC03 | VERIFIED_IN_SCOPE | Persistence gates, required label/command, skipped/unknown/failed, stale binding, retry, review major; lokálně deklarované artefakty |
| T051-AC04 | PARTIAL | Init parity/preservation a CLI handoffs PASS; wheel mimo checkout PASS; živý hostitel NOT_RUN |
| T051-AC05 | PARTIAL | Historických 103 testů PASS a dokumentace po krocích. [T045 schválil přesný publikovaný head #99](https://github.com/p-rum/kgmaker/pull/99#issuecomment-6893012506) v komentáři. Formální GitHub schválení nebylo dostupné. Běhy GitHub Test #99 nemají ověřené výsledky testů. |

T051-AC02–AC05 ve sloučeném [#243](https://github.com/p-rum/kgmaker/pull/243)
zahrnují původní požadavek s referencí plánu v místním packetu, CLI dokončení
bez Git historie i s necommitnutou změnou, aktivní approval policy a paritu
distribuovaných instrukcí v cílové instalaci.
[Doklad revize](changes/258_repairTargetAgentQuality.md) · [Kanonické kroky T051](production-analysis-progress.md#atomické-položky) · [záznam T051](changes/278_recordCanonicalT051Steps.md).


## T050 — cílové Agent Skills, 2026-11-15

Baseline `193c89b4d461047fd3330fd74892c5830ba8ac81`,
[T050 revize 1](tasks/50_addTargetProjectSkills.md),
[change117](changes/117_addTargetProjectSkills.md). Dodání S01/S02 MERGED ([PR #98](https://github.com/p-rum/kgmaker/pull/98),
main `31a69bcf5b72c5f1f3be4ed699cc6b5672bcdcde`);
ověření uvedené níže je lokální a neprokazuje automatickou discovery hostitelů.

| Acceptance | Ověření | Aktuální důkaz |
|---|---|---|
| T050-AC01 | VERIFIED_IN_SCOPE | tests/test_skills.py, všechny 8 resources, parity + references; čistý wheel init mimo checkout PASS |
| T050-AC02 | VERIFIED_IN_SCOPE | Opakovaný init bytes/mtime, úpravy skills/references/cizích instrukcí, explicitní force a cizí skill PASS |
| T050-AC03 | VERIFIED_IN_SCOPE | 12 symlink scénářů + 4 file/directory kolize s nulovou mutací; scan neinstaluje skilly PASS |
| T050-AC04 | PARTIAL | Na schváleném headu #98 prošlo pět formátových validací a 21 lokálních CLI volání. Audit a testgen příklady mají vlastní kontroly v pytest. Od té doby se změnil kontextový skill a reference testgen. Úplné opakování příkladů a živý hostitel mají NOT_RUN. |
| T050-AC05 | PARTIAL | Český záznam, návod, matice a registr mají dohledatelné doklady. Nezávislé T045 pro přesný sloučený head #98 po doplnění lokálních důkazů udělilo APPROVE komentářem. Formální GitHub schválení účet nemohl přidat. Hostovaný Test má FAILURE/CANCELLED, výsledky testů se z dostupných logů nepodařilo ověřit. [Přesný verdikt a kontroly](https://github.com/p-rum/kgmaker/pull/98#issuecomment-6892872266). |

[Aktuální rozsah a kanonické řádky](changes/186_reconcileInstallationCompletionInventory.md).

Dílčí T050-AC01/02/04/05 ve sloučeném [#243](https://github.com/p-rum/kgmaker/pull/243)
ověřují načtení upravených šablon mimo checkout a zachování vlastních pravidel.
Živé chování hostitelů zůstává NOT_RUN. [Doklad](changes/258_repairTargetAgentQuality.md).

Dílčí kontrola T050-AC04/05 ověřuje místní `query`, přesné ID entity
z uloženého grafu a `impact --entity` se stejným rozsahem. Workspace
ověření používá ID z JSON odpovědi. T050-S02 zůstává `PARTIAL` a živí
hostitelé mají `NOT_RUN`. [Postup](agent-skills.md#id-entity-pro-impact) · [Záznam](changes/281_guideContextSkillEntityLookup.md).

## Aktuální audit dodání — 2026-11-14

T048-S01 / T048-AC01: [119 atomických řádků](production-analysis-progress.md)
odděluje delivery, verification, evidence SHA, zdroje/testy, PR, omezení a další
krok; [change111](changes/111_reconcileDeliveryStatus.md) uvádí kontroly.
Historický stav k 2026-11-15 měl v T003/T004 63 položek se sloučenou prací
a 37 bez ní. T046-S01 až S06 byly MERGED a T047 bylo PLANNED se sdílenými
upstream vlastníky. Úplná produkční acceptance všech variant byla NOT_RUN.
[Dobové testy sloučeného main](changes/119_reconcileJpqlDelivery.md).

[Sladění přijatých výsledků k 5. prosinci 2026](changes/242_reconcileAcceptedImplementationEvidence.md)
doplňuje dílčí důkazy a kanonické řádky instalovaných skillů.

**T047-S01 / T047-R01 a T047-AC01 — MERGED / PARTIAL.** Korpus byl
2026-11-21 sloučen do `main` jako `b3bbba43304f499f96950ea4ecc2a2467919e616`.
Na přesném headu prošlo 135 testů se skutečnými K1/K2, TypeScriptem a offline
Gradle. Výběr na sloučeném stromu má 7 PASS a stejný očekávaný strict XFAIL
pro T047-S02. Merge pokrývá dodání reprodukčního korpusu. Inkrementální
přepočet důkazů závislých na těle, scénáře Windows a celá matice §7
zůstávají otevřené. [Doklad integrace](changes/161_recordMutationCorpusMerge.md) · [#121](https://github.com/p-rum/kgmaker/pull/121)

Historie kandidátů #121 do merge 2026-11-21:

Lokální pokračování nad draftem `6333c0a` ověřuje odlišné identity stejného
Kotlin FQN v obou repo a shodný SOURCE_ONLY graf po přesunu workspace.
Přenos z draftu `a20cfa1` na `main` `4011825` již ověřil tyto scénáře.
SOURCE_ONLY mezistavy, Kotlin K1/K2 cold add, změna signatury bez přesměrování
nekompatibilního volání, statický Kafka match a jeho
zamezení při změně topicu, Kotlin DTO → OpenAPI → typovaný TS klient → JSX a
zneplatnění generation provenance při současné změně verze a hashe kontraktu.
Varianta s reálným JVM
`release_mapping` ověřuje přesný `supplies_classpath` a odmítá chybný selektor
i zastaralý JAR. SOURCE_ONLY varianta bez manifestu zůstává PARTIAL. Strict XFAIL eviduje identitu závislou
na řádku pro T047-S02. Přesné testy a rozsah viz [change137](changes/137_prepareIncrementalMutationOracle.md).
Lokální pokračování nad draftem `547ad67` přidává samostatný cold K1/K2 test.
Po odstranění `Renamed.kt` přejde volání v bajtově shodném `Caller.kt` na
`UNRESOLVED` a kontrolní volání do `Added.kt` zůstane rozlišené.
Přenos na `main` `024334a` zachovává přesný test i ruční oracle.
Přenos na `main` `34591e2` přidává cílené offline porovnání K1 a K2 po změně
pouze těla `score(Int)`. Nový kontext váže stejný `Caller.kt` na přesné dvě
signatury bez publikace grafu. Otevřené zůstávají inkrementální přepočet
body-dependent důkazů, scénáře Windows a úplná matice §7.
[Ověření a omezení](changes/137_prepareIncrementalMutationOracle.md).

T047-S02 / T047-R02 a T047-AC02 — `MERGED / PARTIAL` po
[#150](https://github.com/p-rum/kgmaker/pull/150) jako
`9f07bf742a85204760b61bbaf1ae4c360437ead9`.
Skutečné K1 a K2 dokládají logické klíče přetížení `score(Int)` a
`score(String)` s neměnným klíčem a novým ID výskytu po komentáři. Výslovně
vybrané produkční a testovací source sety a různé repozitáře mají vlastní
klíče. Kontroly vyžadují úplný zachycený výběr Kotlin souborů a ověřují
strukturované členství deklarace i při shodném textovém označení dvou source setů.
Přechod z předchozí inspekce na raw workspace po #145 i jeho opakované načtení
ověřily oba workery s neměnným logickým klíčem.
Doklad deklarace po kontrole kolizí zahrnuje i stejnojmenné zdrojové protějšky
bez doložitelného JVM symbolu. Při neznámém vstupním typu protějšku se klíč
zadrží pro stejné jméno a package. Kafka katalog při repo aliasu používá
stejnou kvalifikaci jako snímek workspace.
Po přenosu na `5809e849` prošlo 106 cílených testů se skutečnými K1 a K2
bez přeskočení včetně raw JVM, workspace, cache a Kafka katalogu.
Následující přenos na `b04d064a` zachoval compiler zdroje. Pět cílených
testů porovnalo otisky sešitů a čtení grafů v1–v3, nový nativní běh je
pro tuto revizi NOT_RUN. Přenos na `3a6b97fc` převzal T055, zachoval stejné
compiler zdroje a ověřil 12 cílených případů instalace, migrace a čtení
starších grafů.
Pokud skener hlásí `SOURCE_NOT_ANALYZED` u vybraného souboru Kotlinu,
chybí důkaz úplnosti source setu. Přímá inspekce, offline čtení a opakované
načtení workspace v takovém případě zadrží volitelný klíč. Ostatní platné
compiler údaje a klíče v jiném repozitáři nebo source setu zůstávají dostupné.
Po přenosu na `61cd97d9` prošlo 57 cílených testů se skutečnými K1, K2
a Javacem bez přeskočení. Po sloučení prošlo 29 testů s připnutými K1 a K2
bez přeskočení. Další signatury, TypeScript, Windows a explicitní legacy
reindex zůstávají nedoložené.

An isolated Linux Cloud regression on `3eee721a` covered the T047-AC02
deletion of an unrelated preceding Kotlin declaration. Pinned K1 and K2
each retained the target's logical key and the unchanged caller binding.
T047-AC02 remains `PARTIAL`. [Evidence](changes/346_verifyKotlinIdentityAfterDeletion.md).

Podporované signatury, nejednoznačné deklarace, grafy v1–v3 a zbývající
rozsah popisuje [záznam ověření](changes/166_addKotlinLogicalSymbolKeys.md) ·
[Sloučení a ověření](changes/174_reconcileMergedDelivery.md#t047-s02-t047-r02-a-t047-ac02).

Historické VERIFIED_IN_SCOPE/CI_PENDING/review pending řádky níže zachovávají
původní SHA a výsledky. Již proběhlý merge není čekající gate: T020 PR87,
T014/16/17/18/19 PR80–84, T030/31/32/33 PR75/77/78/79, W05 PR71,
W07 PR76 a W08 PR64 jsou MERGED. Nepřenáší se tím PASS na nový kód.
T045 revize2 dovoluje merge bez GH CI při splnění ostatních povinných kontrol;
staré billing-only blokace níže jsou historické, konkrétní chyba zůstává blokující.

T048-S02 / T046-S01, aktualizováno 2026-11-11: head
`3083215800515e81425d4824c7db5cef0fe1ef10` byl po exact-pair review sloučen
jako `25176ad8f63e3666a051dab9c9216f50adfd6ed3`. Cíleně 83 passed a 7
subtests; full 1602 passed, 1055 skipped a 29 subtests; [záznam 56](changes/56_addDeliveryReferences.md).
Stav MERGED, Python VERIFIED_IN_SCOPE; nepřipravené toolchainy NOT_RUN/SKIP.

T048-S02 / T046-S02, aktualizováno 2026-11-11: integrace merge commitu
S01 `25176ad8f63e3666a051dab9c9216f50adfd6ed3` — po opravách review cíleně
91 passed a 23 subtests; full 1610 passed, 1055 skipped a 45 subtests;
[záznam](changes/57_addArtifactTemplates.md).
Head `351a661641b8a8f619b389c20a7cf32641c23f5a` byl po exact-pair review
sloučen jako `8aae58c0ca280c13ce19ccb6a7c4e3cd46005f10`. Stav MERGED;
Python VERIFIED_IN_SCOPE, nepřipravené toolchainy NOT_RUN/SKIP.

T048-S02 / T046-S03, aktualizováno 2026-11-11: integrace sloučeného S02 —
106 passed, 37 subtests; full 1625 passed, 1055 skipped a 59 subtests;
[záznam](changes/58_addExistingFunctionTests.md). Python VERIFIED_IN_SCOPE;
head `1b7ce435c53a2dca0168997549f0dd587b331d6c` byl po exact-pair
review sloučen jako `f000e3d5eb898031af15785bd1b80427c149ec4c`. Stav MERGED;
širší toolchain NOT_RUN/SKIP.

T048-S02 / T046-S04, aktualizováno 2026-11-12: integrace sloučeného S03 —
111 passed, 45 subtests; full 1630 passed, 1055 skipped a 67 subtests;
[záznam](changes/59_verifySyntheticTestData.md). Python VERIFIED_IN_SCOPE;
head `301bfb9f514c45176f119533303a5c1b1a435d05` byl po exact-pair
review sloučen jako `306cb83105751a7848b9efb4ba8c801e551353df`. Stav MERGED;
širší toolchain NOT_RUN/SKIP.

T048-S02 / T046-S05, aktualizováno 2026-11-12: integrace sloučeného S04 —
114 passed, 49 subtests; full 1633 passed, 1055 skipped a 71 subtests;
[záznam](changes/60_enforceOptionalLocalApprovals.md). Python VERIFIED_IN_SCOPE;
head `bdedb6cc0e4f48a4e19357458a375fe3e04a72d9`
byl po opravě dokumentačního nálezu a exact-pair re-review sloučen jako
`6dffe5e39fb847e5552f38e67b957e4b51b20bed`. Stav MERGED; širší
toolchain NOT_RUN/SKIP.

T048-S02 / T046-S06, aktualizováno 2026-11-12: integrace sloučeného S05 —
309 passed, 10 skipped a 67 subtests; full 1635 passed, 1055 skipped a 76
subtests; [záznam](changes/61_integrateDeliveryWorkflow.md). Python
VERIFIED_IN_SCOPE; head `65e6a3bbe7246ef7d3caac4d0f956cd6d3f81de5` byl po
exact-pair review sloučen jako `9bcf91db1d1349241f7e1f7114f74c0331c25802`.
Stav MERGED; širší toolchain NOT_RUN/SKIP. [Post-merge
srovnání](changes/113_reconcileT046DeliverySummary.md).

## T003-S05-W04 — Spring proxy a async semantics — MERGED / VERIFIED_IN_SCOPE

PR [#95](https://github.com/p-rum/kgmaker/pull/95), první přesně publikovaný
implementační head `d310122e757e881875eb4d498c968af4fe91434d`. Review původního
headu `cbe4a0e42ed97a51ac1c11c980f91d4c5b92fb4d` našlo dva P1; FIELD receiver
provenance a synchronní Async self-call jsou opravené v implementačním headu
`276886c55f16cf09746970342cb2b80ab814745d`.
CI původního i opravného headu je administrativní NOT_RUN (`steps=null`, bez logů).
Druhé review `PRR_kwDOUyD9Wc8AAAABYBNa9Q` na `0de66dde234d7725d06073ed81095c3abca18556`
našlo neprokázanou injection obyčejného pole a falešný same-owner self-call; obě
opravy prošly čistým exact-pair review na finálním headu
`44af09d36b69589fee882d017d22f07bdc2e3216` a PR byl sloučen jako
`39eb46ba283e526d9748e80e2572f28b4f4348ed`.

| ID | Stav | Přímá evidence |
|---|---|---|
| T003-S05-W04-AC01 | LOCAL_VERIFIED_IN_SCOPE | `tests/test_spring_proxy_async.py::test_jdk_proxy_async_event_and_self_invocation_are_bounded`, `test_cglib_path_requires_interceptable_concrete_method`, `test_process_stops_at_async_boundary_without_claiming_execution` a `test_process_expands_async_self_invocation_synchronously`: advice jen přes bounded `may_*` proxy path, self-call synchronní bypass, pouze proxied Async continuation oddělená a execution NOT_OBSERVED |
| T003-S05-W04-AC02 | LOCAL_VERIFIED_IN_SCOPE | `SPRING_RULE_VERSION=annotation-source-v9-proxy-provenance`; `test_legacy_spring_rules_remain_readable_but_require_reinspection` zahrnuje v8, graph/store schema v1/v2/v3 zůstává beze změny a framework výsledek prochází round-trip validací |
| T003-S05-W04-AC03 | LOCAL_VERIFIED_IN_SCOPE | `test_aspectj_declaration_without_weaving_proof_stays_unknown`, `test_ambiguous_interface_injection_never_creates_stronger_proxy_evidence`, `test_local_or_non_injected_field_never_reuses_injected_proxy_evidence`, `test_same_owner_parameter_receiver_is_not_self_invocation` a incompatible JDK/CGLIB receiver assertions nevytvářejí `may_apply_advice`; lokalizují UNKNOWN důvod |
| T003-S05-W04-AC04 | LOCAL_VERIFIED_IN_SCOPE / TOOLCHAIN_SKIP | `test_actual_javac_proxy_async_event_fixture` má JDK/CGLIB, Async a EventListener parametry, ale bez připraveného JVM workeru je lokálně explicitní SKIP, nikoli PASS; [change114](changes/114_modelSpringProxyAsyncSemantics.md), README a compiler-inspection uvádějí tuto hranici; T003-S05 zůstává PARTIAL |

### Opravná Spring fixture v #124, 2026-11-20

T003-S05-W04-AC01/AC03/AC04 a T003-AC05. Dílčí oprava [#124](https://github.com/p-rum/kgmaker/pull/124) je sloučena
v [#127](https://github.com/p-rum/kgmaker/pull/127). Skutečný Javac v `test_ac05_spring_profiles_conditions_qualifier_primary_and_short_name_guard`
na base `8ff2529` před opravou nedoložil `Consumer.gateway`. Po opravě
prošlo všech 15 testů v `tests/test_compiler_workers.py` bez SKIP.
Kladná pole mají kanonické `@Autowired` a negativní případy ověřují chybějící
anotaci i samotné `@Qualifier`. Oprava se týká této fixture. Nadřazená
acceptance proxy/Async a aplikační runtime mají vlastní důkazy.
[Postup, kontroly a otevřená merge brána](changes/139_validateCanonicalInjectionFixture.md).

## T003-S06-W05 — rozšířená JPQL/HQL gramatika — MERGED / LOCAL_VERIFIED_IN_SCOPE

PR [#97](https://github.com/p-rum/kgmaker/pull/97) je MERGED jako `2bebab00c2ca368e3e5a6a4d7daa47fce2addcea`.
Aktuální post-merge full a korekci base ověření dokládá [change119](changes/119_reconcileJpqlDelivery.md).
Historický první implementační head
`1f6f0a9ee63d77d5abb853dd6db057d5b0d15da9`, tree
`fbc521331a7a68a94768d636f52552917008bfba`; historický publikovaný stav. Review opravy z 2026-11-15 byly po výslovném souhlasu uživatele publikovány
v checkpointu `7369e2d`; produkční parser beze změn vůči `1dcf9ff` má
code review bez nálezu. Opravené test/build vstupy mají samostatný aktuální receipt.
Po uživatelem vyžádané opravě fixture a toolchain prostředí má aktuální
full receipt nulový FAIL/ERROR; původní branch evidence níže je odlišná od post-merge main receipt v change119.

| ID | Stav | Přímá evidence |
|---|---|---|
| T003-S06-W05-AC01 | LOCAL_VERIFIED_IN_SCOPE | `tests/test_jpql_hql_grammar.py::test_bounded_jpql_hql_joins_subqueries_dml_and_constructor_projection`: exact compiler-owned root/join/subquery reads, bulk update/delete, DTO constructor a clause-specific path edges; `partialLateral` je PARTIAL s query locatorem |
| T003-S06-W05-AC02 | LOCAL_VERIFIED_IN_SCOPE | `JPA_RULE_VERSION=annotation-source-v8-jpql-hql-grammar`; `test_legacy_jpa_rules_remain_readable_but_require_reinspection` pokrývá v6/v7, graph/store v1/v2/v3 zůstává beze změny a stávající realm/schema suite prochází |
| T003-S06-W05-AC03 | LOCAL_VERIFIED_IN_SCOPE | `test_partial_invalid_and_ambiguous_queries_never_publish_stronger_evidence` plus bounded invalid-clause regressions: malformed/incomplete query, unknown path, duplicate entity, undeclared alias a trailing token nevytvářejí silnější evidence; vstupní graph se nemutuje |
| T003-S06-W05-AC04 | PARTIAL | Finální corpus 42 PASS /0 SKIP včetně actual-javac; T015 actual 1 PASS; širší JPA 130 PASS /32 SKIP. Historický branch full na ff31433: 2264 PASS /481 SKIP /0 FAIL /0 ERROR. Předchozí šest FAIL/41 ERROR odstraněno opravou integračních fixture a přípravou pinned toolchainů. Aktuální merged-main full na 2bebab00: 2318 PASS /481 SKIP /0 FAIL /0 ERROR; viz change119 a korekce v PR97. [Change116](changes/116_parseExtendedJpqlHql.md); T003-S06 zůstává PARTIAL |

## Historická acceptance podle uvedených checkpointů


## T003-S06-W01 — Kotlin JPA use-site a access

| ID | Stav | Přímá evidence |
|---|---|---|
| T003-S06-W01-AC01 | VERIFIED_IN_SCOPE | `tests/test_k2_backend.py::test_k2_jpa_use_site_access_and_ambiguity_are_compiler_attributed`: actual K2 `@field:EmbeddedId`, `@get:Id`, explicit PROPERTY and implicit FIELD, actual dual-site ambiguity, mismatched explicit FIELD, aliased canonical-package/subpackage namespace negatives, nested `@AttributeOverride`, class literal, and embeddable access across unique FIELD, explicit PROPERTY and mixed containers |
| T003-S06-W01-AC02 | VERIFIED_IN_SCOPE | Additive annotation metadata reuses graph schema v3, existing `orm_attribute`/`orm_embeddable` IDs and JPA rules `annotation-source-v4`; existing Java JPA fixture remains unchanged |
| T003-S06-W01-AC03 | VERIFIED_IN_SCOPE | Same K2 fixture proves unknown/mismatched placement creates no persistent attribute; unresolved explicit `@Table`/`@Column` does not emit physical defaults even with matching schema; unresolved `@Access` and unproven/mixed embeddable inheritance remain UNKNOWN; `tests/test_k2_backend.py::test_k2_store_refresh_is_offline_and_strict_failure_preserves_graph` covers strict failure without replacing the last graph |
| T003-S06-W01-AC04 | VERIFIED_IN_SCOPE | `docs/production-analysis-progress.md`, README, `docs/compiler-inspection.md`, this matrix, and [change note 43](changes/43_kotlinJpaUseSiteAccess.md); T003-S06 remains PARTIAL |
## T003-S08-W03 — bounded callbacks — LOCAL_VERIFIED_IN_SCOPE / CI_PENDING

| ID | Stav | Evidence |
|---|---|---|
| T003-S08-W03-AC01 | LOCAL_VERIFIED_IN_SCOPE | Actual `test_typescript_callbacks.py`: nested barrel generic API, overloads, named/inline binding, mutable/union/any distinctions |
| T003-S08-W03-AC02 | LOCAL_VERIFIED_IN_SCOPE | Existing protocol1/schema model reused; v3 candidate roundtrip/offline navigation, W01/provider34PASS, canonical owner/repo variants |
| T003-S08-W03-AC03 | LOCAL_VERIFIED_IN_SCOPE | Candidate-only open-world dispatch and union bindings, explicit local limit PARTIAL, corrupted candidate preserves store |
| T003-S08-W03-AC04 | LOCAL_VERIFIED_IN_SCOPE / CI_PENDING | [Note53](changes/53_resolveBoundedTypeScriptCallbacks.md) and [guide](typescript-callbacks.md) uvádějí actual15PASS/full582PASS10SKIP, overload navigation PARTIAL a pending CI billing |


## T003-S06-W02 — zděděné persistence atributy

| ID | Stav | Přímá evidence |
|---|---|---|
| T003-S06-W02-AC01 | VERIFIED_IN_SCOPE | K2 and Javac fixtures prove chain ownership, FIELD/PROPERTY IDs, overrides, and inheritance table selection; `CompilerWorkerTests.test_repository_generic_uses_exact_entity_owner_for_same_simple_names` proves derived and explicit JPQL entity/return bindings retain exact owners and do not guess missing or generic return types |
| T003-S06-W02-AC02 | VERIFIED_IN_SCOPE | Additive `orm_attribute` metadata and `inherits_attribute` reuse graph schema v3; `test_existing_graph_loader_is_unchanged` accepts store schemas v1/v2/v3; no migration is needed |
| T003-S06-W02-AC03 | VERIFIED_IN_SCOPE | K2 fixture rejects a foreign same-simple-name base and unresolved override without fallback; actual Javac repository regression leaves foreign derived predicates, ambiguous JPQL, missing indexed qualified returns, and generic `T` returns unresolved, while descriptor-proven return types bind only to exact owners; W01 strict-refresh fixture proves last-valid graph preservation |
| T003-S06-W02-AC04 | VERIFIED_IN_SCOPE | README, compiler capability documentation, this matrix and [change note49](changes/49_projectJpaInheritedAttributes.md) document exact K2/Javac fixtures and partial boundaries; T003-S06 remains PARTIAL |

## T003-S06-W03 — ORM XML overrides

| ID | Stav | Přímá evidence |
|---|---|---|
| T003-S06-W03-AC01 | VERIFIED_IN_SCOPE | `tests/test_orm_xml_overrides.py`: actual Javac entity fixture proves selected persistence-unit mapping-file order, XML table/column precedence, XML path/SHA/persistence-unit/order evidence, annotation fallback for untouched partial mappings, and owner-isolated shared mapped-superclass columns |
| T003-S06-W03-AC02 | VERIFIED_IN_SCOPE | Same fixture proves standard nested `xml-mapping-metadata-complete` and `persistence-unit-defaults/access`, annotation suppression, XML-only field mapping, mapped-superclass inherited projection and `exclude-unlisted-classes`; XML freshness replay binds selected paths, content and target identities |
| T003-S06-W03-AC03 | VERIFIED_IN_SCOPE | Same fixture covers invalid class reference with strict last-valid-store preservation, namespace reset, unsupported encoding, bounded input, UTF-8/UTF-16 DTD/entity rejection, unsupported mapping constructs and offline stale replay for changed/appeared/deleted/retargeted inputs; unsupported targets remain UNKNOWN without annotation physical fallback. Python 3.12/3.13 regressions cover looped, out-of-root and dangling XML inputs. [Test evidence](changes/153_classifyLoopedJpaXmlInputs.md). |
| T003-S06-W03-AC04 | VERIFIED_IN_SCOPE | README, compiler capability documentation, this matrix and [change note65](changes/65_ormXmlOverrides.md) state source precedence, provenance and unsupported boundaries; graph/store schema v3 is unchanged and T003-S06 remains PARTIAL |
## T003-S08-W02 — selected config freshness — LOCAL_VERIFIED_IN_SCOPE / CI_PENDING

| ID | Stav | Evidence |
|---|---|---|
| T003-S08-W02-AC01 | LOCAL_VERIFIED_IN_SCOPE | `test_tsconfig_freshness.py`: actual effective extends/paths/exclude, selected A/B freshness, positive/negative/discovery/lockfile changes |
| T003-S08-W02-AC02 | LOCAL_VERIFIED_IN_SCOPE | Graph v1/v2/v3 capture roundtrip, conservative legacy fallback a stable selector replacement; protocol1 |
| T003-S08-W02-AC03 | LOCAL_VERIFIED_IN_SCOPE | Mixed preflight/analysis, malformed/future capture před IO, unavailable helper před procesem, hash-bound helper a zachování store |
| T003-S08-W02-AC04 | LOCAL_VERIFIED_IN_SCOPE / CI_PENDING | [Note45](changes/45_scopeTypeScriptConfigFreshness.md) a [freshness guide](typescript-freshness.md) uvádějí final70PASS focus a567PASS/10SKIP full; CI billing/quota stále blokuje merge acceptance |


## T003-S08-W01 — project references

| ID | Stav | Přímý test / podporovaná matice |
|---|---|---|
| T003-S08-W01-AC01 | VERIFIED_IN_SCOPE | `test_solution_programs_resolve_exact_source_project_identities_without_outputs`, `test_source_redirect_does_not_resolve_against_stale_emitted_declaration`: skutečný TS 5.7.3 / Node 24.19.0; missing/cycle/outside reference je lokalizovaná chyba |
| T003-S08-W01-AC02 | VERIFIED_IN_SCOPE | `test_graph_loader_legacy_versions_remain_accepted`; původní single-project worker regression tests; additive project_graph v1, graph/store/protocol beze změny |
| T003-S08-W01-AC03 | VERIFIED_IN_SCOPE | `test_invalid_reference_graph_is_localized_and_does_not_replace_store`, `test_overlapping_projects_do_not_arbitrarily_choose_symbol_owner`, `test_transitive_project_edit_invalidates_stored_compiler_layer_offline`: žádné falešné rozlišení, žádný zápis na chybě |
| T003-S08-W01-AC04 | VERIFIED_IN_SCOPE | [change note 36](changes/36_resolveTypeScriptProjectReferences.md), [stavová matice](production-analysis-progress.md); celý S08/AC08 nadále PARTIAL |

Review opravy W01: `test_consumer_options_do_not_fork_owner_declaration_or_lose_its_cfg`
ověřuje owner TypeChecker identity, owner CFG a argument parameter při rozdílném
`strictNullChecks`; `test_disabled_source_redirect_rejects_stale_declaration_without_store_mutation`
odmítá stale `.d.ts` přes vypnuté source redirects. Finální integrovaná strict sada
nad main `3503309`: **302 PASS / 7 SKIP**, vlastní worker v2; celý T003-AC08 zůstává PARTIAL.

Další W01 integration regrese: `test_new_alias_dependency_after_preflight_cannot_replace_last_graph`
odmítá změnu úplného compiler input setu mezi fázemi bez store mutace;
`test_legacy_typescript_selection_is_replaced_without_duplicate_contexts`
ověřuje skutečné worker snapshoty pro původní klíč, chybějící klíč a dočasný
K2-era TS digest. W02 config-scoped freshness má samostatný stav výše; W03
callback/generic rozsah zůstává samostatný nedokončený úkol.

## T003-S11-W03 — Windows user-space VERIFIED_IN_SCOPE

| Kritérium | Stav | Evidence |
|---|---|---|
| T003-S11-W03-AC01 | VERIFIED_IN_SCOPE_WINDOWS | Skutečný restricted-user core/Java/K1 Kotlin/TS installed wheel smoke; Windows Server2025/Python3.12.10/JDK21.0.6/Kotlin2.1.10/Node24.19.0/TS5.7.3; paths s mezerami |
| T003-S11-W03-AC02 | VERIFIED_IN_SCOPE_WINDOWS | Protocol1 a graph/store v1/v2/v3 beze změny; installed scan/save/load a T005 legacy loader/model sada prošly také na Windows |
| T003-S11-W03-AC03 | VERIFIED_IN_SCOPE_WINDOWS | Source-only/no-process, missing/ambiguous distribution a JRE/JDK17 negatives; timeout/cancel inherited pipes, thread/stream cleanup a zachování posledního grafu; Windows BUILD_EXECUTE je explicitní unsupported před procesem/zápisem |
| T003-S11-W03-AC04 | VERIFIED_IN_SCOPE | [Note40](changes/40_supportWindowsUserInstall.md), [Windows guide](windows-install.md), skutečný [run40351407076/job121672139333](https://github.com/p-rum/kgmaker/actions/runs/40351407076/job/121672139333): 43 PASS / 2 SKIP, 50.23s; K2 Windows a celý T003-S11 nejsou dokončené |

Historická evidence platí pro `d311231ed4e199ee0c19d9d5037ccfcdcdce199b`.
Dva SKIP odpovídají POSIX-only setup fault testu a nepřipravenému K2 workeru.
Deklarované Windows workery prošly. [Původní záznam](changes/40_supportWindowsUserInstall.md)

Aktualizace 2026-11-21 pro AC01 a AC04. Skutečný Windows job
`136921503216` měl 44 PASS / 1 SKIP / 1 FAIL. Selhal K2 test při host
preflightu před spuštěním instalovaného K2 workeru. Oprava omezuje smoke
na deklarovaný rozsah core, Java, K1 a TypeScript. Opravený head `0329c5d`
prošel skutečným omezeným tokenem Windows. Výsledky 44 PASS / 1 SKIP /
1 DESELECTED potvrzují běh právě v tomto rozsahu.
[Job](https://github.com/p-rum/kgmaker/actions/runs/44929074862/job/136921503216),
[opravený job](https://github.com/p-rum/kgmaker/actions/runs/44930369173/job/136925458350),
[záznam opravy](changes/155_scopeWindowsWorkerSmoke.md)

## T003-S11-W02 — distribuce build exporterů

| ID | Stav | Přímá evidence |
|---|---|---|
| T003-S11-W02-AC01 | VERIFIED_IN_SCOPE | `test_installed_exporters_run_real_builds_outside_checkout` (Maven/Gradle), descriptor hash/protocol negative tests; Linux/Python3.12/JDK21. Na revizích `adca103` a `1841553` prošly obě povinné varianty na Linuxu s CPythonem 3.12, Temurinem 21.0.6, Mavenem 3.9.9 a Gradle 8.12.1. Lokální offline Maven na `fd8d5e9` měl 1 PASS / 0 SKIP, exit 0. [Běh po #182](https://github.com/p-rum/kgmaker/actions/runs/45916224478/job/140235979755) · [běh po #184](https://github.com/p-rum/kgmaker/actions/runs/45920787123/job/140250770614) |
| T003-S11-W02-AC02 | VERIFIED_IN_SCOPE | Aditivní `exporter_contract`, původní BuildPlan/BuildManifest v1 a graph v1/v2/v3; existující build-runner regrese |
| T003-S11-W02-AC03 | VERIFIED_IN_SCOPE | `test_invalid_distribution_fails_before_process_or_store_mutation`, `test_changed_distribution_manifest_invalidates_existing_plan`, `test_output_protocol_mismatch_does_not_publish_manifest_or_graph` |
| T003-S11-W02-AC04 | VERIFIED_IN_SCOPE | [Change note37](changes/37_packageBuildExporters.md) uvádí skutečné běhy i zbývající release gates; T003-S11 zůstává PARTIAL |

## Doplnění T003-S11-W01 (2026-10-26)

| ID | Stav | Podporovaný rozsah a přímá evidence | Běh |
|---|---|---|---|
| T003-S11-W01-AC01 | VERIFIED_IN_SCOPE | `test_worker_install.py`: skutečné sdist/wheel → offline venv mimo checkout, JVM/TS compiler analýza; SOURCE_ONLY bez JDK/Node a child procesů; explicitní/env/resource precedence | 7 PASS, Python 3.12/Linux |
| T003-S11-W01-AC02 | VERIFIED_IN_SCOPE | Stejný graph/store/protocol; instalovaný scan/save/load, existující store a compiler regression tests | Bez schema migrace |
| T003-S11-W01-AC03 | VERIFIED_IN_SCOPE | Missing distribution a ambiguous JVM JAR nevyvolají proces ani nepřepíší poslední graf; žádný automatický fallback explicitní volby | 7 PASS |
| T003-S11-W01-AC04 | VERIFIED_IN_SCOPE | [Stavová matice](production-analysis-progress.md) a [change note 30](changes/30_packageWorkerResources.md) uvádějí konkrétní běhy a omezení | T003-AC11 nadále PARTIAL |

## T005 — model high-level pohledu

| Acceptance | Stav | Přímý test | Výsledek |
|---|---|---|---|
| T005-AC01 deterministická serializace | PASS | `tests/test_t005_add_view_model.py::test_permuted_inputs_have_byte_identical_canonical_json` | cílený běh |
| T005-AC02 endpoint/evidence validace | PASS | `test_unknown_version_and_dangling_endpoint_or_evidence_are_rejected` | cílený běh |
| T005-AC03 graph v1/v2/v3 kompatibilita | PASS | `test_existing_graph_loader_still_accepts_legacy_schema_versions` | cílený běh |
| T005-AC04 invalidní vstup bez mutace | PASS | `test_duplicate_node_id_has_structured_validation_error` | cílený běh |
| T005-AC05 zachování scope, kontextu, evidence a unresolved coverage | PASS | `test_scope_context_and_evidence_kind_are_preserved_without_upgrade`; `test_complete_coverage_cannot_hide_unresolved_edges` | cílený běh |
| T005-AC06 dokumentace a change note | PASS | `docs/changes/11_addViewModel.md` | PR #11 sloučen do main; finální integrované ověření je v change note |

## T007 — explicitní vlastnictví služeb

| Acceptance | Stav | Přímý test | Výsledek |
|---|---|---|---|
| T007-AC01 dvě explicitní služby, shared library bez vlastníka | PASS | `tests/test_t007_define_service_ownership.py::test_ac01_two_declared_services_and_shared_library_is_unassigned` | finální cílená a regresní sada 45 PASS |
| T007-AC02 překryv roots/module mapping | PASS | `tests/test_t007_define_service_ownership.py::test_ac02_overlapping_roots_and_module_mapping_remain_ambiguous` | finální cílená a regresní sada 45 PASS |
| T007-AC03 legacy workspace a service IDs | PASS | `tests/test_t007_define_service_ownership.py::test_ac03_legacy_manifest_without_ownership_preserves_service_identity` | finální cílená a regresní sada 45 PASS |
| T007-AC04 invalidní manifest bez mutace | PASS | `tests/test_t007_define_service_ownership.py::test_ac04_invalid_ownership_is_rejected_without_manifest_mutation`; duplicate identity regression | finální cílená a regresní sada 45 PASS |
| T007-AC05 kontext a nepovýšení evidence | PASS | `tests/test_t007_define_service_ownership.py::test_ac05_resolution_preserves_selected_context_and_never_guesses`; foreign repo context and qualified path regressions | finální cílená a regresní sada 45 PASS |
| T007-AC06 dokumentace a change note | PASS | README, architecture, status a tento inventář; `docs/changes/33_defineServiceOwnership.md` | `kgmaker check` PASS; `git diff --check` PASS |

## T008 — inventář služeb a externích systémů

| Acceptance | Stav | Přímý test | Výsledek |
|---|---|---|---|
| T008-AC01 production inventory uses explicit owners, excludes fixture/shared library and accidental beans | PASS | `test_ac01_inventory_includes_declared_production_service_not_fixture_or_random_beans`; `test_unknown_scope_does_not_enter_production_inventory` | T008 focused suite |
| T008-AC02 missing external checkout preserves declaration without internal endpoints | PASS | `test_ac02_missing_external_checkout_keeps_declared_system_unknown_without_endpoints` | external implementation and endpoints remain UNKNOWN |
| T008-AC03 display-label changes preserve stable service ID | PASS | `test_ac03_stable_service_identity_is_independent_of_display_label` | T008 focused suite |
| T008-AC04 invalid snapshot leaves inputs and checkout unchanged | PASS | `test_ac04_invalid_snapshot_fails_without_mutating_workspace_or_graph` | compares manifest, source file, workspace and graph bytes/state |
| T008-AC05 scope, selected context, evidence and unresolved boundaries are preserved | PASS | `test_ac05_context_and_provenance_are_preserved_and_not_upgraded`; `test_source_only_context_remains_partial_and_reports_unknown_module_coverage`; `test_actual_workspace_source_only_snapshot_projects_declared_root_without_module`; `test_actual_source_only_snapshot_separates_production_and_test_within_repo`; `test_ambiguous_compiler_variants_remain_unknown_until_explicitly_selected`; `test_workspace_alias_requalifies_default_local_compiler_context` | actual snapshot root ownership and same-repository scope separation, T006 selection, SOURCE_ONLY partial status and repo alias behavior retained |
| T008-AC06 implementation, tests, documentation and Czech change note | PASS | README, architecture, this inventory and `docs/changes/41_projectServiceInventory.md` | focused and integrated results are recorded in the change note |

Dílčí regrese T008-AC05 a T008-AC08 doplňuje
`test_repo_wide_source_coverage_distinguishes_disjoint_and_overlapping_owners`
a `test_repo_wide_source_coverage_keeps_independent_compiler_modules_selected`.
Na přípravném stromu `d167a28fefa1921d42f646d323bdac11fef5a47f` má sada
T006/T007/T008/T010/T016 108 PASS / 0 SKIP, raw exit 0. Produkční kořeny
mají samostatné vlastnictví, `SOURCE_ONLY` pokrytí zůstává `PARTIAL` a
modulové pokrytí `UNKNOWN`. Konflikt u stejného souboru zůstává `AMBIGUOUS`.
Jednoznačné aktuální kontexty prošly s explicitními piny i bez nich.
[#204](https://github.com/p-rum/kgmaker/pull/204) je sloučeno jako `a09ff98c408ecf499fe36ff00b98814ffa45425a`. Přímo na merge prošlo 121 cílených testů bez přeskočení a samostatný nativní HTTP scénář, oba běhy raw exit 0. [Doklad sloučení #204](changes/223_recordMergedEvidence.md).

## T009 — propagace evidence a coverage

| Acceptance | Stav | Přímý test / kontrakt |
|---|---|---|
| T009-AC01 evidence kind is not upgraded; legacy defaults remain unresolved/unknown | PASS | `tests/test_t009_propagate_view_evidence.py::test_ac01_syntax_candidate_stays_syntax_candidate_and_legacy_defaults_do_not_upgrade`; `tests/test_t005_add_view_model.py::test_t009_additive_fields_validate_against_public_view_schema` |
| T009-AC02 mixed support, contradiction and unknown refs remain visible; incomplete work stays PARTIAL | PASS | `test_ac02_mixed_evidence_retains_support_conflict_unknown_refs_and_diagnostics`; `test_explicit_unknown_polarity_cannot_be_relabelled_by_view_or_aggregation` |
| T009-AC03 empty unanalysed input is UNKNOWN with zero counts | PASS | `tests/test_t009_propagate_view_evidence.py::test_ac03_empty_unanalyzed_input_is_unknown_with_zero_counts` |
| T009-AC04 invalid inputs leave caller data unchanged | PASS | `test_ac04_invalid_claim_does_not_mutate_inputs`; `test_ac04_malformed_scope_inputs_return_structured_errors_without_mutation` |
| T009-AC05 selected scope/context remains isolated and unsupported polarity UNKNOWN | PASS | `test_ac05_scope_context_exclusions_and_invalid_polarity_stay_unknown`; T008 production/test workspace regressions |
| T009-AC06 implementation, test results, docs and bounded upstream limitation are recorded | PARTIAL | README, `docs/architecture.md`, this matrix, status matrix, and [change note 64](changes/64_propagateViewEvidence.md); current targeted72 PASS; final full466 PASS/109 prerequisite SKIP after all independent review guards; earlier455/109 is intermediate |

## T006 — výběr kontextů pro více služeb

| Acceptance | Stav | Přímý test | Výsledek |
|---|---|---|---|
| T006-AC01 dvě služby a různé čerstvé varianty | PASS | `test_two_services_select_distinct_contexts_and_profiles_without_mixing`; `test_t006_selects_nonempty_workspace_contexts_and_real_release_mapping` | cílený běh nad skutečným workspace/compiler snapshotem |
| T006-AC02 nejednoznačný/stale výběr s volbami nebo příkazem | PASS | `test_missing_variant_selection_returns_choices_and_does_not_mutate_graph`; `test_stale_classpath_returns_diagnostic_and_next_command_without_worker`; `test_t006_release_mapping_becomes_stale_when_reported_output_changes` | cílený běh |
| T006-AC03 bez procesu a mutace grafu/store | PASS | `test_selection_reads_current_context_without_process_or_store_mutation` | cílený běh; subprocess zakázán |
| T006-AC04 chybný výběr beze změny vstupu | PASS | `test_invalid_scope_and_module_mismatch_fail_closed_without_input_mutation`; `test_missing_variant_selection_returns_choices_and_does_not_mutate_graph` | cílený běh |
| T006-AC05 evidence, scope a SOURCE_ONLY hranice | PASS | `test_source_only_requires_declared_repo_coverage_and_stays_partial`; `test_t006_release_report_must_match_declaration_and_graph_evidence`; `test_t006_duplicate_release_report_rows_are_ambiguous`; `test_t006_release_report_without_graph_proof_stays_unresolved`; `test_t006_shared_context_does_not_choose_an_arbitrary_service_owner` | cílený běh |
| T006-AC06 dokumentace a výsledky | PARTIAL | `docs/changes/32_selectServiceContexts.md` | implementace, testy a lokální evidence jsou připraveny; samostatný PR a required CI zůstávají NOT_RUN v této větvi |

Datum auditu: 2026-10-15. Autoritativní scénáře jsou v
[T001](tasks/1_featureAnalysis.md) a [T002](tasks/2_buildAwareInspection.md).
`VERIFIED_IN_SCOPE` platí jen pro verzi adaptéru a fixture uvedené v řádku;
`PARTIAL` a `NOT_IMPLEMENTED` nejsou PASS. Společný lokální běh aktuálního
worktree: `python3 -m pytest -q` — **184 passed in 15.93 s**, Python 3.12.

## T001

| ID | Stav | Verze / podporovaný rozsah | Přímá evidence v testech | Běh |
|---|---|---|---|---|
| T001-FA-01 | PARTIAL | `dataflow-1`, lokální explicitní mapping | `test_dataflow.py::test_kotlin_constructor_fields_expression_and_mapping` | 184 PASS |
| T001-FA-02 | VERIFIED_IN_SCOPE | `feature-inventory-4` | `test_feature.py::test_fa02_04_no_automatic_liquidity_or_absence_claim` | 184 PASS |
| T001-FA-03 | PARTIAL | `dataflow-1`, report contract | `test_feature_fixture.py::test_fixture_cli_lifecycle` | 184 PASS |
| T001-FA-04 | VERIFIED_IN_SCOPE | `feature-inventory-4` | `test_feature.py::test_fa02_04_no_automatic_liquidity_or_absence_claim` | 184 PASS |
| T001-FA-05 | VERIFIED_IN_SCOPE | availability proof v1 | `test_data_check.py::test_derivation_cycles_reuse_validator` | 184 PASS |
| T001-FA-06 | VERIFIED_IN_SCOPE | availability proof v1 | `test_feature.py::test_cyclic_derivation_and_document_only_reuse_are_rejected` | 184 PASS |
| T001-FA-07 | VERIFIED_IN_SCOPE | `feature-inventory-4` | `test_feature.py::test_fa07_apply_isolated_and_idempotent` | 184 PASS |
| T001-FA-08 | PARTIAL | `dataflow-1`, Thymeleaf subset, workspace v1 | `test_workspace.py::test_fa46_47_identity_and_cross_repo_impact`; `test_templates.py` | 184 PASS |
| T001-FA-09 | VERIFIED_IN_SCOPE | `dataflow-1` | `test_dataflow.py::test_ambiguous_types_do_not_create_maps` | 184 PASS |
| T001-FA-10 | VERIFIED_IN_SCOPE | feature validator v1 | `test_feature.py::test_fa10_forged_citations_and_no_mutation` | 184 PASS |
| T001-FA-11 | VERIFIED_IN_SCOPE | feature packet v1 | `test_feature.py::test_fa11_packet_and_revision_mismatch` | 184 PASS |
| T001-FA-12 | VERIFIED_IN_SCOPE | feature packet v1 | `test_feature.py::test_fa12_prepare_is_idempotent_and_preserves_candidate` | 184 PASS |
| T001-FA-13 | VERIFIED_IN_SCOPE | content-bound packet v1 | `test_feature.py::test_fa13_uncommitted_changes_and_requirement_invalidate` | 184 PASS |
| T001-FA-14 | NOT_IMPLEMENTED | selective feature conclusion reuse | žádný přímý acceptance test | NOT_RUN |
| T001-FA-15 | NOT_IMPLEMENTED | negative lookup reverse index | žádný přímý acceptance test | NOT_RUN |
| T001-FA-16 | PARTIAL | revise history v1 | `test_feature.py::test_revise_preserves_history_and_accepts_new_answer_file` | 184 PASS |
| T001-FA-17 | PARTIAL | proposal/report v1 | `test_feature_fixture.py::test_fixture_cli_lifecycle` | 184 PASS |
| T001-FA-18 | VERIFIED_IN_SCOPE | bounded inventory/report v1 | `test_feature.py::test_fa18_19_small_budget_produces_incomplete_inventory` | 184 PASS |
| T001-FA-19 | VERIFIED_IN_SCOPE | bounded inventory/report v1 | `test_feature.py::test_fa18_19_small_budget_produces_incomplete_inventory` | 184 PASS |
| T001-FA-20 | PARTIAL | offline Confluence document validation v1 | `test_scanner.py::test_confluence_code_is_truth_and_report_preserves_stale_documentation`; [ověření zachycených pohledů](#offline-confluence-capture-t001-s03) | Historicky 184 PASS, přípravný rozsah níže |
| T001-FA-21 | NOT_IMPLEMENTED | approved methodology authority model | žádný přímý acceptance test | NOT_RUN |
| T001-FA-22 | VERIFIED_IN_SCOPE | `xlsx-offline-1` | `test_workbooks.py::test_fa22_extracts_cells_formula_dependencies_named_ranges_and_cache` | 184 PASS |
| T001-FA-23 | VERIFIED_IN_SCOPE | `xlsx-offline-1` | `test_workbooks.py::test_fa23_reports_shared_indirect_external_and_binary_xls` | 184 PASS |
| T001-FA-24 | NOT_IMPLEMENTED | canonical incremental add/change/delete/rename | žádný full-vs-incremental acceptance test | NOT_RUN |
| T001-FA-25 | VERIFIED_IN_SCOPE | feature lifecycle v1 | `test_feature.py::test_fa25_cli_workflow_without_semantic_packet_or_git` | 184 PASS |
| T001-FA-26 | VERIFIED_IN_SCOPE | optional artifact coverage | `test_feature_fixture.py::test_fixture_cli_lifecycle` | 184 PASS |
| T001-FA-27 | VERIFIED_IN_SCOPE | feature validator v1 | `test_feature.py::test_fa27_dangling_proposal_and_traversal_rejected` | 184 PASS |
| T001-FA-28 | VERIFIED_IN_SCOPE | fake Confluence sync boundary v1 | `test_confluence_sync.py::test_fa28_page_version_change_after_approval_conflicts_without_overwrite` | 184 PASS |
| T001-FA-29 | VERIFIED_IN_SCOPE | fake Confluence sync boundary v1 | `test_confluence_sync.py::test_fa29_payload_change_after_approval_is_rejected_before_adapter_write` | 184 PASS |
| T001-FA-30 | VERIFIED_IN_SCOPE | fake Confluence sync boundary v1 | `test_confluence_sync.py::test_fa30_publish_preserves_owner_content_and_reimport_remains_to_be` | 184 PASS |
| T001-FA-31 | PARTIAL | graph schemas v1/v2/v3 | `test_feature.py::test_fa31_graph_version_compatibility`; `test_production_scope.py::test_bc01_existing_build_scan_and_hook_never_launch_project_tools` | 184 PASS |
| T001-FA-32 | VERIFIED_IN_SCOPE | init templates v1 | `test_feature.py::test_init_preserves_user_analyst_and_junie_files`; `test_init.py` | 184 PASS |
| T001-FA-33 | VERIFIED_IN_SCOPE | report marker v1 | `test_feature.py::test_fa33_report_not_used_as_source_evidence` | 184 PASS |
| T001-FA-34 | VERIFIED_IN_SCOPE | report state v1 | `test_feature.py::test_fa34_processing_complete_with_business_decision_blocked` | 184 PASS |
| T001-FA-35 | VERIFIED_IN_SCOPE | `dataflow-1` | `test_dataflow.py::test_fa35_direction_weakest_link_and_external_boundary` | 184 PASS |
| T001-FA-36 | VERIFIED_IN_SCOPE | `flyway-offline-1` / `postgres-ddl-1` | `test_flyway.py::test_fa36_37_order_lifecycle_and_constraints` | 184 PASS |
| T001-FA-37 | VERIFIED_IN_SCOPE | `flyway-offline-1` / `postgres-ddl-1` | `test_flyway.py::test_fa36_37_order_lifecycle_and_constraints` | 184 PASS |
| T001-FA-38 | VERIFIED_IN_SCOPE | `flyway-offline-1` | `test_flyway.py::test_fa38_repeatables_and_historical_diff` | 184 PASS |
| T001-FA-39 | VERIFIED_IN_SCOPE | `flyway-offline-1` | `test_flyway.py::test_fa39_44_equivalent_versions_but_no_gap_guess` | 184 PASS |
| T001-FA-40 | VERIFIED_IN_SCOPE | `flyway-offline-1` / `postgres-ddl-1` | `test_flyway.py::test_fa40_placeholders_quoting_and_search_path` | 184 PASS |
| T001-FA-41 | VERIFIED_IN_SCOPE | `flyway-offline-1` / `postgres-ddl-1` | `test_flyway.py::test_fa41_61_unknown_body_and_literals` | 184 PASS |
| T001-FA-42 | VERIFIED_IN_SCOPE | schema evidence v1, availability UNKNOWN | `test_workspace.py::test_workspace_data_check_and_report_are_valid`; `test_availability.py::test_dto_or_migration_declaration_alone_not_available` | 184 PASS |
| T001-FA-43 | VERIFIED_IN_SCOPE | Flyway checkpoints v1 | `test_flyway.py::test_fa43_checkpoint_replay_matches_full_after_old_change` | 184 PASS |
| T001-FA-44 | VERIFIED_IN_SCOPE | `flyway-offline-1` | `test_flyway.py::test_fa39_44_equivalent_versions_but_no_gap_guess` | 184 PASS |
| T001-FA-45 | VERIFIED_IN_SCOPE | schema mapping v1 | `test_flyway.py::test_fa45_schema_mapping_precision_nullability_and_absent_column` | 184 PASS |
| T001-FA-46 | VERIFIED_IN_SCOPE | workspace v1 | `test_workspace.py::test_fa46_47_identity_and_cross_repo_impact` | 184 PASS |
| T001-FA-47 | VERIFIED_IN_SCOPE | workspace v1 / `dataflow-1` | `test_workspace.py::test_fa46_47_identity_and_cross_repo_impact` | 184 PASS |
| T001-FA-48 | VERIFIED_IN_SCOPE | explicit service identity v1 | `test_workspace.py::test_fa48_duplicate_service_identity_not_confirmed` | 184 PASS |
| T001-FA-49 | VERIFIED_IN_SCOPE | generated contract metadata v1 | `test_workspace.py::test_fa49_generation_origin_and_stale_contract` | 184 PASS |
| T001-FA-50 | VERIFIED_IN_SCOPE | test overlay v1 | `test_workspace.py::test_fa50_request_only_not_field_coverage` | 184 PASS |
| T001-FA-51 | VERIFIED_IN_SCOPE | test impact v1 | `test_workspace.py::test_fa63_test_sql_mismatch_and_fa51_fixture_impact` | 184 PASS |
| T001-FA-52 | VERIFIED_IN_SCOPE | workspace v1 | `test_workspace.py::test_fa52_59_missing_checkout_and_reappearance` | 184 PASS |
| T001-FA-53 | VERIFIED_IN_SCOPE | content-addressed repo cache v1 | `test_workspace.py::test_fa53_unchanged_backend_not_reparsed` | 184 PASS |
| T001-FA-54 | VERIFIED_IN_SCOPE | repo-qualified validator v1 | `test_workspace.py::test_fa54_evidence_repo_mismatch_and_idempotent_prepare` | 184 PASS |
| T001-FA-55 | VERIFIED_IN_SCOPE | isolated apply v1 | `test_workspace.py::test_fa55_57_apply_no_source_write_or_execution` | 184 PASS |
| T001-FA-56 | PARTIAL | runtime/test state separation v1 | `test_build_runner.py::test_xml_build_pass_is_not_test_pass` | 184 PASS |
| T001-FA-57 | VERIFIED_IN_SCOPE | offline workspace v1 | `test_workspace.py::test_fa55_57_apply_no_source_write_or_execution` | 184 PASS |
| T001-FA-58 | VERIFIED_IN_SCOPE | coherent workspace snapshot v1 | `test_workspace.py::test_fa58_mixed_snapshot_rejected` | 184 PASS |
| T001-FA-59 | VERIFIED_IN_SCOPE | workspace presence baseline v1 | `test_workspace.py::test_fa52_59_missing_checkout_and_reappearance` | 184 PASS |
| T001-FA-60 | VERIFIED_IN_SCOPE | single-repo compatibility | `test_feature_fixture.py::test_fixture_cli_lifecycle` | 184 PASS |
| T001-FA-61 | VERIFIED_IN_SCOPE | `postgres-ddl-1` | `test_flyway.py::test_fa41_61_unknown_body_and_literals` | 184 PASS |
| T001-FA-62 | VERIFIED_IN_SCOPE | `flyway-offline-1` | `test_flyway.py::test_fa62_baseline_script_and_undo` | 184 PASS |
| T001-FA-63 | VERIFIED_IN_SCOPE | test/schema comparison v1 | `test_workspace.py::test_fa63_test_sql_mismatch_and_fa51_fixture_impact` | 184 PASS |
| T001-FA-64 | VERIFIED_IN_SCOPE | multi-stream replay v1 | `test_flyway.py::test_fa64_independent_streams_have_no_version_collision` | 184 PASS |
| T001-FA-65 | VERIFIED_IN_SCOPE | init data-auditor templates v1 | `test_init.py::test_init_generates_all_agent_templates` | 184 PASS |
| T001-FA-66 | VERIFIED_IN_SCOPE | deterministic data-check v1 | `test_data_check.py::test_fa66_68_static_candidates_are_unknown_and_use_existing_validation` | 184 PASS |
| T001-FA-67 | PARTIAL | LLM decomposition remains host-agent behavior | agent template plus `test_data_check.py`; no model integration acceptance | NOT_RUN |
| T001-FA-68 | VERIFIED_IN_SCOPE | availability proof v1 | `test_data_check.py::test_fa66_68_static_candidates_are_unknown_and_use_existing_validation` | 184 PASS |
| T001-FA-69 | VERIFIED_IN_SCOPE | content-bound data-check v1 | `test_data_check.py::test_fa69_source_and_answer_hash_drift_fail_closed` | 184 PASS |
| T001-FA-70 | VERIFIED_IN_SCOPE | coverage/delivery separation v1 | `test_data_check.py::test_fa70_coverage_gaps_are_not_delivery_gaps` | 184 PASS |
| T001-FA-71 | VERIFIED_IN_SCOPE | argv-only CLI v1 | `test_data_check.py::test_fa71_72_cli_no_shell_and_incomplete_exit` | 184 PASS |
| T001-FA-72 | VERIFIED_IN_SCOPE | Python CLI core | `test_data_check.py::test_fa71_72_cli_no_shell_and_incomplete_exit` | 184 PASS |
| T001-FA-73 | NOT_IMPLEMENTED | dependency-aware LLM extraction reuse | žádný přímý acceptance test | NOT_RUN |
| T001-FA-74 | VERIFIED_IN_SCOPE | data-check/apply isolation v1 | `test_data_check.py::test_fa74_validate_apply_report_preserve_sources_and_as_is` | 184 PASS |

### Obnova výběru compiler kontextu v packetu

Pro T001-FA-13 a FA-25 ověřuje
`test_actual_javac_feature_status_guides_explicit_context_recovery` skutečnou
výměnu Javac capture a pokračování podle `feature status` s výslovným
výběrem. Kontrola zahrnuje nezávislý kontext, prázdný výběr, cestu požadavku
s počáteční pomlčkou a tabulátorem, původní rozsah a bajty předchozího packetu, aplikované revize a
receipt. W02-AC01 zůstává `PARTIAL`.
[Záznam ověření](changes/275_guideFeatureContextRecovery.md).

### Offline Confluence capture (T001-S03)

Dílčí příprava T001-FA-20 ověřila externí report ze samostatného lokálního
exportu. Nové případy v `test_scanner.py` pokrývají oba čtecí příkazy po novém
`docs check`, platné `documented_calls` v obou pohledech a změnu zdroje,
sémantické vazby, Markdownu nebo Mermaid. Základ vykázal čtyři očekávaná
selhání a dvě průchozí kontroly. Na připraveném zdroji prošlo šest případů
bez přeskočení s raw kódem 0. Revize po review má 14 průchodů bez
přeskočení. Ověřila jeden odečet grafu pro oba příkazy včetně chybějícího
indexu, výměnu generace během kontroly a následné rozpoznání zastaralých
pohledů. Samostatná oprava vnitřních reportů ověřuje výchozí a vlastní cesty,
prázdný report bez exportu, zachování běžného Markdownu, limit skutečných zdrojů
a shodu inkrementálního a čistého běhu. T001-FA-20 zůstává `PARTIAL`.
[CLI příklady a hranice](architecture.md#captured-confluence-views) ·
[Čtení zachycených pohledů](changes/270_checkCapturedConfluenceViews.md) ·
[Vynechání vygenerovaných reportů](changes/273_ignoreGeneratedConfluenceReports.md).


## T002

| ID | Stav | Verze / podporovaný rozsah | Přímá evidence v testech | Běh |
|---|---|---|---|---|
| T002-CG-01 | VERIFIED_IN_SCOPE | `inspection-1`, Java/mixed fixture | `test_compiler_workers.py::test_p0_jv01_real_mixed_compiler_calls_exactly_match_ground_truth` | 184 PASS |
| T002-CG-02 | PARTIAL | declared target + omezené CHA | `test_compiler_workers.py::test_bytecode_is_distinct_and_cha_completeness_is_not_invented` | 184 PASS |
| T002-CG-03 | PARTIAL | bounded traversal/CFG, ne úplná konstrukční matice | `test_control_flow.py`; `test_compiler_workers.py` | 184 PASS |
| T002-CG-04 | PARTIAL | K1 compatibility backend, unsupported boundaries | `test_compiler_workers.py::test_unsupported_property_bodies_have_boundaries_instead_of_guessed_callers` | 184 PASS |
| T002-CG-05 | PARTIAL | unresolved boundary model | `test_control_flow.py::test_unknown_expression_calls_do_not_gain_invented_evaluation_order` | 184 PASS |
| T002-MV-01 | PARTIAL | `build-manifest-1`, profily bez úplného BOM/toolchain modelu | `test_build_aware.py::test_maven_discovery_is_declared_and_reports_missing_reactor_module` | 184 PASS |
| T002-MV-02 | NOT_IMPLEMENTED | reactor output precedence proti stale local JAR | žádný skutečný acceptance test | NOT_RUN |
| T002-MV-03 | VERIFIED_IN_SCOPE | `build-plan-1` | `test_build_runner.py::test_failed_build_cannot_claim_old_fresh_output` | 184 PASS |
| T002-MV-04 | PARTIAL | XML test-state import v1 | `test_build_runner.py::test_xml_build_pass_is_not_test_pass`; `test_actual_xml_test_execution_is_visible_even_before_test_phase` | 184 PASS |
| T002-MV-05 | VERIFIED_IN_SCOPE | SOURCE_ONLY fallback | `test_production_scope.py::test_bc01_existing_build_scan_and_hook_never_launch_project_tools` | 184 PASS |
| T002-SP-01 | PARTIAL | framework rules v1 | `test_build_aware.py::test_framework_projection_keeps_framework_evidence_separate` | 184 PASS |
| T002-SP-02 | PARTIAL | self-invocation/proxy evidence subset | `test_build_aware.py::test_framework_projection_keeps_framework_evidence_separate` | 184 PASS |
| T002-SP-03 | PARTIAL | explicit framework boundary subset | `test_build_aware.py::test_framework_projection_keeps_framework_evidence_separate`; `test_control_flow.py::test_flow03_await_has_explicit_resume_and_exception_boundary` | 184 PASS |
| T002-HB-01 | PARTIAL | Java annotation mapping subset | `test_build_aware.py::test_framework_projection_keeps_framework_evidence_separate` | 184 PASS |
| T002-HB-02 | NOT_IMPLEMENTED | custom naming + multi-datasource realm matrix | žádný přímý acceptance test | NOT_RUN |
| T002-HB-03 | PARTIAL | Spring Data/query projection subset | `test_build_aware.py::test_framework_projection_keeps_framework_evidence_separate` | 184 PASS |
| T002-HB-04 | PARTIAL | Flyway stream/type/nullability subset | `test_flyway.py::test_fa45_schema_mapping_precision_nullability_and_absent_column` | 184 PASS |
| T002-WS-01 | VERIFIED_IN_SCOPE | selective source/module/classpath/profile packet invalidation | `test_graph_provider.py::test_stale_module_is_projected_out_while_other_context_remains_usable`; `test_compiler_workers.py::CompilerWorkerTests::test_ac02_real_end_to_end_context_profile_and_classpath_lifecycle`; workspace freshness tests | 197 PASS |
| T002-EV-01 | PARTIAL | hash-bound runtime import v1 | `test_build_aware.py::test_runtime_import_is_bound_to_context_and_rejects_stale_source`; `test_production_scope.py::test_ev02_forged_evidence_reference_and_promoted_candidate_are_rejected` | 184 PASS |
| T002-EV-02 | VERIFIED_IN_SCOPE | availability proof v1 | `test_availability.py::test_dto_or_migration_declaration_alone_not_available` | 184 PASS |
| T002-BC-01 | VERIFIED_IN_SCOPE | graph v1/v2/v3 migration; offline refresh | `test_production_scope.py::test_bc01_existing_build_scan_and_hook_never_launch_project_tools`; `test_graph_provider.py` | 184 PASS |
| T002-EX-01 | PARTIAL | worker timeout/cancel + copied-input mutation | `test_worker_protocol.py`; `test_build_runner.py::test_project_mutating_copied_inputs_cannot_produce_fresh_analysis` | 184 PASS |

T003-S03-W05 doplňuje bounded workspace release mapping v1. Přímá evidence
`test_content_bound_release_output_links_exact_consumer_classpath`,
`test_same_gav_and_class_name_with_different_bytes_stays_partial`,
`test_duplicate_content_match_is_ambiguous_and_creates_no_edge` a
`test_invalid_release_mapping_preserves_existing_store_and_legacy_absence`;
`test_directory_outputs_are_not_misreported_as_content_identical` drží
class-directory/resource mismatch explicitně `PARTIAL`;
`test_artifact_mutation_during_snapshot_is_stale_and_preserves_store` navíc
ověřuje nulovou publikaci/cache mutaci při závodu. Sada pokrývá
T003-S03-W05-AC01 až AC04. Stav je VERIFIED_IN_SCOPE pouze pro přesně
deklarovaný BuildManifest output a fresh compiler context; celý T003-S03 zůstává
PARTIAL a runtime deployment zůstává UNKNOWN.

## Neuzavřené blokátory

Aktualizace 2026-10-16: následující evidence nahrazuje odpovídající starší řádky
tabulky. Celý navazující běh měl **197 passed in 45.14 s**; zaměřený
worker/build/provider/feature běh měl **53 passed in 28.60 s**.

| ID | Aktuální stav | Nová přímá evidence | Zbývající rozsah |
|---|---|---|---|
| T001-FA-21 | VERIFIED_IN_SCOPE | `test_scanner.py::test_fa21_approved_requirement_conflict_preserves_authority` | Libovolná business/číselná ekvivalence není tímto tvrzena; explicitní hash-bound sidecar je dodaná provenance |
| T002-MV-02 | VERIFIED_IN_SCOPE | `test_build_runner.py::test_mv02_real_reactor_output_precedes_stale_repository_jar` — skutečný Maven/JDK/exporter | Širší packaging/variant/toolchain matrix patří do S03/S11 |
| T002-MV-01 / T003-S03-W01 / T003-S03-W04 | VERIFIED_IN_SCOPE | Testy explicitního Java home ověřují content-bound JDK selection/fingerprint, skutečné `JAVA_HOME`, změnu/chybění a mismatch bez fresh outputs. `test_kotlin_build_options.py` ověřuje reálný Maven 2.1.10 a Gradle 8.13 export task/execution-level Kotlin language/API/JVM targetu a flags; implicitní nevyřešené defaults dávají PARTIAL, skutečný Maven `all-open` plugin je SHA-256-bound a jeho výměna se odmítá před store zápisem. Změna flagu mění pouze dotčenou context identity; malformed options jsou odmítnuty bez implicitního procesu. Reactor fixture dále ověřuje `maven-session-2`, inherited profil, parent/BOM, dependency model a generated source až po JVM symbol `origin=generated` | Gradle custom varianty/included builds a cross-repo artefakty zůstávají v T003-S03; zachycené options nerozšiřují K1 podporu |
| T002-CG-03 | PARTIAL | konstrukční test ověřuje compiler-resolved constructor/lambda/reference/operator, primary-constructor initializer/init pořadí a custom accessor; `test_kotlin_file_facade_and_object_initializers_keep_distinct_callers` ověřuje file `<clinit>` proti object constructor realm; `test_control_flow.py` ověřuje when/Elvis/short-circuit/try/finally/break/continue | K2, default-body/coroutine mapping a širší ručně anotovaný corpus |
| T003-AC05 / T002-SP-01–03 | VERIFIED_IN_SCOPE | `test_ac05_spring_profiles_conditions_qualifier_primary_and_short_name_guard` — dva profily, qualifier, primary, collection/map/optional/provider, property/custom condition UNKNOWN, ambiguity, self-invocation, compiler-symbol meta-stereotype, explicitní component package, statický Configuration/Import/Bean graf a cizí short-name anotace; rules `annotation-source-v5`; bounded selector/registration testy níže | Selectors mimo bounded literal subset, registrars/factories a runtime proxy/async execution zůstávají mimo tvrzený scope |

| T002-CG-03 | PARTIAL | konstrukční test ověřuje compiler-resolved constructor/lambda/reference/operator, primary-constructor initializer/init pořadí a custom accessor; `test_kotlin_file_facade_and_object_initializers_keep_distinct_callers` ověřuje file `<clinit>` proti object constructor realm; `test_control_flow.py` ověřuje when/Elvis/short-circuit/try/finally/break/continue | K2, default-body mapping mimo W02 a coroutine mapping a širší ručně anotovaný corpus |
| T003-AC05 / T002-SP-01–03 | VERIFIED_IN_SCOPE | `test_ac05_spring_profiles_conditions_qualifier_primary_and_short_name_guard` — dva profily, qualifier, primary, collection/map/optional/provider, property/custom condition UNKNOWN, ambiguity, self-invocation, compiler-symbol meta-stereotype, explicitní component package, statický Configuration/Import/Bean graf a cizí short-name anotace; rules `annotation-source-v3` | Dynamic ImportSelector/registrars/factories a runtime proxy/async execution zůstávají mimo tvrzený scope |
| T002-HB-02 | PARTIAL | `test_build_aware.py::test_hb02_schema_realm_and_unverified_naming_do_not_silently_merge` | Kompletní multi-datasource konfigurace, entity access a naming strategie |
| T003-AC06 / T002-HB-01 | PARTIAL | Existing Java/Kotlin persistence fixtures plus `tests/test_jpql_hql_grammar.py` — bounded join/subquery/bulk DML/constructor/path grammar; current rules `annotation-source-v10-programmatic-queries` | Broader Criteria/Specification/QueryDSL beyond [W07 scope](programmatic-queries.md), broader provider grammar, implicit Kotlin annotation-target resolution and complete schema matrix |
| T003-AC08 | PARTIAL | `test_compiler_workers.py::test_ts_reexport_resolves_and_lockfile_change_marks_only_context_stale` | Multi-project references a kompletní BE–FE value flow |

Workspace cache invalidaci při publikaci další inspection bez změny zdrojů navíc
ověřuje rozšířený `test_workspace_preserves_repo_qualified_compiler_collections`.
Focused běh workspace/provider: **24 passed in 3.74 s**.

T003-AC02 je VERIFIED_IN_SCOPE v publikované JVM/Python matici. Nový
`test_graph_provider.py::test_feature_requires_and_persists_explicit_context_for_variants`
ověřuje, že feature prepare odmítne nejednoznačné module/profile varianty, uloží
explicitní scope/context a graph provider následně vrátí jen zvolenou compiler
vrstvu. Focused feature/provider/workspace běh: **49 passed in 6.13 s**.
`test_graph_provider.py::test_status_separates_current_source_graph_from_stale_compiler_context`
a rozšířený `test_workspace_preserves_repo_qualified_compiler_collections` navíc
ověřují fail-closed status/check pro single-root i repo-qualified workspace bez
spuštění workeru, buildu nebo projektu. Focused workspace/provider běh: **26 passed
in 1.81 s**.

Skutečný
`test_compiler_workers.py::CompilerWorkerTests::test_ac02_real_end_to_end_context_profile_and_classpath_lifecycle`
navíc provádí celý inspect/refresh/query/impact/feature/report sled, dvě profilové
varianty a content změnu classpath. Focused worker/provider/workspace/feature/dataflow
běh: **68 passed in 20.07 s**. Rozšíření jazykových, buildových a framework variant
patří do S03–S10 a není součástí tohoto VERIFIED tvrzení.

T003-S02 / AC02 zahrnuje ověřený Javac výběr pro LF a CRLF. Nová JVM inspekce
publikuje otisk bajtů odděleně od normalizovaného otisku strukturálního grafu.
Ověřeny byly konkrétní a abstraktní deklarace, replay T025 local operations, Criteria filtr,
odmítnutí nesouhlasících otisků a offline zastarání po změně konců
řádků. `test_selected_kotlin_coordinate_guard_preserves_mixed_jvm_scope` hlídá
identitu seznamu compiler vstupů a odmítá vybraný Kotlin s nesouhlasícími bajty.
`test_process_flow_preserves_javac_cfg_edges_across_line_endings` a
`test_actual_java_crlf_keeps_byte_bound_kafka_retry_declarations` ověřují CFG, T025 a
statické deklarace Kafka retry/DLT. [Přesná evidence a hranice](changes/160_bindJvmSourceBytes.md).

Povinné mezery pro T003-S11 zůstávají viditelné zejména v T001-FA-14/15/24/73
a T002-HB-02. Řádky PARTIAL vyžadují rozšíření fixture/matice uvedené
v T003; zelený souhrnný běh jejich chybějící varianty nedokládá.

T003-S03-W01 AC01/AC03: `test_external_toolchain_two_real_jdks` ověřuje skutečný Maven/JDK21+22 export; `test_explicit_java_home_is_content_bound_and_used_by_build` ověřuje i omezený environment allowlist. Dvě JDK jsou povinná pro tuto fixture, nepřítomnost je SKIP, nikoli PASS. Detail běhu: [change note 10](changes/10_selectExternalToolchain.md).
| Work package | Acceptance | Version/scope | Test evidence |
|---|---|---|---|
| T003-S03-W02 | AC01–AC04 | gradle-source-sets-2, Gradle 8.13 Java SourceSetContainer, custom explicit scope | `tests/test_gradle_variants.py`: real Gradle main/test/generated/custom/unknown; invalid provenance rejects publication; ambiguous membership stays unknown; mandatory full suite 206 passed in 55.56 s, no skips |

T003-S03-W02 review P1 evidence: `test_selected_variant_snapshot_ignores_sibling_sources_and_configs_offline`
proves selected variant freshness across sibling edits/additions and resource changes,
while selected/shared config changes stale it without processes.
`test_forged_gradle_convention_preserves_existing_store` rejects custom or mismatched
conventional pairs before mutation; `test_conventional_pairs_and_legacy_manifest_remain_readable`
preserves the three exact conventions and absent-provenance legacy input.
Current full evidence is recorded in change note13; T003-S03 remains PARTIAL.

| Work package | Acceptance | Supported version and evidence | Actual run |
|---|---|---|---|
| T003-S03-W03 | AC01–AC04 | gradle-composite-1 / Gradle8.13; `tests/test_gradle_included.py` duplicate lib repos, stale jar substitution, exact resolved order, unique execution-bound producer realm, ambiguous ownership/no-mutation import; legacy manifests covered by existing build suite | rebased review-fix full suite 221 PASS, 0 SKIP; external roots UNBOUND/PARTIAL |

## T003-S04-W01 — K2 Analysis API 2.1.10

| Acceptance | Podporovaný rozsah | Konkrétní evidence |
|---|---|---|
| AC01 | `k2-analysis-api-2.1.10-v1`, mixed Java/Kotlin, compiler PSI JVM signatures, backend/version provenance | `test_real_mixed_k2_calls_have_stable_jvm_symbols_and_backend_evidence`, `test_packaged_k2_analyzes_outside_checkout` |
| AC02 | Protocol v1; graph loader v1/v2/v3; explicit K1 compatibility | `test_existing_graph_loader_is_unchanged`, `test_k1_distribution_stays_explicitly_limited` |
| AC03 | Unsupported version/config rejected before processes; missing/ambiguous unresolved; no implicit K1 fallback, strict no-mutation | `test_unsupported_backend_or_version_never_runs_or_mutates`, `test_unsupported_captured_k2_options_are_not_silently_ignored`, `test_unresolved_and_ambiguous_k2_calls_remain_partial`, `test_direct_worker_rejects_unsupported_version_and_backend`, `test_k2_store_refresh_is_offline_and_strict_failure_preserves_graph`, `test_explicit_k2_fetch_rejects_wrong_bytes_without_publishing` |
| AC04 | Actual pinned K2/JDK fixture, honest PARTIAL boundaries | [change note35](changes/35_addK2AnalysisBackend.md), `tests/test_k2_backend.py`, required compiler CI K2 gate |

Obnovení explicitní přípravy K2 (2026-11-21) ověřilo osm připnutých JARů
a skutečný build K2 v Cloud Environmentu. K2 a kontroly předpokladů CI mají
51 PASS / 0 SKIP. Hostovaný `compiler-workers` na `7345f02` znovu připravil
osm kontrolovaných JARů, sestavil K2, vykázal 1 441 PASS / 1 SKIP a dokončil
explicitní Maven plan/runner/export.
[Hostovaný job](https://github.com/p-rum/kgmaker/actions/runs/44934058014/job/136936734963),
[Change 156](changes/156_restorePinnedK2Download.md).

T003-AC04/S04 není tím uzavřen. K2 CFG, property/lambda execution, default-body
a coroutine source mapping, další compiler verze a širší corpus zůstávají samostatné.

| Work package acceptance | Scope/version | Evidence | Actual run |
|---|---|---|---|
| T003-S09-W04-AC01–AC04 | Offline approval sidecar v1; optional additive index hash, graph/store v1/v2/v3 unchanged | `tests/test_methodology_conflicts.py` (11 cases, včetně změny/smazání SVG a nulových procesů při freshness kontrole), existing `test_fa21_approved_requirement_conflict_preserves_authority` | 203 passed in 39.44 s; `KGMAKER_REQUIRE_WORKERS=1`, existing baseline build outputs reused; no whole-S09 claim |

T003-S09-W04 integration against main `0c09028` (2026-10-26): focused feature/scanner/methodology **56 PASS**; full suite **229 PASS, 21 SKIP** without prepared compiler/build artifacts. Historical strict evidence above remains unchanged; see [change note 9](changes/9_bindMethodologyApproval.md).

Prepared packets revalidate documentation conflict coverage outside checkout too; three external HTML/approval/attachment mutation tests reject stale approval without mutating packet/index.

Final integration run after external-packet freshness fix: **232 PASS, 21 SKIP** (5.00 s); focused **56 PASS**. Strict attempt blocked by missing actual Maven fixture (14 setup errors), documented in change note9; no worker PASS is claimed for this environment.

After actual Maven fixture preparation, final strict integrated run **246 PASS, 7 SKIP** (84.81 s); both real compiler workers exercised. Remaining skips require Maven/Gradle executables or a second JDK; see change note9.

## T003-S12-W01 revize 2 — offline konfigurace

| Acceptance | Stav | Přímá evidence |
|---|---|---|
| AC01 | LIVE NOT_RUN, odloženo uživatelem | configuration status zůstává NOT_RUN i s přítomnými auth references |
| AC02–AC03 | VERIFIED_IN_SCOPE | 5 stávajících sync testů a konfigurační negativní/no-mutation testy; žádná změna graph/store |
| AC04–AC05 | VERIFIED_IN_SCOPE | `test_confluence_configuration.py`, capability dokumentace a change note 38; focused 28 PASS, full 281 PASS / 23 toolchain SKIP |


## T003-S09-W03 — Thymeleaf fragment provenance

| Acceptance | Stav | Konkrétní evidence | Výsledek |
|---|---|---|---|
| T003-S09-W03-AC01 | VERIFIED_IN_SCOPE | `tests/test_templates.py::test_static_fragment_arguments_bind_scoped_fragment_parameters_without_collisions`, `test_nested_fragment_arguments_follow_exact_scoped_variables`; existing `test_thymeleaf_literal_binding_and_pdf_boundary`; SOURCE_ONLY `SYNTAX_CANDIDATE` edges | full core: 475 PASS / 114 SKIP; focused: 65 PASS; no expression/render execution |
| T003-S09-W03-AC02 | VERIFIED_IN_SCOPE | Existing literal template variable IDs and PDF boundary remain covered; graph/store schema unchanged; `thymeleaf-bindings-2` capability marker | existing tests plus focused template suite |
| T003-S09-W03-AC03 | VERIFIED_IN_SCOPE | `test_dynamic_ambiguous_and_wrong_arity_fragments_have_diagnostics_and_no_edges`, `test_duplicate_reference_attributes_and_aliases_are_ambiguous_without_edges`, `test_conditional_and_unsupported_expressions_remain_partial_unknown`, and `test_loop_and_local_alias_scopes_do_not_bind_model_variables`; input graph immutability | full core: 475 PASS / 114 SKIP |
| T003-S09-W03-AC04 | VERIFIED_IN_SCOPE | README, compiler-inspection capability, this matrix, progress status, and [change note55](changes/55_expandThymeleafFragments.md) bound the subset; T003-S09/AC09 remain PARTIAL | `kgmaker check` and `git diff --check` after final scan; full-suite skips and boundaries in change note55 |

Only unique same-scope static fragment targets with exact arity are linked. Conditions are not evaluated, unsupported expressions remain UNKNOWN, and no MVC-handler/runtime claim is made.

## T003-S09-W02 — diagnostika binárních XLS

Rozsah `xls-unsupported-1`, `feature-inventory-5`, Python 3.12, bez externího
parseru nebo runtime. [Change note 34](changes/34_diagnoseBinaryXls.md).

| ID | Stav | Přímá evidence | Běh |
|---|---|---|---|
| T003-S09-W02-AC01 | VERIFIED_IN_SCOPE | `test_binary_xls.py::test_real_biff2_fixture_is_unsupported_before_zip_parse_or_process` — BIFF2 fixture, .xls a přejmenované .xlsx; status/hash/file locator | focused 65 PASS |
| T003-S09-W02-AC02 | VERIFIED_IN_SCOPE | `test_packet_and_audit_preserve_hash_bound_gap_without_confirming_missing_data` — save/load a graph v1/v2/v3; stávající `test_workbooks.py` zachovává XLSX cell evidence | focused 65 PASS |
| T003-S09-W02-AC03 | VERIFIED_IN_SCOPE | malformed/compound-container/direct-extractor testy; UNKNOWN audit, nulová mutace store, scope a repo-qualified workspace gaps; oversized hash/freshness/cache regressions v `test_binary_xls.py` | finální focused 100 PASS |
| T003-S09-W02-AC04 | VERIFIED_IN_SCOPE | README, capability docs, tato tabulka, stavová matice a change note 34 vymezují přesný rozsah | S09/AC09 zůstávají PARTIAL |

## T003-S04-W04 — Dependency dispatch hierarchy

| Acceptance | Evidence within scope | Test/fixture |
|---|---|---|
| AC01 | Declared API target separate from realm-specific candidate implementations; missing hierarchy explains incomplete result | `test_source_interface_call_finds_two_dependency_implementation_realms`, `test_missing_parent_excludes_unprovable_implementation`, actual JDK21 JARs |
| AC02 | Additive protocol-v1 provenance; existing graph/store schema v1/v2/v3 retained | existing model/store/protocol suites, compiler integration |
| AC03 | Ordered shadow, generic/intersection fail-closed, physical/source realm separation, exact static ABI conflict, JDK parent-first shadow, runtime-effective MR physical lookup, unresolved declared API PARTIAL, missing/corrupt/bounded negatives, static/private/final/reference boundaries, zero store mutation | `tests/test_dependency_dispatch.py`, actual K1/K2 2.1.10 |
| AC04 | Scoped production matrix and truthful checks | [change44](changes/44_addDependencyDispatchHierarchy.md), S04 remains PARTIAL |
## T003-S09-W01 — přesné tokeny a XLSX reference boundaries

`xlsx-offline-3`; oprava již existujícího offline adaptéru z change note5,
nikoli nová implementace celé extrakce. [Change note39](changes/39_boundXlsxFormulaReferences.md).

| ID | Stav | Konkrétní evidence |
|---|---|---|
| T003-S09-W01-AC01 | VERIFIED_IN_SCOPE | `test_xlsx_references.py::test_formula_tokens_do_not_invent_cell_dependencies` — skutečné ZIP/XML, exponents, LOG10, strings, explicitní sheet/$/range včetně spaced range; `test_literal_sheet_qualifiers_never_fall_back_to_local_cells` — Unicode/numeric/quoted názvy; `test_unsupported_formula_forms_are_boundaries` — shared/follower, INDIRECT, OFFSET, external, 3D a celé řádky/sloupce včetně whitespace bez domyšlených hran |
| T003-S09-W01-AC02 | VERIFIED_IN_SCOPE | Stávající `test_workbooks.py` — hash-bound locators, jednoduché dependency a ZIP ochrany; `test_binary_xls.py` — graph v1/v2/v3 čitelnost; `test_workspace_does_not_reuse_dependencies_from_old_workbook_parser` — reparse v1 i dřívější candidate-v2 cache |
| T003-S09-W01-AC03 | VERIFIED_IN_SCOPE | `test_dynamic_audit_stays_unknown_and_forged_locator_preserves_store` — UNKNOWN, žádný business missing verdict, falešný sheet/cell odmítnut a nulová mutace; qualifier tests zakazují falešný local fallback i process/network |
| T003-S09-W01-AC04 | VERIFIED_IN_SCOPE | Tato tabulka, README, capability dokumentace a stavová matice uvádějí omezený `xlsx-offline-3` scope; S09/AC09 zůstávají PARTIAL |

Přesné finální běhy a SKIP důvody jsou v change note39; plná Excel grammar,
vyhodnocování vzorců a runtime availability nejsou tímto scope dodány.

## T003-S05-W01 — bounded dynamické Spring importy

Aktuální integrační oprava zamýšlených `@Autowired` polí a actual K1/K2 receipt
jsou v [change116](changes/116_parseExtendedJpqlHql.md); UNKNOWN/may-inject
hranice nebyla uvolněna.

`annotation-source-v4`, Java/Javac21, skutečné Spring6.2.2 API, obě JVM distribuce
K1/K2. [Change note42](changes/42_resolveBoundedSpringImports.md); celý S05/AC05 zůstává PARTIAL.

| ID | Stav | Konkrétní test/evidence |
|---|---|---|
| T003-S05-W01-AC01 | VERIFIED_IN_SCOPE | `test_spring_imports.py::test_actual_compiler_qualified_transitive_selector_facts`, `test_literal_and_static_imports_link_without_processor_beans` — exact/inherited/deferred literal selection, static import a fake-name guard |
| T003-S05-W01-AC02 | VERIFIED_IN_SCOPE | `test_legacy_facts_stay_readable_without_literal_promotion` — protocol-v1 legacy UNKNOWN a graph v1/v2/v3; existující actual AC05/compiler/K2 regrese |
| T003-S05-W01-AC03 | VERIFIED_IN_SCOPE | `test_unknown_filters_and_deferred_groups_remain_unknown`, `test_bounded_missing_and_non_type_results_remain_boundaries`, `test_invalid_selector_fact_rejects_before_store_mutation`, strict/offline refresh, profile isolation a UNKNOWN data audit |
| T003-S05-W01-AC04 | VERIFIED_IN_SCOPE | Reprodukovatelná pinned fixture POM + SHA/license lock, mandatory CI bootstrap a `test_required_api_inputs_fail_before_any_process`; README/capability/matice vymezují přesný scope |

## T003-S11-W04 — required worker CI gates

| AC | Concrete evidence | Scope |
|---|---|---|
| AC01 | `tests/test_mandatory_worker_ci.py::test_missing_prerequisite_fails_required_but_skips_optional` (5 absent prerequisites × unset/0/1); existing Spring and exporter prerequisite negatives | Required gates FAIL; optional gates SKIP; real command discovery, no processes |
| AC02 | Existing graph v1/v2/v3 loader regressions and full suite; no product/schema changes | Existing persisted formats unchanged |
| AC03 | Negative matrix checks unchanged last-valid graph bytes and absent worker home; prohibits subprocess | Missing prerequisites never manufacture compiler evidence |
| AC04 | `compiler-workers` actual K1/K2/TS/mixed fixture/Spring6.2.2, separate installed Maven/Gradle exporter job | Pinned declared matrix; second JDK remains optional |

Actual positive CI and final local outcomes are recorded in
[change note 48](changes/48_enforceMandatoryWorkerCi.md); broader production
coverage and later end-to-end/benchmark packages are separate gates.

## T003-S04-W02 — bounded default/bridge declaration mapping

| AC | Evidence | Scope |
|---|---|---|
| AC01 | `test_default_body_mapping.py::test_real_default_and_bridge_mapping` | actual Java default, generic value/void bridges, Kotlin DefaultImpls and JVM-default=all; K1/K2, debug/no-debug; mapping facts and graph roundtrip |
| AC02 | same graph roundtrip + existing graph v1/v2/v3 loader tests | additive metadata, unchanged bytecode/source IDs and store schema |
| AC03 | `test_absent_sources_remain_bytecode_only`, `test_wrong_source_signature_never_maps_generated_body`, `test_nontrivial_bridge_body_stays_bytecode_only`, `test_foreign_default_impls_realm_cannot_claim_local_source`, `test_test_scope_bytecode_never_claims_production_source`, `test_duplicate_class_bodies_do_not_prove_source_mapping` | explicit bytecode-only diagnostics, no guessed mapping; full source/class/store byte comparison |
| AC04 | change46 and compiler-inspection matrix | bounded compiler evidence, no runtime or full S04 completion |

S04 remains PARTIAL: other generated shapes, default-argument masks, coroutines,
statement-level source mapping and unrestricted dependency dispatch are not covered.

Historical pre-ABI W02 evidence: **410 PASS, 9 optional exporter/toolchain SKIP**; all 32
K1/K2/debug mapping cases ran. Commands and limits: [change46](changes/46_mapDefaultBodySources.md).

W02 ABI regression: `test_same_realm_static_instance_abi_changes_never_map` rejects
same-realm static/instance mismatches with compiler-proven flags. The expanded
matrix has 36 actual cases; historical410/9 is superseded for final ABI validation.

Final W02 ABI/main evidence superseding historical410/9: **425 PASS /10 SKIP**,
36 actual mapping cases, focused8 PASS; actual Windows smoke is a remote CI gate.

## T003-S07-W01 — Argument → parameter binding

| Acceptance | Implemented scope | Concrete evidence |
|---|---|---|
| AC01 | Attributed call-site argument → declared formal mapping with context/transformation; candidate execution not inferred | `tests/test_argument_parameter_flow.py`: actual Javac/K1/TS overload, named/default and vararg fixtures; virtual contract negative |
| AC02 | Additive mapping version1; existing worker protocol v1 and graph/store v1/v2/v3 retained; legacy unversioned facts readable | graph/process roundtrip, legacy tests and existing model/store suites |
| AC03 | Unknown K2/ASM bindings, compiler-error recovery, unresolved/reference boundaries, malformed/ambiguous and zero store mutation | actual negative compiler fixtures, atomic last-valid-store fixture, workspace qualification and candidate/legacy impact tests |
| AC04 | Bounded versioned matrix; S07/T003 remain PARTIAL | [change52](changes/52_bindArgumentParameterFlow.md), [compiler matrix](compiler-inspection.md#argument-to-parameter-bindings); final checks recorded after execution |

## T003-S08-W04 — versioned bounded React events

| AC | Actual check | Scope |
|---|---|---|
| AC01 | `test_ui_events.py::test_intrinsic_and_verified_wrapper_have_library_bound_event_evidence` | pinned versions/declaration/package hashes, direct and sole-return forwarder |
| AC02 | existing graph v1/v2/v3 and worker installation tests; legacy context equality | additive evidence, same protocol/store |
| AC03 | changed library, lexical writes/member aliases/eval/factory overwrite/duplicate bindings and conditional/spread/fake/missing-package negatives; offline old-rule/store snapshots | no stronger handler/runtime/data claims |
| AC04 | change69 and supported adapter matrix | S08 broader wrappers/versions remain PARTIAL |

Current rule4 results are recorded in change69; GH CI is optional under T045 revision2, while publication and independent exact-pair review remain required.

## T003-S08-W05 — backend→frontend value flow (PR_OPEN / VERIFIED_IN_SCOPE)

| Acceptance | Actual check | Scope |
|---|---|---|
| T003-S08-W05-AC01 | `tests/test_backend_frontend_value_flow.py::test_ac01_actual_backend_field_has_exact_ui_and_test_paths` | Actual Javac21 field → declared current contract → exact TS5.7.3 destructuring/mapping → React18.3.1 state → JSX and test argument. Exact IDs/edges/proofs and request/JSON ancestry; no runtime or payload-equivalence claim. |
| T003-S08-W05-AC02 | `test_ac02_source_only_and_legacy_versions_never_gain_compiler_flow`, `test_ac02_genuine_legacy_worker_facts_still_publish`, `tests/test_workspace.py` | Graph v1/v2/v3 and manifest v1 read compatibility; SOURCE_ONLY keeps syntax inventory and reports missing compiler evidence. |
| T003-S08-W05-AC03 | `test_ac03_stale_and_ambiguous_inputs_do_not_join`, `test_ac03_compiler_symbols_reject_name_only_flow`, `test_ac03_invalid_worker_value_does_not_replace_store` | Stale contract/generated/backend input, release conflict, missing repo, ambiguous service, unrelated JSON/promise/state/assertion, symbol shadowing, multiple writes, invalid worker hash/range/context/version; actual alias-chain writes/escapes (including Readonly/casts) remove native and public workspace paths while primitive copies retain them; missing/unknown/mixed v1 claims reject publication; same-input dependency invalidation/restoration recovers only the original verified path without inspection; last-valid store and offline snapshot unchanged. |
| T003-S08-W05-AC04 | [change125](changes/125_backendFrontendValueFlow.md), [capability/workflow](backend-frontend-value-flow.md) | Await/local-const + pinned React only; Promise callbacks, arbitrary UI frameworks and Kotlin matrix NOT_RUN. S08/T003-AC08 remains PARTIAL. |

Current PR: [#107](https://github.com/p-rum/kgmaker/pull/107); review-fix6389c8d against baseline1550978, preserved at340a1d7 and integrated main9f538634 (change125 step11).
Alias/protocol regression scope and final results are recorded in change125.
Focused checks and exact commands are in change125; full suite is NOT_RUN
under the user's targeted-only instruction until completion of the package.

T003-S08-W04 historical pre-binding proof: matrix43 PASS/32 DESELECTED237.28s;
full624 PASS/10 SKIP762.95s. Historical rule3 proof: final focus36 PASS/30 DESELECTED
266.43s; prepared strict full727 PASS/10 SKIP791.26s, all66 UI cases, zero failures/errors. onChange input/select/textarea and form onSubmit are actual positives;
source/runtime availability remains UNKNOWN. Current rule4: full785 PASS10 SKIP and current-parent focused189 PASS0 SKIP; exact manifests and limits are in change69.

## T003-S04-W03 — bounded coroutine source mapping

| AC | Evidence | Scope |
|---|---|---|
| AC01 | `test_actual_suspend_source_sites_keep_boundaries`, `test_actual_k1_cfg_preserves_suspend_calls_and_resume_boundary`, `test_real_continuation_maps_declaration_without_mapping_state_instructions` | actual suspend/launch/async/await, multiple suspension points, K1/K2 debug/no-debug; K2 CFG remains unavailable |
| AC02 | Existing v1/v2/v3 graph/store loader suite; additive worker metadata | unchanged identities and persistence formats |
| AC03 | `test_missing_sources_never_map_continuation`, `test_foreign_continuation_realm_never_claims_source`, metadata-negative and ordinary-name tests | no inferred scheduler/target/source instruction locator; byte snapshots unchanged |
| AC04 | change51, pinned Kotlin2.1.10/coroutines SHA fixture | bounded static evidence; whole S04/T003 remains PARTIAL |

## T003-S04-W05 — exact hand-labelled JVM corpus

| AC | Concrete evidence | Scope |
|---|---|---|
| AC01 | `test_actual_inventory_and_unsupported_identity_match_hand_annotations`, `tests/fixtures/jvm-golden/expected.json` | five scenarios × pinned K1/K2; counts, exact owner/descriptor/source locators and unsupported identities |
| AC02 | Existing graph v1/v2/v3 loader tests + corpus graph roundtrip | no model/store/protocol change |
| AC03 | `test_inventory_rejects_missing_extra_retargeted_and_stronger_observations`, reflection/reference/CFG and offline/store snapshots | no fabricated target, source line, runtime execution or availability |
| AC04 | change62 and corpus README version/support matrix | explicit PR35+37 stack; whole S04/T003 remains PARTIAL |

Validation is recorded in change62. Resolved source declarations, unsupported CFG
results and runtime UNKNOWN are distinct; these counts are not production precision.

Prepared strict golden full on ed5ed7c: **646 PASS, 10 SKIP /991.96s**, including21 corpus cases; no failures/setup errors. Historical environment-failed run remains in change62.

## T003-S05-W02 — registrars a FactoryBean produkty

Podporovaný Java/compiler subset, Spring6.2.2, rules `annotation-source-v5`.
Skutečná pinned fixture a kontroly jsou v `tests/test_spring_registrations.py`;
[change note47](changes/47_declareSpringRegistrations.md).

| ID | Stav | Konkrétní evidence a hranice |
|---|---|---|
| T003-S05-W02-AC01 | VERIFIED_IN_SCOPE | `test_literal_registrar_preserves_origin_and_import_condition`, `test_factory_object_and_literal_product_are_distinct`: actual registry/FactoryBean APIs, inherited owner/generic, literal source facts, import conditions, distinct &object/product; custom body/overload/condition a abstract factory UNKNOWN |
| T003-S05-W02-AC02 | VERIFIED_IN_SCOPE | `test_legacy_registration_facts_remain_readable_without_promotion`: graph/store v1/v2/v3 a additive protocol1; TS ordinary/React context snapshots zůstávají současnému main stejné |
| T003-S05-W02-AC03 | VERIFIED_IN_SCOPE | namespace/decoy receiver a129-call budget, `test_registration_profiles_do_not_cross_context`, malformed schema/owner/context/return, strict/timeout nulová store mutace a offline refresh; `test_registrar_and_factory_static_beans_are_not_data_availability` zachovává UNKNOWN/bez business missing verdictu |
| T003-S05-W02-AC04 | VERIFIED_IN_SCOPE | README, compiler capability, tato matice, production progress a note47 vymezují bounded literal scope a actual toolchain evidence; celý S05/AC05 zůstává PARTIAL |
## T015 — database resource projection

| Acceptance | Concrete evidence | Scope |
|---|---|---|
| AC01 | `test_two_actual_datasources_keep_distinct_resources_and_table_drilldown`, `test_identity_ignores_table_details_and_input_order` | Actual workspace/Flyway replay; two explicit realms, stable IDs and deterministic serialization |
| AC02 | `test_only_existing_context_bound_read_write_is_projected`, `test_entity_mapping_is_only_a_dependency_not_read_or_write`, `test_plain_connection_configuration_never_creates_database_access` | Existing source/context/evidence-bound facts only; no query inference |
| AC03 | Migration-only/default-DB/DTO cases | MIGRATION_DERIVED attribute; deployment/data availability UNKNOWN |
| AC04 | `test_stale_migration_fails_without_mutating_last_valid_artifact`, invalid schema and malformed-evidence regressions | Pure reads; unchanged workspace, graph, coverage and last artifact; subprocess forbidden |
| AC05 | Foreign/test/stale/missing/conflicting realm and evidence cases; explicit conflict buckets; unknown file scope; upstream truncation | No confidence, freshness, polarity or scope upgrade; full S06 remains PARTIAL |
| AC06 | [Change note68](changes/68_projectDataResources.md) | Public36 cases; broader focused115 PASS/6.79s; final full tracked there |

## T003-S07-W02 — Return → consumer binding

| AC | Bounded delivered proof | Evidence |
|---|---|---|
| AC01 | Compiler-owned ranges/direction, branch alternatives, distinct assignments, nullable/chained consumers | `tests/test_return_consumer_flow.py`, `fixtures/return-consumer` actual Javac/K1/TS |
| AC02 | Additive protocol1/graph1/2/3; stale explicit rule stays offline | Legacy and stale-rule tests in the same module |
| AC03 | Opaque/open/recursive/callable/void/any/async/custom-projection bodies remain UNKNOWN; malformed input does not mutate store | Actual worker negatives and malformed-IR/zero-store tests |
| AC04 | `return-consumer-1` matrix; K2 Kotlin missing source CFG remains UNKNOWN; S07/T003 PARTIAL | [change66](changes/66_bindReturnConsumerFlow.md), [compiler matrix](compiler-inspection.md#return--consumer-bindings); full result pending |

## T023 — explicit process model

| Acceptance | Stav | Konkrétní důkaz | Hranice |
|---|---|---|---|
| T023-AC01 | VERIFIED_IN_SCOPE | `test_ac01_diamond_loop_exception_and_async_roundtrip_preserve_exact_ids`, `test_documented_fixture_loads_on_public_api_with_loop_and_no_guessed_branch_join` | Explicitní JSON struktura, nikoli discovery/observed execution |
| T023-AC02 | VERIFIED_IN_SCOPE | `test_ac02_approved_czech_label_never_changes_technical_truth` | Review stav je dodané metadata, ne nové approval rozhodnutí |
| T023-AC03 | VERIFIED_IN_SCOPE | `test_ac03_annotation_technical_injection_is_rejected` | Pouze allowlisted semantic overlay |
| T023-AC04 | VERIFIED_IN_SCOPE | invalidní revision/target/evidence input před/po; `test_pure_parse_and_serialization_perform_no_file_network_or_process_io` | Žádný model apply/store API |
| T023-AC05 | VERIFIED_IN_SCOPE | missing/stale/foreign/unused proof, truncation a kind/status negatives v `test_t023_define_business_process_model.py` | PARTIAL/UNKNOWN a no evidence upgrade |
| T023-AC06 | VERIFIED_IN_SCOPE | [note70](changes/70_defineBusinessProcessModel.md), [capability](process-model.md), schema/fixture; focused130 PASS; frozen full729 PASS/10 SKIP,515 hashes beze změny | Lokální model proof; publikace, exact-pair review a fresh CI jsou samostatné release gates |

## T010 — HTTP provider inventory (bounded PARTIAL)

| AC | Local evidence | Boundary |
|---|---|---|
| T010-AC01 | `test_two_services_in_same_repository_do_not_share_global_endpoint_identity` and two-repository `/orders` test | explicit service ownership; no inferred service realm |
| T010-AC02 | `test_contract_revisions_stay_separate_without_automatic_handler_binding` and contract-only test | contracts never prove handler, deployment or runtime |
| T010-AC03 | `test_actual_spring_class_method_mirrors_preserve_handlers_and_route_case` actual JDK21/K1/Spring6.2.2; dynamic-prefix test | exact annotation mirrors; unresolved/custom/inherited mappings remain UNKNOWN |
| T010-AC04 | malformed metadata/hash/edge tests and no-process/network/file/store mutation checks | pure projection only; source/declaration mismatches fail closed |
| T010-AC05 | explicit test scope, foreign context, missing ownership, legacy metadata and runtime-label/unbound-edge negatives | source evidence stays candidate; imported runtime binding unsupported UNKNOWN |
| T010-AC06 | README, architecture guide, status matrix and [change67](changes/67_catalogHttpProviders.md) |145 focused +strict596 PASS/10optional SKIP; main integration199 PASS; exact review/remote CI pending (billing blocked) |

Actual compiler is a static compiler fixture, not a real application runtime test.
Runtime acceptance NOT_RUN; no data availability or overall T004 completion claim.

## T003-S05-W03 — condition matrix

[Change116](changes/116_parseExtendedJpqlHql.md) opravuje canonical injection
v actual fixture; condition/property/profile assertions zůstaly stejné a
nový K1/K2 běh prochází.

| AC | Test and supported proof |
|---|---|
| AC01 | `test_actual_pinned_conditions_and_negated_profile_injection`; `test_actual_variant_input_and_classpath_freshness_are_isolated`: labelled real annotations, explicit variant inputs, independently stale config/JAR with unchanged second context/store |
| AC02 | `test_legacy_spring_rules_remain_readable_but_require_reinspection`; existing graph v1/v2/v3 tests, unchanged schema |
| AC03 | `test_unresolved_compiler_class_literal_never_proves_presence_or_absence`, typed malformed/unknown cases and `test_required_pinned_apis_missing_or_changed_fail_before_process`; no fabricated class absence/activation |
| AC04 | Actual pinned Spring6.2.2/Boot3.4.2 fixture and declared grammar/property/class scope; [change note50](changes/50_expandSpringConditions.md) records exact outcomes |


### T003-S07-W04 — bounded Kafka configuration identity

- AC01: `test_exact_cluster_topic_contract_release_and_profile_identity` uses
  actual base/blue properties and JSON contract: two same-topic clusters never
  match; distinct release never matches. Dynamic/cyclic/partial values and
  unsupported profile/config/contract remain UNKNOWN. No transport proof.
- AC02: optional workspace schema1 block; old HTTP services default unchanged;
  `test_config_and_contract_hash_changes_invalidate_bindings_without_source_mutation`
  reads graph/store v1/v2/v3. Legacy syntax nodes remain distinct.
- AC03: structural/path/ownership and context ambiguity fail closed; missing
  evidence creates UNKNOWN; snapshot race/cancellation and disk-cache failure
  publish no cache/source/store changes. Actual K1/K2 captured context test verifies
  precedence/freshness without implicit repair. It compares the canonical
  workspace reference as the exact repository and original JVM context ID.
  Password sentinel is absent from graph; offline source-only checks allow
  only existing Git baseline reads. [Current native check](changes/168_assertQualifiedKafkaContext.md).
- AC04: matrix remains PARTIAL; source contract scope/version and fixture are in
  compiler-inspection and [note54](changes/54_scopeKafkaBindingIdentity.md).


S07-W04 AC03 privacy correction: `test_sensitive_property_reference_never_exports_topic`,
`test_public_workspace_captured_property_privacy_and_freshness` and
`test_binding_cluster_alias_reference_privacy` exercise the public snapshot API
for direct/transitive property references. `kafka-binding-2` returns UNKNOWN and
no match before reading sensitive aliases; the full public graph redacts captured
sensitive values while original input bytes/cache/context hashes remain valid.
`test_public_kafka_projection_preserves_non_jvm_selection_identity` guards the
postvalidation projection boundary. Prior613 full PASS does not cover this later
review regression; note54 records separate current evidence.
## T024 — bounded trigger inventory

AC01/02: explicit and actual K1 HTTP/Kafka/scheduler candidates with production/test
separation. AC03/05: unsupported scheduler/K2 annotation capture, missing CFG,
canonical source/symbol/edge/proof/hash/scope negatives stay PARTIAL/UNKNOWN.
AC04: actual offline projection forbids subprocess and compares inputs/captured
checkout bytes; malformed inputs preserve last-valid artifact. AC06: capability
and note71 supplied; strict frozen full812PASS/10optionalSKIP is recorded in note71. Current-main
integration236PASS is recorded; final independent review/merge remain pending (PR59).
Focused41PASS and current-base199PASS (actual K1/K2 included), no runtime observation.

## T003-S06-W04 — Explicit persistence realms (VERIFIED_IN_SCOPE)

`tests/test_persistence_realms.py` covers two databases sharing stream main with
different actual offline migrations/targets, exact duplicate-pair rejection,
shared migration-path isolation, delimiter/percent IDs, quoted-dot SQL component
collisions and metadata tamper. Actual K1/K2 contexts over the same entity retain
separate native/JPQL scope, idempotent local reprojection and selected T015 access.
Two actual persistence units bind the same entity to their own DB/schema/table
with XML provenance; ambiguous PU produces no physical claim and preserves store.
The new current-JPA layer rejects missing/partial/foreign realm proof. Legacy
source-only regex fields remain readable, with no new strong physical link.

Final strict full: **1348 PASS, 10 SKIP in1583.75s**, mandatory workers/K2/Spring/
HTTP flags, XML1358 tests/0failures/0errors. Exact HEADb75370d and all623 frozen
input hashes remained unchanged. Earlier182PASS+setupERROR is a partial result,
not the final full. See change note74 and persistent validation receipts.

Supported physical bindings are non-renamed replay tables/columns. Valid renamed
objects with stable creation IDs currently remain UNKNOWN; S06-W08 supplies the
creation-identity lifecycle follow-up. Broader provider, grammar, schema lifecycle,
deployment and populated-data availability are not proved. S06 remains PARTIAL.

## T003-S07-W06 — HTTP client intent, omezený compiler subset

| ID | Stav | Přímá evidence |
|---|---|---|
| AC01 | VERIFIED_IN_SCOPE | `test_http_client_execution.py`: actual Spring6.2.2/Reactor3.7.2 Java v K1/K2; cold publisher vs same-origin terminal, RestClient retrieve/body/exchange; explicit property source/profile/SHA provenance |
| AC02 | VERIFIED_IN_SCOPE | `test_old_graph_store_versions_remain_readable` schema1/2/3; legacy coverage UNKNOWN; additive IR optional, fresh HTTP version/input fingerprint validated |
| AC03 | VERIFIED_IN_SCOPE | Escaped/captured/stored/returned/unknown operators, unrelated terminals, reference and local fake negatives; URI credentials removed; malformed IR/config snapshot reject before store write |
| AC04 | PARTIAL_MILESTONE | [Supported matrix](compiler-inspection.md#http-client-intent), [note63](changes/63_classifyHttpClientExecution.md); Kotlin missing bindings UNKNOWN, no runtime HTTP/availability or complete S07/T003 claim |

Lokální přesné výsledky a explicitní neprovedené remote gates jsou v note56.
Remote Actions billing je BLOCKED; lokální evidence nenahrazuje povinné CI.

S07-W06 review follow-up (rule2): actual K1/K2 throw/ternary/update/resource negatives, URI callback and Feign path-prefix boundaries, unsupported properties override, embedded scheme-relative URI privacy, and stale-v1/no-process/no-mutation proof are covered by `tests/test_http_client_execution.py`. Exact final checks are in change63; runtime HTTP/data availability remains UNKNOWN.

## T025 — local technical process path

| Acceptance | Bounded evidence | Remaining gate |
|---|---|---|
| AC01 | Public diamond and actual Javac/K1: no left↔right path, nested bodies and returns_to | Source closure/full/final review |
| AC02 | Recursion/dispatch/depth/async boundaries retain original call-site; actual target/complete/receiver mutations cannot expand another body | Bounded source CFG only; no runtime claim |
| AC03 | Existing flow.process root overflow + typed output budgets1/2/3 preserve explicit node-limit boundary | No unbounded root copy |
| AC04 | Input bytes and last-valid artifact unchanged for malformed/foreign proof; actual offline path forbids subprocess/network | Pure API writes nothing |
| AC05 | Canonical declaration, source file scope/hash, selected context and both call-site edges/proofs; missing CFG/unsupported legacy remains UNKNOWN/PARTIAL | Current physical snapshots are caller responsibility |
| AC06 | [Capability](process-paths.md), [note73](changes/73_buildLocalProcessPath.md), README/status updates | T024 PR59 dependency, required full and release pending |

T025-AC04/05/09. Nová Javac 21 regrese ověřuje lokální trigger z jednoho ze
dvou fyzických repozitářů s aktuálním compiler kontextem. Definice, technický
pohled a T030 souhlasí na vybraném kontextu a vstupní graf, inventář a soubory
zůstávají shodné. Dříve čitelný ProcessView s cizím výběrem T030 stále odmítne.
[Change190](changes/190_bindLocalProcessContext.md).

Sloučený [#174](https://github.com/p-rum/kgmaker/pull/174) na `cb9848520b05`
má 19 cílených PASS bez SKIP, včetně Javacu, Kotlin K1, striktní validace
obálky výběru a čtení starších grafů. Širší T025 zůstává PARTIAL.
[Doklad sloučení a kontroly](changes/192_recordLocalProcessContextMerge.md).

## T011 — typed HTTP consumer inventory

AC01 lazy/static intent, AC02 dynamic URI/source identity, AC03 actual Feign and
WebClient occurrences, AC04 offline/input preservation, AC05 malformed source/
edge/scope/owner/SHA and selected stale siblings are in
`tests/test_t011_catalog_http_consumers.py`. AC06 documentation and actual outcome
are in [change76](changes/76_catalogHttpConsumers.md) (historical strict full1373PASS/10optionalSKIP). Current portable actual capture and full-suite repair are recorded in [change116](changes/116_parseExtendedJpqlHql.md); runtime NOT_RUN.

[Change352](changes/352_captureTypedTypeScriptPost.md) records bounded
TypeScript DOM POST definition evidence. The native controls cover exact
explicit W07 releases, ambiguity, stale source, shadowing and spread
options. The eight-case selection passed with zero skips, raw exit 0.
Runtime and T047-AC09 mutation impact retain their separate scopes.

## T025 revision2 — compiler local operation evidence (candidate)

T025-AC07–09 require the actual typed local-literal chain in both JVM backends,
unsupported/error/legacy cases, exact IR/source/context/CFG proof mutation guards,
finally-clone and workspace preservation, and unresolved control transitions.
`tests/test_local_operation_proofs.py` contains these candidate checks. Executed:
pre-feature actual RED1FAIL0.73s, explicit protocol11PASS and legacy/model/protocol
120PASS2actualDESELECTED4.44s. JavaFrontend source-only javac compilation passed;
both fresh workers built successfully; initial matrix36PASS1ERROR is preserved.
After origin and proof-retention corrections,39purePASS and bounded actual K1
workspace/process1PASS4.69s; corrected complete matrix/full remain pending. No
T026 or whole T025/T003/T004 completion is implied by this row.

T025-AC04/05/08/09. Five malformed block-reference variants verify that scope
projection preserves the source metadata without retaining its evidence. The
scoped process and graph suite passed 113 tests with zero skips using actual
K1/K2 on main `8ff2529`. The original delivery remains in history. Fix
[#122](https://github.com/p-rum/kgmaker/pull/122) was merged in
[#127](https://github.com/p-rum/kgmaker/pull/127). Broader
acceptance remains PARTIAL.
[Per-step evidence](changes/136_preserveMalformedCfgEvidence.md).

## T026 — lossless business-step projection (candidate)

| AC | Concrete public-contract test in `tests/test_t026_collapse_business_steps.py` | Evidence |
|---|---|---|
| AC01 | actual Javac literal-local collapse; ordered roundtrip; parallel edges; finally clones and unused exit | Actual K1/K2; final full 1566PASS/10SKIP v 1532.43s |
| AC02 | disconnected equal DTO; diamond remains separate | 95 T026 cases in strict full |
| AC03 | field/call/finally actual boundaries; decisions/loops/exception/unknown boundary matrix | Strict full includes actual and pure cases |
| AC04 | immutable inputs on invalid/stale/foreign/tampered proof, no subprocess/network; structural budgets | No write/publish API |
| AC05 | aggregate SYNTAX evidence remains UNRESOLVED/PARTIAL; scope/context/method/proof guards | No runtime promotion |
| AC06 | README, capability, status and change82 | Source APPROVE cff803c; strict full 1566PASS/10SKIP v 1532.43s; PR65 merged32a3bca, metadata-only integration |

## T027 — HTTP process boundary

Delivery MERGED ([PR105](https://github.com/p-rum/kgmaker/pull/105),
`93c52d338ea273175b9c0ed5a7a5477ae6bf2de0`); historical approved
HEAD `82eef329` integrates main `ec05a329fe2e51dbfe0eb47888bed037a251b8bf` with MERGED
PR101–104. New targeted run: **200 PASS / 0 SKIP, 10.76 s** (191 public cases +
9 reviewer reproductions), actual Javac/K1/K2. Independent exact integration review
passed 200 / 0 SKIP in 13.00 s before merge; status reconciled in change127.
Historical validation after the original corrections:
**187 PASS / 0 SKIP** in T027/T014/T025/T026 with prepared JDK21/Javac/K1/K2;
the final terminal-only and request-origin guards were then verified by
**38 PASS / 0 SKIP** (29 public T027 cases + 9 independent reviewer reproductions).

| Acceptance | Concrete public-contract test | Current evidence / remaining gate |
|---|---|---|
| AC01 | `test_public_t014_projection_links_cross_repository_client_callsite_to_target_process`, `test_invalid_remote_endpoint_or_binding_cannot_authorize_expansion` | VERIFIED_IN_SCOPE; exact T014 version, HTTP endpoint direction, service/context and stale guards |
| AC02 | `test_ac02_incompatible_or_nonresolved_release_stays_external`, `test_public_t014_incompatible_release_without_candidate_edge_remains_external` | VERIFIED_IN_SCOPE; incompatible selector and ambiguity have no handler winner |
| AC03 | `test_ac03_missing_target_cfg_retains_external_boundary_and_local_continuation`, `test_terminal_only_target_does_not_supply_a_cfg_body` | VERIFIED_IN_SCOPE; unavailable body remains external, local continuation survives |
| AC04 | `test_ac04_bad_input_and_failure_boundary_do_not_mutate_inputs`, `test_normal_response_retains_original_witness_without_mapping_server_errors` | VERIFIED_IN_SCOPE; immutable inputs, original exception edges retained, expanded-CFG reachability prevents false REQUEST/RESPONSE paths |
| AC05 | `test_target_selection_must_match_boundary_scope`, `test_imported_target_truncation_and_limits_remain_visible`, `test_local_and_remote_and_imported_coverage_are_preserved` | VERIFIED_IN_SCOPE; selected scope and every imported limitation preserved; runtime/availability UNKNOWN/NOT_OBSERVED |
| AC06 | [Capability](process-paths.md#explicit-http-process-boundary-t027), README, status and [change123](changes/123_crossHttpProcessBoundary.md) | VERIFIED_IN_SCOPE; PR105 merged after independent APPROVE; integration tests/semantic audit in change123, delivery reconciliation in change127; full suite/remote CI NOT_RUN |

## T003-S06-W06 — NamedQueries a named native queries (MERGED / VERIFIED_IN_SCOPE)

Aktuální integrační evidence 2026-11-15; [change120](changes/120_namedQueryContainers.md).
JPA rule `annotation-source-v9-named-query-containers`; skutečný Javac 21.0.13.0.3.
Dodání `MERGED` ([PR102](https://github.com/p-rum/kgmaker/pull/102), commit
`9f88d8463b3c968592f0f1937736b752dfccee1d`). Historická společná cílená sada nad
HEAD `00603901`: 205 PASS / 0 SKIP, 36.87 s (W06 117 + runtime 88); nezávislé
review opakovalo 205 PASS / 0 SKIP, 37.88 s. PR103 zachovává obsah W06/runtime
zdrojů; nejde o nový běh této sady ([change121](changes/121_invalidateDerivedViews.md)).

| Acceptance | Konkrétní evidence |
|---|---|
| T003-S06-W06-AC01 | `test_actual_javac_named_query_containers_reference_parameters_and_projections`: kontejnery, repeatable JPQL/native, XML root/entity, named/positional parametry a projekce; trojitá duplicita, chybějící jméno/tělo, XML/anotace a malformed tělo. `test_actual_named_queries_select_xml_persistence_realm_without_cross_binding`: dva publikované kontexty, žádný cross-realm fallback. |
| T003-S06-W06-AC02 | `test_legacy_named_query_metadata_remains_readable`: v1/v2/v3; structured compiler roundtrip; existující `test_jpql_hql_grammar.py` a `test_orm_xml_overrides.py`. Graph schema ani worker protocol se nemění; framework rule v9 vyžaduje refresh. |
| T003-S06-W06-AC03 | `test_actual_named_query_strict_rejection_cancel_timeout_preserve_store`: strict invalid XML, cancellation a skutečný worker timeout zachovají byte-identický store. `test_actual_offline_scan_and_hook_preserve_named_query_evidence`: zákaz subprocess; pure projection nemutuje vstup. Foreign container/class a malformed XML nevytvoří binding. `test_public_native_query_lexical_boundaries_and_statement_intent` a actual Javac fixture ověřují, že SQL literály/komentáře nevytváří tabulky a komentovaný UPDATE/DELETE zachová write/delete intent. |
| T003-S06-W06-AC04 | `fixtures/named-queries/Model.java`, `orm.xml`; testy výše a přesný příkaz/výsledek v change120. Ověřené compiler fakty nepovyšují runtime/data availability. |

Hranice: native SQL poskytuje statické přesné table/type bindings, nikoli provider
validaci; result-set mapping je PARTIAL. `@Param` aliasy, implicitní repository
named convention, dynamické EntityManager lookupy a samostatná actual Kotlin
container matice nejsou tímto scope garantovány. Celý T003-S06 není dokončen.

## T003-S06-W08 — bounded schema compatibility (VERIFIED_IN_SCOPE)

Dependency W04 PR62 merged. Current main c193748 (Return+Kafka+HTTP ambiguity)
is integrated; final independent exact-pair review/ready/merge remain separate.

| Acceptance | Supported proof / tests | Actual evidence |
|---|---|---|
| W08-AC01 | `tests/test_schema_compatibility.py`: actual Javac FIELD/PROPERTY/inherited, canonical descriptors, null/decimal, PK/UK, explicit ManyToOne FK, current target rename/drop/incarnation | Both K1/K2 distributions; strict full ced1591PASS/10optionalSKIP; Return67 matrix174PASS/0SKIP. Local, CLI and workspace parity after LF/CRLF refresh is recorded separately. [Change160](changes/160_bindJvmSourceBytes.md) |
| W08-AC02 | Legacy graphv1/v2/v3 readable; absent fingerprint/canonical witness UNKNOWN | Included own public matrix and full; no migration guessed |
| W08-AC03 | Exact selected realm/context/SHA/snapshot, custom same-name types/SQLdomain UNKNOWN, malformed member and unknown version negatives, no mutation/availability promotion | P1/P2 source findings closed, actual guard29PASS and current matrix; full1471 inputs unchanged |
| W08-AC04 | README, capability/CLI, note78, current state and exact source evidence | Final parent pure HTTP ambiguity4PASS/0SKIP0.56s; no repeated full/build solely for parent |

Full1591PASS/10optionalSKIP1646.65s is attributed only to ced9717; current
Return174PASS/0SKIP248.87s only to67b8341. No runtime/data/deployment proof.
Unsupported XML effective constraints, naming/converters/composite/defaulted FK
remain UNKNOWN; no whole S06/T003/T004 completion claim.

### T010 rev2 — colliding normalized variants (VERIFIED_IN_SCOPE)

AC03–05: `tests/test_http_provider_ambiguity.py` covers actual JSON aliases,
two service realms, method/sibling separation, deterministic order and duplicate
records, YAML distinct locators and immutable caller inputs. Original actual focus149PASS/0SKIP; strict full493:1605PASS/10SKIP1683.18s; Return-parent e740 composition284PASS/0SKIP219.41s. Full and focused source attribution stay distinct; no runtime/deployment or whole-milestone claim. See change88.
### T003-S07-W04 revize2 — historické code/group ověření před integrací

`tests/test_kafka_code_bindings.py` přidává actual Java listener/send v obou
backendech, Kotlin K1 listener a explicitní Kotlin K2 PARTIAL negative (pinned
backend nemá method annotations). Replay mutation testy mění annotation mirrors,
realm, range a compiler witness; config-only/SOURCE_ONLY nejsou code proof.
Schema2 public snapshot ověřuje explicitní původní code refs, group property
provenance, subscription a private-property redakci; cizí ID/context/SHA se
nepovýší. Regex nikdy není exact-topic join. Current-parent19b focus102PASS/0SKIP
a strict full1576PASS/10optionalSKIP v1536.69s drží1477 frozen input hashů beze
změny; source composition má nezávislé root APPROVE. Revize2 byla sloučena
v [#69](https://github.com/p-rum/kgmaker/pull/69). Tento historický běh zůstává
vázaný na uvedenou revizi. K2 listener metadata zůstávají PARTIAL a runtime/data
availability UNASSESSED. Viz note77.

## T006/T008 revision2 — derived context role boundary

T006-AC07–08 and T008-AC07–09: `tests/test_context_roles.py` covers full mixed and
config-only public snapshots, T010/T011/T015/trigger consumers, historical captured
hashes versus role freshness, malformed/unknown version/identity/input/realm,
source/compiler pins, original strict foreign paths and immutable full inputs.
The coalesced existing T005–T010/T015/Kafka/trigger regressions passed294/0SKIP
(9actual deselected). A separate pure replay of the actual current-parent Kafka
capture retained2CURRENT compiler contexts across5projections with no process,
network or input/store mutation. Common runtime/test are exact in combined descendant `2df55ff`: strict full 2587 PASS / 10 exact optional SKIP, 2042.93 s, all 4897 hashes and five member inventories unchanged. All 1966 Common-parent IDs occur in that one XML: 1956 PASS / 10 optional SKIP. Current-parent actual focus 217 PASS / 0 SKIP. This is descendant superset evidence, not a standalone Common full or T016/runtime availability acceptance; final exact-pair review/merge is separate.
## T003-S07-W05 — retry/DLT policy

Aktualizace 2026-11-20 pro AC01 a AC03. Seznam nebo objekt v identitě kontextu
vykázaly čtyři TypeError na baseline. Opravená projekce vyloučí vadný uzel a
process report vrátí neprázdné UNKNOWN. Java, Kotlin a související HTTP testy
mají 240 PASS / 0 SKIP. Oprava je sloučena v [#127](https://github.com/p-rum/kgmaker/pull/127). Širší rozsah zůstává PARTIAL. Viz [výsledek integrace](changes/143_recordCompilerIntegrationMerge.md).
[Přesné důkazy](changes/141_handleInvalidKafkaPolicyContext.md).

AC01–04 map to `tests/test_kafka_retry_dlt.py` and [note87](changes/87_captureKafkaRetryDlt.md).
Current-parent coalesced actual/pure470PASS/0SKIP186.44s preserves1620input hashes.
Historical initial6PASS and pure-only replays remain distinct in note87. Current
source has independent focus closure; strict full647 passed1908/10; current-parent pure23PASS,
final exact-pair review/ready pending. No runtime/delivery or whole-S07 completion follows.


## T012 — Kafka interface catalogue (verified bounded scope)

T012-AC01–AC05 map to `tests/test_t012_catalog_kafka_interfaces.py`: separate realms
and consumer groups, canonical send versus config-only/NewTopic, immutable public
and private proof inputs, exact qualified Node/source/edge tuple guards, selected
and historical contexts, regex and Kotlin K2 annotation UNKNOWN. All105 own IDs
PASS in combined descendant2df55 strict full2587PASS10exactoptionalSKIP2042.93s;
all2071 parent IDs present there are2061PASS10SKIP. Corrected own actual selection
10PASS/0SKIP36.89s; current-parent coalesced444PASS/0SKIP370.90s. AC06 docs and
preserved failures/limits are in note81. Main/Common dependencies merged; exact
finalpair review/merge separate. No standalone parent full or transport observation.

T012-AC01/02/04/05 and T019-AC01/03 use actual Javac LF and CRLF catalogues
from the same source text. Both groups and broker realms survive in the API
and CLI. A workspace inventory with a substituted normalized digest fails
closed. [Exact regression and evidence](changes/160_bindJvmSourceBytes.md).

T012-AC04 a AC05 mají nový případ Kafka katalogu se skutečným K1, stejným
repo ID a výslovným modelem produkčního source setu. Katalog zachová oba
statické consumery a odmítne chybějící, duplicitní nebo změněný veřejný
File i pozměněnou soukromou klasifikaci. Vstup a uložené soubory zůstaly
shodné po čtení. Opakovaná kontrola čerstvých bajtů odmítá i změnu pouze
konců řádků mezi ověřením snímku a čtením uzlu. AC06 a meze jsou v
[Change179](changes/179_validateKafkaProjectModelFiles.md).


## T013 — explicit versioned contract attachments (verified bounded scope)

T013-AC01 content revisions/stable original IDs, AC02 no DTO-name compatibility,
AC03 generated-origin binding preserved as stale after contract changes, AC04
bounded read-only/immutable capture/attachment and AC05 selected scope/context,
ambiguous operations and external/malformed pointers map to
`tests/test_t013_attach_interface_contracts.py` (43 PASS) and actual K1/K2 captured
Kafka revisions `tests/test_t013_captured_kafka_contracts.py` (2 PASS). All45 own IDs
PASS in ONE combined descendant2df55 strict full2587PASS10exactoptionalSKIP2042.93s;
ALL2116 parent IDs in that XML are2106PASS10SKIP, not a standalone parent full.
Corrected current-composition focus444PASS0SKIP370.90s and pure59PASS3.03s retained.
AC06 [change85](changes/85_attachInterfaceContracts.md) explains actual capture,
payload-type UNKNOWN, stricter invalid-input helper limits and preserved failures.
T012 dependency merged; independent finalpair review/ready/merge separate.

T013-AC01 through AC06 have additional scoped [Change 392 evidence](changes/392_verifyKafkaRawReleasePin.md). A real K1 capture before and after
a terminal LF-to-CRLF schema edit verifies the raw release rejection,
read-only source fence, and recovery of one exact source-only Kafka edge.
The ordinary run has one optional pinned Maven prerequisite skip for this selector. Overall
acceptance remains PARTIAL.

## T030 — pure process-label packet (candidate)

| AC | Concrete public proof | Current result |
|---|---|---|
| AC01 | exact existing targets/origins/proofs, order/generation invariance, changed content/doc/ordered collapse hash | 153purePASS; all47T030 actualPASS in descendant2df55 |
| AC02 | tiny mandatory overflow, complete omissions, UTF8, exact adjacent char/token cost and hard-envelope failure | 153purePASS; all47T030 actualPASS in descendant2df55 |
| AC03 | no I/O/process/network/feature.prepare; raw label/config/proof/doc/error sentinel and ref-only provenance | 153purePASS; all47T030 actualPASS in descendant2df55 |
| AC04 | success/error deep equality; cyclic/shared/huge preflight before model copy; no last-artifact write | 153purePASS; all47T030 actualPASS in descendant2df55 |
| AC05 | captured structured conflicts, selection scope/context rejection, unsupported/unresolved/truncated preservation | 153purePASS; all47T030 actualPASS in descendant2df55 |
| AC06 | spec Rev2, Python API/capability docs, note90, descendant proof | exact final review/PR pending |

No model call, semantic approval, T031 apply or T034 CLI is supplied by this row.

T030-AC01/04/05. Cílený doklad T025 → T030 zachovává lokální identitu a vazby na
scope a baseline v Javac 21 workspace se dvěma kontexty. Cizí kontext se
stále odmítá. Neznámá pole obálky výběru se zachovají pro přísnou validaci,
která je odmítne kódem `UNSUPPORTED_SELECTION_SHAPE`. Širší acceptance T030
zůstává PARTIAL.
[Change190](changes/190_bindLocalProcessContext.md).

T030 full support is ONE actual descendant2df55 run2587PASS10allowedSKIP, not a
standalone parent full. ALL1990parent IDs classified1980PASS10allowedSKIP; all47own
PASS. Original32AST/35globalbindings+byteprefix and whole testfile exact; see
[bounded proof](validation/t030-descendant-proof.json). GHCI optional/unverified.

Current main2a (Common/T012/T013 merged) requires all2116current-main parent
identities plus47T030 cases:2163total,2153PASS10sameallowedSKIP in actual2df.
OriginalT0301990 is also fully contained. This is an exact source/ID-union proof,
not a new parent collection/full/test execution. Original47own cases remain PASS.
## T046 — Offline delivery workflow

| Požadavek / acceptance | Implementace | Ověření / scénář |
|---|---|---|
| T046-R01 / AC01 | artifact_templates, template CLI, init | test_artifact_templates: defaults, custom content, hash, preserved edits, collision and symlink guards |
| T046-R02 / AC02–03 | testgen prepare/validate/apply/export | test_delivery: existing-function E2E, actual PASS then deliberate behaviour FAIL, framework/target ambiguity |
| T046-R05 / AC04 | schema_errors, JSON/CSV export | test_synthetic_data + delivery negative dataset, foreign-key and preflight tests |
| T046-R03 / AC05 | provenance journal, trace sync/show/check | delivery forward/backward traversal, requirement/test/data refs, staleness and missing actors |
| T046-R04 / AC06 | policy, decisions, workflow save gate | delivery optional gate, direct-save bypass rejection, review source binding and agent rejection |
| T046-R05 / AC07–08 | workflow v1/v2, CAS, atomic state | delivery ID preservation, journal tampering, writer conflict, invalid-input zero mutation and Git-only metadata process guard |

Výsledky skutečných běhů a limity prostředí jsou v change notes 56–61. Testovací
návrh má NOT_RUN; výsledek unittest E2E je oddělená validační evidence. Tato tabulka
nenahrazuje review ani chybějící pytest/compiler/GitHub CI běhy.

T046 revize 2 doplňuje protipříklady review: delayed creator + immutable history
(test_provenance), canonical protected code/data paths + FK missing-vs-null +
record/direct-save gate + all trace CAS routes (test_delivery) a recursive typed
enum equality (test_synthetic_data). Každý scénář před opravou reprodukoval chybu;
nové běhy nejsou zaměňovány s původními 198 testy.


T046 integrace 2026-11-05 nad main9eec41a: 52 cílených pytest PASS; dostupná celá sada 1152 PASS /1045 SKIP, bez failures. Skips nedokládají nepřipravené toolchainy. Přesné limity jsou v change61; GH CI je podle T045 revize 2 doplňující evidence. Nové exact-pair review není nahrazeno historickým review.

## T003-S07-W07 — explicit remote mapping draft

| AC | Current evidence | Pending |
|---|---|---|
| AC01 | Actual HTTP Java/Kafka K1/K2 mapping, explicit v1/v2 pairing, ambiguity and Kotlin HTTP UNKNOWN;334 unique source-specific cohort PASS | Final current-parent pair |
| AC02 | Strict optional manifest/capture version, existing workspace regressions; all1973 parent IDs covered in combined2df full | Exact refreshed composition review |
| AC03 | Actual/public realm/operation/hash/release/ambiguity/privacy/no-I/O/transport/budget negatives;334 cohort PASS | No runtime/availability proof claimed |
| AC04 | [contract](remote-contract-mapping.md), [note91](changes/91_planRemoteContractMapping.md); combined2df2587PASS/10approvedSKIP, W07-parent1963PASS/10SKIP | Final independent review |

The full ran on combined descendant2df55ff8, not standalone W07. Historical
failures and partial runs remain separately attributed in note91.

## T031 — read-only annotation validation (final review candidate)

| AC | Concrete public proof | Actual result |
|---|---|---|
| AC01 | Self-rehashed allowlist, stale current-process/docs/context/budgets rejection | PASS |
| AC02 | Czech group/outcome proposals, unchanged technical subtree and fingerprints | PASS |
| AC03 | All overlapping-field and captured documentary conflicts retained for review | PASS |
| AC04 | NoIO/immutability/error privacy/no partial proposals/bounded structures | PASS |
| AC05 | Forged refs/status/technical fields rejected; unsupported coverage unchanged | PASS |
| AC06 | SpecRev2/API/docs/note92 + bounded actual proof | Final exactpair review/PR pending |

ALL76owncases PASS in ONEactual descendant2df55 full2587PASS10allowedSKIP, not
standaloneT031. Original2066parentIDs2056PASS10SKIP. Currentmain5ffe2252 +own76
source/IDunion2328 gives2318PASS10sameSKIP fromthatXML; no new test/collection.
Whole module/testfile exactactual; T03032AST/35globals prefix+6disjointbindings.
See [bounded proof](validation/t031-descendant-proof.json). GHCI optional/unverified.

Explicit stack T030070. Its47tests and complete original module AST/byte prefix
are unchanged; full proof is pending, not inferred from these pure results.

## T032 — explicit local semantic review (historical checkpoint, 2026-11-07)

| AC | Concrete public evidence | Result |
|---|---|---|
| AC01 | Same operation/no rewrite; historical retry cannot rewind head | PASS |
| AC02 | Real processes+threads CAS; stale/different operation conflict | PASS |
| AC03 | Changed explicit baseline/capture revalidation; scope isolation | PASS |
| AC04 | Pre/postpublication failure/cancel; unchanged inputs and lastvalidJSON | PASS |
| AC05 | Documentary namespace; conflict blocks; safe error/bounds/unsupported paths | PASS |
| AC06 | Spec/API/docs/note94 + actual descendant proof | Final exactpairreview/PRpending |

All36owncases PASS in ONEactual2df55 full2587PASS10allowedSKIP; whole module/testfile
and currentT031 dependency exactactual. Original2102parent2092PASS10SKIP; current
2328main+36union2364=2354PASS10sameSKIP. Derived source/IDunion, not newexecution
orcollection. See [proof](validation/t032-descendant-proof.json). GHCIoptional/unverified.

Source `tests/test_t032_persist_process_review.py`:36PASS1.93s. Combined inherited
pure regression269PASS94SKIP8.74s; compiler cases SKIPPED without native execution.
The separately frozen T030/T031 full is not evidence of T032 full validation.

### Oprava opakovaného čtení kontextu T032

[PR #132](https://github.com/p-rum/kgmaker/pull/132) je od 2026-11-21 MERGED do main
jako `4011825b15e4b65e1f57576a0986ca05b3cf810e`. Výsledný tree
`d8021d4f2eefe3b1576c75ed66e7e5f71d642fbd` odpovídá ověřenému kandidátu.
[Záznam integrace](changes/152_recordNormalizedProcessReviewMerge.md) obsahuje SHA a výsledky.
[Předslučovací záznam](changes/147_replayNormalizedProcessContext.md) zachovává reprodukci
na `17e9e736`, původní ověření na `fad4fc6` a přenos na `c2885a6`.

| Acceptance | Ověření | Důkaz |
|---|---|---|
| T032-AC01/03 | VERIFIED_IN_SCOPE | Skutečný Javac/JDK21 graf přes T024/T025/T027–T029 dříve vyvolal `UNSUPPORTED_SELECTION_SHAPE`. Po opravě T032 zaznamenal revizi 1 a načetl `APPROVED`. Test `test_public_persists_normalized_capture_and_rechecks_raw_binding` ověřuje idempotenci, zachované hashe a `NEEDS_REVALIDATION` po změně. |
| T032-AC02/04 | VERIFIED_IN_SCOPE | Cílená sada zachovává CAS dvou procesů a vláken. `test_invalid_candidate_and_stale_initial_head_leave_no_coordination_state` ověřuje prázdný adresář po neplatném kandidátu i konfliktu prvního headu. |
| T032-AC05 | VERIFIED_IN_SCOPE | `test_review_store_rejects_modified_normalized_context_bindings` odmítá změny i po přepočtu řetězce hashů. `test_forged_hash_binding_is_not_a_raw_context_capture` zachovává vstupní kontrakt T030. |
| T032-AC06 | VERIFIED_IN_SCOPE | Sloučený POSIX rozsah. 3698 PASS / 2 SKIP / 0 FAIL / 0 ERROR v úplné cloudové sadě, z toho 43 T032 PASS. Reálný uložený Javac 21.0.6/K1 kontext prošel. T045 APPROVE je doložené pro přesný pár. GitHub Actions NEOVĚŘENO. Windows zápis a T034 zůstávají mimo tento rozsah. |

### Read a recorded T032 review head

T032-AC03–AC05 scoped verification on the local candidate covered exact history
selection, revalidation, invalid and missing heads, and a damaged later journal entry.
The three regressions passed within a 141-case run with zero skips. See the
[implementation and test evidence](changes/344_readHistoricalProcessReview.md).
[#329](https://github.com/p-rum/kgmaker/pull/329) merged as `6d6ce2dc` with the scoped regular-file read correction.
The T032-AC04 follow-up covers refusal before opening an ordinary directory
at the journal path in both read modes. The format-v1 validation, write and
paired-comparison scopes are tracked in the same record.

## T033 — read-only process catalog (final review candidate)

| AC | Concrete public evidence | Result |
|---|---|---|
| AC01 | Same label distinct trigger identity; explicit multiple triggers | PASS |
| AC02 | Candidate never approved; alias preserves every member review/label state | PASS |
| AC03 | Missing/stale/context trigger remains inactive historical, partial absence qualified | PASS |
| AC04 | No writes/network/process execution; immutable valid/invalid snapshots/store | PASS |
| AC05 | Scope/context/collision/alias/caps/privacy negatives; outcomes/owner/uncertainty retained | PASS |
| AC06 | SpecRev2/API/docs/note96 + actual proof | Finalexactpairreview/PRpending |

All37owncases XMLPASS in ONEactual2df55 full2587PASS10allowedSKIP; wholemodule/
testfile+5processdependencies exactactual. Original2139parent2129PASS10SKIP;
currentmain2364+37source/IDunion2401=2391PASS10sameSKIP. No new run/collection.
See [proof](validation/t033-descendant-proof.json). GHCIoptional/unverified.

## T034 — lokální technický JSON render

Rozsah zahrnuje [čtecí katalog současných lokálních kandidátů](process-paths.md#read-only-process-list-t034) a [přípravu a validaci z explicitních souborů](process-paths.md#prepare-and-validate-supplied-process-files-t034).
Dílčí T034-AC01 a AC03–AC06 pokrývají přímý technický Mermaid nad stejným
`ProcessView` pro spouštěč, aktuální ID a výslovný pohled. Sonda ověřila přesné
piny, ekvivalentní diagram a chyby bez zápisu, skutečný parser také uzly a
hrany diagramu. Vyhledání historických revizí má samostatný rozsah.
[Doklad Mermaid CLI](changes/285_renderCurrentProcessMermaid.md).

| Kritérium | Ověření | Důkaz |
|---|---|---|
| T034-AC01 | PARTIAL | `test_workspace_entry_and_stored_process_use_one_current_canonical_view` ověřuje shodné JSON bajty pro přesný trigger a explicitní ProcessView v reálném Javac workspace se dvěma službami. Přímo na [merge #221](https://github.com/p-rum/kgmaker/pull/221) stejný nativní test ověřil i průchod z `process list` podle stejného deterministického ID bez dodaného pohledu. V explicitně připnutém workspace odpovídá ID, revize 1, JSON i jeho otisk. Dodaný pohled může použít vlastní ID a jinou revizi. Vyhledání uložených a historických revizí zůstává otevřené. [Příkaz pro aktuální proces](process-paths.md#read-only-process-render-t034) · [Doklad aktuálního ID](changes/236_renderCurrentProcessId.md). |
| T034-AC02 | PARTIAL | Na přípravném výřezu `process review` odmítl chybný vstup kódem 2 a zastaralý token či head kódem 3 bez změny vstupů a posledního validního store. Kanonický doklad UTF-8 a bezpečné opakování po ztrátě dokladu zachovaly bajty i mtime store. Přímo na [merge #210](https://github.com/p-rum/kgmaker/pull/210) veřejné `process review` vydalo `COMMITTED` i při ASCII stdout. Přesné opakování vrátilo doklad téhož rozhodnutí s příznakem `idempotent` a raw kódem 0. Bajty i mtime vstupů a uložené revize zůstaly shodné. Přípravný běh `process apply` ověřil odmítnutí neplatného vstupu a store kódem 2, zastaralé revize a tokenů kódem 3, i přesné opakování po ztrátě výstupu. Na [merge #213](https://github.com/p-rum/kgmaker/pull/213) přesný příklad s ASCII stdout uložil návrh `PENDING` se stavem rozhodnutí `EMPTY`. Opakování bylo idempotentní. [Doklad souborového review](changes/226_reviewExplicitProcessFiles.md) · [Souborový apply](process-paths.md#apply-supplied-process-files-t034). |
| T034-AC03 | VERIFIED_IN_SCOPE | Stejný test ověřuje původní `flow render --view process` s Javac a CFG schema 1. |
| T034-AC04 | VERIFIED_IN_SCOPE | Shoda bajtů vstupů, indexů a posledního validního JSON při chybném výběru, revizi, souboru, pinování a chybějícím původním indexu. Chybný výslovný pin druhé služby skončí u všech tří variant exit 2. Průchod podle aktuálního ID zachová také mtime zdrojů, vybraných vstupů a indexů. Historický jinak platný ProcessView se stejným baseline skončí exit 3. Seznam zachoval vstupní bajty při úspěchu a při chybě pinu nebo indexu. Kontrola 256 spouštěčů odmítla nadlimitní výběr před sestavením pohledů. `test_explicit_prepare_failure_preserves_files` a `test_explicit_validate_failure_preserves_files` ověřily neměnnost vstupů a posledního artefaktu při chybné vazbě, cestě, kandidátovi a výstupním limitu. Kontrola souboru změněného při čtení vrátila exit 3 před výstupem. |
| T034-AC05 | VERIFIED_IN_SCOPE | Přesný kontext `orders`, scope, provenance a obě větve zůstávají v PARTIAL výsledku. Render cizího scope podle spouštěče nebo aktuálního ID nevydá JSON. `--strict` vydá shodný JSON s exit 4 pro obě tyto varianty. Seznam zachoval `PARTIAL`, přesný kontext a důkazy. Prázdný test scope má nula řádků a `UNKNOWN`. `test_explicit_prepare_and_validate_keep_capture_evidence_and_require_review` ověřil původní scope, kontext, technický otisk a nejistotu. Návrh má stav `PROPOSED` a vyžaduje review. Cizí kontext a klientem přepočítaný paket se odmítnou. |
| T034-AC06 | PARTIAL | [PR #177](https://github.com/p-rum/kgmaker/pull/177) je sloučené do `main` na `a2adbe2e8666fbc76bf87b0aa2fd2be288bdf6bc`. Schválený head má 51 PASS / 0 SKIP a cílená sada na sloučeném stromu 16 PASS / 0 SKIP s Javac 21. Původní selhání při chybějícím příkazu a následných 237 PASS / 0 SKIP patří dřívějšímu výřezu. [Implementace](changes/193_renderLocalProcess.md) · [Přesný doklad](changes/196_recordProcessRenderMerge.md). Nový čtecí katalog má 44 cílených PASS, 0 SKIP a raw pytest exit 0 na zdrojovém kandidátovi po #194. Doklad pokrývá i dva T038 export testy a přímé veřejné CLI nad skutečným Javac workspace. [PR #198](https://github.com/p-rum/kgmaker/pull/198) je sloučené jako `e63a821`. Přímý cílený běh po sloučení má 57 PASS / 0 SKIP, raw exit 0. [Doklad seznamu](changes/214_listCurrentProcessCandidates.md). Zdrojový výřez explicitní přípravy a validace má 165 PASS / 0 SKIP, raw exit 0, a samostatný veřejný průchod CLI. Doklady přesné revize jsou u [PR #205](https://github.com/p-rum/kgmaker/pull/205). Na merge prošlo 180 cílených testů bez přeskočení s Javacem a Mermaid, raw exit 0. Přímé příkazy měly kódy 0, 0 a 2 při chybném otisku a zachovaly poslední platný artefakt. [Doklad sloučení #205](changes/223_recordMergedEvidence.md). [Doklad přípravy a validace](changes/221_prepareValidateProcessFiles.md). Na [merge #210](https://github.com/p-rum/kgmaker/pull/210) `875eeabd9c40a77c091663909581ff3ea7f3be47` prošlo 237 cílených testů bez přeskočení s Javacem a Mermaid, raw kód 0. Úplná sada schválené revize vykázala 2 874 PASS, 1 409 SKIP a jeden očekávaný XFAIL s raw kódem 0. [Příkazy a hranice souborového review](changes/226_reviewExplicitProcessFiles.md). Na [merge #213](https://github.com/p-rum/kgmaker/pull/213) `9ecf1163d0dbc0d5f6a405b8db74c080409e23be` prošlo 259 cílených testů bez přeskočení, raw kód 0. Úplná sada schválené revize měla 2 959 PASS, 1 410 SKIP a jeden očekávaný XFAIL s raw kódem 0. [Rozsah příkazu apply](changes/229_persistExplicitProcessProposals.md). |

Přípravný výřez T034-S01/S02/S04/S05 pro `apply` má 22 cílených a 261
souvisejících offline testů bez přeskočení, raw exit 0. Testy AC04 zachovaly
vstupy, graf, uložené rozhodnutí a poslední platný návrh při odmítnutí i
neúspěšné výměně. Testy AC05 ověřily odmítnutí cizího scope, uložení
`PENDING` a `CONFLICT` bez účinného rozhodnutí a zachování baseline.
Uvedené počty patří k přípravnému offline běhu. Výsledky pozdější integrační revize uvádí [doklad změny](changes/229_persistExplicitProcessProposals.md).
[Příkaz a ověření rozsahu](process-paths.md#apply-supplied-process-files-t034).

[#213](https://github.com/p-rum/kgmaker/pull/213) bylo sloučeno jako
`9ecf1163d0dbc0d5f6a405b8db74c080409e23be`. Skutečný běh na merge
ověřil kanonický UTF-8 doklad při ASCII stdout a bezpečné opakování
stejné operace. Obě volání skončila kódem 0. Návrh má `PENDING` a
aktivní rozhodnutí `EMPTY`. Vstupy i uložený návrh zachovaly bajty
a mtime. T034 zůstává `PARTIAL`. V době sloučení #213 mělo T040 stav `NOT_RUN`.
[Posudek T045](https://github.com/p-rum/kgmaker/pull/213#issuecomment-7431701598).
Při merge ještě v obou maticích běžely úlohy kompilátorů. Pozdější
kontrola přesného headu #213 doložila 9 z 9 dokončených úloh v obou
maticích, včetně těchto úloh. [PR](https://github.com/p-rum/kgmaker/actions/runs/47476838684) ·
[Push](https://github.com/p-rum/kgmaker/actions/runs/47476830471).

[#221](https://github.com/p-rum/kgmaker/pull/221) bylo sloučeno jako
`d5a720b4674477d7079aa082506f9adf37a68fa9`. Schválený head je
`195e8fb9082177b80e48d85510924881eb5a1981`. Na schváleném headu prošlo 2 972 standardních testů, 1 411 bylo přeskočeno a jeden měl očekávaný XFAIL. Úplný běh měl raw kód 0. Přímo na merge prošlo 264 nativních testů bez přeskočení s raw kódem 0.
V připnutém Javac workspace se dvěma službami nativní test ověřil shodný JSON a otisk po skutečném výpisu a čtení podle ID aktuální revize 1. Výslovně dodaný pohled zachoval vlastní ID i revizi 3.
T034 a T034-AC01 zůstávají `PARTIAL`. Vyhledání uložených a historických revizí má samostatný rozsah. V době sloučení #221 mělo T040 stav `NOT_RUN`.
[Doklad aktuálního ID](changes/236_renderCurrentProcessId.md) · [Posudek T045](https://github.com/p-rum/kgmaker/pull/221#issuecomment-7432968844).
Při sloučení v obou hostovaných maticích #221 ještě běžely úlohy kompilátorů. Pozdější kontrola přesného headu #221 doložila 9 z 9 úspěšných úloh v obou hostovaných maticích včetně kompilátorů. [PR](https://github.com/p-rum/kgmaker/actions/runs/47485467492) · [Push](https://github.com/p-rum/kgmaker/actions/runs/47485463578).

## T035 — Mermaid nad dodaným typovaným ProcessView

| Kritérium | Ověření místního výřezu | Důkaz |
|---|---|---|
| T035-AC01 | VERIFIED_IN_SCOPE | T023 `checkout` zachovává větve a cyklus. Projekce T028 zachovává dvě výslovné service lanes a vějíř dvou konzumentů bez pořadí mezi nimi. Javac fixture T029 zachovává statickou cestu výjimka → retry → DLT. |
| T035-AC02 | VERIFIED_IN_SCOPE | Aktivní lokální schválení T032 doplňuje titulek a popisky přesných výskytů. Připnutý Mermaid parser a SVG ověřují stejné vrcholy, pořadí a násobnost orientovaných hran a lanes. Popisek patří právě vybranému z dvojice paralelních výskytů. Chybějící, odmítnuté nebo zastaralé schválení výstup odmítne. [Cílené ověření výřezu](changes/204_renderReviewedProcessMermaid.md). |
| T035-AC03 | VERIFIED_IN_SCOPE | Golden a skutečný parser Mermaid 11.4.1 se SVG ověřují přesné vrcholy, orientované hrany a jejich násobnost, lanes a vazby na původní výskyty. Platný vstup s 501 hranami nebo tělem nad 50 000 jednotek UTF-16 se odmítne celý. Rozsáhlejší metadata v komentářích mají vlastní kladnou kontrolu. |
| T035-AC04 | VERIFIED_IN_SCOPE | Neplatný typ, cizí scope/kontext, nebezpečný obsah a překročený rozpočet odmítne čisté API. Vstup a poslední uložený artefakt zůstávají beze změny. |
| T035-AC05 | VERIFIED_IN_SCOPE | Diagramy s technickým stavem `PARTIAL`, včetně omezení `TRUNCATED`, zachovávají původní důkazy, hranice a hlášená vynechání. Výslovné hodnoty `UNKNOWN` zůstávají v metadatech dotčených hranic. |
| T035-AC06 | PARTIAL | První čisté Python API je v [PR #183](https://github.com/p-rum/kgmaker/pull/183). Otevírací strom má 109 cílených PASS / 0 SKIP. Schválené popisky a širší napojení CLI zůstávají samostatným rozsahem. [Přesný doklad](changes/199_renderSuppliedProcessMermaid.md). |

## T036 — Markdown výkaz dodaného procesu

| Kritérium | Ověření místního výřezu | Důkaz |
|---|---|---|
| T036-AC01 | VERIFIED_IN_SCOPE | Markdown parser rozlišuje každý krok, orientovaný paralelní výskyt, nevyřešené ruční předání i přesná ID s mezerami a s doslovnými escape sekvencemi. |
| T036-AC02 | NOT_RUN | Schválené popisky a přehled konfliktních či zastaralých schválení mají vlastní rozsah. |
| T036-AC03 | VERIFIED_IN_SCOPE | Jediná normalizace váže Markdown a bajtově shodný blok Mermaid na stejnou revizi. Připnuté parsery a SVG ověřují strukturu a technické výskyty. |
| T036-AC04 | VERIFIED_IN_SCOPE | Neplatný typ, scope, kontext důkazu či reference, nebezpečný obsah a překročený rozpočet vyvolají `ProcessMarkdownError` bez změny vstupu či posledního uloženého výkazu. |
| T036-AC05 | VERIFIED_IN_SCOPE | Fixture zachovávají `PARTIAL`, vynechání, samostatné lokální truncation, důvod nevyřešeného ručního předání a `STALE` zachyceného důkazu. Neznámý důkaz a stav `NOT_CHECKED` zůstávají výslovné. |
| T036-AC06 | PARTIAL | Čisté Python API a konkrétní fixture mají po sloučení [#190](https://github.com/p-rum/kgmaker/pull/190) na `71ace79` 122 PASS / 0 SKIP, raw exit 0, včetně připnutých parserů, SVG a Javacu. [Dokumentace, doklady a oddělený rozsah](changes/206_renderBusinessProcessReport.md) · [Přímý běh na merge](changes/208_recordBusinessProcessReportMerge.md). |

## T038 — atomická publikace dodaného ProcessView

| Kritérium | Ověření místního výřezu | Důkaz |
|---|---|---|
| T038-AC01 | VERIFIED_IN_SCOPE | Tři formáty mají společný fingerprint. Test čtenáře přes přepnutí manifestu ověřuje bajty a hashe staré i nové generace. Opakování aktivního exportu zachovává manifest i soubory. |
| T038-AC02 | VERIFIED_IN_SCOPE | V technickém exportu na Linuxu selhání rendereru, zápisu či výměny, zrušení a deadline před přepnutím zachovají předchozí generaci. Testy přerušení po potvrzené výměně ověřují platnost nové i dřívější generace. Přerušení při předání do CLI hlásí `EXPORT_RECEIPT_INTERRUPTED` s exit 1. [Doklad sloučení](changes/212_recordProcessExportMerge.md). |
| T038-AC03 | VERIFIED_IN_SCOPE | Pokus o traversal a přesměrování symlinkem odmítne veřejný příkaz. Dva samostatné zapisovače ze stejného základu mají právě jeden úspěch. Posloupnost A → B → A má novou identitu exportu a odmítne původního zapisovače. |
| T038-AC04 | VERIFIED_IN_SCOPE | Neplatný scope, cizí manifest i selhání renderu či zápisu zachovají porovnané bajty a časy změn uložených artefaktů. Změna obsahu snapshotu nebo připraveného artefaktu před publikací se odmítne. |
| T038-AC05 | VERIFIED_IN_SCOPE | Skutečný Markdown parser a Mermaid parser s SVG potvrzují identický diagram, příslušnost ke snapshotu a zachování `PARTIAL`, `TRUNCATED` i výslovné nevyřešené hranice. Dodaná review anotace zůstává v JSON a technické výstupy ji nepoužijí jako schválený popisek. |
| T038-AC06 | PARTIAL | [#194](https://github.com/p-rum/kgmaker/pull/194) je sloučeno jako `2e393c0`. Cílený běh T038 a T036 na tomtéž merge měl 39 PASS / 0 SKIP, raw exit 0, s připnutým Markdown parserem a Mermaid 11.4.1 s výstupem SVG a jsdom 26. Na schváleném headu `c536066` má úplná standardní sada 2 733 PASS / 1 409 SKIP / 1 očekávaný XFAIL, raw exit 0. Nezávislá revize přesné dvojice SHA je doložená. Úplná sada přímo na merge má stav NOT_RUN. Tento běh měří technický ProcessView. [Implementace](changes/210_publishProcessViewAtomically.md) · [Doklad sloučení](changes/212_recordProcessExportMerge.md). |

### T038 — sloučený export zachycené topologie

[#200](https://github.com/p-rum/kgmaker/pull/200) je sloučeno jako
`eaf6dce8f0914fb0da8ac4d727c1e67672fe8ac5` se stromem `39430e0aa583b3445b2435512e2e00e075e61b53`.
Na Linuxu používá explicitní T016 zachycení. AC01 ověřuje shodné formáty,
hashe, opakování a starší generace. AC02–AC04 ověřují selhání rendereru,
zrušení, časový limit, změnu vstupu, cestu, cizí manifest a dva souběžné
zápisy. AC05 kontroluje skutečný výstup Mermaid se dvěma uzly a jednou
hranou, Markdown a zachování `PARTIAL` a vynechané hranice.

Přímý běh na merge má 127 PASS / 0 SKIP, raw exit 0. Na schváleném headu
`6d45a6a8d56e99d9b5e7576a0c3fe8cfcf7c4656` má úplná standardní sada 2 787 PASS /
1 409 SKIP / 1 očekávaný XFAIL, raw exit 0. Úplná sada přímo na merge má
stav `NOT_RUN`. T038-AC06 zůstává `PARTIAL`. Průchod T041 se skutečným
workerem a více repozitáři zůstává `NOT_RUN`.
[Přípravná měření](changes/216_publishArchitectureTopology.md) ·
[Ověření po sloučení](changes/223_recordMergedEvidence.md).


## T039 — porovnání dodaných ProcessView

| Kritérium | Ověření | Důkaz |
|---|---|---|
| T039-AC01 | VERIFIED_IN_SCOPE | Přeuspořádání kanonických kolekcí, řádků výběru T025 a diagnostik vybraného kontextu i změna metadat generování dávají prázdný rozdíl. Samostatná kontrola ověřila 111 diagnostik skutečného snímku Javac. Dvojice shodných katalogů HTTP providerů a změna pořadí kolekcí vracejí prázdný rozdíl. Přeskládání záznamů a deklarovaných release T016 zachovává prázdný rozdíl. |
| T039-AC02 | PARTIAL | Testy oddělují změnu popisku, změnu technického vztahu a odebrání jednoho paralelního výskytu hrany. Dvojice explicitních HTTP katalogů s přesným kontextem oddělila popisek a změnu otisku deklarace `raw_sha256`. `payload_compatibility` zůstala `UNKNOWN`. V zachycení T016 zůstaly tři služby a dvě dříve evidované hrany dostaly `not_observed_after`. U zachovaných hran se změnily pouze doklady. |
| T039-AC03 | PARTIAL | Neshoda scope, ID procesu, pravidel nebo kontextu dává `INCOMPARABLE` s prázdnými změnami. Nový otisk zachycení vyžaduje novou vazbu i při shodném klíči build varianty. Dvojice HTTP katalogů ověřila rozdílný scope, změněný kontext, odlišnou deklarovanou revizi i nesouhlas lokátoru nebo operace. Platné nesrovnatelné dvojice mají `INCOMPARABLE` bez změn, nepodporovaný scope kód 2. Rozdílný scope nebo deklarované release vedou také u topologie k `INCOMPARABLE` s prázdnými změnami. The pinned native HTTP test confirms this result when a release-only change makes a previously resolved binding unresolved. [Native topology diff evidence](changes/361_verifyNativeTopologyReleaseDiff.md). |
| T039-AC04 | VERIFIED_IN_SCOPE | Neplatný vstup a překročení rozpočtu zachovávají bajty obou snímků i původního artefaktu. Změna vnořeného výsledku se do vstupu nepropíše. Samotné Python API porovnává bez otevření souborů, procesu nebo socketu. Deset přípravných volání katalogového CLI zachovalo bajty i mtime vstupů. Sedm veřejných kontrol topologie zachovalo také předchozí artefakt. |
| T039-AC05 | VERIFIED_IN_SCOPE | Procesní snímky zachovávají nevyřešené hranice, freshness, původní důkazy a ID místně zkrácených uzlů a hran. Neúplné, zkrácené nebo odlišné pokrytí kvalifikuje absenci v příslušném snímku. Obsah plně zachycených srovnatelných výřezů má potvrzený rozdíl záznamů. V katalogu zůstávají víceznačné vybrané varianty, výskyty bez doloženého kontextu, coverage a omezení. Změna deklarace zachovává původní doklad `SOURCE_ONLY`. Topologie zachovává `UNKNOWN`, nevyřešené kontexty, zkrácení a detaily dokladů. At the default 200-node display cap, public comparison reports the exact locally omitted Kafka edge as non-observed, preserves the NODE_LIMIT frontier and retains capture-time evidence in both directions. [Change 375](changes/375_verifyTopologyDiffDisplayLimit.md). |
| T039-AC06 | PARTIAL | Po opravách prošlo na vývojové dvojici 88 testů bez SKIP, raw exit 0, z toho 19 T039 a 69 T023. Obě nezávislé reprodukce mají dohromady pět úspěšných případů, obě raw exit 0. Doložené testy a příkazy jsou v [Change215](changes/215_compareCapturedProcessViews.md). Dílčí [#199](https://github.com/p-rum/kgmaker/pull/199) je sloučeno jako `e7391ea58bb4d6e519a1886c309710752d8472e4`. Na této revizi prošlo v Cloud Environment 102 cílených testů bez přeskočení, kód 0. Zahrnují procesní porovnání, procesní model a plánovač. Přesné ověření po sloučení uvádí popis PR. |

[Consolidated current acceptance evidence](changes/364_consolidateT039AcceptanceEvidence.md)
maps T039-S01–S05 and AC01–AC06 to the tracked comparisons and published
Cloud receipts. The existing criterion grades and aggregate status remain
in place for independent disposition. Compatible unequal-release pairing
remains outside the verified contract.

Dílčí kontrola veřejného CLI na přípravném zdrojovém stromu `4577195` nad
`575b2c7` (#229) dokládá prázdný rozdíl po změně pořadí, popisek oddělený
od změny hrany, nesrovnatelný scope a zachování neúplných dokladů. Vadný
vstup a překročený limit zachovají soubory i předchozí artefakt bez
částečného výsledku. Prošlo 10 cílených a 134 širších testů bez přeskočení,
oba běhy raw exit 0. T039 nadále má stav `PARTIAL`.
[Příkaz a doklad](changes/247_compareExplicitProcessViewsCli.md).

Na skutečném merge [#232](https://github.com/p-rum/kgmaker/pull/232)
`5a45aa6` prošlo 134 cílených procesních testů bez přeskočení, kód 0.
Dne 5. prosince 2026 přibyla příprava katalogového výřezu na zdrojích nad
#232. Opravená příprava měla 124 průchodů bez přeskočení, kód 0.
Skutečný Javac 21 s K1 dodal přesné katalogové vstupy. Deset autorských a
11 nezávislých veřejných volání odpovídalo očekávaným kódům a zachovalo
vstupy. Stav AC06 zůstává `PARTIAL`. Přesná publikovaná revize a formální
review mají pro katalogový výřez stav `NOT_RUN`.
[Katalogové kontroly a otisky](changes/253_compareHttpProviderCatalogues.md).

Na kandidátu topologického výřezu nad `c83c1b533d2e29c5d9ce4f646e36b971757900af`
prošlo v Cloud Environment 214 cílených testů bez přeskočení, kód 0. Sedm
veřejných scénářů nad oddělenými, dříve zachycenými fixture ověřilo kódy,
bajty výstupů a zachování vstupů i předchozího artefaktu.
T039 zůstává `PARTIAL`. Stav celé sady a review je v change note.
[Topologické kontroly a otisky](changes/259_compareServiceTopologyCaptures.md).

### Compare effective T032 process review decisions

Scoped T039-AC02–AC05 on the dependent candidate. Six tests cover paired
heads, effective label changes, rejection, partial coverage and documentary
drift. The 150-case run and public CLI witness also preserve snapshot and
journal inputs. [Paired-head verification](changes/345_comparePairedProcessReviewHeads.md).
The Revision 3 follow-up exercises matching, omitted, swapped and invalid
explicit per-side documentary and conflict inputs against recorded T032 heads.
An incompatible pair performs no supplemental or journal read. Technical output
and stored approvals remain separate. Cross-release pairing remains open.
Aggregate T039 acceptance remains `PARTIAL`.
[Revision 3 scope](tasks/T-039_diff-architecture-and-processes.md#revision-3--replay-per-side-review-evidence). [Change 354](changes/354_replayPerSideProcessReviewEvidence.md).

## T040 — instrukce pro výslovně dodaný pohled procesu

| Kritérium | Ověření souborového výřezu | Důkaz |
|---|---|---|
| T040-AC01 | VERIFIED_IN_SCOPE | Čistý `init` instaluje bajtově shodný spravovaný skill. Čtyři příklady běžely přes veřejné CLI na POSIX nad dodaným ProcessView, paketem a kandidátem. Instalovaný text uvádí požadavky na deskriptory a zámky. |
| T040-AC02 | VERIFIED_IN_SCOPE | Opakovaný `init` zachoval místní změny i mtime. Výslovný `--force` obnovil spravovanou kopii a zachoval cizí soubor. |
| T040-AC03 | VERIFIED_IN_SCOPE | Nepovolený cíl, citace, přidaná technická hrana a klientské `APPROVED` selhaly. `apply` ponechal návrh neaktivní, review přijalo zvlášť výslovné odmítnutí i schválení. |
| T040-AC04 | VERIFIED_IN_SCOPE | Při chybných souborech, cizí revizi a CAS konfliktu se zachovaly bajty a mtime vstupů a posledních artefaktů. Regrese apply ověřila, že neplatný požadavek nevytvoří store. |
| T040-AC05 | VERIFIED_IN_SCOPE | `process:checkout` revize 3 zachoval production scope, kontext `ctx-prod`, stav `PARTIAL`, hranici `send` i zkrácení. Cizí kontext selhal v regresi T034. Markdown ze stejného pohledu uchoval technické pokrytí a Mermaid. |
| T040-AC06 | PARTIAL | Opravený přípravný zdroj má 2 cílené a 110 souvisejících regresních PASS bez SKIP, raw exit 0. [Merge #223](https://github.com/p-rum/kgmaker/pull/223) je v `main` jako `dbc522dad289d9b4fe3241d6b901b2abcd9702ce`. Na zveřejněném headu i přímo na merge prošlo 112 cílených testů bez přeskočení s raw kódem 0. Čistý `init` na Linuxu a souborové `prepare`, `validate`, `apply` a `review` ověřily instalovaný POSIX postup, zachování důkazů a záznam výslovného rozhodnutí z testovacího scénáře. Úplná sada schváleného headu měla 2 979 PASS, 1 411 SKIP a jeden očekávaný XFAIL, raw kód 0. Automatické zjištění skillu, reload a odpovědi hostitelského modelu mají stav `NOT_RUN`. [Příkazy, výsledky a limity](changes/238_addAgentProcessInstructions.md). |

[Posudek T045](https://github.com/p-rum/kgmaker/pull/223#issuecomment-7433953847). V okamžiku sloučení ještě v obou hostovaných maticích #223 běžely úlohy kompilátorů. [PR](https://github.com/p-rum/kgmaker/actions/runs/47491536308) · [Push](https://github.com/p-rum/kgmaker/actions/runs/47491532612). Obě matice se následně uzavřely s 9 úspěšnými úlohami. Každý běh kompilátorů zaznamenal 1 457 PASS a 1 SKIP. Úspěšně skončila i úloha PR Review Agent.

## T041 — první HTTP scénář architektonické přejímky

Aggregate T041 was outside this original HTTP check. Externí přípravná dvourepozitářová
fixture na zdrojovém stromu `d167a28fefa1921d42f646d323bdac11fef5a47f`
ověřila následující část matice. [Doklad změny](changes/220_retainDisjointSourceOwners.md).

| Kritérium | Doklad v HTTP scénáři |
|---|---|
| T041-AC01, AC02 | WebClient a Spring provider z Javac 21/K1, stejné `POST /orders` u druhého providera a skutečné DTO. Explicitní OpenAPI v1 dává pouze checkout → orders. Nekompatibilní v2 má prázdné kandidáty a dohledatelný důvod. Vysvětlení obsahuje zdrojové lokátory a provenance. |
| T041-AC03 | Jediný přípravný nativní výřez má 1 PASS / 0 SKIP s Markdown parserem, Mermaid 11.4.1 a jsdom 26. Pytest, runner a samostatná kontrola otisků mají raw exit 0. Nadřazený Cloud tool vrátil 1. Na přesném headu `59f92e0` i na merge `a09ff98` prošel tentýž nativní HTTP scénář, 1 PASS / 0 SKIP, raw exit 0 na obou revizích. [Přímé ověření merge](changes/223_recordMergedEvidence.md). |
| T041-AC04, AC05 | Oddělené produkční a testové handlery, chybné tvrzení o scope zachová předchozí generaci a kontrolované vstupy. Výstup T016/T017 zachová `NOT_OBSERVED` a `UNKNOWN`. Celková coverage topologie je `UNKNOWN`. Všechny tři exporty mají doložený otisk. |

The original HTTP check did not run the combined T041-AC06 acceptance.

## T041 — Public HTTP release-only rejection

The scoped native check preserves the provider, operation and contract hash
while changing its declared release. Public topology keeps the expected
edge for the compatible declaration and an unresolved boundary for the
incompatible declaration. Inputs retain their bytes and modification times.
This supplied bounded T041-AC02, T041-AC04 and T041-AC05 evidence. The earlier
release-only check did not run the combined T041 matrix. [Fixture and results](changes/343_verifyHttpReleaseOnlyTopologyNegative.md).

## T041 — statický Kafka scénář architektonické přejímky

Dílčí přípravný důkaz vznikl nad přijatým main po #226 `8720a8e71488532a419352c158a8555735131692` s přidanou fixture.
Shodný topic a skupina konzumentů ve dvou Kafka realmech zůstávají
oddělené. Chybné mapování napříč realms je nerozřešené, druhá větev zůstává
platná. Vysvětlení zachovává Java lokátory a jejich otisky a tři formáty
exportu zachovávají tentýž zachycený pohled. Chybný scope vrátí kód 2 bez
přepisu artefaktů. Pokryté části T041-AC01 až AC05 mají v dokladu 1 nativní
a 33 offline PASS, bez přeskočení, raw kód 0. Úplná přejímka, skutečný
broker a ověření výsledné integrace mají v přípravě stav `NOT_RUN`.
[Rozsah a doklady](changes/244_verifyKafkaStaticArchitecture.md).

## T041 — chybějící checkout ve statickém Kafka scénáři

Dílčí T041-AC02, AC04 a AC05 v `test_pinned_kafka_architecture_pipeline`
ověřují chybějící checkout konzumenta po úspěšném nativním zachycení a
exportu. Nové místní zachycení vrátí `ORIGINAL_INDEX_REQUIRED` s kódem 2
před spuštěním zachycení a zápisem cache. Čtení výslovného snapshotu má
stejné bajty. Výslovná kontrola zdrojů hlásí `SOURCE_MISSING` pouze pro
konzumenta a `CONTENT_MATCH` pro původní dostupné zdroje monorepa.
Verze grafů, artefakty, vstupy i stav Git zůstávají doložené.
Combined T041 and live broker delivery were outside this checkout-loss verification.
[Příkazy a výsledky](changes/286_verifyMissingKafkaCheckout.md).

## T041 — Static Kafka topology resource evidence

| Criterion | Scoped evidence |
|---|---|
| T041-AC02 | The native topology matches the declared database dependency, JPA read and external system edges. Flyway and JPA evidence carry captured source identifiers and exact content hashes. The wrong Kafka realm retains the resource edges and reports the missing Kafka link. |
| T041-AC04 | A mismatched scope returns code 2 and preserves the inputs and previously published JSON, Markdown and Mermaid artifacts. |
| T041-AC05 | The JPA read is framework-derived in the selected production context, and the external declaration is source-only. Runtime execution and data availability retain their unobserved and unknown states. |

One native case and ten focused offline cases passed without skips on the
scoped replay. The resource-only run did not perform combined T041 verification.
[Fixture, commands and results](changes/340_verifyKafkaArchitectureResources.md).

## T041 — Scoped static architecture acceptance

Current candidate verification on actual main `93381eaebd51f2eb6bb37cb10855b19e8c1403c9`. The native fixture and
original HTTP acceptance passed with zero skips, alongside the exact whole standard suite.
The AC01–06 mapping and test identity are in [Change353](changes/353_verifyCapturedTopologyEdgeExplanations.md).

The scoped native T041 fixture now checks public explanation for all four transport edges and the three database
and external declaration edges. The JPA read exposes the canonical Java path and SHA-256. The captured SQL
migration and ledger manifest keep their source proofs and report `SOURCE_LOCATOR_UNAVAILABLE` for canonical
physical locators. The wrong-realm capture retains
an `UNKNOWN_ELEMENT` result with empty proof for the absent consumer edge. The exact combined acceptance matrix
and release evidence are recorded in [Change353](changes/353_verifyCapturedTopologyEdgeExplanations.md).

## T014 — current-parent descendant-result transfer

- AC01–03: public hand-labelled HTTP/Kafka mapping, same URL/no mapping, wrong
  release/hash/pointer, ambiguous/incomplete candidates and original refs.
- AC04–05: input equality, changed capture/selection/graph/interface, no-I/O,
  credential IDs, hard bounds, source-proof polarity and UNKNOWN capture freshness.
- AC06: Root SOURCE_APPROVE09d plus accepted2df full2587PASS10allowedSKIP; owned
  source/tests exact, all24own cases XMLPASS. Current509+24own union2425 maps to
  2415PASS10sameSKIP on that accepted descendant; no new run. Exact-pair independent
  review/Root merge remain pending. See note93 and validation/t014-descendant-proof.json.

Hand-labelled protocol positives are not compiler/native acceptance proof.

## T016 — current-parent descendant-result transfer

- AC01: public HTTP origin interface/mapping/release/operation/edge expansions.
- AC02: Kafka publishes/consumes through realm/topic channels, distinct groups.
- AC03: graph enum noise changes input binding, not topology identities/expansions.
- AC04: pure denied I/O, input equality, capture file changes after remote phase,
  malformed/version/hash/selection and credential negative cases.
- AC05: separate resource polarity, UNKNOWN/truncated coverage, foreign scope,
  unresolved owner boundaries and independent upstream selection/baseline forms.
- AC06: Root SOURCE_APPROVE806 plus accepted2df source/test and all46own XMLPASS.
  Currentec6a1272425+46own union2471 is2461PASS10same optionalSKIP on the one
  accepted2587PASS10SKIP descendant; collection-only, no new full/build. Independent
  current exact-pair review pending. See note95/validation/t016-descendant-proof.json.

## T017 — current-parent descendant-result transfer

- AC01: shuffled star input/selector sets, directions, cycle and timestamp controls
  in `tests/test_t017_filter_topology_scope.py` prove stable selection and fingerprints.
- AC02: max-nodes=1, zero hops and upstream truncation preserve exact known omission
  IDs/counts/frontier and PARTIAL/UNKNOWN; metadata overflow rejects the result.
- AC03: middle-node and Kafka-channel removal never creates a shortcut.
- AC04: input equality, explicit no-I/O sentinels, invalid selectors, cycles/depth,
  credential references and Unicode identity controls.
- AC05: full cross-context tuples, original context selection/baseline, AMBIGUOUS,
  STALE and contradicting/unknown provenance buckets remain unchanged.
- AC06: note97 preserves historical149pure/source evidence. All33own cases PASS
  on accepted2df, source/tests exact. Current130720f2471+33own=2504 IDs maps
  2494PASS10same optionalSKIP, collection-only/no new full/build. Root is original
  author; architect plus another independent final-pair approval mandatory.
  See validation/t017-descendant-proof.json.

## T018 — current-parent descendant-result transfer

- AC01: exact summary/candidate/filter-origin inventories; missing graph/ref boundary.
- AC02: missing range null, canonical range tamper rejected without invented lines.
- AC03: actual temporary files match/edit/delete across two repos, original hash/
  fingerprint preserved; stale context does not become CURRENT after file match.
- AC04: input equality, source-status tamper, denied pure I/O/projectors/process/
  network, confined symlink/traversal/foreign refs, bounds and credential controls.
- AC05: original evidence buckets/type/freshness, UNKNOWN remote realm/group and
  filtered ambiguity/omitted alternatives preserved; no new availability proof.
- AC06: note98 retains historical RED/pure/source evidence. Owned source/tests
  exact299/accepted2df; all59own XMLPASS. Current4e4fcd6 base2504+59own=2563 IDs
  maps2553PASS10same optionalSKIP on the oneaccepted2587PASS10SKIP descendant;
  collection-only, no new actual/full/build. Current exact-pair independent review
  remains pending; see validation/t018-descendant-proof.json.

## T019 — current-parent exact descendant-result transfer

- AC01–AC02: public JSON interfaces/topology/explain; exact full filter envelope, selectors and fixed diagnostics.
- AC03: missing/corrupt original indexes fail before capture; temporary-file explicit capture leaves source/index bytes unchanged.
- AC04: invalid JSON, privacy, cancellation, pipe, conflict, bounded output, strict partial and source-status replay controls.
- AC05: legacy CLI smoke and documentation; coalesced 307 PASS / 10 actual deselected in 5.29s.
- Accepted2df own34 XMLPASS, owned architecture_cli/global5CLI lines/tests exactabad.
  Current1005b9f2563+34own union2597 is the EXACT acceptedfull ID set,2587PASS10same
  optionalSKIP; all302present runtime/test/fixture/CI files exact. Collection-only,
  no new actual/full/build/tool mutation. Independent current final-pair review
  remains pending; see validation/t019-descendant-proof.json.

## W07/T014 cold invocation correction (note108)

Runtime869ab/metadata91ca retains normalization/VERSION2 and adds the fresh-process
public T014 I/O audit regression. Pure25PASS is source-specific protocol evidence.
Continuation006 is terminal1176PASS/1typedWindowsSKIP, with source304 historical
1561PASS/9typedSKIP yielding source-corrected2747:2737PASS/10optionalSKIP.
This is not a fresh single full. All102 affected prior W07/T014 IDs were rerun.
The exact current-main publication subset2598 is2588PASS/10SKIP, with every ID's
actual source/origin/XML/phases retained. Runtime/test source is exact91ca;
main CLI three formatter bindings and main workflow remain main-owned instead of
renderer additions. External SVG15+4 proof is complete in the larger aggregate;
those149renderer IDs/features are outside this publication. Source/native/pins
and1364kindroots/94333entries are unchanged; old failures remain preserved.
Final architect+resume_t010 exact-pair reviews are PENDING. Root authored this fix
and acts only as execution/merge guard. See note108 and the per-ID terminal ledger.

## T020 — Markdown renderer, pre-staging source candidate

| AC | Concrete public check | Evidence status |
|---|---|---|
| AC01 | Golden decoded IDs/status/context, internal anchors and explicit generated/contract file capture | Historical compatibility176PASS6.59s; corrected renderer49PASS1.24s |
| AC02 | Real GFM AST hostile label/escaped ID tests, fixed headings/table shapes/internal links | Focused GREEN |
| AC03 | Empty scope retains UNKNOWN coverage reason and diagnostics | Focused GREEN |
| AC04 | Deep-input/sentinel equality, no renderer provider/I/O/process/network/store, CLI invalid/no-write/fingerprint | Expanded pure matrix GREEN |
| AC05 | Contradictory/stale evidence, contract revisions and Kafka realms/groups remain distinct; malformed/privacy/budget negatives | Focused GREEN |
| AC06 | Rev2/spec, note100, docs and dev parser lock | Source checkpoint review/full/upstream closure pending |


## T020 current-main publication transfer (2026-11-06)

Current parentfbb includes merged PR79–85; older checkpoint/review-pending entries
above are historical. T020 adds only interface Markdown: topology/explain stay
JSON-only, original286-line renderer and original49test source are preserved.
The source-corrected006 aggregate is2737PASS/10typedoptionalSKIP across2747IDs,
not a fresh single full. The T020 stage2647-ID subset is2637PASS/10typedSKIP.
Its49feature cases use48 assertion-equivalent aggregate cases and the original
unsupported topology-Markdown negative PASS on source446ddbe/metadataaa539.
The aggregate's same-ID topology-Markdown positive is T022 evidence, never the
T020 negative. Parser rejection route/entrypoint/helpers and original test body
are source-verified against that original execution; no new test was run here.
Current-main cold fix and all other APIs/CI jobs stay intact. Original249parent
capsules +three exactT020capsules=252; historical validation fields are unchanged.
Fresh scoped semantic CLI, source/global/ID proof and two-stage attribution are
recorded in /workspace/t020-publication-proof. Current T020 exact-pair independent
review/publication are pending; no T021/T022 code/capsules or wholeW09 claim.


### Current blocker — first-call renderer purity

Root's fresh ordinary CPython public-module invocation confirmed file-open I/O
inside `architecture_render._render`'s lazy `_safe_output` import (original
renderer SHAed93abfb9e4052ceef9a2aaf0b7ff2ecbed6be96db48a0948343aff97a00c8b7).
The original49 test result and2647 per-ID ledger remain source-attributed case
results, not closure of this newly uncovered first-call contract. Root RED receipt:
`/workspace/t020-cold-purity-proof/receipt.json`. The initial payload-preparation
missing parser path is separate from the corrected confirmed importlib-open RED.
This checkpoint is HOLD/REQUEST_CHANGES pending separately reviewed corrective
source/regression/affected-result transfer. No corrective code or new execution
was performed here; no final readiness or pure first-call support is claimed.


## Aktuální oddělený T020 checkpoint — 2026-11-06

Base je ověřený cold main `fbb0957`; pouze interface Markdown, nikoli Mermaid
ani topology Markdown. Původní 49 test bodies z aa539 zůstává beze změn; přidána
jedna přijatá first-call cold regrese. Schválená korekce109 extrahuje pouze původní
helpery do architecture_render_common a přesouvá existující importy do module scope
v rendereru/CLI/inspection; algoritmy, limity, veřejná exception a JSON zůstávají.
Historický HOLD výše je uzavřen korekcí, nikoli zpětným přepsáním starých důkazů.

Přijatý pokračovací běh007v2 na `41b9a454`: 152 PASS / 0 SKIP a 19 actual SVG.
Celková SOURCE_CORRECTED evidence je 2740 PASS + 10 typed optional SKIP / 2750;
nejde o nový jediný full běh. Oddělený T020 ledger má přesně 2648 IDs =
2638 PASS + 10 typed optional SKIP: 2598 parent + 50 T020. Původní unsupported
[topology] negative čerpá výhradně skutečný původní446/aa 49PASS receipt;
pozdější combined same-ID positive jej nedokládá. Ostatní47 původních případů
a specialized [explain]/path-error odpovídají přijatým cestám; nový cold případ
má exact41b9 AST. Source/global/per-ID proof je externě v
`/workspace/t020-corrected-publication-proof`. Native630 artefakty ani tools se
nemění; žádný nový test, collection, parser/SVG, preflight, build či full nebyl
pro tento isolated head spuštěn. Nezávislé finální review a publication PENDING.
T021 následně přidá Mermaid; T022 topology Markdown až ve vlastním odděleném PR.


## Aktuální stage ověření — 2026-11-06

Testovaný runtime/source checkpoint `fc6f58f997281e9dee871ae9ab61a90ddaea4578`:
jediná current-stage collect-only kontrola přesně 2648 unique IDs, bez module
skip/missing/extra; následný autorizovaný narrow běh **85 PASS / 0 SKIP, 14.05s**
(50 T020, 34 T019, jedna T014 first-call cold public regrese). Původní unsupported
topology-Markdown negative i explain/path-error nyní skutečně prošly na current
stage; původní446/aa receipt i pozdější combined positive historie zůstávají.
Před/po všech306 source/build/test inputs a čistý HEAD přesné; read-only parser
162regular-file/184total-member kind/hash/membership přesný proti accepted007v2. Cacheoff/PND1, mandatory
Markdown parser, maxfail1, vlastní tmp; žádný nový native/browser/SVG/build/full.

Aktuální per-ID SOURCE_CORRECTED union **2638 PASS + 10 typed optional SKIP /2648**
obsahuje85 skutečných current-stage řádků a2563 dříve přijatých source-qualified
řádků. Není to fresh2648 full. Raw XML, commands, collect a před/po guards i přesné
source-attribution řádky jsou v `/workspace/t020-corrected-stage-validation`;
receipt SHA256 `4256910e7b59ac67c396fa20751ed88235b4b2d7c779c1503bb95e41a1f72696`.
Finální metadata head je následník téhož testovaného runtime; nezávislé FINAL
review Root+resume10 před publikací čeká. GH CI neověřené/doplňující; žádný push,
PR ani merge nebyl proveden. Závislosti T013/T019 a cold main PR85 jsou sloučené;
T021/T022 nejsou součástí tohoto stage. AC01–05 dokládá původních49+novýcold
current-stage případ, CLI JSON/Markdown/fixed-error kontrakty dalších34T019;
AC06 čeká na finální review a samostatnou publikaci.

Finální integrační baseline 2026-11-05: `5ffe09952930a5a3e7a5d7b88a08560b7775ee9d`, včetně nového remote contract mapping. Skutečný nový plný dostupný pytest běh: **1231 PASS /1055 SKIP**, 60 subtests PASS, bez selhání (42,98 s). Cílená sada T046/context/feature/Thymeleaf/remote mapping: **179 PASS /10 SKIP**, 51 subtests PASS (5,23 s). Toolchain SKIP nejsou PASS; worker/package data zůstávají identická s tímto main. Historické výsledky nad9eec zůstávají oddělenou evidencí. Nezávislé review a publikace se ověřují nad novými přesnými SHA.


T046 integrace 2026-11-06 nad `250e7c16250a97b9f8df5256b9894c8119dc64d9`: plná dostupná pytest sada **1577 PASS /1056 SKIP**, 60 subtests PASS, bez selhání (60,33 s). Cílená sada včetně architecture CLI: **229 PASS /10 SKIP**, 51 subtests PASS (16,01 s). Oba CLI dispatchery zůstávají aktivní. Skips nedokládají nepřipravené compiler/build/Windows toolchainy. Předčasný běh před dokončením snapshotu byl přerušen a nezapočítává se; uvedený výsledek pochází z následného dokončeného běhu. GitHub publikace/review/merge se ověřují odděleně.


### T046 — integrační evidence f115 (2026-11-06)

- T046-S01: [konkrétní změny, dokumentační dopad a skutečné kontroly](changes/56_addDeliveryReferences.md). Při předání PR_OPEN; Python VERIFIED_IN_SCOPE, volitelné toolchainy SKIP/NOT_RUN.
- T046-S02: [konkrétní změny, dokumentační dopad a skutečné kontroly](changes/57_addArtifactTemplates.md). Při předání PR_OPEN; Python VERIFIED_IN_SCOPE, volitelné toolchainy SKIP/NOT_RUN.
- T046-S03: [konkrétní změny, dokumentační dopad a skutečné kontroly](changes/58_addExistingFunctionTests.md). Při předání PR_OPEN; Python VERIFIED_IN_SCOPE, volitelné toolchainy SKIP/NOT_RUN.
- T046-S04: [konkrétní změny, dokumentační dopad a skutečné kontroly](changes/59_verifySyntheticTestData.md). Při předání PR_OPEN; Python VERIFIED_IN_SCOPE, volitelné toolchainy SKIP/NOT_RUN.
- T046-S05: [konkrétní změny, dokumentační dopad a skutečné kontroly](changes/60_enforceOptionalLocalApprovals.md). Při předání PR_OPEN; Python VERIFIED_IN_SCOPE, volitelné toolchainy SKIP/NOT_RUN.
- T046-S06: [konkrétní změny, dokumentační dopad a skutečné kontroly](changes/61_integrateDeliveryWorkflow.md). Při předání PR_OPEN; Python VERIFIED_IN_SCOPE, volitelné toolchainy SKIP/NOT_RUN.

## T049 — oddělení cílových agentů (2026-11-11)

[Scénáře AC01–AC12](tasks/49_separateTargetAgents.md) nemají úplné ověření.
Sloučený [#243](https://github.com/p-rum/kgmaker/pull/243) dokládá dílčí
T049-AC01/02/12 pro instalované instrukce a oddělení pravidel cíle. Chování
skutečných hostitelů a vynucení Git oprávnění zůstávají NOT_RUN.
[Rozsah a kontroly](changes/258_repairTargetAgentQuality.md).

## T003-S07-W03 — field a explicitní mapping flow

Dodání MERGED na `ec05a329fe2e51dbfe0eb47888bed037a251b8bf`, 2026-11-15
([PR104](https://github.com/p-rum/kgmaker/pull/104)), ověření omezené na
`field-mapping-1`, nikoli celé T003-AC07. Integrační běh nad `1f2acec0`: 166 PASS /
0 SKIP, 67.84 s; nezávisle 166 PASS / 0 SKIP, 68.33 s. PR105 zachovává jeho source
obsah, tuto sadu znovu neopakuje.
Přesné příkazy/výsledky: [change124](changes/124_fieldAndMappingFlow.md).

| Acceptance | Ověření | Konkrétní důkaz |
|---|---|---|
| T003-S07-W03-AC01 | VERIFIED_IN_SCOPE | `test_public_manual_and_actual_generated_mapper`, `test_source_provenance_and_generated_origin_are_captured`: skutečný Javac/JDK21 a MapStruct1.6.3, public fields i getter/identity/setter, source SHA/ranges |
| T003-S07-W03-AC02 | VERIFIED_IN_SCOPE | `test_legacy_schema_has_no_invented_compiler_mapping` v1/v2/v3, store roundtrip/offline scan, workspace kvalifikace |
| T003-S07-W03-AC03 | VERIFIED_IN_SCOPE | `test_unknown_business_transform_dispatch_recursion_and_aliases`, invalid actual compiler response, timeout/cancel orchestrace, source/version STALE, nulové implicitní procesy SOURCE_ONLY |
| T003-S07-W03-AC04 | PARTIAL | [Podporovaná matice](field-mapping.md), skutečná [fixture](../fixtures/field-mapping/README.md), lokální targeted regrese; full/GH CI NOT_RUN |

## T037 — invalidace odvozených pohledů (2026-11-15)

Delivery MERGED na `b1a8ba1f4234cd399de8319fcf5cde2c670dac26`
([PR103](https://github.com/p-rum/kgmaker/pull/103)); ověření PARTIAL v
dokumentovaném scope. HEAD `03aaf0d` má nezávislé APPROVE a 298 PASS / 0 SKIP,
21.57 s. [Zadání](tasks/T-037_invalidate-derived-views.md),
[API](view-cache.md), [change121](changes/121_invalidateDerivedViews.md).

| Acceptance | Ověření | Přímý test / limit |
|---|---|---|
| T037-AC01 | VERIFIED_IN_SCOPE | `test_dependency_mutations_force_rebuild_without_reusing_cached_approval`: service, contract, context, rule, annotation a workspace mapping changes způsobují miss; T032 review test doloží APPROVED→NEEDS_REVALIDATION. |
| T037-AC02 | VERIFIED_IN_SCOPE | `test_negative_lookup_new_provider_and_unrelated_edit_invalidate_conservatively`: přidaný dříve chybějící provider znovu spouští builder; celý snapshot je konzervativní invalidation boundary. |
| T037-AC03 | VERIFIED_IN_SCOPE | `test_mutation_refresh_matches_independent_full_rebuild` testuje create/edit/delete/rename proti nezávislému builderu, bez cache readback. |
| T037-AC04 | VERIFIED_IN_SCOPE | `test_invalid_inputs_and_builder_failure_leave_input_and_last_valid_artifact_unchanged`, corrupted cache, stale builder, mid-build dependency drift a symlink negatives zachovávají poslední validní artefakt. Oprava review navíc dokládá `test_cli_rejected_request_preserves_inputs_and_cache`, `test_cli_late_output_failure_never_publishes`, `test_cli_failed_atomic_publication_preserves_files_and_removes_temporary_paths`, input/source alias matice a `test_snapshot_wrapper_detects_original_input_mutations`; původní snapshot se kontroluje i při odložené publikaci. |
| T037-AC05 | VERIFIED_IN_SCOPE | Scope/context cache isolation, exact ViewDocument round-trip a test no approval/runtime evidence in cached topology; limity/truncation se kopírují beze změny v T016 view. |
| T037-AC06 | PARTIAL | README, architecture/API, CLI příklad, progress, acceptance row a [český change note](changes/121_invalidateDerivedViews.md) jsou aktualizované; první nezávislé review REQUEST_CHANGES bylo opraveno ve třech samostatně evidovaných krocích change121. PR103 je MERGED po nezávislém APPROVE integračního HEAD 03aaf0d; full suite a remote CI NOT_RUN. |

Původní checkpoint `43d7010` historicky uváděl 22/244 passed; jeho review přesto
odhalilo mezery AC04 a sémantické evidence. Po opravách obsahuje T037 modul 74
případů a stejná cílená view/provider/dependency sada má **296 passed in 10.96s**.
Po doplnění cleanup při přerušení zápisu prošel přímo dotčený T037 modul
**76 passed in 4.65s**; přesné příkazy, základní
dependency evidence a neprovedené kontroly viz change121. Není to full pytest,
actual runtime/toolchain ani úplná T004/produkční acceptance.

Nový integrační běh T037 po merge main `9f88d846`: **298 PASS / 0 SKIP,
11.07 s** v sedmi modulech uvedených v change121. Source identity vůči oběma
reviewovaným rodičům PASS; runtime/W06 sady se tímto výsledkem znovu nedokládají.

## T042 — přípravná přejímka importovaného procesu retry/DLT

Celá přejímka T042 má stav **PLANNED / NOT_RUN**. Na základu
[#227](https://github.com/p-rum/kgmaker/pull/227)
(`07be42b5941399f52d424be0930de7dd2ff51b72`) byl izolovaně ověřen jediný statický
scénář pro jednu importovanou skupinu Kafka se skutečným Javacem 21/K1.
První běh měl 5 PASS a 1 FAIL, raw exit 1. Test nesprávně četl chybějící pole
`context_ids` na koncovém bodu T014. Po použití kontextu z doloženého
`code_ref.context_id` a jeho převodu na identitu workspace prošlo 6 testů
bez přeskočení, raw exit 0. Jde o výsledky izolované přípravy. Samotný test
jedné skupiny byl sloučen v [#231](https://github.com/p-rum/kgmaker/pull/231)
na `9fa4f0efe542fb8977a630e4736558e9eeb0fc11`.
[Test T042](../tests/test_t042_verify_process_acceptance.py) · [Přípravný doklad #231](changes/246_verifyImportedRetryProcessAcceptance.md).

Dílčí export ze skutečného Javacu ověřuje, že JSON zachová správné vazby
odběrů a nezávislost obou větví. Markdown zachová produkční scope, kontexty
a zdrojové doklady. Mermaid zpracoval připnutý parser i renderer SVG.
[Záznam ověření](changes/288_verifyNativeKafkaFanoutExport.md).

| Kritérium | Přípravný doklad | Zbývající rozsah |
|---|---|---|
| T042-AC01, AC05 | #231 ověřuje jednu skupinu a cestu z výjimečného výstupu k retry a DLT bez cesty z normálního výstupu k retry. Nativní export dvou skupin zachovává každý odběr dosažitelný ze společného vstupu, správnou vazbu na jeho trigger a nezávislost skupin. Uzly a hrany Kafka nesou `NOT_OBSERVED` pro běh i doručení a `UNKNOWN` pro dokončení. Zdrojové doklady zůstávají dohledatelné. Společný Javac pohled zachová oddělené větve HTTP a Kafka a pouze první skupina dosáhne retry/DLT. Test ověřuje dva jednotlivé odběry a statické stavy uzlů i hran. [Doklad společného scénáře](changes/292_verifyHttpKafkaRetryFlow.md). | Úplná S01 kombinace, běžící broker a živé prostředí či model T040. |
| T042-AC02, AC04 | Po změně zdroje a novém zachycení se starý návrh a schválení odmítnou proti novému podkladu. Původní explicitní podklad, export a historie zůstávají čitelné. Neplatný návrh ani neplatný export nepřepisují uložené soubory. | Výsledky jednotlivých kandidátů se dokládají na jejich přesných revizích. |
| T042-AC03 | Technické JSON, Markdown a Mermaid mají společný podklad. Nový výřez ověřuje doklady obou nativních skupin v Markdownu a skutečný Mermaid parser a SVG. #231 ověřil i samostatné Mermaid zobrazení se schváleným popiskem. Vysvětlení kroku a přechodu ve stejném exportu zachovává baseline, otisk a zachycené doklady. Zkrácení vybraného výskytu vrací v režimu `--strict` kód 4. [Dílčí ověření](changes/290_explainSuppliedProcessView.md). Vysvětlení retry má shodnou baseline se společným exportem z HTTP vstupu. Běžný a přísný režim vydají stejný JSON s kódy 0 a 4. [Doklad společného scénáře](changes/292_verifyHttpKafkaRetryFlow.md). | Úplný společný scénář S01 a vysvětlení všech jeho hranic mají stav `NOT_RUN`. |
| T042-AC06 | Izolovaná nativní sada a přesné počáteční selhání jsou doložené. | Úplná sada, publikace a přejímka mají vlastní doklady přesné revize. |

The combined fixture also follows the accepted branch through a repository call
before Kafka publication. The separate T015 projection records a framework-derived
read with the repository and Flyway source locators and unknown data availability.
The process export and explanation retain the call as an unresolved boundary in
the same baseline. This is partial evidence for T042-AC01, AC03 and AC05.
[Static persistence evidence](changes/336_verifyStaticPersistenceEvidence.md).

## T043 — limity velikosti a výkonu pohledů

| Kritérium | Ověření | Důkaz a rozsah |
|---|---|---|
| T043-AC01, T043-AC02 | PARTIAL | Regrese ověřují nejdelší přípustný prefix CFG, sdílené hranice a počet návštěv hran při dvojnásobném větvení. Topologie 100 služeb a 10 000 vazeb má doložený uzlový a skokový limit. Proces zachovává přesnou hranici hloubky. CFG a proces ponechávají prvních 256 zdrojových diagnostik na seznam a zveřejňují počty vynechaných řádků. `integrations` a `data-flow` ponechávají nejvýše 256 HTTP řádků v kanonickém pořadí a hlásí počet a otisk vynechaných ID. `data-flow` má samostatný limit 256 vazeb návratové hodnoty s počtem a otiskem vynechaných ID. For T043-AC01, [#327](https://github.com/p-rum/kgmaker/pull/327) merged as `1a5827b50916a5d3b628c11d27543ecfff522da5` with a 256-row return-consumer detail cap per process call occurrence, an omission count and a digest. Aggregate bytes and broader structural gaps retain their own scope. [Doklad HTTP přílohy](changes/219_boundFlowHttpAnnex.md) · [Doklad přílohy vazeb](changes/289_boundDataFlowReturnBindings.md). [Process return-consumer evidence](changes/342_boundProcessReturnBindingDetails.md) The nested public process admits the complete CFG at 15 nodes and keeps the local continuation at 14. [Change338](changes/338_verifyProcessNodeBudgetBoundary.md). |
| T043-AC03 | VERIFIED_IN_SCOPE | Stejný syntetický vstup a shodné výstupy na stejném Cloud runneru. Cold, warm a maximum alokací Pythonu prošly relativní hranicí 25 %. [Měření a postup](changes/189_reduceBoundedCfgTraversal.md). |
| T043-AC04, T043-AC05 | PARTIAL | Regrese ověřují neměnnost vstupu, shodu výstupu, původní ID, rozlišení kontextu a zobrazené výstupní hranice. Nadlimitní diagnostika zachovává důvody `UNKNOWN`, strukturální mezery a předchozí soubor při chybě. Ve zkoumaných reportech zůstává `NOT_OBSERVED`. Regrese HTTP a návratové přílohy ověřují zachování původních řádků, scope i stavu pokrytí. Neplatný vynechaný řádek neovlivní vstup ani poslední platný soubor. [Doklad HTTP přílohy](changes/219_boundFlowHttpAnnex.md) · [Doklad přílohy vazeb](changes/289_boundDataFlowReturnBindings.md). Process call overflow preserves retained proof and context, and malformed omitted rows preserve the last valid export. [Process return-consumer evidence](changes/342_boundProcessReturnBindingDetails.md) The exact-fit check verifies unchanged input bytes and timestamps, static status, call and return provenance. [Change338](changes/338_verifyProcessNodeBudgetBoundary.md). |
| T043-AC06 | PARTIAL | [PR #173](https://github.com/p-rum/kgmaker/pull/173) je sloučené na `8290606eace7d7c94497cca143fa8e70c0042d38`. Nezávislá kontrola schváleného headu má 26 PASS / 0 SKIP, cílená sada na sloučeném stromu 33 PASS / 0 SKIP. [Implementace](changes/189_reduceBoundedCfgTraversal.md) · [Přesné doklady sloučení](changes/192_recordLocalProcessContextMerge.md#t043--sloučené-omezení-toku-a-diagnostiky). [#203](https://github.com/p-rum/kgmaker/pull/203) je sloučeno jako `ec7e9a9c6ad8d8a0405fb54b73a5eeb44ec7a8cb`. Nativní sada na schváleném headu `fc14eb1` má 141 PASS / 0 SKIP a obě skutečná SVG, raw exit 0. Přímé ověření merge: 141 PASS / 0 SKIP a dvě skutečná SVG s bajty shodnými se schváleným headem, raw exit 0. [Doklad sloučení #203](changes/223_recordMergedEvidence.md). [Výsledky a zbývající ověření](changes/219_boundFlowHttpAnnex.md). |

## T028 — Potential asynchronous process paths

Historical initial handoff `1732a3d` (subsequent AC05 REQUEST_CHANGES and fixes below):
initial targeted T028/T012/T014/T025/T027 run on base `93c52d33` plus the original diff:
**242 PASS / 0 SKIP, 136.07 s**, actual JDK21/Javac with prepared K1/K2 workers.
Final bounded-input follow-up: 42 PASS / 0 SKIP, 20.18 s including actual pipeline;
Kafka-only metadata compatibility follow-up: 66 PASS, 2 deselected, 1.21 s.
That initial handoff had 43 T028 cases, including two actual public pipeline cases; no new worker
protocol or Kotlin annotation support is claimed. Commands and compatibility:
[change127](changes/127_crossAsyncProcessBoundary.md), [API/capability](process-paths.md#potential-asynchronous-process-paths-t028).

| AC | Concrete test / evidence | Result and limit |
|---|---|---|
| AC01 | `test_ac01_fanout_groups_have_real_paths_without_consumer_order`, `test_actual_t012_t014_t025_t028_fanout_paths_and_exact_identity`, `test_same_group_consumers_are_potential_alternatives_without_order` | PASS; reachable consumer paths without A-before-B or return to publisher; groups are distinct potential memberships |
| AC02 | `test_ac02_publish_is_not_completed_processing_or_instance_correlation` | PASS; publication is not delivery, completed processing or exactly-once |
| AC03 | `test_ac03_missing_consumer_keeps_every_declared_boundary_and_valid_branch`, `test_topic_match_without_remote_declaration_never_expands_consumer`, `test_async_loop_preserves_cycle_boundary_without_unbounded_copies` | PASS; unknown consumer/correlation and bounded async loops remain visible; no supported instance-correlation mapping contract |
| AC04 | `test_ac04_invalid_input_does_not_mutate_or_write`, `test_invalid_budgets_are_rejected_without_mutation`, `test_cycle_rejected_before_copy_and_terminal_site_does_not_publish` | PASS; pure API, no I/O/subprocess/network, inputs and last valid artifact unchanged |
| AC05 | `test_ac05_invalid_membership_retains_boundary_without_import`, `test_target_process_identity_is_required`, `test_actual_expanded_callee_exception_cannot_initiate_publish`, `test_blocked_target_and_remote_upstream_truncation_are_not_dropped`, `test_provenance_and_original_local_paths_are_preserved_without_uplift` | PASS; exact membership/scope/context/evidence, exception origin isolation, upstream diagnostics/limits and truncation retained |
| AC06 | README, process-paths API example, remote-interfaces identity handoff, progress inventory, change127 and independent PR review | Implementation/docs/tests and semantic preservation supplied; independent PR review pending. Full suite and GH CI NOT_RUN |


### T028 — PR108 AC05 review-fix evidence

Baseline `1732a3d7b924a7dfd60c67436622ae05db43dfff` plus fixes in
[change127 steps 7–8](changes/127_crossAsyncProcessBoundary.md). Delivery PR_OPEN,
verification VERIFIED_IN_SCOPE: **264 PASS / 0 SKIP, 138.32 s**, 260 public cases
and 4 independent reviewer repros, actual JDK21/Javac/K1/K2. Historical results above
remain historical. New independent review is pending; original REQUEST_CHANGES
must be superseded for the current HEAD before merge.

| AC | Added concrete regression | Current bounded result |
|---|---|---|
| AC04/AC05 | `test_referenced_endpoint_and_binding_proofs_gate_expansion_and_survive` (9 cases), `test_binding_declaration_authority_must_match_membership` (4 cases) | PASS; stale/contradicting/foreign raw endpoint and declaration authority blocks expansion, inputs and original proof records preserved |
| AC05 | `test_unknown_scopeless_framework_proof_is_retained_as_reference_without_uplift` | PASS; canonical UNKNOWN framework proof preserved inside reference-only envelope; no virtual context promotion, PARTIAL gap remains, stale raw record still blocks |
| AC01/AC03/AC05 | `test_release_aliases_across_bindings_preserve_conflicts_without_duplicate_consumer_paths` | PASS; two RESOLVED T014 binding objects retain two conflict boundaries and zero duplicated consumer imports |
| AC01/AC05 | `test_distinct_versioned_endpoints_across_bindings_keep_independent_paths`, existing same-group/fanout and actual pipeline tests | PASS; genuinely different endpoint/version/group memberships remain potential independent paths, no A-before-B |
| AC06 | README, capability/API example, remote-interface handoff, progress and change127 review steps | Updated; full suite and runtime NOT_RUN; new PR review/CI status tracked in PR108 |


## T003-S07-W08 — vysvětlitelný evidence ranking

Dodání MERGED ([PR106](https://github.com/p-rum/kgmaker/pull/106), main `8e7dff5b82597184662797c07a68e5ec460e9e0e`); ověření VERIFIED_IN_SCOPE nad main
`93c52d338ea273175b9c0ed5a7a5477ae6bf2de0`, verze `execution-2`/`impact-2`.
Přesné příkazy a skutečné výsledky: [change126](changes/126_evidenceRanking.md).
[Podporovaný kontrakt](evidence-ranking.md), [fixture](../fixtures/evidence-ranking/README.md).

| Acceptance | Ověření | Konkrétní důkaz |
|---|---|---|
| T003-S07-W08-AC01 | VERIFIED_IN_SCOPE | `test_every_score_has_traceable_contributions_and_local_penalty`, `test_noise_and_order_do_not_inflate_execution_and_impact_is_separate`, `test_confidence_and_duplicate_records_do_not_add_weight`, actual Javac/JSON/Markdown CLI |
| T003-S07-W08-AC02 | VERIFIED_IN_SCOPE | `test_old_schemas_roundtrip_without_invented_execution` v1/v2/v3; validovaný store, `test_selected_variant_retains_only_required_source_contexts_and_valid_records`, graph-provider feature packet regrese |
| T003-S07-W08-AC03 | VERIFIED_IN_SCOPE | unresolved/ambiguous/stale/runtime parametrizace, invalid refs před scope filtering, no mutation/implicit process, nezávislá static completeness; actual unresolved Javac target |
| T003-S07-W08-AC04 | VERIFIED_IN_SCOPE | README, capability, CLI příklady, production matrix, change126; framework side effects jsou schema fixture, pouze Java má nový actual-native ranking průchod |

Full/GH CI NOT_RUN; kompletní S07, W09, runtime dostupnost a obecná dispatch
úplnost zůstávají mimo ověřený rozsah.


### T003-S07-W08 — review regresní rozšíření AC01/AC03

Nad reviewed HEAD `e0bfd41b13fe0190e5608f88964a0eef36f274de` reviewer doložil
2 FAIL, které předchozí72PASS nepokrývaly. `test_stale_proof_records_cannot_supply_current_weight_or_paths`
nově ověřuje execution/impact, nulovou mutaci, contributions a paths;
`test_non_execution_site_cannot_close_runtime_only_dispatch_gap` pokrývá
METHOD_REFERENCE/INVOKEDYNAMIC/unsupported kind.
`test_only_admitted_current_static_path_closes_observation_gap` pokrývá
stale/unknown/site-only proof, chybějící hrany, unresolved/scope/config hranice.
`test_runtime_only_and_unknown_proof_gaps_follow_the_selected_path` ověřuje
přenesení konkrétních gap refs do potomků. Skutečný Javac test rozšířen o public
CLI nad stale evidence records. Cílená sada **96 PASS / 0 SKIP, 3.20 s**;
nezávislé repro **2 PASS**. Historický pre-merge stav byl PR_OPEN, verification
VERIFIED_IN_SCOPE; následné APPROVE a merge jsou doloženy níže. Podrobnosti a přesné příkazy:
[change126 kroky6–7](changes/126_evidenceRanking.md).


### T003-S07-W08 — authority/variant regrese AC01–AC04

Nad reviewed `7169e88d97595694bf7591117c683716bb812218` měly nové nezávislé
reprodukce 2 FAIL. Dodatečná verification VERIFIED_IN_SCOPE nyní pokrývá:
`test_context_authority_is_required_before_execution_admission` (oba profily a scopes,
SOURCE_ONLY/UNKNOWN, bare build, missing producer/binding a foreign proof negativy),
`test_legacy_source_only_label_never_becomes_execution` (v2/v3),
`test_real_producer_context_shape_preserves_separate_evidence_families`
(compiler/candidate/framework/runtime plus source/imported-build původ),
`test_mixed_compiler_edge_is_omitted_without_importing_other_variant`,
`test_variant_boundary_cannot_expand_symbols_sites_cfg_or_evidence` a
`test_selected_projection_retains_source_provenance_of_evidence_without_compiler_promotion`.
Public actual Javac a feature graph_selection/roundtrip regrese prošly beze změny
runtime identit. **173 PASS / 0 SKIP / 3.50 s + 31 PASS / 1.23 s**, nezávislé repro 4 PASS / 0.14 s.
Historický pre-merge stav PR_OPEN následně uzavřelo APPROVE nad `9117c801`
a merge `8e7dff5b`. [Change126 kroky 9–10](changes/126_evidenceRanking.md)
obsahuje přesné příkazy a kompatibilitu; full/GH CI NOT_RUN.

### T003-S07-W09 — unified flow model

Delivery MERGED ([PR109](https://github.com/p-rum/kgmaker/pull/109)) v `cceb1109`, approved HEAD `999e60f`; původní verification evidence níže. T029 integration zachovává jeho source byte identity (change130 krok8).
[Change128](changes/128_unifiedFlowViews.md), [capability](unified-flow-views.md).

| Acceptance | Aktuální cílený důkaz |
|---|---|
| W09-AC01 | `test_three_formats_share_cfg_order_provenance_and_gaps`, permutation/cycle, truthful bounded truncation, Mermaid11.4.1 actual parser deep comparison |
| W09-AC02 | legacy v1/all, v2/v3 SOURCE_ONLY UNKNOWN; current CFG/process IDs; původní W08/provider/T025/argument/return regrese |
| W09-AC03 | invalid refs před projection; current authority/call witness/callee CFG guard; stale/nonexecution negative; exact initial index/source inventory a late binary/text mutation; atomic timeout/cancel/interrupt cleanup bez implicitních procesů |
| W09-AC04 | `test_actual_javac_public_formats_parser_and_readonly_failures`, fixture/golden a konkrétní limity v capability; scoped native Javac, nikoli libovolný production CFG |

Předintegrační349 PASS + po exact-proof doplnění221 PASS (překrývající se sady,
nesčítají se jako unikátní testy). Finální293 PASS / 0 SKIP / 46.72 s ověřuje
integrovaný main7bb, T028, BEFE relation/cache/legacy a dotčené flow kontrakty.
Následný R07 guard ověřuje samostatná sada **84 PASS / 0 SKIP / 9.30 s**
(vlastní W09, provider, workbook); včetně skutečného Javac/TS/Mermaid a v1/v2/v3
SOURCE_ONLY mutation negatives. Full/GH CI NOT_RUN; T003-S07 stále PARTIAL.
Review-fix caller/CFG ownership a current proof: **429 PASS /0 SKIP /78.90 s**,
včetně dvou nezávislých reprodukcí a34 root/nested/occurrence/context negativů.
Doplňující actual binding/guard/repro sada38 PASS /3.46 s; actual positive kontrola
zůstává oddělená od modelů. Reference-only binding
zachovává raw freshness a nevytváří expanzi. Nové review nad opraveným HEAD zbývá.


### T028 integration with MERGED PR106

PR106 delivery is MERGED at `8e7dff5b82597184662797c07a68e5ec460e9e0e` after
independent APPROVE of `9117c801` (173 ranking/projection PASS, 31 context-role
PASS, 4 reviewer repro PASS). This is historical upstream evidence. PR108 merges
that actual main into review-fixed `284dc68`, preserving exact source/test contents
of both parents. AC01/AC04/AC05 integration is checked through T028/T025 actual
pipeline and context/projection tests; new counts and precise commands are in
[change127 step 10](changes/127_crossAsyncProcessBoundary.md). PR108 was PR_OPEN at that handoff and is now MERGED at9f538634 after independent APPROVE;
new independent review of its exact base/HEAD is required. Full suite NOT_RUN.

Current integration result: **158 PASS / 0 SKIP, 28.09 s**, actual JDK21/Javac/K1/K2,
including all 4 reviewer reproductions. T028/T025 plus service/context/projection
regressions pass against the merged W08 context isolation. Both parents' functional
source/test content is byte-identical; no new implementation change was needed.
This result is distinct from the historical 264-case review-fix run.

PR108 merge at9f538634 and its317 targeted review PASS are historical upstream
evidence ([audit](https://github.com/p-rum/kgmaker/pull/108#issuecomment-6899650441)).
PR107 preserves those exact T028/remote sources and checks their workspace/HTTP
value-flow intersection separately; see [change125 step11](changes/125_backendFrontendValueFlow.md).

## T029 — static process failure projection

Delivery PR_OPEN; verification VERIFIED_IN_SCOPE on actual main `9c86d29`. New integration: **203 PASS / 0 SKIP, 74.02 s**, T014/T028/T029 + all three actual reviewer reproductions + report projection/publication (change130 step12). Source byte identity preserved. Historical integration on main `83999fb`: T014 + T025–T029 + all three reviewer reproductions: **345 PASS / 0 SKIP, 83.01 s** (change130 krok11). The former301 checkpoint predates the second membership correction.
[Change130](changes/130_projectProcessFailures.md) contains exact commands and all
intermediate FAIL/error results. New pure API has no persistent schema migration.

| Acceptance | Public test/evidence | Result |
|---|---|---|
| T029-AC01 | `test_finally_keeps_distinct_return_throw_paths_through_collapse`, `test_actual_certified_group_and_finally_clones_survive_projection` | PASS; original paths/IDs and certified finally clones preserved through collapse/expand |
| T029-AC02 | `test_actual_retry_dlt_static_path_and_finally`, `test_policy_budget_and_upstream_truncation_are_explicit` | PASS; actual Java/K1 3.3.2 static retry→DLT only at canonical Kafka entry or witnessed T028 import; ordinary listener calls UNKNOWN, no normal-exit retry/handler execution; actual K2 UNKNOWN |
| T029-AC03 | `test_local_transaction_never_rolls_back_http_or_kafka`, `test_compensation_is_only_an_explicit_proposed_annotation` | PASS; declaration-only local scope, remote rollback NOT_PROVEN, no new compensation edges |
| T029-AC04 | `test_invalid_inputs_preserve_input_and_last_artifact`, `test_invalid_graph_snapshot_never_mutates_inputs_or_artifact`, actual snapshot/filesystem equality and offline mocks | PASS; no mutation or implicit process/network |
| T029-AC05 | `test_endpoint_proof_cannot_replace_removed_mapping_declarations`, `test_import_requires_exact_t014_tuple_and_declaration_type`, `test_copied_actual_other_endpoint_witness_cannot_authorize_retry`, `test_actual_ordinary_listener_callee_has_no_container_policy`, `test_actual_imported_entry_and_ordinary_same_method_are_distinct`, `test_imported_retry_requires_current_exact_entry_authority`, `test_policy_authority_never_borrows_stale_foreign_or_unsupported_proofs`, `test_unproved_policy_without_proofs_remains_a_boundary`, `test_legacy_graph_or_policy_names_cannot_invent_retry`, `test_unscoped_upstream_truncation_and_selected_diagnostics_survive` | PASS; raw proof preservation, current service/context/scope checks, explicit UNKNOWN/truncated |
| T029-AC06 | README, capability/API examples, progress and change130 per-step evidence | Updated; PR/review and semantic publication recorded with final handoff |

Historically, 281 targeted tests passed before the diagnostics fix; the pre-review T029 module then passed **60 / 0 SKIP, 13.02 s** with actual JDK21/Javac/K1/K2.
Full suite, runtime delivery/rollback and actual unavailable Kafka3.2.0 JAR gate
are NOT_RUN. Framework version support is inherited, not broadened by this API.

PR110 review-fix adds canonical invocation authority and preserves each rejected
ordinary callee as UNKNOWN. Actual mixed T028-import/local-call and ten negative
entry/proof/membership cases pass: 75 PASS / 0 SKIP, 36.24 s (73 public + 2 actual reviewer Java reproductions). Exact history and commands are in
[change130 step6](changes/130_projectProcessFailures.md). Independent review of
the new published revision is required; the initial REQUEST_CHANGES is historical
evidence, not an approval of this correction.

T028-S01/S03–S05, AC04–AC06 additive membership tuple preservation in PR110:
`test_unknown_scopeless_framework_proof_is_retained_as_reference_without_uplift`
now supplies canonical T012 service topology before T014 capture.
`test_post_capture_candidate_tamper_cannot_reuse_membership_declaration_id` keeps
the former post-capture modification as a negative. T029 AC04 adds cycle/size
witness guards; AC05 distinguishes endpoint refs from exact mapping declarations.
Current review-fix results are in [change130 steps9–11](changes/130_projectProcessFailures.md);
historical passing checkpoints do not substitute for this correction.

Second PR110 membership correction: **177 PASS / 0 SKIP, 71.60 s** in T014/T028/T029
and all three reviewer reproductions before the separate main83999fb integration;
see [change130 steps9–11](changes/130_projectProcessFailures.md).


## T003-S09-W05 — complete analytical report (MERGED / VERIFIED_IN_SCOPE)

Baseline `cceb1109df6d88e4f46107f9f9ad12f5e563c0d3`; [change131](changes/131_completeAnalysisReport.md),
[capability/CLI](complete-analysis-report.md). Merged in `9c86d29fc267014e2bee4b197c7692f17a1cda93` (approved `edb5cff`); report source preserved in T029 integration (change130 step12). Historical integration against main83999fb: **73 PASS / 0 SKIP / 34.73 s**, including 25 own report/actual/legacy checks. Historical regression checkpoint 215 PASS / 2 DESELECTED is recorded separately in change131. Subsequent publication audit: 151 PASS / 0 SKIP / 2 DESELECTED; nested empty-parent cleanup, concurrent content preservation, hardlink alias rejection and exact pinned JSON payload are covered by five new tests. Actual post-fix report fixture: 5 PASS / 0 SKIP / 26.31 s. [PR112](https://github.com/p-rum/kgmaker/pull/112).

| Acceptance | Public test | Bounded evidence |
|---|---|---|
| AC01 | `tests/test_complete_analysis_report.py`, `tests/test_complete_analysis_report_actual.py` | Independent facets, evidence/questions/changes/acceptance/test trace; declared business/tool blockers. Actual Javac21/TS5.7.3/React BEFE artifact and separate SOURCE_ONLY template/PDF capability. |
| AC02 | `tests/test_feature.py`, `tests/test_feature_fixture.py`, `tests/test_unified_flow_views.py` legacy cases | Existing feature v1 candidates/receipts and graph/store v1/v2/v3 readable, optional blocker type additive. |
| AC03 | report late input drift/abort tests, scoped absence and ambiguous evidence tests; actual foreign path/artifact drift | No inference uplift, no implicit worker/network; invalid/cancelled/timeout keeps last valid report and inputs. |
| AC04 | [scope matrix](complete-analysis-report.md#actual-cross-layer-acceptance-and-boundary) | Single-context feature selection unchanged. Artifact citation is not a validated cross-context path. No runtime/data/PDF rendering claim; full suite NOT_RUN by user instruction. |
## T003-S06-W07 — programmatic query intent

Delivery MERGED ([PR111](https://github.com/p-rum/kgmaker/pull/111)) v `83999fb`, approved `c57b57f`; verification VERIFIED_IN_SCOPE, Java/Javac scope.
Aktuální ordinary merge maincceb + vlastní844c: **397 PASS /0SKIP /95.57s**,
včetně45W07 a aktuálních W09/flow integračních kontrol; full/GHCI NOT_RUN.
Korekčních147PASS/85.27s i původních134PASS jsou samostatné historické checkpointy. Base
`cceb1109df6d88e4f46107f9f9ad12f5e563c0d3`; [change129](changes/129_criteriaSpecificationQuerydsl.md)
records actual commands/results and separate fixes. No whole S06 completion.

| Acceptance | Source/fixture/check | Boundary |
|---|---|---|
| T003-S06-W07-AC01 | `test_actual_criteria_specification_querydsl_and_fragment`, actual QueryDSL APT + official API JARs; `test_actual_criteria_where_replaces_querydsl_where_accumulates_and_helpers_are_unknown` | Only supported root/equality intent, query=null, no runtime/data proof |
| T003-S06-W07-AC02 | `test_old_graph_and_worker_protocol_remain_readable`, offline scan/hook/store error tests | Schema1/2/3 and legacy payloads; old intent v1 replay rejected pending explicit reinspection; invalid/timeout/cancel preserve last valid generation |
| T003-S06-W07-AC03 | invalid IR/replay parametrizations, source-shadow/ambiguity, unused selector/projection, generated Qfield mismatch, inherited access conflict and selected XML persistence-unit cases; `test_actual_review_query_state_and_callable_boundaries` (6 cases), immutable field/override replay checks | Dynamic/ambiguous/stale facts cannot create stronger ORM evidence |
| T003-S06-W07-AC04 | [versioned matrix](programmatic-queries.md), [fixture](../fixtures/criteria-queries/README.md), [change129](changes/129_criteriaSpecificationQuerydsl.md) | Kotlin, additional operators/provider grammar and runtime NOT_RUN; full postponed per user |


## T021 — topology Mermaid (PR #123 MERGED)

Integrovaný rozsah T021-AC01–05 má **194 cílených PASS / 0 SKIP** se
skutečným Mermaid 11.4.1 nad base `17e9e7368e6cc2d6550983c3039eb39debd65424`.
Historický přenos nad base `8ff2529ffb50b42ed2209d97478ea3e4cbf46042` měl
191 PASS / 0 SKIP. [Příkazy a hranice důkazu](changes/138_rejectForeignTopologyEvidence.md).

Sloučeno do `main` jako `61a554174b1c23257878fffae0e125f146223d79`.
Úplná sada nad přesným schváleným párem má **3672 PASS / 1 SKIP / 0 FAIL / 0 ERROR**.
Windows instalační SKIP je mimo rozsah Mermaid. T045 zopakoval 28 případů
se skutečným rendererem. [Doklad integrace](changes/146_recordTopologyMerge.md).

Historický checkpoint #113. Integration base `84f94d4462437fe1228f07d0ba8f51071224952e` (ordinary merge after report main); original renderer base `83999fb2e08c6d9d67449687c95b2217eee08b09`; dependencies verified as ancestors:
T017 merge `64e56d0efaa20830e7ecc3dbd86779a5a05c84f3`, T019 merge
`0dcbf4a0fb23cc5d860f93aeee8da9b86bab4e40`, and W09 `cceb1109`. The combined
targeted run `PYTHONPATH=src /tmp/kgmaker-test-venv/bin/python -m pytest -q
tests/test_t017_filter_topology_scope.py tests/test_t019_add_architecture_json_cli.py
tests/test_t020_render_interface_markdown.py tests/test_t021_render_topology_mermaid.py
tests/test_t005_add_view_model.py::test_existing_graph_loader_still_accepts_legacy_schema_versions`
reported 129 PASS / 0 SKIP / 5.69s after current main integration. The T021-specific file
reported 9 PASS / 0 SKIP / 1.70s, including actual T016 HTTP and Kafka diagrams.
Mermaid 11.4.1 and jsdom 26.0.0 parse/render ran under Node v24.22.1 at this historical checkpoint. The full suite was NOT_RUN at that checkpoint. The selected compatibility case also confirms graph schema 1/2/3 loading. The report source identity integration check was attempted and SKIP because its trusted prebuilt JVM worker is unavailable; see change132.
Původní [#113](https://github.com/p-rum/kgmaker/pull/113) byl po ověřeném
merge náhradního [#123](https://github.com/p-rum/kgmaker/pull/123) uzavřen.
Příkazy a výsledky tohoto historického checkpointu jsou v [change132](changes/132_renderTopologyMermaid.md).

| Acceptance | Current evidence | Status |
|---|---|---|
| T021-AC01 | Golden T016/T017 envelope, exact Mermaid parser node/edge endpoint comparison, no synthetic node/edge | PASS |
| T021-AC02 | `test_t021_hashes_logical_identity_with_realm_and_keeps_provenance`, same logical resource ID in two realms | PASS |
| T021-AC03 | Malicious labels plus actual T016 HTTP/Kafka topology; Mermaid 11.4.1 parse/render in jsdom 26.0.0 | PASS |
| T021-AC04 | Invalid/dangling input equality; CLI render failure preserves existing artifact and skips cache publish | PASS |
| T021-AC05 | Cizí scope a explicitní kontext u přímé provenance viditelných uzlů/hran vyvolá chybu. Neznámé hodnoty, omitted-only provenance, PARTIAL/TRUNCATED/UNKNOWN a async delivery boundary jsou zachované. | PASS |
| T021-AC06 | README, architecture, CLI, service topology, stavová a acceptance matice, [historická změna](changes/132_renderTopologyMermaid.md), [aktuální ověření](changes/138_rejectForeignTopologyEvidence.md), úplná sada a [T045 merge doklad](changes/146_recordTopologyMerge.md). | PASS |

## T022 — Markdown report topologie

Na referenční revizi `c5db937845a3a9f7296bc789b6eb57f6999675d1` nad
`c4a1edb59f140faeafba0d5e979023bba185f3f1` mělo úplné standardní opakování
**2 662 PASS / 1 396 SKIP / 1 očekávaný XFAIL**, exit 0. Samostatně prošlo
**26 cílených testů bez přeskočení**, včetně skutečného Mermaid 11.4.1/jsdom 26.0.0,
Markdown-it 3.0.0 a Javacu 21. Předchozí dvojici `44ea312` / `a2adbe2` a první
pokus na `c5db937` dokládá change note. [Přesné historické výsledky](changes/195_renderTopologyMarkdown.md).

| Acceptance | Cílený důkaz | Stav |
|---|---|---|
| T022-AC01 | `test_public_topology_three_formats_share_model_and_ids`; všech 13 původních JSON/Mermaid výstupů zachovává bytes. | PASS |
| T022-AC02 | `test_public_partial_topology_exposes_all_frontiers_and_preserves_cache`; všechny frontier IDs a vynechané uzly/hrany jsou viditelné. | PASS |
| T022-AC03 | `test_report_is_pure_deterministic_and_abstains_on_missing_source`; stejné bytes, vstup beze změny a zákaz I/O během renderu. | PASS |
| T022-AC04 | `test_public_rejected_topology_markdown_keeps_last_artifact` a `test_markdown_render_failure_never_publishes_prepared_cache`; původní vstupy i artefakt zůstávají stejné. | PASS |
| T022-AC05 | `test_foreign_visible_claim_or_proof_is_rejected_without_mutation`, `test_explicit_context_report_does_not_display_uncited_proof_as_selected` a nevyřešená vazba v deterministické fixture. | PASS |
| T022-AC06 | [PR #179](https://github.com/p-rum/kgmaker/pull/179) je sloučené jako `fd8d5e958bf45b67775c04f78e817cc7d41ebfe9`. Nezávislé T045 na schváleném headu i přímý běh na merge daly 26 PASS / 0 SKIP. [Doklad sloučení](changes/201_recordTopologyMarkdownMerge.md) váže samostatné běhy na přesné revize. [Předchozí příklady a výsledky](changes/195_renderTopologyMarkdown.md) zůstávají historické. Širší provozní ověření má stav NOT_RUN. | PARTIAL |

## T003-S10-W06 — souběh publikace a poškozená cache

Dodání MERGED v [#129](https://github.com/p-rum/kgmaker/pull/129), merge `c067f9c3c7b3266842fc4f2230b4eaf65182e4df`. Lokální úplné
ověření přesného tree `570a6590eda49cdb2b8b8c1168f0c78655af7aca` má 3692 PASS / 1 SKIP se skutečnými workery.
GitHub Actions NEOVĚŘENO a samostatný Windows běh NOT_RUN.
[Doklad aktuálního ověření](changes/149_recordGraphPublicationMerge.md).

| Acceptance | Ověření | Důkaz a limit |
|---|---|---|
| T003-S10-W06-AC01 | VERIFIED_IN_SCOPE | `test_competing_publisher_cannot_cross_the_first_graph_commit`, `test_overlapping_real_workers_do_not_overwrite_newer_publication`, `test_confluence_graph_commit_failure_rolls_back_related_outputs`. Platná generace zůstává zachována. |
| T003-S10-W06-AC02 | VERIFIED_IN_SCOPE | Podporovaný legacy store v1/v2/v3 v úplné sadě. Současný runtime import kontroluje shodu explicitního schema 3. |
| T003-S10-W06-AC03 | VERIFIED_IN_SCOPE | Neplatné cache payloady a odmítnutý stale import nepovyšují evidence. Replay HIT má samostatný rozsah #116. |
| T003-S10-W06-AC04 | VERIFIED_IN_SCOPE | Přesný base/head, Linux toolchainy, JUnit a hranice další práce v [dokladu](changes/149_recordGraphPublicationMerge.md). |

Předchozí cílené ověření:


W06 má cílené ověření nad opravou série publikací. Deterministické regrese
dokládají odmítnutí druhého zapisovače mezi výměnami souborů, ochranu
novějšího grafu při scan, runtime importu, migraci a workspace scan a
ochranu souvisejících Confluence výstupů. Chyba poslední výměny grafu vrací
obsah nebo nepřítomnost Confluence indexu a reportu. Runtime import odmítá
odlišný explicitní schema 3 graf a zachová novější kontext. Cíleně 250 PASS / 0 SKIP se skutečnými workery a JDK 21/22. Ověření zahrnuje
neplatný cache envelope a původní graph/store schéma v1/v2/v3.
[Change 144](changes/144_serializeGraphPublication.md) eviduje přesné kontroly
a samostatný úplný gate. Replay HIT se zatím nepovoluje.

## T047-S10 — Záznam ověření z jednoho checkoutu

[PR #135](https://github.com/p-rum/kgmaker/pull/135) je `MERGED` do `main` jako
`52af545bfc97396a0001432abc5d58ab7c3663af`. Tree merge odpovídá kandidátu
schválenému pro první souborově vázaný rozsah. [Doklad integrace](changes/158_recordFileBoundVerificationMerge.md)

| Acceptance | Ověření | Důkaz |
|---|---|---|
| T047-AC10 | PARTIAL | `test_actual_maven_surefire_pass_and_fail` prokázal skutečný Maven/Surefire PASS, STALE po editaci při stejném HEAD a následný skutečný FAIL. Evidence rozlišuje výsledek skutečného runneru, deklaraci a import. Změny během běhu, změny POSIX režimu, nesoulad s XML, nesprávná revize tasku, neshoda executable a chybějící či vadný report mají samostatné testy. `test_workspace_verification_is_rejected_before_build_or_journal_writes` ověřuje odmítnutí záznamu z platného workspace se dvěma checkouty. Přesný head má 133 PASS / 2 SKIP v cílené Maven sadě, merge má 27 PASS / 0 SKIP v sadě dokladů se skutečným Maven/Surefire. Vícerepozitářový doklad, ověřitelné importy a širší matice zůstávají otevřené. T047-S11 má vlastní acceptance. [Doklad integrace](changes/158_recordFileBoundVerificationMerge.md) · [Historie kandidátů](changes/150_captureBoundVerification.md) |

## T047-S11 — Aktuální lokální ověření před dokončením

**T047-S11 / T047-R11 a T047-AC11 — MERGED / PARTIAL.** Volitelná brána
pro jeden lokální checkout je v `main` jako `47807742a07c4a4fb92a590479fbfa0b558bf7fe`.
Přesný head i sloučený strom mají 179 PASS a 0 SKIP v sadě se skutečným
Mavenem a Surefire. Na přesném headu skutečný offline Gradle potvrdil
cyklus PASS, FAIL a nový PASS i šest odmítnutých přechodů se zachovaným
taskem a journalem. [Doklad integrace](changes/161_recordMutationCorpusMerge.md#t047-s11--t047-r11--t047-ac11-a-t048-s01--t048-ac01) · [#144](https://github.com/p-rum/kgmaker/pull/144)

| Acceptance | Ověření | Důkaz a limit |
|---|---|---|
| T047-AC11 | PARTIAL | `test_actual_maven_surefire_pass_and_fail` pokrývá PASS, editaci při stejném HEAD, odmítnutí v `save_task` i `advance_task`, skutečný FAIL, nový PASS a oddělené historické `done` a pozdější `STALE`. Regrese pro oba vstupy dokládají úpravu zdroje během kontroly XML a posun HEAD při závěrečném výpočtu úplného inventáře se stejným obsahem. Trace pozoruje aktuálnost dokladu jednou pro řádek i souhrn. Testy téže sady ověřují retry, zachycení fáze před spuštěním, ochranu revize plánu, čitelnost v1, neautoritativní import a deklarace, novější FAIL či neúplný report, shodu času zahájení, default-off a odvolané review. Scope je jeden explicitní běh lokálního checkoutu. Mapování jednotlivých požadovaných testů, selektivní dopad, širší matice a samostatná projekce v paměti zůstávají otevřené. [Change159](changes/159_gateCompletionOnCurrentVerification.md). |

## T059 — Kotlin concurrency skill

| Acceptance | Ověření | Důkaz |
|---|---|---|
| T059-AC01 | VERIFIED_IN_SCOPE | `test_init_installs_complete_skills_and_local_references` po opravě ověřil devět konkrétních vstupních cest, obsah instalovaných souborů a lokální odkazy. Čtyři soubory T059 jsou bajtově shodné se šablonami. [Doklad opravy](changes/233_verifyInstalledSkillRoster.md). |
| T059-AC02 | VERIFIED_IN_SCOPE | `test_upgrade_adds_kotlin_concurrency_skill_and_references` ověřil upgrade o čtyři soubory. Kontrola lokálních úprav a životního cyklu offline instalovaného wheelu prošla v témž opravném výřezu. |
| T059-AC03 | NOT_RUN | živý hostitel a syntetické concurrency scénáře |

Přímo na [merge #218](https://github.com/p-rum/kgmaker/pull/218)
prošlo 132 cílených testů bez přeskočení, raw kód 0. Veřejný init doložil
devět vstupních souborů SKILL.md a shodu všech 21 instalovaných souborů
se šablonami. Prošel i offline životní cyklus instalovaného wheelu.

## T057 — FX architecture skill

| Acceptance | Ověření | Důkaz |
|---|---|---|
| T057-AC01 | VERIFIED_IN_SCOPE | Na [merge #218](https://github.com/p-rum/kgmaker/pull/218) prošel `test_init_installs_complete_skills_and_local_references`. Veřejný init doložil shodu instalovaného obsahu s šablonami. Kontrola lokálních referencí v uloženém výstupu původního init doložila všech 5 souborů. |
| T057-AC02 | VERIFIED_IN_SCOPE | Na merge #218 prošel `test_upgrade_adds_fx_architecture_skill_and_references` pro 5 souborů a `test_conflict_is_global_force_is_explicit[upgrade]` pro ochranu místních úprav. |
| T057-AC03 | NOT_RUN | živý agent a RTDS simulátor v cílovém projektu |

## T058 — task analysis skill

| Acceptance | Ověření | Důkaz |
|---|---|---|
| T058-AC01 | VERIFIED_IN_SCOPE | Na [merge #218](https://github.com/p-rum/kgmaker/pull/218) prošel `test_init_installs_complete_skills_and_local_references`. Veřejný init doložil shodu instalovaného obsahu s šablonami. Kontrola lokálních referencí v uloženém výstupu původního init doložila všech 3 souborů. |
| T058-AC02 | VERIFIED_IN_SCOPE | Na merge #218 prošel `test_upgrade_adds_task_analysis_skill_and_references` pro 3 souborů a `test_conflict_is_global_force_is_explicit[upgrade]` pro ochranu místních úprav. |
| T058-AC03 | NOT_RUN | živý hostitel: varianty, evidence odpovědí, blokující discovery, balíčky |

[Dodací předpoklady T057 až T059](production-analysis-progress.md#závislosti-skillů-t057-až-t059) určují připravenost
na ověřování v plánovači. Pro T057-AC03, T058-AC03 a T059-AC03 zůstává
živý hostitelský scénář samostatnou kontrolou se stavem `NOT_RUN`.
[Záznam změny](changes/280_declareTargetSkillCompletionDependencies.md).

## T045 revize 3 — review smysluplnosti a konzistence

T045-S04 a T045-AC05 mají stav dodání `MERGED` a ověření `PARTIAL`.
Profil a instalační šablona byly sloučeny do `main` v [#240](https://github.com/p-rum/kgmaker/pull/240)
jako `67540f7a4f2e8ec7e1bd214b514db4cea59442ee`. Na této revizi prošlo v Cloud
Environment 87 testů instalace, aktualizace a správy instrukcí bez přeskočení.
Parsování 101 profilů TOML potvrdilo jedinečný profil `code_review`. Veřejné
`init` a `upgrade` v oddělených cílových projektech ověřily shodu instalovaného
reviewera s Python šablonou. Opakovaná aktualizace zachovala bajty a metadata.
Aktualizace místně upraveného reviewera skončila očekávaným kódem 2 a zachovala
uživatelskou úpravu. Samostatná sada živých scénářů T045-AC05 měla při
ověření merge stav `NOT_RUN`. Pokus o
`codex debug prompt-input` skončil kódem 1 při zápisu do prostředí pouze pro
čtení, ještě před voláním modelu. [Zadání](tasks/45_addCodeReviewAgent.md) ·
[Záznam při předání revize](changes/255_requirePragmaticReview.md) ·
[Aktualizace stavu](changes/265_reconcileReviewSkillEvidence.md).

## T060 — adaptive analysis skills

Dodání revize 2 je `MERGED` jako `c83c1b533d2e29c5d9ce4f646e36b971757900af`.
Celkové ověření zůstává `PARTIAL`. [Aktualizace stavu](changes/265_reconcileReviewSkillEvidence.md).

| ID | Ověření | Důkaz |
|---|---|---|
| T060-AC01 | VERIFIED_IN_SCOPE | 19 instalovaných skillů, shoda deseti přenosných kopií se šablonami, upgrade bez přepsání lokálně upravených skillů, čistý wheel mimo checkout. [Kontroly](changes/256_addAdaptiveAnalysisSkills.md). |
| T060-AC02 | VERIFIED_IN_SCOPE | Validace UTF-8 a JSON, omezení referencí a výstupu, tranzitivní a nezávislý výřez, zachování snapshotu, skutečný CLI příkaz z čistého wheelu. [Kontroly](changes/256_addAdaptiveAnalysisSkills.md). |
| T060-AC03 | PARTIAL | Místní pilot v Codexu ručním načtením skillů ověřil scénáře FX, jednoduchou opravu i revizi rozsahu a pět výřezů přes CLI. Živý Atlassian Rovo a automatické objevení skillů `NOT_RUN`. [Kontroly](changes/256_addAdaptiveAnalysisSkills.md). |

## T003-S10-W04 — filesystem mutation parity (VERIFIED_IN_SCOPE)

| Criterion | Verification | Evidence |
|---|---|---|
| T003-S10-W04-AC01 | VERIFIED_IN_SCOPE | [Independent twin source and installed Kafka scan/update comparison](../tests/test_incremental_equivalence.py), [receipt and cancellation regressions](../tests/test_reverse_dependency_index.py): canonical graph/evidence counts and directions, no dangling old facts. |
| T003-S10-W04-AC02 | VERIFIED_IN_SCOPE | Existing graph/store schema v1/v2/v3 and optimistic ownership guards unchanged. Actual cancellation/rollback and full source suite pass at exact product-equivalent bytes. |
| T003-S10-W04-AC03 | VERIFIED_IN_SCOPE | Missing/case/collision import diagnostics, prior timestamp content drift, malformed history rejected; exact W02/W03 receipt-bound stale reasons, app compiler evidence stale and independent stage retained; PARTIAL/UNKNOWN, no implicit worker or stronger proof. |
| T003-S10-W04-AC04 | VERIFIED_IN_SCOPE | [Change322](changes/322_verifyFilesystemMutationEquivalence.md) links current PR, precise source/native/installed tests, pinned fixture, versions, commands, results, unresolved scope and actual-product parity. |
| T003-S10-W04-AC05 | VERIFIED_IN_SCOPE | Twenty twin source states (normal/shuffled), actual TS and Javac, pinned external Kafka clean/update, stage counts and sample timings, nine guarded cancellation variants, no stale metadata reuse. See [Change322](changes/322_verifyFilesystemMutationEquivalence.md). |

Delivery MERGED, scoped verification only. [Actual merged receipt](changes/323_recordFilesystemMutationMergeReceipt.md). No full T003-AC10, native replay/HIT, broad runtime or W05 selective feature revision acceptance.

## T003-S10-W05 — bounded selective feature revision (VERIFIED_IN_SCOPE)

| Criterion | Verification | Evidence |
|---|---|---|
| T003-S10-W05-AC01 | VERIFIED_IN_SCOPE | [Fixed-input feature oracle](../tests/test_feature_fixture.py): independent formatting/age, joint conclusion; exact retained/reopened IDs and reasons, original authority, no approval transferred to new hash. |
| T003-S10-W05-AC02 | VERIFIED_IN_SCOPE | Backward-compatible ordinary prepare/legacy answer patch, packet-bound optional selection, existing graph/store v1/v2/v3 unchanged; existing source/installed suites pass. |
| T003-S10-W05-AC03 | VERIFIED_IN_SCOPE | [Feature publication](../tests/test_feature.py), [retained authority and dependency tests](../tests/test_feature_fixture.py): revoked support, unknown and proposal dependencies, stale candidates, exact original receipt, contradictory semantic/evidence bindings, current stale read fail closed; concurrent cancellation rollback without stronger proof. |
| T003-S10-W05-AC04 | VERIFIED_IN_SCOPE | [Change330](changes/330_implementSelectiveFeatureRevision.md) names exact test/source/native/installed artifacts, versions, product and scope limits. |
| T003-S10-W05-AC05 | VERIFIED_IN_SCOPE | Reword/changed age, retained independent format, reopened joint/age, exact history/receipt, invalid old patch, fresh independent oracle, count and no automatic approval/model call, real rollback and final lineage drift, S05 selected pending plan and original authority. |

Delivery MERGED, scoped verification only. [Actual merged receipt](changes/331_recordSelectiveFeatureRevisionMergeReceipt.md). No full T003-AC10, arbitrary semantic dependency inference or T047-S05 crash/power-loss recovery acceptance.
