# D06-R1.3 — Complete Fashion and Resource Data Architecture

Founder approved. Logical architecture only; no implementation, physical schemas, APIs, vendors, infrastructure, repository or UI/UX changes. A = inherited approved; F = approved elaboration; E = historical evidence; U = unresolved; V = verified source. This is a reconstructed substantive consolidation, not a certified verbatim transcript.

## 1. Purpose and authority
Combine DD01–DD06 customer context with actual resources, eligible knowledge, references, discovery and acquisition feasibility. S13 coordinates relevant context; M2 understands, M3 interprets eligible knowledge, M4 evaluates, M5 validates. Deterministic retrieval and saving need not invoke intelligence. All five tabs and seven customer jobs retain D01–D05 authority. S05 owns actual items, S06 taxonomy and knowledge lifecycle, S07 reference identity and rights, S08 discovery, S04 budget, S16 saved/selected looks, S18 progress, S19 outcome evidence. S21 acquires authorized external product information; canonical product and offer ownership remains unresolved. S07 may maintain supported catalogue associations, not a new commerce system. S20–S24 support persistence, providers, runtime, protection and reliability.


## 2. Foundation rules

| ID | Requirement |
| --- | --- |
| FRR01 | Preserve canonical identities |
| FRR02 | Distinguish actual from possible resources |
| FRR03 | Never infer ownership from browsing or saving |
| FRR04 | Distinguish confirmed attributes from observations |
| FRR05 | Preserve taxonomy and aliases |
| FRR06 | Enforce knowledge eligibility |
| FRR07 | Preserve knowledge provenance and evidence |
| FRR08 | Preserve reference rights |
| FRR09 | Distinguish popularity from suitability |
| FRR10 | Distinguish concepts from products |
| FRR11 | Distinguish products from offer validity |
| FRR12 | Preserve price currency and budget semantics |
| FRR13 | Evaluate actual resource feasibility |
| FRR14 | Propagate corrections |
| FRR15 | Preserve historical decision meaning |
| FRR16 | Protect private wardrobe and appearance information |
| FRR17 | Avoid duplicate retrieval and intelligence |
| FRR18 | Preserve UI/UX and commerce boundaries |


## DD07 — Wardrobe and Actual Resources — logical entities

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| WR01 | Item management | stable item/customer/status |
| WR02 | Ownership assertion | customer/item/evidence/confirmation |
| WR03 | Item classification | category/subcategory/concept/reliability |
| WR04 | Item attribute | type/value/unit/provenance |
| WR05 | Color and pattern information | colors/patterns/observations |
| WR06 | Material and construction information | material/construction/uncertainty |
| WR07 | Size and fit information | size system/measurements/fit experience |
| WR08 | Item media reference | authorized image/purpose |
| WR09 | Garment extraction candidate | source image/region/observations/review |
| WR10 | Item availability | usability/reason/effective period |
| WR11 | Item condition | condition/limitations |
| WR12 | Item-to-look relationship | item/look/component |
| WR13 | Resource requirement | workflow requirement |
| WR14 | Resource eligibility result | eligible/ineligible/unresolved/reason |
| WR15 | Item correction and revision | previous/current/correction |
| WR16 | Item lifecycle record | creation/change/restriction/removal |


## DD07 — 32 architecture assessments

| Dimension | Assessment |
| --- | --- |
| DA01 — Identity and purpose — what information represents | actual customer resources and usability |
| DA02 — Requirement traceability — dependent approved requirements | ML03 AS02 AS03 AS07 H02 ML04 |
| DA03 — Authoritative ownership — domain controlling meaning | S05 |
| DA04 — Producers — authorized creators and updaters | customer input and authorized extraction |
| DA05 — Consumers — authorized users | Home Stylist My Looks Discover M2–M5 |
| DA06 — Logical entities — information objects | WR01–WR16 |
| DA07 — Attributes and semantics — meaning of elements | ownership classification attributes condition fit availability |
| DA08 — Identity and references — distinguish and reference records | customer-scoped item independent of image |
| DA09 — Relationships — connections between objects | customer 1 to many items; item 0 to many attributes/images/looks/revisions; image 0 to many candidates; candidate 0 or 1 accepted item; current availability 0 or 1 per scope |
| DA10 — Information scope — persistent, situational, session, historical | persistent items, situational availability, historical activities |
| DA11 — Acquisition — how obtained | approved manual input and extraction |
| DA12 — Provenance — origin | explicit input versus image observations |
| DA13 — Reliability — confirmed, inferred, uncertain and other states | confirmed/inferred/uncertain/missing/outdated/conflicting attributes |
| DA14 — Freshness — continued applicability | reassess condition and availability |
| DA15 — Validation — acceptance conditions | validate ownership category media and values |
| DA16 — Constraints — mandatory rules and permitted values | never fabricate owned items or fit |
| DA17 — Lifecycle — creation, use, change, retirement | acquire classify confirm update restrict remove |
| DA18 — Persistence — survival across sessions and interruptions | authorized resource records and relationships |
| DA19 — Retrieval — relevant logical requests | task-relevant eligible items |
| DA20 — Processing — interpretation or transformation | normalize attributes and assess eligibility |
| DA21 — Communication — inputs, outputs and exchange | item identity attributes availability reliability limitations |
| DA22 — Context assembly — relevant combination | actual resources plus DD01–DD06 |
| DA23 — Synchronization — consistent dependent representations | refresh affected outfits and workflows |
| DA24 — Versioning and concurrency — reconcile changes and competing operations | reject stale classification or availability overwrites |
| DA25 — Duplication prevention — repeated operation integrity | reconcile retries without merging distinct physical items |
| DA26 — Corrections — authoritative propagation | correct ownership classification attributes availability |
| DA27 — Security and authorization — access and modification rights | customer-scoped access |
| DA28 — Privacy and permitted use — processing purpose | authorized relevant purposes only |
| DA29 — Retention and deletion — retirement and removal | reconcile removal media deletion history |
| DA30 — Failure recovery — interrupted operation reconciliation | failed extraction upload persistence retrieval |
| DA31 — Efficiency and observability — avoid unnecessary work and verify behavior | reuse eligible attributes and image analysis |
| DA32 — Acceptance criteria — evidence of correctness | ownership classification availability feasibility correction isolation |


## DD08 — Fashion Knowledge — logical entities

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| FK01 | Knowledge domain | identity/scope |
| FK02 | Taxonomy category | parent/definition/boundaries |
| FK03 | Fashion concept | canonical identity/definition/domain |
| FK04 | Concept alias | term/concept/language |
| FK05 | Attribute definition | meaning/value semantics |
| FK06 | Concept attribute | characteristic/applicability/evidence |
| FK07 | Fashion principle | principle/conditions/limits |
| FK08 | Conditional rule | requirements/exceptions/conclusion |
| FK09 | Concept relationship | source/target/semantics |
| FK10 | Compatibility relationship | conditions/limits |
| FK11 | Contextual applicability | occasion/environment |
| FK12 | Component relationship | whole/part |
| FK13 | Alternative relationship | substitute/comparison |
| FK14 | Professional guidance record | instruction/prerequisites/limits |
| FK15 | Knowledge revision | version/supersession |
| FK16 | Knowledge retrieval requirement | task/concepts/needs |


## DD08 — 32 architecture assessments

| Dimension | Assessment |
| --- | --- |
| DA01 — Identity and purpose — what information represents | canonical concepts principles relationships |
| DA02 — Requirement traceability — dependent approved requirements | Discover Stylist Wardrobe Home professional guidance |
| DA03 — Authoritative ownership — domain controlling meaning | S06 |
| DA04 — Producers — authorized creators and updaters | authorized research and governance |
| DA05 — Consumers — authorized users | S05 S07 S08 M2–M5 |
| DA06 — Logical entities — information objects | FK01–FK16 |
| DA07 — Attributes and semantics — meaning of elements | taxonomy aliases attributes principles conditions |
| DA08 — Identity and references — distinguish and reference records | canonical identity independent of wording |
| DA09 — Relationships — connections between objects | domain 0 to many concepts; concept 1 or more categories where classified, 0 to many aliases/attributes; category 0 or more parents without cycles; rules 0 to many conditions/exceptions; relationship 2 or more participants; versioned record 1 or more versions |
| DA10 — Information scope — persistent, situational, session, historical | persistent versioned knowledge; task interpretation separate |
| DA11 — Acquisition — how obtained | authorized research |
| DA12 — Provenance — origin | source relationships and generated candidates |
| DA13 — Reliability — confirmed, inferred, uncertain and other states | reliability uncertainty limitations |
| DA14 — Freshness — continued applicability | reassess superseded knowledge |
| DA15 — Validation — acceptance conditions | validate definitions references consistency |
| DA16 — Constraints — mandatory rules and permitted values | principles not universal mandatory rules |
| DA17 — Lifecycle — creation, use, change, retirement | create review revise authorize activate restrict retire |
| DA18 — Persistence — survival across sessions and interruptions | canonical knowledge and versions |
| DA19 — Retrieval — relevant logical requests | eligible relevant knowledge |
| DA20 — Processing — interpretation or transformation | resolve concepts and contextual relationships |
| DA21 — Communication — inputs, outputs and exchange | identity version applicability evidence limits |
| DA22 — Context assembly — relevant combination | combine with customer and resources |
| DA23 — Synchronization — consistent dependent representations | reconcile consumers after change |
| DA24 — Versioning and concurrency — reconcile changes and competing operations | obsolete versions not current |
| DA25 — Duplication prevention — repeated operation integrity | avoid duplicate aliases/concepts |
| DA26 — Corrections — authoritative propagation | governed corrections |
| DA27 — Security and authorization — access and modification rights | restrict modification |
| DA28 — Privacy and permitted use — processing purpose | source rights and customer boundaries |
| DA29 — Retention and deletion — retirement and removal | retire with permitted traceability |
| DA30 — Failure recovery — interrupted operation reconciliation | missing conflicting unavailable knowledge without fabrication |
| DA31 — Efficiency and observability — avoid unnecessary work and verify behavior | reuse canonical concepts and eligible retrieval |
| DA32 — Acceptance criteria — evidence of correctness | taxonomy applicability provenance versioning eligibility |


## DD09 — Knowledge Evidence and Eligibility — logical entities

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| KE01 | Knowledge source | origin/rights |
| KE02 | Source revision | version/retrieval |
| KE03 | Knowledge claim | statement/scope |
| KE04 | Evidence record | source/relevance/limits |
| KE05 | Claim-evidence relationship | support/contradiction |
| KE06 | Essential claim designation | importance |
| KE07 | Knowledge validation result | structural/semantic findings |
| KE08 | Review record | authority/content/decision |
| KE09 | Usage assessment | content/purpose/limits |
| KE10 | Release authorization | version/purpose/decision |
| KE11 | Eligibility result | eligibility/reasons |
| KE12 | Knowledge restriction | scope/reason/status |
| KE13 | Contradiction record | claims/evidence/resolution |
| KE14 | Knowledge correction request | issue/correction |
| KE15 | Publication and lifecycle record | transition/authorization |
| KE16 | Knowledge gap | missing requirement |


## DD09 — 32 architecture assessments

| Dimension | Assessment |
| --- | --- |
| DA01 — Identity and purpose — what information represents | evidence governance permitted usage |
| DA02 — Requirement traceability — dependent approved requirements | all knowledge-dependent features |
| DA03 — Authoritative ownership — domain controlling meaning | S06 |
| DA04 — Producers — authorized creators and updaters | authorized research review governance |
| DA05 — Consumers — authorized users | S06 S07 S08 M3–M5 |
| DA06 — Logical entities — information objects | KE01–KE16 |
| DA07 — Attributes and semantics — meaning of elements | claims evidence reviews assessments restrictions |
| DA08 — Identity and references — distinguish and reference records | stable source claim content version authorization |
| DA09 — Relationships — connections between objects | source 1 or more versions where versioned; record 0 to many claims; claim 0 to many evidence links subject to policy; evidence 1 or more sources; version 0 to many reviews/assessments/authorizations; one result per content/purpose; restriction 1 or more records |
| DA10 — Information scope — persistent, situational, session, historical | persistent governance; purpose-specific evaluation |
| DA11 — Acquisition — how obtained | authorized sources |
| DA12 — Provenance — origin | traceable provenance and rights |
| DA13 — Reliability — confirmed, inferred, uncertain and other states | support contradiction uncertainty |
| DA14 — Freshness — continued applicability | reassess changed content and expired authorization |
| DA15 — Validation — acceptance conditions | validate claim support review and eligibility |
| DA16 — Constraints — mandatory rules and permitted values | no unauthorized draft usage |
| DA17 — Lifecycle — creation, use, change, retirement | acquire validate review authorize publish restrict correct retire |
| DA18 — Persistence — survival across sessions and interruptions | governance evidence relationships |
| DA19 — Retrieval — relevant logical requests | eligible content and traceability |
| DA20 — Processing — interpretation or transformation | evaluate policy without inventing authorization |
| DA21 — Communication — inputs, outputs and exchange | eligibility version limits reasons |
| DA22 — Context assembly — relevant combination | authorized knowledge only |
| DA23 — Synchronization — consistent dependent representations | reconcile restrictions and corrections |
| DA24 — Versioning and concurrency — reconcile changes and competing operations | old reviews cannot validate changed content |
| DA25 — Duplication prevention — repeated operation integrity | avoid duplicate evidence effects |
| DA26 — Corrections — authoritative propagation | governed correction |
| DA27 — Security and authorization — access and modification rights | authorized review/publication actors |
| DA28 — Privacy and permitted use — processing purpose | separate private evidence from public knowledge |
| DA29 — Retention and deletion — retirement and removal | retain permitted audit evidence |
| DA30 — Failure recovery — interrupted operation reconciliation | insufficient evidence or authorization blocks applicable use |
| DA31 — Efficiency and observability — avoid unnecessary work and verify behavior | reuse valid content-bound eligibility |
| DA32 — Acceptance criteria — evidence of correctness | draft exclusion evidence release restrictions traceability |


## DD10 — Visual Catalogue and References — logical entities

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| VC01 | Visual reference | identity/type/status |
| VC02 | Visual media reference | media/format/purpose |
| VC03 | Reference source | source/provider/provenance |
| VC04 | Reference classification | categories/reliability |
| VC05 | Reference attribute | value/evidence |
| VC06 | Reference description | description/limits |
| VC07 | Concept association | concept link |
| VC08 | Complete-look reference | overall identity/components |
| VC09 | Reference component | component type |
| VC10 | Related reference | similarity/variation |
| VC11 | Reference quality assessment | usability/relevance |
| VC12 | Rights and attribution record | rights/attribution |
| VC13 | Synthetic provenance record | generated origin/limits |
| VC14 | Reference eligibility | display/reuse eligibility |
| VC15 | Reference revision | metadata/version |
| VC16 | Reference withdrawal record | restriction/dependencies |


## DD10 — 32 architecture assessments

| Dimension | Assessment |
| --- | --- |
| DA01 — Identity and purpose — what information represents | visual examples and permitted usage |
| DA02 — Requirement traceability — dependent approved requirements | D01–D08 AS04–AS08 ML01 Home |
| DA03 — Authoritative ownership — domain controlling meaning | S07 |
| DA04 — Producers — authorized creators and updaters | authorized acquisition classification review |
| DA05 — Consumers — authorized users | Discover Stylist Home My Looks M3–M5 |
| DA06 — Logical entities — information objects | VC01–VC16 |
| DA07 — Attributes and semantics — meaning of elements | media attributes components provenance rights |
| DA08 — Identity and references — distinguish and reference records | reference distinct from URL product or item |
| DA09 — Relationships — connections between objects | reference 1 or more media/source links where required; 0 to many attributes/concepts/related references/assessments/saves/revisions; complete look 1 or more components; applicable rights assertions required |
| DA10 — Information scope — persistent, situational, session, historical | persistent catalogue; task interpretation separate |
| DA11 — Acquisition — how obtained | authorized sources and approved generation |
| DA12 — Provenance — origin | source synthetic provenance attribution |
| DA13 — Reliability — confirmed, inferred, uncertain and other states | observations versus uncertain attributes |
| DA14 — Freshness — continued applicability | reassess rights availability metadata |
| DA15 — Validation — acceptance conditions | validate classification usability rights |
| DA16 — Constraints — mandatory rules and permitted values | no inference of suitability ownership exact product |
| DA17 — Lifecycle — creation, use, change, retirement | acquire classify review activate correct restrict withdraw |
| DA18 — Persistence — survival across sessions and interruptions | permitted metadata and media |
| DA19 — Retrieval — relevant logical requests | eligible relevant references |
| DA20 — Processing — interpretation or transformation | normalize classification and concept links |
| DA21 — Communication — inputs, outputs and exchange | identity attributes components provenance limits |
| DA22 — Context assembly — relevant combination | relevant reference context |
| DA23 — Synchronization — consistent dependent representations | reconcile discovery saves handoffs |
| DA24 — Versioning and concurrency — reconcile changes and competing operations | stale eligibility cannot override restrictions |
| DA25 — Duplication prevention — repeated operation integrity | avoid duplicates preserve variations |
| DA26 — Corrections — authoritative propagation | correct metadata provenance components |
| DA27 — Security and authorization — access and modification rights | catalogue permissions and private isolation |
| DA28 — Privacy and permitted use — processing purpose | source rights and permitted processing |
| DA29 — Retention and deletion — retirement and removal | withdrawal deletion historical associations |
| DA30 — Failure recovery — interrupted operation reconciliation | missing media rights provider failure |
| DA31 — Efficiency and observability — avoid unnecessary work and verify behavior | reuse eligible media metadata |
| DA32 — Acceptance criteria — evidence of correctness | identity provenance rights withdrawal boundaries |


## DD11 — Discovery Information — logical entities

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| DS01 | Discovery category | category/scope/presentation |
| DS02 | Category membership | reference/category |
| DS03 | Collection | identity/definition/scope |
| DS04 | Collection membership | reference/collection/basis |
| DS05 | Search request | query/mode/category/session |
| DS06 | Search interpretation | terms/concepts/ambiguity |
| DS07 | Filter definition | category-specific semantics |
| DS08 | Applied filter context | values/scope |
| DS09 | Trend signal | source/period/scope/reliability |
| DS10 | Trend assessment | interpretation/limits |
| DS11 | Discovery personalization context | M2 context/revision |
| DS12 | Discovery candidate | reference/evidence |
| DS13 | Discovery relevance result | relevance/explanation |
| DS14 | Discovery result set | mode/candidates/validity |
| DS15 | Reference detail context | reference/attributes/links |
| DS16 | Discovery handoff | reference/action/context |
| DS17 | Discovery interaction evidence | exposure/selection |
| DS18 | Discovery revision and refresh state | dependencies/refresh |


## DD11 — 32 architecture assessments

| Dimension | Assessment |
| --- | --- |
| DA01 — Identity and purpose — what information represents | discovery retrieval relevance and source mode |
| DA02 — Requirement traceability — dependent approved requirements | all Discover families and Home Stylist My Looks |
| DA03 — Authoritative ownership — domain controlling meaning | S08 |
| DA04 — Producers — authorized creators and updaters | catalogue organization queries trend sources personalization |
| DA05 — Consumers — authorized users | Discover Home Stylist My Looks intelligence |
| DA06 — Logical entities — information objects | DS01–DS18 |
| DA07 — Attributes and semantics — meaning of elements | categories collections search filters trends relevance |
| DA08 — Identity and references — distinguish and reference records | stable category collection reference; distinct query/result |
| DA09 — Relationships — connections between objects | category/collection 0 to many members; classified reference 1 or more categories; query 0 to many interpretations/filters; trend claim 1 or more signals; result 0 to many candidates; candidate 1 reference; personalized result 1 context; handoff 1 or more references as approved; interaction 1 authorized scope |
| DA10 — Information scope — persistent, situational, session, historical | persistent definitions; session search and situational context |
| DA11 — Acquisition — how obtained | approved interactions and authorized sources |
| DA12 — Provenance — origin | catalogue trend customer provenance |
| DA13 — Reliability — confirmed, inferred, uncertain and other states | supported relevance uncertain personalization missing trend |
| DA14 — Freshness — continued applicability | reassess eligibility trend customer revision |
| DA15 — Validation — acceptance conditions | validate scope filters eligibility mode |
| DA16 — Constraints — mandatory rules and permitted values | no fabricated popularity suitability results |
| DA17 — Lifecycle — creation, use, change, retirement | define retrieve filter rank refresh retire |
| DA18 — Persistence — survival across sessions and interruptions | justified evidence not unnecessary search history |
| DA19 — Retrieval — relevant logical requests | eligible candidates in active scope |
| DA20 — Processing — interpretation or transformation | interpret query filter evaluate relevance |
| DA21 — Communication — inputs, outputs and exchange | result mode context limits handoff |
| DA22 — Context assembly — relevant combination | minimum relevant customer context |
| DA23 — Synchronization — consistent dependent representations | refresh after reference preference context changes |
| DA24 — Versioning and concurrency — reconcile changes and competing operations | late responses cannot replace newer scope |
| DA25 — Duplication prevention — repeated operation integrity | avoid duplicate results preserve variations |
| DA26 — Corrections — authoritative propagation | correct membership trend inputs |
| DA27 — Security and authorization — access and modification rights | protect personalization and evidence |
| DA28 — Privacy and permitted use — processing purpose | authorized discovery and learning only |
| DA29 — Retention and deletion — retirement and removal | expire temporary context reconcile deletion |
| DA30 — Failure recovery — interrupted operation reconciliation | empty results missing context stale trends provider failure |
| DA31 — Efficiency and observability — avoid unnecessary work and verify behavior | reuse eligible retrieval avoid AI |
| DA32 — Acceptance criteria — evidence of correctness | categories collections search filters modes handoff |


## DD12 — Products, Offers and Budget — logical entities

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| PB01 | Product identity | commercial identity/source |
| PB02 | Product variant | size/color/variant |
| PB03 | Product attribute | characteristic/provenance |
| PB04 | Product-concept relationship | concept link |
| PB05 | Product-reference relationship | reference link |
| PB06 | Merchant or offer source | source/provenance |
| PB07 | Offer | variant/seller/conditions/validity |
| PB08 | Price observation | amount/currency/source/time |
| PB09 | Offer validity assessment | validity/conditions |
| PB10 | Acquisition availability assertion | availability/reliability |
| PB11 | Budget reference | DD05 identity/scope |
| PB12 | Acquisition requirement | owned-only/acquisition allowed |
| PB13 | Component cost estimate | component/amount/limits |
| PB14 | Combined cost assessment | total/currency/unknown costs |
| PB15 | Acquisition feasibility result | feasible/conditional/ineligible/unresolved |
| PB16 | Product or offer revision | change/version |
| PB17 | External product reference | destination/provenance |


## DD12 — 32 architecture assessments

| Dimension | Assessment |
| --- | --- |
| DA01 — Identity and purpose — what information represents | commercial identity costs acquisition feasibility |
| DA02 — Requirement traceability — dependent approved requirements | discovery details recreation recommendations budget |
| DA03 — Authoritative ownership — domain controlling meaning | S04 budget; S21 acquisition; product/offer authority unresolved |
| DA04 — Producers — authorized creators and updaters | authorized commercial sources and customer requirements |
| DA05 — Consumers — authorized users | S07 S08 S13 M2–M5 |
| DA06 — Logical entities — information objects | PB01–PB17 |
| DA07 — Attributes and semantics — meaning of elements | product variant offer price currency validity budget |
| DA08 — Identity and references — distinguish and reference records | distinct product variant offer price budget identities |
| DA09 — Relationships — connections between objects | product 0 to many variants/attributes/concepts/references/offers; offer 1 seller and 1 or more observations where history represented; task 0 to many budget scopes; look 0 to many acquisition components; total 0 to many costs; result 1 or more requirements |
| DA10 — Information scope — persistent, situational, session, historical | persistent identity; time/scope dependent offer and budget |
| DA11 — Acquisition — how obtained | authorized sources and interactions |
| DA12 — Provenance — origin | seller price source time conditions |
| DA13 — Reliability — confirmed, inferred, uncertain and other states | known estimated missing outdated conflicting |
| DA14 — Freshness — continued applicability | reassess offer and price freshness |
| DA15 — Validation — acceptance conditions | validate variant currency amount conditions scope |
| DA16 — Constraints — mandatory rules and permitted values | no fabricated price availability affordability ownership |
| DA17 — Lifecycle — creation, use, change, retirement | acquire associate validate refresh expire restrict retire |
| DA18 — Persistence — survival across sessions and interruptions | justified records under source rights |
| DA19 — Retrieval — relevant logical requests | relevant eligible commercial information |
| DA20 — Processing — interpretation or transformation | known and unknown costs constraints |
| DA21 — Communication — inputs, outputs and exchange | identity provenance currency validity limits |
| DA22 — Context assembly — relevant combination | budget acquisition plus actual resources |
| DA23 — Synchronization — consistent dependent representations | reconcile price offer budget changes |
| DA24 — Versioning and concurrency — reconcile changes and competing operations | stale offers/budgets cannot override accepted context |
| DA25 — Duplication prevention — repeated operation integrity | distinct variants and offers |
| DA26 — Corrections — authoritative propagation | correct metadata price feasibility |
| DA27 — Security and authorization — access and modification rights | private budget and source access |
| DA28 — Privacy and permitted use — processing purpose | source terms and authorized transfer |
| DA29 — Retention and deletion — retirement and removal | expire offers preserve permitted history |
| DA30 — Failure recovery — interrupted operation reconciliation | unknown price currency provider failure |
| DA31 — Efficiency and observability — avoid unnecessary work and verify behavior | reuse valid metadata avoid external calls |
| DA32 — Acceptance criteria — evidence of correctness | identity currency validity budget commerce boundaries |


## Primary subsystem traceability (V)
Exact source labels and inherited functional rules from D03-R1.2; original registry provenance remains unresolved.

| ID / subsystem | Input | Processing | Output | Functional rule |
|---|---|---|---|---|
| S05.01 Item management | Identity, item information, supported acquisition input | Validate ownership, establish unique record, create/retrieve/edit/remove | Current authoritative item | Inspiration does not automatically create ownership |
| S05.02 Classification | Description, image or selected category | Map supported taxonomy using S06 and supported classification | Category, subcategory, concept references | Uncertain classification is correctable |
| S05.03 Attributes | Customer input, image observations, knowledge | Represent color, fit, pattern, material, construction and reliability | Structured attributes | Do not invent material, size or fit |
| S05.04 Images | Authorized item images | Validate usability, associate correct item, coordinate protected storage | Authorized media references | Image is evidence, not the complete record |
| S05.05 Availability | Item lifecycle and supported availability information | Determine current eligibility | Availability state | Ownership does not establish availability |
| S05.06 Retrieval | Authorized identity and task requirements | Retrieve relevant eligible items and attributes | Task-specific resource set | No other customer's items or inspiration as owned resources |
| S05.07 Relationships | Item and look references | Maintain valid associations with look owners | Traceable item-to-look associations | S16 owns saved/selected looks |
| S05.08 Consistency | Edits, removal, availability changes, workflow references | Invalidate affected resource context and coordinate revalidation | Consistent resource state | Do not silently rewrite history |
| S06.01 Taxonomy | Domains and category definitions | Maintain hierarchies and classification boundaries | Canonical taxonomy | No incompatible feature-specific definitions |
| S06.02 Identity | Concept definitions and aliases | Establish canonical identities and distinguish concepts | Unique concept references | Image is not a canonical identity |
| S06.03 Attributes | Structured concept characteristics | Represent construction, color, fit, material, maintenance and domain attributes | Concept attributes | Typical characteristics are not actual owned-item facts |
| S06.04 Principles/rules | Reviewed principles and evidence | Represent conditions, exceptions and limitations | Contextual rules | Principles are not universally mandatory |
| S06.05 Relationships | Concept references and relationships | Maintain compatibility, similarity, alternatives, components | Structured relationships | Require meaningful semantics |
| S06.06 Context | Occasion, environment, maintenance knowledge | Represent applicability and limitations | Contextual suitability knowledge | Workplace requirements vary |
| S06.07 Evidence | Research and reviewed observations | Maintain provenance, reliability, scope, limitations | Traceable evidence | Generated claims are not verified knowledge |
| S06.08 Validation | New/updated records | Check schema, identity, attributes, references, contradictions and content | Validated record or rejection | Schema validity is not factual correctness |
| S06.09 Lifecycle | Creation, correction, review, retirement | Version and distinguish development, approved and active records | Controlled state | No silent AI/feedback rewrite |
| S06.10 Access | Concept, relationship or task query | Supply relevant active knowledge and evidence | Retrieval result | Missing knowledge is not a negative judgment |
| S07.01 Acquisition | Approved provider or authorized source | Acquire candidates through S21 | Candidate information | Provider access is not permission for every use |
| S07.02 Identity | Candidate and provider IDs | Establish stable identity and detect applicable duplicates | Reference ID | Avoid unnecessary duplicate identities |
| S07.03 Classification | Image, metadata, evidence | Map supported fashion categories | Validated classification | Provider keywords alone are insufficient |
| S07.04 Metadata | Attributes, descriptions, source | Maintain searchable information | Structured record | Preserve uncertainty |
| S07.05 Knowledge linking | Reference and S06 identities | Associate relevant concepts/components | Visual-to-knowledge links | Do not force unsupported links |
| S07.06 Quality | Candidate/existing reference | Evaluate usability, relevance, classification and content requirements | Eligible reference or rejection | Resolution alone does not establish relevance |
| S07.07 Rights/attribution | Terms, licenses, restrictions | Verify permitted retrieval, display, storage and reuse | Eligibility and attribution requirements | Unknown/incompatible rights prevent unauthorized activation |
| S07.08 Retrieval | Category, concept, query or task | Retrieve eligible relevant references and metadata | Usable reference set | No unrelated substitution to fill results |
| S08.01 Categories | Selected category and browsing context | Retrieve eligible category content | Category-specific results | No unrelated category rows |
| S08.02 Collections | Definitions and eligible references | Organize meaningful membership | Collection results | Respect category and definition |
| S08.03 Search | Query and active scope | Interpret supported intent, map terms, retrieve | Results or empty state | Respect active category scope |
| S08.04 Filters | Supported filters and scope | Apply category-specific constraints | Filtered results | No irrelevant/unsupported filtering |
| S08.05 Trending | Eligible catalogue and trend evidence | Interpret signals and organize references | Grounded trends | No unsupported live popularity claims |
| S08.06 Personalization | M2 context, candidates, knowledge | Evaluate relevance and conditional ranking | Personalized or general results | No false strong personalization |
| S08.07 Detail intelligence | Reference ID and knowledge links | Assemble approved attributes, variations, professional knowledge, components | Grounded detail | No invented guidance |
| S08.08 Related content | Reference and relationships | Retrieve similar, alternative or related references | Relevant related content | Respect relationship semantics and category |
| S08.09 Inspiration/handoff | Selected reference and action | Save through S16 or transfer context to approved workflow | Saved association or handoff | Saving is not ownership, execution or success |

## Feature dependencies

| Exact family | Domains |
| --- | --- |
| H01 — Personalized Home | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| H02 — Today's Look | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| H03 — Intentions | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| H04 — Quick Assistance | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| H05 — Style Progress | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| D01 — For You | DD07–DD12 as applicable; DD08–DD11 primary |
| D02 — Trending | DD07–DD12 as applicable; DD08–DD11 primary |
| D03 — Explore by Category | DD07–DD12 as applicable; DD08–DD11 primary |
| D04 — Collections and Complete Looks | DD07–DD12 as applicable; DD08–DD11 primary |
| D05 — Search | DD07–DD12 as applicable; DD08–DD11 primary |
| D06 — Filters | DD07–DD12 as applicable; DD08–DD11 primary |
| D07 — Visual Reference Details | DD07–DD12 as applicable; DD08–DD11 primary |
| D08 — Professional Knowledge | DD07–DD12 as applicable; DD08–DD11 primary |
| AS01 — Conversational Assistance | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| AS02 — Build Outfit | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| AS03 — Scan My Outfit | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| AS04 — Hairstyle Assistance | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| AS05 — Beard and Grooming Assistance | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| AS06 — Appearance Comparison | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| AS07 — Personalized Recommendations | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| AS08 — Result and Action Continuity | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ML01 — Saved Looks | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ML02 — Selected Looks | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ML03 — Wardrobe | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ML04 — Action Plans | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ML05 — Tried Looks | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ML06 — Maintenance | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ME01 — Profile | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ME02 — Style DNA | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ME03 — Preferences | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ME04 — Appearance Information | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ME05 — Style Progress | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ME06 — Goals and Lifestyle | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ME07 — Account and Settings | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |
| ME08 — Privacy and Customer Control | DD07–DD12 as applicable; DD07–DD09 primary for actual resource tasks |


## Communication contracts

| ID | Requirement |
| --- | --- |
| RC01 | Interaction → S05: authorized item input and accepted item/candidate |
| RC02 | S05 → S06: classification and canonical concept |
| RC03 | S05 → S20/S21: authorized media and processing status |
| RC04 | S21 → S05: extraction observations and limitations |
| RC05 | Customer → S05: review and confirmation |
| RC06 | S05 → M2: relevant actual resources |
| RC07 | S05 → M4: eligible attributes and availability |
| RC08 | S05 → M5: resource evidence |
| RC09 | S05 → S16/S17: item and action/look relationships |
| RC10 | S05 → consumers: correction/removal reconciliation |
| RC11 | Knowledge process → S06: candidate record |
| RC12 | S06 → S05/S07/S08: taxonomy and aliases |
| RC13 | S06 → M2: preference concepts |
| RC14 | S06 → M3: eligible knowledge and limitations |
| RC15 | M3 → M4: applicable principles |
| RC16 | S06/M3 → M5: evidence and versions |
| RC17 | M3/M5 → S06: gaps and quality issues |
| RC18 | S06 → consumers: correction/restriction |
| RC19 | Source process → S06: traceable evidence |
| RC20 | Reviewer → S06: content-bound review |
| RC21 | Governance → S06: usage/release authorization |
| RC22 | S06 → M3/M5: eligibility |
| RC23 | M5 → S06/S24: validation failure |
| RC24 | S06/S23 → consumers: restriction enforcement |
| RC25 | S21 → S07: authorized reference candidate |
| RC26 | S07 ↔ S06: classification and concepts |
| RC27 | S07 → S08: eligible references |
| RC28 | S07 → S13/M3/M4: reference components |
| RC29 | S07 → S16: saved association |
| RC30 | S07 → consumers: correction/withdrawal |
| RC31 | Interaction → S08: query category filters |
| RC32 | S21 → S08: authorized trend signals |
| RC33 | M2 → S08: relevant context |
| RC34 | S08 → experience: source-mode result |
| RC35 | S08 → S13: reference and intended action |
| RC36 | S08 → S19/M2: eligible interaction evidence |
| RC37 | S21 → unresolved product owner: commercial candidate |
| RC38 | S04 → M2/M4: budget and constraints |
| RC39 | Product/offer responsibility → M4: price validity limits |
| RC40 | M4 → M5: acquisition assessment |
| RC41 | M5/S13 → experience: validated feasibility and uncertainty |
| RC42 | Owners → consumers: changed price offer budget reconciliation |


## Customer scenarios

| ID | Requirement |
| --- | --- |
| RFJ01 | New customer explores eligible references, establishes work objective and neutral preferences, confirms wardrobe, chooses owned-first, evaluates via M2–M5, selects via S16, records actual wear and learns from outcomes |
| RFJ02 | Returning customer recreates beige jacket white shirt navy trousers brown loafers reference: jacket missing, shirt available, trousers unavailable, similar shoes require evaluation |
| RFJ03 | Multiple garment images reconcile item identities |
| RFJ04 | Correct classification and refresh retrieval |
| RFJ05 | Unavailable item triggers reassessment |
| RFJ06 | Hairstyle request uses eligible knowledge and references |
| RFJ07 | Withdrawn knowledge authorization blocks use |
| RFJ08 | Withdrawn reference rights restrict access |
| RFJ09 | Changed preferences refresh For You |
| RFJ10 | Stale trends lose current claims |
| RFJ11 | Changed budget triggers reassessment |
| RFJ12 | Expired offer retained only as permitted history |
| RFJ13 | Compare looks using consistent criteria |
| RFJ14 | Save reference without ownership |
| RFJ15 | Record wear separately from selection and satisfaction |
| RFJ16 | Provider failure preserves independent functionality |


## Security and rights

| ID | Requirement |
| --- | --- |
| RSP01 | Customer-scoped wardrobe access |
| RSP02 | Protect garment photos |
| RSP03 | Protect appearance media in extraction |
| RSP04 | No private media transfer to public catalogue |
| RSP05 | Minimum authorized provider payload |
| RSP06 | Source rights and attribution |
| RSP07 | Permitted storage and reuse |
| RSP08 | Restrict knowledge publication |
| RSP09 | Evidence and review authority |
| RSP10 | No unauthorized draft retrieval |
| RSP11 | Protect discovery preferences |
| RSP12 | Purpose-limited interaction evidence |
| RSP13 | Protect budget |
| RSP14 | Minimize identity exposure to merchants |
| RSP15 | Account and guest boundaries |
| RSP16 | No cross-customer cache contamination |
| RSP17 | Protect credentials |
| RSP18 | Propagate privacy restrictions and deletion |
| RSP19 | Authorized audit evidence |
| RSP20 | Restoration cannot bypass restrictions |


## Efficiency

| ID | Requirement |
| --- | --- |
| RFE01 | Reuse canonical concepts |
| RFE02 | Avoid duplicate taxonomies |
| RFE03 | Reuse eligible item attributes |
| RFE04 | Avoid repeated extraction where permitted |
| RFE05 | Deterministic retrieval without AI |
| RFE06 | Reuse valid eligibility |
| RFE07 | Task-relevant knowledge only |
| RFE08 | Relevant resources only |
| RFE09 | Reuse reference metadata |
| RFE10 | Avoid unnecessary media transfers |
| RFE11 | Reuse matching discovery results |
| RFE12 | Refresh affected information only |
| RFE13 | Avoid unnecessary commercial retrieval |
| RFE14 | Prevent duplicate ranking/evidence effects |
| RFE15 | Reuse context across handoffs |
| RFE16 | Never sacrifice correctness security eligibility |


## Failure recovery

| ID | Requirement |
| --- | --- |
| RFR01 | Interrupted creation reconcile status before retry |
| RFR02 | Duplicate submission prevent duplicate item |
| RFR03 | Unusable image preserve manual path |
| RFR04 | Extraction failure preserve source/status |
| RFR05 | Uncertain classification preserve correction |
| RFR06 | Conflicting attribute reconcile authority |
| RFR07 | Changed availability reassess |
| RFR08 | Partial removal reconcile current/history |
| RFR09 | Unknown concept preserve unresolved |
| RFR10 | Ambiguous alias resolve or limit |
| RFR11 | Invalid taxonomy reject |
| RFR12 | Unavailable knowledge limit claims |
| RFR13 | Uncertain applicability qualify |
| RFR14 | Contradictory relationships reconcile |
| RFR15 | Changed version reassess |
| RFR16 | Failed correction preserve accepted version |
| RFR17 | Missing essential evidence block applicable use |
| RFR18 | Missing provenance unresolved |
| RFR19 | Obsolete review reject eligibility |
| RFR20 | Mismatched usage reject |
| RFR21 | Missing release block activation where required |
| RFR22 | New restriction enforce |
| RFR23 | Contradictory evidence governed review |
| RFR24 | Unauthorized publication reject and audit |
| RFR25 | Reference acquisition failure preserve existing retrieval |
| RFR26 | Identity conflict reconcile distinct examples |
| RFR27 | Unsupported classification unresolved |
| RFR28 | Missing image supported fallback |
| RFR29 | Missing rights prevent activation |
| RFR30 | Withdrawal reconcile access |
| RFR31 | Unknown component preserve incompleteness |
| RFR32 | Missing synthetic provenance prevent authenticity claim |
| RFR33 | Ambiguous search clarify |
| RFR34 | No results valid empty state |
| RFR35 | Unsupported filter reject/reconcile |
| RFR36 | Stale trend remove current claims |
| RFR37 | Missing personalization approved general fallback |
| RFR38 | Late search reject overwrite |
| RFR39 | Restricted reference enforce |
| RFR40 | Interrupted handoff restore valid context |
| RFR41 | Uncertain product preserve generic concept |
| RFR42 | Variant mismatch reject price association |
| RFR43 | Missing price unknown |
| RFR44 | Invalid currency prevent unsupported total |
| RFR45 | Expired offer stop validity claim |
| RFR46 | Unknown availability conditional |
| RFR47 | Changed budget reassess |
| RFR48 | Provider unavailable preserve owned/general assistance |


## Acceptance scenarios

| ID | Requirement |
| --- | --- |
| RFA01 | Stable customer-scoped owned item |
| RFA02 | Saved reference not ownership |
| RFA03 | Canonical classification |
| RFA04 | Uncertain attributes distinct |
| RFA05 | No fabricated material size fit |
| RFA06 | Correct image ownership |
| RFA07 | Extraction candidate distinct |
| RFA08 | No duplicate submission effect |
| RFA09 | Ownership distinct from availability |
| RFA10 | Owned-only excludes unavailable/unowned |
| RFA11 | Corrections reach consumers |
| RFA12 | Removal preserves permitted history/privacy |
| RFA13 | Stable concepts |
| RFA14 | Consistent aliases |
| RFA15 | Valid taxonomy |
| RFA16 | Concept attributes distinct from item facts |
| RFA17 | Principle conditions |
| RFA18 | Exceptions and limits |
| RFA19 | Scoped compatibility |
| RFA20 | Similarity not substitution |
| RFA21 | Occasion applicability |
| RFA22 | No fabricated knowledge |
| RFA23 | Version relationships |
| RFA24 | Eligible retrieval without duplication |
| RFA25 | Traceable evidence |
| RFA26 | Generated claims not verified |
| RFA27 | Schema validity not factual correctness |
| RFA28 | Essential support enforced |
| RFA29 | Review correct version |
| RFA30 | Usage purpose |
| RFA31 | Release enforced |
| RFA32 | Draft restrictions |
| RFA33 | DEC-054 enforced |
| RFA34 | Restricted future use prevented |
| RFA35 | Feedback not publication |
| RFA36 | Correction accountability |
| RFA37 | Stable reference identity |
| RFA38 | Supported taxonomy |
| RFA39 | Attribute uncertainty |
| RFA40 | Source provenance |
| RFA41 | Synthetic provenance |
| RFA42 | Rights enforced |
| RFA43 | Private media not public |
| RFA44 | Complete-look components |
| RFA45 | Reference distinct from product |
| RFA46 | Meaningful related content |
| RFA47 | Withdrawal reconciles access |
| RFA48 | Saved association not ownership |
| RFA49 | Category scope |
| RFA50 | Eligible collections |
| RFA51 | Canonical search terms |
| RFA52 | Source context |
| RFA53 | Filter semantics |
| RFA54 | Trend evidence |
| RFA55 | No stale current trend |
| RFA56 | Authorized For You context |
| RFA57 | General browsing minimal private data |
| RFA58 | Popularity not suitability |
| RFA59 | Late response cannot overwrite |
| RFA60 | Handoff identity action mode |
| RFA61 | Concept distinct from product |
| RFA62 | Product variant offer distinct |
| RFA63 | Price source currency |
| RFA64 | Unknown price not zero |
| RFA65 | Expired offer not current |
| RFA66 | Correct variant price |
| RFA67 | Budget scope currency |
| RFA68 | Unknown costs and charges preserved |
| RFA69 | Owned-only acquisition constraint |
| RFA70 | No unsupported affordability |
| RFA71 | Changed offer/budget reassess |
| RFA72 | Commerce boundaries unchanged |


## Safeguards

| ID | Requirement |
| --- | --- |
| RFS01 | Authoritative wardrobe ownership |
| RFS02 | Actual item identity |
| RFS03 | Ownership versus availability |
| RFS04 | Attributes versus observations |
| RFS05 | No invented material |
| RFS06 | No invented size/fit |
| RFS07 | No ownership from saves |
| RFS08 | No ownership from unreviewed extraction |
| RFS09 | Distinct physical items |
| RFS10 | Private garment media |
| RFS11 | Canonical taxonomy |
| RFS12 | No alias double counting |
| RFS13 | Principle applicability |
| RFS14 | Exceptions/limits |
| RFS15 | Similarity not compatibility |
| RFS16 | Knowledge provenance |
| RFS17 | Evidence links |
| RFS18 | Review requirements |
| RFS19 | Release authorization |
| RFS20 | DEC-032 and DEC-033 |
| RFS21 | DEC-054 |
| RFS22 | No unauthorized draft activation |
| RFS23 | No autonomous public knowledge rewrite |
| RFS24 | Reference identity |
| RFS25 | Rights/attribution |
| RFS26 | Synthetic provenance |
| RFS27 | No private media public catalogue |
| RFS28 | Complete-look components |
| RFS29 | No invented exact products |
| RFS30 | Category/filter scope |
| RFS31 | For You versus Trending |
| RFS32 | No fabricated popularity |
| RFS33 | Popularity not suitability |
| RFS34 | Product/variant identity |
| RFS35 | Offer conditions/validity |
| RFS36 | Price provenance/currency |
| RFS37 | Unknown price not zero |
| RFS38 | No fabricated affordability/availability |
| RFS39 | Budget authority |
| RFS40 | Mandatory acquisition constraints |
| RFS41 | Commerce boundaries |
| RFS42 | Correction propagation |
| RFS43 | No stale overwrite |
| RFS44 | Historical meaning |
| RFS45 | No unauthorized transfer |
| RFS46 | Avoid unnecessary processing |
| RFS47 | Approved UI/UX |
| RFS48 | No unsupported implementation claims |


## Unresolved areas

| ID | Requirement |
| --- | --- |
| RFU01 | Exact wardrobe attribute inventory |
| RFU02 | Garment identity duplicate reconciliation |
| RFU03 | Ownership confirmation semantics |
| RFU04 | Availability condition vocabulary |
| RFU05 | Size fit normalization |
| RFU06 | Extraction capabilities |
| RFU07 | Extraction review UI |
| RFU08 | Item-to-look authority details |
| RFU09 | Physical wear ownership |
| RFU10 | Canonical taxonomy inventory |
| RFU11 | Alias multilingual semantics |
| RFU12 | Relationship types |
| RFU13 | Rule applicability exceptions |
| RFU14 | Evidence requirements by type |
| RFU15 | Exact eligibility predicates |
| RFU16 | Persistent usage/release representation |
| RFU17 | DEC-054 historical conflict |
| RFU18 | Facial knowledge inventory |
| RFU19 | Catalogue source rights inventory |
| RFU20 | Synthetic review requirements |
| RFU21 | Withdrawal saved history |
| RFU22 | Complete-look component representation |
| RFU23 | Approved category/filter inventory |
| RFU24 | Trend sources freshness |
| RFU25 | Ranking weights evidence |
| RFU26 | Search semantics |
| RFU27 | Canonical product ownership |
| RFU28 | Canonical offer ownership |
| RFU29 | Commercial sources rights |
| RFU30 | Currency conversion QC03 |
| RFU31 | Additional costs budget |
| RFU32 | IA-P08 exact scope |
| RFU33 | Communication synchronization guarantees |
| RFU34 | Media rights retention deletion |
| RFU35 | Repository CI status |
| RFU36 | Production thresholds provider guarantees |


## Cross-domain semantics and structured examples
A fashion concept (navy blazer), visual reference, actual garment, product, offer, generated possibility, validated recommendation, saved look, selected look, actual wear and outcome have distinct identities. Saving does not establish ownership or execution. A photograph cannot prove material, size, actual fit or brand. Two identical physical shirts may be distinct resources. Extraction proceeds from authorized photograph to candidate observations, classification, applicable review and confirmation, then S05 authoritative item. Exact extraction scope and UI remain unresolved.

Fashion relationships distinguish type, attribute, component, similarity, alternative, compatibility, applicability, requirement, exclusion and relatedness. Similarity is not substitution. Business-casual principles are conditional on workplace, fit, availability and mandatory exclusions. M3 interprets, M4 evaluates, M5 validates. Preserve garment, aesthetic, color, fit, material, footwear, accessory, outfit, hair, beard, grooming, occasion, maintenance and professional guidance knowledge within approved scope.

DEC-032/033 govern eligibility; structural validity is not truth. Evidence-ranked illustration: published status, essential claim support, current content-bound review, usage assessment and separate release authorization must all apply, with no applicable restriction. Missing review or release blocks this illustrated path. Rule-only policies retain their own predicates; development fixtures are not production authorization. DEC-054 bounded descriptive face knowledge remains draft-only development scope, no new facial suitability, proportions, symmetry, attractiveness or biometric identification. Preserve both historical DEC-054 and FD-P04D-01 backup policy conflict entries; no silent repair. Customer feedback never automatically publishes knowledge.

Visual sources distinguish authorized professional/original salon photos, licensed provider images, synthetic illustrations, private customer photos and product photos. Preserve hybrid hairstyle strategy, synthetic provenance, rights and attribution. Complete-look example: Oxford shirt, chinos, loafers, belt; components have concept links and uncertain observations, not exact products or owned items. Withdrawn rights restrict future use and reconcile saved associations.

Discovery: For You uses relevant authorized preferences; Trending uses grounded source, observation period, scope and reliability. Neither implies the other or personal suitability. General editorial collections are not live trend measurements. Search “minimalist office outfits” resolves aesthetic, occasion and category without requiring generation. Category-specific filters for clothing, sneakers, hairstyles, beards, accessories, outfits and grooming remain within approved controls. Example hypothetical classic Oxford/chinos and loafers rank by classic preference in For You, streetwear with stronger trend signal ranks first in Trending; category scope still applies. No numerical ranking algorithm authorized.

Budget example: hypothetical INR budget 3000, owned available shirt costs zero new acquisition, trousers 1200 and shoes 1600 give known cost 2800. If shoes price unknown, total feasibility unresolved; if offer expired, current cost unresolved; owned-only blocks missing components. If shirt also missing add 900, known total 3700 exceeds budget. Additional charges and suitability still require evaluation. Unknown is not zero; price observations preserve currency, source, time, variant, conditions. QC03 currency conversion requires authorized source/time/reliability. IA-P08 does not authorize live inventory/pricing, checkout, payments, affiliate or autonomous purchasing; persistent product bookmarking/suppression and live demand remain deferred.

Owned-only example: white shirt and navy trousers available but formal shoes missing: not eligible as complete owned outfit; find eligible alternative or explain missing resource. Acquisition permitted makes it conditional, not owned. All three available passes resource check only, not suitability or quality.

## Readiness, synchronization and lifecycle
Authorization and eligibility precede mandatory constraints, resource feasibility, suitability and soft preferences; quality applies throughout, not a fixed call sequence. General exploration requires eligible references, not private profile. Personalized exploration needs relevant M2 context; trends need evidence; classification needs supported input/taxonomy; owned outfits need available resources; recreation needs components and substitutions; hairstyle and scan need eligible knowledge; product comparison needs identity and criteria; budget needs costs/currency/validity; saving needs valid identity; wear needs actual activity relationship. Ready, conditional, fallback and not-ready are task-specific.

Removal of item: S05 accepts removal, Home reassesses Today’s Look, Discover refreshes relevant personalization, Stylist excludes unavailable item, My Looks preserves permitted history, Me reconciles understanding, M2–M5 invalidate affected context. Classification correction, knowledge revision/restriction, reference withdrawal, trend staleness, preference change, offer expiry and budget change propagate to affected consumers. Late search/filter responses cannot replace newer scope; account switch during analysis blocks previous-account exposure. Reassess changes during active decisions. Historical recommendation retains permitted original item/knowledge/reference/offer/budget versions without claiming current validity. Privacy and deletion override history. No fixed consistency mechanism or retention duration approved.

Deduplicate repeated operations, images where permitted, extraction confirmation, concepts/aliases, claims/evidence/reviews, reference identities, memberships/results, interactions, products and cost components. Preserve distinct physical items, variants, offers and meaningful visual examples. Retention covers private item/media/derived extraction, public references and rights, governed claims/reviews, search/interaction purpose, product source terms, offer expiry and private budget scope. Deleted photo requires derived reconciliation; independently confirmed facts may remain only with independent permitted basis. No new deletion deadlines or backup mechanisms.

Learning: exposure is not preference, save is possible interest, selection is choice, wear actual activity, discomfort/satisfaction scoped experience, non-use reason unknown, correction authoritative, incorrect advice quality issue. M2 individual learning does not silently overwrite confirmed preferences; M5 quality improvement is governed; S06 knowledge review is separate. No autonomous training or policy changes. Efficiency illustration: 100 operations, 55 deterministic, 40% of remaining 45 reused = 18, 27 new processing (not necessarily AI); hypothetical only. Independent fallback: manual wardrobe if extraction fails, existing eligible references if provider fails, general exploration if trend/personalization fails, owned/general guidance if commercial provider fails, deterministic operations if AI fails, non-media operations if media fails, approved guest functionality if account access fails.

## Historical evidence and transition
Historical migration 0049 saved-look wear relationship, D11 knowledge records, eligibility fixtures, Discover category navigation/prototype, For You CI issues, hard aesthetic exclusion and temporary override gaps, Scan browser acceptance (physical camera unverified), extraction scope and native acceptance are evidence only, not fresh audit. Preserve D05 unresolved registers, UI naming/placement and historical conflicts. R1.4 intelligence inputs/outputs; R1.5 workflow readiness/handoff; R1.6 decisions/actions/outcomes and wear; R1.7 media/providers/persistence; R1.8 communication consolidation XC/FC/RC; R1.9 lifecycle/concurrency; R1.10 security/governance; R1.11 combined acceptance; R1.12 consolidation. D07 journeys and D08 production acceptance precede implementation audit. All RC contracts inherit master contract fields (authority, identity, purpose, input/output, authorization, freshness, ordering, dependencies, failure, acceptance). No final APIs.


## Inherited exact source register — D03_SYSTEMS_AND_SUBSYSTEMS.md

| S01 Identity & Account | Identity; authentication; session; account management; isolation; deletion coordination | Identity and authentication records |
| S02 Customer Profile | Profile; preferences; lifestyle; constraints; correction; metadata | Explicit profile and preferences |
| S03 Appearance | Structured attributes; hair; beard; facial attributes; body and fit; photo acquisition; analysis; correction | Appearance information |
| S04 Intention & Context | Intention; occasion; situational constraints; lifecycle; restoration; handoff | Active task context |
| S05 Wardrobe | Item management; classification; attributes; images; availability; retrieval; relationships; consistency | Owned items |
| S06 Fashion Knowledge | Taxonomy; identities; attributes; rules; relationships; context; evidence; validation; lifecycle; access | Fashion knowledge records |
| S07 Visual Catalogue | Acquisition; reference identity; classification; metadata; knowledge linking; quality; rights and attribution; retrieval | Visual references |
| S08 Discovery | Category; collection; search; filtering; trending; personalized discovery; detail assembly; related references; inspiration handoff | Discovery experience coordination; consumes catalogue and knowledge |
| S09 M2 User Intelligence | Customer retrieval; attribute interpretation; preference understanding; behavioral understanding; situational understanding; readiness; reliability; conflict resolution; context assembly; learning | Derived customer understanding, not all customer source data |
| S10 M3 Fashion Intelligence | Concept interpretation; attributes; retrieval; rule applicability; relationships; context; comparison; grounding; uncertainty | Interpreted fashion knowledge; S06 owns source knowledge |
| S11 M4 Decision Intelligence | Formulation; retrieval; generation; constraints; compatibility; personal suitability; context; preferences; ranking and comparison; selection; explanation; traceability | Evaluated decision results |
| S12 M5 Quality Intelligence | Input quality; knowledge quality; constraint validation; recommendation validation; consistency; uncertainty; completeness; outcome; measurement; improvement | Quality evaluation |
| S13 Workflow Orchestration | Routing; workflow definitions; requirements; readiness; context; service coordination; conditional execution; workflow state; recovery and retry; completion | Workflow state and coordination, not domain records or decision algorithms |
| S14 AI Stylist | Conversation; request interpretation; assistance mode; guided interaction; delegation; response; explanation; handoff; continuity | Stylist experience coordination |
| S15 Home Experience Coordination | Home context; Today's Look; intention; quick routing; personalized content; progress summary; refresh and continuity | Home experience coordination, not duplicate intelligence |
| S16 Looks Management | Look representation; saved inspiration; selected looks; tried looks; status; relationships; retrieval; consistency | Look records |
| S17 Action & Maintenance | Action plan; barber instructions; grooming; outfit execution; maintenance; completion; lifecycle | Action and maintenance records |
| S18 Style Progress | Goals; habits; overview; journey; progress calculation; synchronization | Progress based on evidence, not arbitrary scores |
| S19 Feedback & Outcomes | Acquisition; decision feedback; execution outcomes; satisfaction; classification; history; intelligence feedback | Feedback and outcome evidence |
| S20 Data & Persistence | Customer, domain, knowledge and media storage; retrieval; validation; consistency; versioning; retention and deletion | Persistence infrastructure, not ownership of every domain |
| S21 Integration & Providers | API; internal communication; AI, visual and trend providers; adapters; failures; contracts | Integration boundaries |
| S22 Application Runtime | Initialization; navigation; state; hydration; session; network; cache; background and foreground; recovery; Android and iOS | Application runtime and lifecycle |
| S23 Security & Privacy | Authorization; isolation; protection; consent; photo privacy; credentials; deletion; audit; provider privacy | Security and privacy enforcement |
| S24 Production Operations | Environments; deployment; configuration; monitoring; observability; analytics; backup and recovery; performance; cost; incidents and releases | Production operation |


## Inherited exact source register — 08_COMPLETE_FEATURE_ARCHITECTURE.md

| M2.01–M2.10 | Customer retrieval; attribute interpretation; preference intelligence; behavioral intelligence; situational intelligence; readiness evaluation; information reliability; conflict resolution; context assembly; customer learning |
| M3.01–M3.09 | Fashion concept interpretation; attribute intelligence; knowledge retrieval; rule applicability; relationship intelligence; context knowledge; fashion comparison; knowledge grounding; knowledge uncertainty |
| M4.01–M4.12 | Problem formulation; candidate retrieval; candidate generation; constraint evaluation; compatibility evaluation; personal suitability; context suitability; preference evaluation; ranking and comparison; recommendation selection; decision explanation; decision traceability |
| M5.01–M5.10 | Input quality; knowledge quality; constraint validation; recommendation validation; consistency evaluation; uncertainty evaluation; output completeness; outcome evaluation; quality measurement; improvement feedback |
- CF01 — Application initialization — S22
- CF02 — Account and guest context — S01/S23
- CF03 — Customer information retrieval — S01–S05/M2
- CF04 — Customer information acquisition — S02–S04
- CF05 — Approved navigation and handoff — S13/S22
- CF06 — Task readiness — S13/M2
- CF07 — Knowledge retrieval — S06/M3
- CF08 — Decision processing — M4
- CF09 — Quality validation — M5
- CF10 — Media acquisition and processing — S03/S05/S07/S21
- CF11 — Persistence and retrieval — S20
- CF12 — Synchronization and refresh — S20–S22
- CF13 — Feedback and outcome acquisition — S19
- CF14 — Customer learning — M2/M5
- CF15 — Security and privacy — S23
- CF16 — Error handling and recovery — S13/S20–S24
- CF17 — Production reliability — S24
- CF18 — Accessibility and platform behavior — S22/S24
| S01 | Identity & Account | Customer scope and session | Protected operations | Identity, authentication, session, ownership, isolation | H01–H05 |
| S02 | Customer Profile | Confirmed preferences and information | Contextual | Profile, preferences, lifestyle, constraints, corrections, metadata | H01–H03 |
| S03 | Appearance | Relevant appearance information | Task-dependent | Attributes, observations, corrections | H01,H02 |
| S04 | Intention & Context | Current objective and situation | Contextual | Intention, occasion, situational constraints, lifecycle, restoration, handoff | H01–H04 |
| S05 | Wardrobe | Actual available resources | Outfit-dependent | Item attributes, availability, retrieval, relationships, consistency | H01,H02 |
| S06 | Fashion Knowledge | Eligible knowledge | Decision-dependent | Retrieval, context, evidence, validation, eligibility | H02 |
| S07 | Visual Catalogue | Eligible references | Content-dependent | Identity, metadata, quality, rights, retrieval | H01,H02 |
| S08 | Discovery | Exploration continuation | Handoff-dependent | Personalized exploration, retrieval, handoff | H01,H04 |
| S09 | Customer Understanding M2 | Customer interpretation | Conditional | Context retrieval, preferences, situational understanding, readiness, reliability, learning | H01–H05 conditional |
| S10 | Fashion Intelligence M3 | Applicable knowledge | Conditional | Retrieval, applicability, compatibility, context, grounding | H02 |
| S11 | Decision Engine M4 | Candidate evaluation and selection | Decision-dependent | Formulation, retrieval, generation, constraints, suitability, ranking, explanation | H02 |
| S12 | Quality & Improvement M5 | Quality gates and improvement | Task-dependent | Input/knowledge quality, recommendation validation, consistency, uncertainty, outcomes | H01–H05 conditional |
| S13 | Workflow Orchestration | Readiness, routing, execution | Workflow-dependent | Routing, requirements, readiness, context, coordination, state, recovery, completion | H01–H04 |
| S14 | AI Stylist | Assistance continuation | Handoff-dependent | Interpretation, guidance, delegation, response, continuity | H02,H04 |
| S15 | Home Experience | Contextual composition | Primary | Home context, Today, intentions, quick routing, personalization, progress, refresh | H01–H05 |
| S16 | Looks Management | Saved/selected relationships | Contextual | Saved inspiration, selection, relationships, retrieval, consistency | H01,H02,H04 |
| S17 | Action & Maintenance | Ongoing/completed actions | Contextual | Planning, execution, completion, lifecycle | H01,H02,H05 |
| S18 | Style Progress | Authoritative progress | Progress-dependent | Goals, progress, journey, calculation, synchronization | H01,H05 |
| S19 | Feedback & Outcomes | Eligible evidence | Outcome-dependent | Feedback, execution outcomes, satisfaction, history, intelligence integration | H01,H02,H05 |
| S20 | Data & Persistence | Reliable access and integrity | As required | Retrieval, integrity, relationships, versioning, retention | H01–H05 |
| S21 | Integration & Providers | External capabilities | Conditional | Communication, APIs, provider integration, recovery | Conditional |
| S22 | Application Runtime | Initialization, state, sync | Runtime | Initialization, navigation, state, synchronization, session, cache, recovery | H01–H05 |
| S23 | Security & Privacy | Protection and authorization | Throughout | Authorization, isolation, sensitive protection, consent, retention, audit | H01–H05 |
| S24 | Operations & Reliability | Visibility and recovery | Throughout | Monitoring, observability, performance, reliability, recovery, release governance | H01–H05 |
| S01 | Account identity | Authorized consumption |
| S02 | Confirmed profile | Relevant consumption |
| S03 | Appearance observations | Relevant consumption |
| S04 | Current intention | Acquire/update through owner |
| S05 | Owned garments | Relevant retrieval |
| S06 | Fashion knowledge | Eligible retrieval |
| S07 | Visual references | Eligible retrieval |
| S08 | Exploration state | Authorized continuity |
| S09 | Derived understanding | Task-relevant consumption |
| S10 | Applied knowledge | Decision-dependent consumption |
| S11 | Recommendation result | Validated result consumption |
| S12 | Quality result | Respect delivery consequence |
| S13 | Workflow state | Activate/continue |
| S14 | Stylist conversation | Authorized handoff |
| S15 | Home composition | Experience-specific ownership |
| S16 | Saved/selected looks | Authorized retrieval/delegation |
| S17 | Action state | Authorized retrieval |
| S18 | Progress | Authoritative summary retrieval |
| S19 | Outcome evidence | Relevant consumption |
| S20 | Technical persistence | Approved data access |
| S21 | Integration state | Capability-dependent |
| S22 | Runtime state | Approved runtime behavior |
| S23 | Privacy/access rules | Mandatory enforcement |
| S24 | Operational telemetry | Approved operational use |
| S01 Identity & Account | Guest/authenticated scope; protected operations | Identity, authentication, session, ownership, isolation |
| S02 Customer Profile | Confirmed preferences; personalization | Profile, preferences, constraints, lifestyle, correction, metadata |
| S03 Appearance | Relevant appearance; suitability-dependent | Attributes, observations, hair, beard, corrections |
| S04 Intention & Context | Current objective; contextual | Intention, occasion, situational constraints, restoration, handoff |
| S05 Wardrobe | Actual resources; conditional matching/recreation | Resource attributes, availability, retrieval, relationships |
| S06 Fashion Knowledge | Principal taxonomy, principles, guidance | Taxonomy, identity, attributes, principles, relationships, context, evidence, validation, lifecycle, access |
| S07 Visual Catalogue | Principal references and visuals | Acquisition, identity, classification, metadata, knowledge linking, quality, rights, retrieval |
| S08 Discovery | Primary retrieval, ranking, search and filters | Category retrieval, collections, search, filters, Trending, personalization, details, related references, handoff |
| S09 Customer Understanding M2 | Conditional interpretation | Customer retrieval, preference interpretation, behavior, situational context, readiness, reliability, conflict, context assembly, learning |
| S10 Fashion Intelligence M3 | Conditional semantic knowledge | Concepts, attributes, retrieval, rule applicability, relationships, context, comparison, grounding, uncertainty |
| S11 Decision Engine M4 | Decision-dependent suitability and recreation | Formulation, retrieval, generation, constraints, compatibility, personal/contextual suitability, preferences, ranking, selection, explanation, trace |
| S12 Quality & Improvement M5 | Task-dependent quality | Input/knowledge quality, constraint/recommendation validation, consistency, uncertainty, completeness, outcomes, measurement, improvement |
| S13 Workflow Orchestration | Workflow-dependent readiness and continuation | Routing, requirements, readiness, context, coordination, conditional execution, state, recovery |
| S14 AI Stylist | Handoff-dependent assistance | Interpretation, assistance, explanation, delegation, handoff, continuity |
| S15 Home Experience | Contextual continuity | Home context, personalization, relevant continuation |
| S16 Looks Management | Action-dependent saves and decisions | Saved inspiration, selection, relationships, retrieval, consistency |
| S17 Action & Maintenance | Handoff-dependent practical execution | Action planning, practical guidance, maintenance, lifecycle |
| S18 Style Progress | Outcome-dependent progress | Progress, journey, calculation, synchronization |
| S19 Feedback & Outcomes | Conditional evidence | Acquisition, feedback, execution outcomes, satisfaction, classification, learning integration |
| S20 Data & Persistence | As required reliable retrieval | Retrieval, media, integrity, relationships, versioning, retention |
| S21 Integration & Providers | Conditional approved capabilities | Communication, APIs, adapters, dependency recovery, compatibility |
| S22 Application Runtime | Runtime navigation and state | Navigation, state, synchronization, session, network, cache, recovery |
| S23 Security & Privacy | Throughout | Authorization, isolation, sensitive protection, consent, provider privacy, retention, audit |
| S24 Operations & Reliability | Throughout | Configuration, monitoring, observability, analytics, performance, scalability, cost, recovery, release governance |
| S01 Identity & Account | identity authentication account session ownership isolation | Protected operations |
| S02 Customer Profile | profile preferences lifestyle persistent constraints corrections metadata | Personalization |
| S03 Appearance | attributes hair beard face body/fit media acquisition analysis correction | Appearance-dependent |
| S04 Intention & Context | intention occasion situational constraints lifecycle restoration handoff | Task-dependent |
| S05 Wardrobe | item management classification attributes images availability retrieval relationships consistency | Resource-dependent |
| S06 Fashion Knowledge | taxonomy identity attributes principles relationships context evidence validation lifecycle access | Knowledge-dependent |
| S07 Visual Catalogue | acquisition identity classification metadata knowledge linking quality rights retrieval | Reference-dependent |
| S08 Discovery | personalized exploration categories details related references handoff | Handoff-dependent |
| S09 Customer Understanding M2 | retrieval interpretation preferences behavior situation readiness reliability conflicts context assembly learning | Personalized assistance |
| S10 Fashion Intelligence M3 | concepts attributes retrieval applicability relationships context comparison grounding uncertainty | Knowledge-dependent |
| S11 Decision Engine M4 | formulation retrieval generation constraints compatibility personal suitability contextual suitability preferences ranking selection explanation trace | Decision-dependent |
| S12 Quality & Improvement M5 | input quality knowledge quality constraints recommendation consistency uncertainty completeness outcomes measurement improvement | Applicable quality |
| S13 Workflow Orchestration | routing definition requirements readiness context coordination conditional execution state recovery completion | Workflow-dependent |
| S14 AI Stylist | conversation interpretation assistance mode guidance delegation response explanation handoff continuity | Primary |
| S15 Home Experience | context Today’s Look intentions quick routing progress | Contextual |
| S16 Looks Management | representation saved inspiration selection tried looks lifecycle relationships retrieval consistency | Action-dependent |
| S17 Action & Maintenance | plans barber grooming outfit execution maintenance completion lifecycle | Action-dependent |
| S18 Style Progress | goals habits progress journey calculation synchronization | Outcome-dependent |
| S19 Feedback & Outcomes | acquisition decision feedback execution satisfaction classification history intelligence integration | Evidence-dependent |
| S20 Data & Persistence | customer/domain/knowledge/media data retrieval integrity relationships versioning retention | As required |
| S21 Integration & Providers | internal communication APIs AI providers adapters recovery compatibility | Conditional |
| S22 Application Runtime | initialization navigation state synchronization session network cache lifecycle recovery | Runtime |
| S23 Security & Privacy | authentication authorization isolation sensitive information consent media credentials provider privacy retention audit | Throughout |
| S24 Operations & Reliability | environments deployment configuration monitoring observability analytics backup performance scalability cost incidents release governance | Throughout |
| S14 responsibility | Feature coverage |
| S01 | Identity & Account: customer scope, authentication, account/session, ownership, isolation, lifecycle |
| S02 | Customer Profile: preferences, lifestyle, constraints, corrections, metadata |
| S03 | Appearance: attributes, hair, beard, body/fit, media, correction |
| S04 | Intention & Context: objective, occasion, constraints, lifecycle, restoration, handoff |
| S05 | Wardrobe: authoritative resources and availability |
| S06 | Fashion Knowledge: taxonomy, identity, attributes, principles, relationships, context, evidence, validation, lifecycle, access |
| S07 | Visual Catalogue: identity, classification, metadata, knowledge links, quality, rights, retrieval |
| S08 | Discovery: retrieval, details, related references, handoff |
| S09 | M2 Customer Understanding: retrieval, preferences, behavior, readiness, reliability, conflicts, context, learning |
| S10 | M3 Fashion Intelligence: concepts, attributes, retrieval, applicability, relationships, grounding, uncertainty |
| S11 | M4 Decision Engine: retrieval, generation, constraints, compatibility, suitability, ranking, selection, explanation, trace |
| S12 | M5 Quality & Improvement: input/knowledge quality, constraints, recommendation validation, consistency, uncertainty, outcomes, improvement |
| S13 | Workflow Orchestration: routing, requirements, readiness, context, coordination, state, recovery, completion |
| S14 | AI Stylist: guidance, delegation, response, explanation, handoff, continuity |
| S15 | Home Experience: context, Today, intentions, quick assistance, progress |
| S16 | Looks Management: saved, selected, tried relationships |
| S17 | Action & Maintenance: practical lifecycle |
| S18 | Style Progress: goals, habits, overview, journey, calculation, sync |
| S19 | Feedback & Outcomes: acquisition, decision feedback, execution, satisfaction, classification, history, intelligence integration |
| S20 | Data & Persistence: customer/domain data, media, retrieval, integrity, relationships, versioning, retention, deletion |
| S21 | Integration & Providers: communication, APIs, AI, adapters, recovery, compatibility |
| S22 | Application Runtime: initialization, navigation, state, sync, session, network, cache, lifecycle, recovery |
| S23 | Security & Privacy: authentication, authorization, isolation, sensitive information, consent, media, credentials, provider privacy, retention, audit |
| S24 | Operations & Reliability: environments, deployment, configuration, monitoring, observability, analytics, backup, performance, scalability, cost, incidents, release governance |
### S05 primary responsibilities
| S05-R01 | Item management: add/edit/retrieve/remove |
| S05-R02 | Classification: supported categories |
| S05-R03 | Attributes: supported characteristics |
| S05-R04 | Images: authorized acquisition/relationships |
| S05-R05 | Availability: current usability |
| S05-R06 | Retrieval: relevant resources |
| S05-R07 | Relationships: outfit/wear |
| S05-R08 | Consistency: resource integrity |
### S16 primary responsibilities
| S16-R01 | Look representation: inspiration/decisions |
| S16-R02 | Saved inspiration: ML01 |
| S16-R03 | Selection: ML02 |
| S16-R04 | Tried looks: ML05 |
| S16-R05 | Lifecycle: distinct meanings |
| S16-R06 | Relationships: source/decision/resource |
| S16-R07 | Retrieval: authorized history |
| S16-R08 | Consistency: no contradictions |
### S17 primary responsibilities
| S17-R01 | Action plans: ML04 |
| S17-R02 | Barber guidance: ML04.03 |
| S17-R03 | Beard and grooming: ML04.04/ML06.03 |
| S17-R04 | Outfit execution: ML04.05 |
| S17-R05 | Maintenance: ML06 |
| S17-R06 | Completion: ML04.07/ML06.05 |
| S17-R07 | Lifecycle: state/continuity |
| S01 Identity & Account | account identity session lifecycle |
| S02 Customer Profile | confirmed information preferences lifestyle |
| S03 Appearance | authoritative appearance |
| S04 Intention & Context | current objectives situational requirements |
| S05 Wardrobe | actual owned resources |
| S06 Fashion Knowledge | eligible taxonomy and knowledge |
| S07 Visual Catalogue | reference sources |
| S08 Discovery | exploration evidence and personalization |
| S09 Customer Understanding M2 | derived understanding readiness learning |
| S10 Fashion Intelligence M3 | applicable interpretation |
| S11 Decision Engine M4 | customer-specific decisions |
| S12 Quality & Improvement M5 | evidence quality validation improvement |
| S13 Workflow Orchestration | acquisition correction readiness continuity |
| S14 AI Stylist | context and eligible task evidence |
| S15 Home Experience | personalization progress consistency |
| S16 Looks Management | saved selected tried evidence |
| S17 Action & Maintenance | activity completion |
| S18 Style Progress | authoritative milestones |
| S19 Feedback & Outcomes | classified evidence |
| S20 Data & Persistence | storage relationships lifecycle |
| S21 Integration & Providers | authorized capabilities |
| S22 Application Runtime | settings navigation synchronization session |
| S23 Security & Privacy | choices isolation protection |
| S24 Operations & Reliability | monitoring recovery release |
### S01 responsibility areas
| S01.01 | Identity | correct customer identity |
| S01.02 | Authentication | approved authentication |
| S01.03 | Account | authorized account information |
| S01.04 | Session | valid lifecycle |
| S01.05 | Ownership | correct customer scope |
| S01.06 | Isolation | prevent cross-account exposure |
| S01.07 | Lifecycle | entry sign-out deletion |
### S02 responsibility areas
| S02.01 | Profile | confirmed information |
| S02.02 | Preferences | confirmed style and practical preferences |
| S02.03 | Lifestyle | persistent circumstances |
| S02.04 | Persistent constraints | ongoing requirements |
| S02.05 | Correction | authoritative updates |
| S02.06 | Metadata | reliability provenance freshness |
### S03 responsibility areas
| S03.01 | Appearance attributes | supported characteristics |
| S03.02 | Hair | relevant hair information |
| S03.03 | Beard | relevant beard information |
| S03.04 | Face | bounded authorized information |
| S03.05 | Body and fit | supported context |
| S03.06 | Photo acquisition | private media |
| S03.07 | Analysis | authorized observations |
| S03.08 | Correction | updates and freshness |
### S18 responsibility areas
| S18.01 | Goals | progress objectives |
| S18.02 | Habits | actual recurring activities |
| S18.03 | Progress overview | authoritative representation |
| S18.04 | Journey | history |
| S18.05 | Calculation | approved evidence interpretation |
| S18.06 | Synchronization | Home and Me consistency |
### S19 responsibility areas
| S19.01 | Acquisition | permitted evidence |
| S19.02 | Decision feedback | feedback on decisions |
| S19.03 | Execution outcome | actual experience |
| S19.04 | Satisfaction | reported satisfaction |
| S19.05 | Classification | evidence meaning |
| S19.06 | History | authorized history |
| S19.07 | Intelligence integration | eligible M2/M5 evidence |
### S09 responsibility areas
| S09.01 | Customer retrieval | authoritative information |
| S09.02 | Attribute interpretation | supported characteristics |
| S09.03 | Preference understanding | confirmed versus inferred |
| S09.04 | Behavior understanding | exploration and activity |
| S09.05 | Situational understanding | current objectives |
| S09.06 | Readiness | task sufficiency |
| S09.07 | Reliability | quality freshness |
| S09.08 | Conflict handling | authority |
| S09.09 | Context assembly | unified relevant context |
| S09.10 | Learning | eligible evidence |
### CF01 — Application initialization
### CF02 — Account and guest context
### CF03 — Customer information retrieval
### CF04 — Customer information acquisition
### CF05 — Approved navigation and handoff
### CF06 — Task readiness
### CF07 — Knowledge retrieval
### CF08 — Decision processing
### CF09 — Quality validation
### CF10 — Media acquisition and processing
### CF11 — Persistence and retrieval
### CF12 — Synchronization and refresh
### CF13 — Feedback and outcome acquisition
### CF14 — Customer learning
### CF15 — Security and privacy
### CF16 — Error handling and recovery
### CF17 — Production reliability
### CF18 — Accessibility and platform behavior
- S01 — Identity & Account — Identity authentication account session ownership isolation lifecycle
- S02 — Customer Profile — Profile preferences lifestyle persistent constraints correction metadata
- S03 — Appearance — Appearance attributes hair beard face body/fit photo acquisition analysis correction
- S04 — Intention & Context — Intentions occasions situational constraints lifecycle restoration handoff
- S05 — Wardrobe — Item management classification attributes images availability retrieval relationships consistency
- S06 — Fashion Knowledge — Taxonomy concept identity attributes principles relationships context evidence validation lifecycle access
- S07 — Visual Catalogue — Acquisition reference identity classification metadata knowledge linking quality rights retrieval
- S08 — Discovery — Category retrieval collections search filters Trending personalization details related references handoff
- S09 — M2 Customer Understanding — Customer retrieval attribute interpretation preference understanding behavior situational understanding readiness reliability conflict handling context assembly learning
- S10 — M3 Fashion Intelligence — Concepts attributes retrieval rule applicability relationships context comparison grounding uncertainty
- S11 — M4 Decision Engine — Formulation candidate retrieval generation constraints compatibility personal suitability contextual suitability preferences ranking/comparison selection explanation traceability
- S12 — M5 Quality & Improvement — Input quality knowledge quality constraint validation recommendation validation consistency uncertainty completeness outcome assessment measurement improvement
- S13 — Workflow Orchestration — Routing workflow definition requirements readiness context coordination conditional execution state recovery completion
- S14 — AI Stylist — Conversation interpretation mode guidance delegation response explanation handoff continuity
- S15 — Home Experience — Home context Today's Look intentions quick assistance personalization progress refresh
- S16 — Looks Management — Look representation saved looks selection tried looks lifecycle relationships retrieval consistency
- S17 — Action & Maintenance — Action plans barber guidance beard/grooming guidance outfit execution maintenance completion lifecycle
- S18 — Style Progress — Goals habits overview journey calculation synchronization
- S19 — Feedback & Outcomes — Acquisition decision feedback execution outcomes satisfaction classification history intelligence integration
- S20 — Data & Persistence — Customer data appearance-domain data knowledge media retrieval integrity relationships version/history retention/deletion
- S21 — Integration & Providers — Internal communication application APIs AI capabilities visual capabilities trend/context capabilities adapters dependency recovery compatibility
- S22 — Application Runtime — Initialization navigation state hydration/synchronization session network cache background execution runtime recovery/platform
- S23 — Security & Privacy — Authentication authorization isolation sensitive information consent media privacy credentials provider privacy retention/deletion auditing
- S24 — Operations & Reliability — Environments deployment configuration monitoring observability analytics backup/disaster recovery performance scalability/cost incidents release governance


## Inherited exact source register — 07_CROSS_FEATURE_INTEGRATION.md

### CF01 — Application initialization
### CF02 — Account and guest context
### CF03 — Customer information retrieval
### CF04 — Customer information acquisition
### CF05 — Approved navigation and handoff
### CF06 — Task readiness
### CF07 — Knowledge retrieval
### CF08 — Decision processing
### CF09 — Quality validation
### CF10 — Media acquisition and processing
### CF11 — Persistence and retrieval
### CF12 — Synchronization and refresh
### CF13 — Feedback and outcome acquisition
### CF14 — Customer learning
### CF15 — Security and privacy
### CF16 — Error handling and recovery
### CF17 — Production reliability
### CF18 — Accessibility and platform behavior
- S01 — Identity & Account — Identity authentication account session ownership isolation lifecycle
- S02 — Customer Profile — Profile preferences lifestyle persistent constraints correction metadata
- S03 — Appearance — Appearance attributes hair beard face body/fit photo acquisition analysis correction
- S04 — Intention & Context — Intentions occasions situational constraints lifecycle restoration handoff
- S05 — Wardrobe — Item management classification attributes images availability retrieval relationships consistency
- S06 — Fashion Knowledge — Taxonomy concept identity attributes principles relationships context evidence validation lifecycle access
- S07 — Visual Catalogue — Acquisition reference identity classification metadata knowledge linking quality rights retrieval
- S08 — Discovery — Category retrieval collections search filters Trending personalization details related references handoff
- S09 — M2 Customer Understanding — Customer retrieval attribute interpretation preference understanding behavior situational understanding readiness reliability conflict handling context assembly learning
- S10 — M3 Fashion Intelligence — Concepts attributes retrieval rule applicability relationships context comparison grounding uncertainty
- S11 — M4 Decision Engine — Formulation candidate retrieval generation constraints compatibility personal suitability contextual suitability preferences ranking/comparison selection explanation traceability
- S12 — M5 Quality & Improvement — Input quality knowledge quality constraint validation recommendation validation consistency uncertainty completeness outcome assessment measurement improvement
- S13 — Workflow Orchestration — Routing workflow definition requirements readiness context coordination conditional execution state recovery completion
- S14 — AI Stylist — Conversation interpretation mode guidance delegation response explanation handoff continuity
- S15 — Home Experience — Home context Today's Look intentions quick assistance personalization progress refresh
- S16 — Looks Management — Look representation saved looks selection tried looks lifecycle relationships retrieval consistency
- S17 — Action & Maintenance — Action plans barber guidance beard/grooming guidance outfit execution maintenance completion lifecycle
- S18 — Style Progress — Goals habits overview journey calculation synchronization
- S19 — Feedback & Outcomes — Acquisition decision feedback execution outcomes satisfaction classification history intelligence integration
- S20 — Data & Persistence — Customer data appearance-domain data knowledge media retrieval integrity relationships version/history retention/deletion
- S21 — Integration & Providers — Internal communication application APIs AI capabilities visual capabilities trend/context capabilities adapters dependency recovery compatibility
- S22 — Application Runtime — Initialization navigation state hydration/synchronization session network cache background execution runtime recovery/platform
- S23 — Security & Privacy — Authentication authorization isolation sensitive information consent media privacy credentials provider privacy retention/deletion auditing
- S24 — Operations & Reliability — Environments deployment configuration monitoring observability analytics backup/disaster recovery performance scalability/cost incidents release governance


## Inherited exact source register — D04_R1_INTELLIGENCE_ARCHITECTURE.md

| M2.01–M2.10 | Customer retrieval; attribute interpretation; preference intelligence; behavioral intelligence; situational intelligence; readiness evaluation; information reliability; conflict resolution; context assembly; customer learning |
| M3.01–M3.09 | Fashion concept interpretation; attribute intelligence; knowledge retrieval; rule applicability; relationship intelligence; context knowledge; fashion comparison; knowledge grounding; knowledge uncertainty |
| M4.01–M4.12 | Problem formulation; candidate retrieval; candidate generation; constraint evaluation; compatibility evaluation; personal suitability; context suitability; preference evaluation; ranking and comparison; recommendation selection; decision explanation; decision traceability |
| M5.01–M5.10 | Input quality; knowledge quality; constraint validation; recommendation validation; consistency evaluation; uncertainty evaluation; output completeness; outcome evaluation; quality measurement; improvement feedback |


## Source preservation and verification
All inherited requirements remain authoritative by reference, including 227 functions, 840 mappings, 18 CF, 48 XC, ten cross-tab pairs, 12 CW, FC01–36, all unresolved identifiers and acceptance/safeguard/recovery registers.

- D01_EXPECTED_PRODUCT.md: SHA-256 `8ad674317d7af2ce0548732a1abcae439f128cf1486db99e79cde95836cd63e7`

- D02_R1_CUSTOMER_ARCHITECTURE.md: SHA-256 `a70274b042cfda4f26b5d0f2f2778d4ebdd238525ba962b35439a3903f87d463`

- D03_SYSTEMS_AND_SUBSYSTEMS.md: SHA-256 `4bfd865a9e8530739203409ed220900a58342ca3775fc754f2a0790e2397cb3d`

- 01_DATA_ARCHITECTURE_MASTER_PLAN.md: SHA-256 `08720c4d4fac775ed044f7567a429c9c9c1efa88cb4016791101ac47e5e58f47`

- 02_CUSTOMER_FOUNDATION_DATA.md: SHA-256 `58bd1068f7c007b368951b279501db711d0b431bbcb18fef1c5ea9ca2d5c3f67`

- 01_FEATURE_INVENTORY.md: SHA-256 `57275c545536dd41fe095ba87f38b443a7511facdbfa139e97df0476c5e40569`

- 02_HOME_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `2b26696a14721b7a13a6226707c5b9cf075fa1f9f6efa343f696fe39c8bd89b9`

- 03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `4dd39636d3259f1afa1bc6071fb9d39a28999e23950634ec83b0a8e8755d434b`

- 04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `0e24573dd9e7db9c73f75fcb94923f668b17924dfb0e3a106c9f4cc66025042d`

- 05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `b41ef980471bd2b9f5db2ab925f2e482f7dd01f4ae9604324ff7050a8855a94e`

- 06_ME_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `a3e19ec0c2369d0cf1d43f5c5216abe858e2046c7a0b01c13446d4fc45da463c`

- 07_CROSS_FEATURE_INTEGRATION.md: SHA-256 `1d1adbfe5fa66f99ac58be192120da2c7f4dbfdecb7c2c7776e18228ec3ed91d`

- 08_COMPLETE_FEATURE_ARCHITECTURE.md: SHA-256 `f9f5c124588e8deeaa90c1785e0ecf87a37a0c1531bc91514b3ffe8d7892fda1`

- 01_CUSTOMER_FOUNDATION.md: SHA-256 `dc98a68c53b4616396640a8cf1abd201bfad88a852643345a66a380ea5b968ea`

- 02_APPEARANCE_DOMAIN.md: SHA-256 `7326d6c4ff8398e12f1c7307aad223e51ae8d00d7a6534a93a8a79d7354f25ef`

- 03_SHARED_INTELLIGENCE.md: SHA-256 `9c5bc67a36b5a452caa3b54f2daa05ec90be51982eba6fb19fe675d75ce8d885`

- 04_APPLICATION_EXECUTION.md: SHA-256 `8fd9d3d47928914874b522b07fdd308f27c2e1d5e4c152c2dc8b4623ef116880`

- 05_CUSTOMER_OUTCOMES.md: SHA-256 `19cea8720554e8e4c0187bfa2b65e216154ed683c553bf2139cceaedf940c761`

- 06_TECHNICAL_FOUNDATION.md: SHA-256 `d1b6b6beb588569b6648e9029aef53059314da1f541ae78cc5229466890b1cf0`

- 07_PRODUCTION_FOUNDATION.md: SHA-256 `8f323c4b0ce8d0874928ab6aa251cbfa0b3c95794394255f3da700386b757a87`

- 08_COMBINED_SYSTEM_ARCHITECTURE.md: SHA-256 `606928c96dbdfd61ef762508208784559aa934aa4200230d57aec63a1ad5f9dc`

- D04_R1_INTELLIGENCE_ARCHITECTURE.md: SHA-256 `5c9e8fd9c65a100c519c6665c4ea7afe48b8a956d5c378c005a693123466daa1`
