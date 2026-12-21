# T047-S16 / AC16 — Frozen manual relevance oracle

Prepared read-only from source before any S16 ranking change/results, on 2026-12-21. No KGMAKER graph or ranking output was used to choose labels. `git rev-parse HEAD` and tracked status verified the pins and no tracked modifications. Re-run against these exact pins; a source mutation invalidates this oracle unless separately versioned.

## Comparable measurements

- Exact queries, unchanged text: `KafkaTemplate` and `OwnerRepository.findByLastName`; **code intent, production scope**. Identify the subject by qualified type/containing class, not unqualified string occurrence. Do not mix the separate Angular/REST petclinic repositories into Kotlin MVC.
- Freeze relevance at semantic symbol granularity (repository pin + relative file path + owner + signature, with declaration line). Match a line/range to its containing symbol only when the cited source actually identifies that symbol. Multiple graph nodes, file wrappers, duplicated citations and AST/semantic replicas of one symbol count once; constructors with different signatures are distinct. A declaration file alone points to the exact definition only if the result cites or identifies its exact declaration; it cannot be counted a second time alongside that definition. An arbitrary member/field merely sharing the declaration's filename is not a hit. For direct call references, several call sites in the same method count as one caller; a class/file alias is not another hit.
- Strict production precision@5 = count of distinct exact-definition, constructor-definition (Kafka class query only), or source-grounded caller labels below in the first five slots / 5. Empty/duplicate/distractor slots score 0. Report each ranked hit, label and evidence; don't inflate this metric with tests. Report the first-five precision independently for store query, task context and feature/context policy using identical candidate source tree/scope, and show each policy-specific difference. Preserve evidence level: hand inspection establishes the source fact; it doesn't demonstrate worker coverage or runtime execution.
- Required coverage gate independent of precision: Kafka exact primary definition first; Kotlin exact repository method declaration and controller caller both in the first five. Relevant tests belong in separately labeled recommendations outside production hits, with framework and linkage or explicit missing/ambiguous evidence. Report whether each first-choice definition agrees across all three entry points; do not silently discard equally named definitions from genuinely different owners in separately authored ambiguous fixtures.

## Query 1 — `KafkaTemplate`

Repository: Spring Kafka `spring-projects/spring-kafka@5c9c927e187f432025df3b7158e7d02559c8b866`.
For brevity **K** = `spring-kafka/src/main/java/org/springframework/kafka/`; **KT** = `spring-kafka/src/test/java/org/springframework/kafka/`. The sought type is `org.springframework.kafka.core.KafkaTemplate<K,V>` in the library's production module. Documentation/sample modules are useful examples for other intents but not evidence of this core type's declaration or core call graph. Freeze the following positive labels (not a desired ranking among the nonprimary positives):

| Label | Relative path | Declaration line | Qualified subject / relevant source evidence |
|---|---|---:|---|
| K-D0 (required rank 1) | K/core/KafkaTemplate.java | 99 | `org.springframework.kafka.core.KafkaTemplate<K,V>` declaration implementing `KafkaOperations<K,V>`; exact requested library implementation. |
| K-D1 | K/core/KafkaTemplate.java | 160 | `KafkaTemplate(ProducerFactory<K,V>)`; exact constructor, delegates at 161. |
| K-D2 | K/core/KafkaTemplate.java | 173 | `KafkaTemplate(ProducerFactory<K,V>, Map<String,Object>)`; delegates at 174. |
| K-D3 | K/core/KafkaTemplate.java | 188 | `KafkaTemplate(ProducerFactory<K,V>, boolean)`; delegates at 189. |
| K-D4 | K/core/KafkaTemplate.java | 214 | `KafkaTemplate(ProducerFactory<K,V>, boolean, Map<String,Object>)`; initialization at 217–227. |
| K-C1 | K/core/RoutingKafkaTemplate.java | 48 | `RoutingKafkaTemplate(Map<Pattern,ProducerFactory<Object,Object>>)`; extends exact core type (34); directly calls its `super(ProducerFactory)` at 49–51. |
| K-C2 | K/requestreply/ReplyingKafkaTemplate.java | 131 | `ReplyingKafkaTemplate(ProducerFactory<K,V>, GenericMessageListenerContainer<K,R>, boolean)`; extends core type (76); directly calls its `super(producerFactory, autoFlush)` at 134. |
| K-C3 | K/listener/adapter/MessagingMessageListenerAdapter.java | 721 | `sendResponse(Object,String,Object,boolean)` invokes `replyTemplate.send(...)` at 729/735/738; declared `KafkaTemplate` receiver at 142. One caller label across those calls. |
| K-C4 | K/listener/adapter/MessagingMessageListenerAdapter.java | 777 | `sendSingleResult(Object,String,Object)` invokes `replyTemplate.send(topic,result)` at 782; receiver 142. |
| K-C5 | K/listener/adapter/MessagingMessageListenerAdapter.java | 787 | `sendReplyForMessageSource(Object,String,Message<?>,byte[])` invokes `replyTemplate.send(builder.build())` at 813; receiver 142. |

Additional non-scoring context and distractors (do not promote type/config references into calls):

| Relative path:line | Classification / reason |
|---|---|
| K/core/RoutingKafkaTemplate.java:34; K/requestreply/ReplyingKafkaTemplate.java:76 | Subclass declarations, distinct type names; not the exact requested definition and not separate direct caller symbols (K-C1/K-C2 cover their constructor calls). |
| K/requestreply/ReplyingKafkaTemplate.java:124–127 | Overload delegates via `this`, not itself direct call of the requested base type. |
| K/core/KafkaTemplate.java:118, 1017 | `beanName` string and timer label, not separate exact-definition/caller evidence. Arbitrary internal method/field file-path matches likewise cannot score. |
| K/annotation/RetryableTopic.java:77 | `String kafkaTemplate()` is a bean name configuration attribute — a same-spelling (ignoring case) method, not the class or a call to its implementation. |
| K/annotation/RetryableTopicAnnotationProcessor.java:167,189 | Bean lookup by `KafkaOperations` or annotation string; don't assert concrete implementation invocation based on the name. |
| K/aot/KafkaRuntimeHints.java:96 | `KafkaTemplate.class` registration is a reflection/type reference, not a call. |
| K/support/micrometer/KafkaTemplateObservation.java:26,133; K/support/micrometer/KafkaTemplateObservationConvention.java:18 | Observation enum/convention/implementation, named similarly, not the queried type. |
| K/config/AbstractKafkaListenerEndpoint.java:93,306,310; K/config/AbstractKafkaListenerContainerFactory.java:86,211; K/listener/adapter/MessagingMessageListenerAdapter.java:142,311 | Field/signature/setter/getter wiring only. Useful as grounding for K-C3–5; not separate direct execution hits. |
| K/listener/DefaultAfterRollbackProcessor.java:60,166–168,211–212; K/listener/DeadLetterPublishingRecoverer.java:497,529,625,630 | `KafkaOperations` interface typed variable named `kafkaTemplate`; not a proven concrete KafkaTemplate target from source alone. Mark uncertainty, not a false resolved call. |
| `spring-kafka-docs/src/main/antora/modules/ROOT/pages/kafka/sending-messages.adoc:7,9,108–109`; `spring-kafka-docs/src/main/antora/modules/ROOT/pages/appendix/change-history.adoc:610` | Docs headings, prose and code examples — relevant to docs intent but distractors for production core exact lookup. |
| `spring-kafka-docs/src/main/java/org/springframework/kafka/jdocs/started/noboot/Config.java:91–92`; `spring-kafka-docs/src/main/kotlin/org/springframework/kafka/kdocs/started/noboot/Config.kt:65`; `samples/sample-01/src/main/java/com/example/Controller.java:24,27–28` | Real demonstrations of the API in docs/sample modules. Not exact core definition/core caller labels for this query; show as examples if user requests. |

Strong test links (separate test-scope recommendations; no execution claim):

- `KT/core/KafkaTemplateTests.java:145`, `KafkaTemplateTests.testTemplate()`: JUnit `@Test`, real instance at 157, `sendDefault`/record assertion 167–168. Primary relevant test.
- `KT/core/KafkaTemplateTests.java:501`, `KafkaTemplateTests.testConfigOverridesWithDefaultKafkaProducerFactory()`: constructors at 511,514,516 and assertions at 518–522. Relevant constructor behavior.
- `KT/core/KafkaTemplateTransactionTests.java:99`, `KafkaTemplateTransactionTests.testLocalTransaction()`: constructor at 105 and transaction send at 113. Relevant transaction behavior; secondary suggestion.
- Any other test must cite actual construction/invocation/assertion of this exact type or a bound call, rather than a substring in the test name. Test-file recommendation may group linked methods instead of treating them as duplicate production hits.

## Query 2 — `OwnerRepository.findByLastName`

Repository: Spring Petclinic Kotlin MVC `spring-petclinic/spring-petclinic-kotlin@c8a715b8d1f4cf03b4fee687ea61eed0f3dd26ae`.
**O** = `src/main/kotlin/org/springframework/samples/petclinic/owner/`; **OT** = `src/test/kotlin/org/springframework/samples/petclinic/owner/`.

| Label | Relative path | Declaration line | Qualified subject / relevant source evidence |
|---|---|---:|---|
| O-D0 (required top 5, preferred definition) | O/OwnerRepository.kt | 44 | `org.springframework.samples.petclinic.owner.OwnerRepository.findByLastName(lastName: String): Collection<Owner>`; interface 33 and exact JPQL `LIKE :lastName%` annotation 42, read-only transaction 43. The method is a Spring Data repository declaration, not handwritten implementation; actual behavior is framework query binding. |
| O-C1 (required top 5) | O/OwnerController.kt | 71 | `OwnerController.processFindForm(Owner,BindingResult,Model): String`; class constructor type `OwnerRepository` at 42; `GET /owners` at 70; direct exact call at 73 and empty/single/multiple branches 74–91. |

These are the only strict production definition/direct caller symbols of the exact method in the pinned Kotlin project (`rg -n 'OwnerRepository|findByLastName'` located them plus docs/test references). Maximum strict production precision@5 for this query is therefore 2/5 = 0.4; don't fabricate three additional hits or pad by duplicating the file, class or call site. Entry-point policy should preserve coverage of the two, not merely a numerical ratio.

Non-scoring related/distractor locations:

| Relative path:line | Classification / reason |
|---|---|
| O/OwnerRepository.kt:33 | Interface owner of required method. Context for O-D0; not an additional relevant method definition separate from O-D0. |
| O/OwnerRepository.kt:53,59 | `findById`, `save` are unrelated operations of same interface. |
| O/OwnerController.kt:42,60,97,108 | Receives repository but class itself is not a direct caller method; other methods call save/findById. |
| O/PetController.kt:43,49 | Uses same repository type but invokes `findById`, not `findByLastName`. |
| O/Owner.kt:38; `src/main/kotlin/org/springframework/samples/petclinic/model/Person.kt:37` | Owner model/inherited lastName field; not target query/caller. |
| `src/main/resources/templates/owners/findOwners.html:8,14` | GET form/source parameter is indirect UI context; not an exact repository method call. |
| `AGENTS.md:108,294` | Documentation mention of repository and repository tests; not implementation. |
| OT/PetControllerTest.kt:34; OT/PetRepositoryTest.kt:10 | Repository injection alone does not establish a test of the exact method. |
| OT/OwnerRepositoryTest.kt:21,30,55 | Tests `findById`/other behavior, not directly the exact search method. |

Relevant test suggestions (must remain separate under production scope, JUnit Jupiter `org.junit.jupiter.api.Test` imports in each test file):

| Relative path | Method declaration + exact linked evidence | Why |
|---|---|---|
| OT/OwnerRepositoryTest.kt | `OwnerRepositoryTest.shouldFindOwnersByLastName()` at 12, calls 13,16, asserts at 14,17; `@DataJpaTest` 8, injected repository 9, Jupiter import 4. | Primary direct repository search behavior, multiple and empty. |
| OT/OwnerRepositoryTest.kt | `OwnerRepositoryTest.shouldInsertOwner()` at 36, calls 37 and 49 plus save 46 and count assertion 50. | Secondary coverage through search after insert; not just name. |
| OT/OwnerControllerTest.kt | `OwnerControllerTest.testProcessFindFormSuccess()` at 126, exact mock method 127 and GET `/owners` 128–132. | Multiple result / empty input controller behavior; distinguish mocked dependency from real DB. |
| OT/OwnerControllerTest.kt | `OwnerControllerTest.testProcessFindFormByLastName()` at 136, exact mock method 137, GET/param 138–142. | Single-match redirect controller behavior. |
| OT/OwnerControllerTest.kt | `OwnerControllerTest.testProcessFindFormNoOwnersFound()` at 147, exact mock 148, request and error 149–157. | No-match validation controller behavior. |

## Verification boundaries

Manual commands: `git rev-parse HEAD`, `git status --short --untracked-files=no`, `rg -n` qualified declarations, constructor spelling, exact `findByLastName`, typed receiver declarations and `.send` call sites; inspect statements with `nl -ba`. Kotlin real external framework execution, Java compiler resolution, tests, and current KGMAKER rankings were not run as part of this source-only oracle. Relevant source locations can be verified without a graph and do not elevate SOURCE_ONLY to compiler or runtime evidence. Keep candidate input/labels fixed for the before/after comparison; do not adjust them in response to ranking output. Version a separate oracle for deliberately injected unrelated same-name symbols, enums, documentation or test decoys.
