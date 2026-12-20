# Fansivibe Discovery 2.0 · D02.C / F10

## Professional fashion knowledge retrieval, evidence resolution and FFO integration

Functional specification and local evidence checkpoint · 14 December 2026

### 1. Founder summary

Discovery should explain what a reference is, how it is constructed or coordinated, what it generally requires, and which next actions have enough evidence. Everyone can read that information without a profile. Personal suitability belongs to AI Stylist and Decision Intelligence, using authorized context and explicit uncertainty.

The local FFO corpus contains 54 published terms, mostly in clothing, materials, colour, aesthetics and accessory vocabulary. There is a published denim–cotton relationship and one published composition rule. French Crop, Short Boxed Beard, Clean-Shaven and Interview have internal matches that are absent from the public canonical projection. The isolated D01.3 examples define the section structure and provide sample content. Each live reference still needs release evidence for its own construction, composition, manufacturer facts, visuals and actions.

Start with FFO's existing resolver and customer projection, join their eligible output to the exact released reference, then fill the approved sections with reviewed statements and qualified guidance. The knowledge program supplies reviewed, published professional facts and conditions. D03 verifies live paths and withdrawal, D04 approves evidence, admissions and wording, and D05 chooses the serving and invalidation design. F10 establishes this contract and the local evidence baseline.

### 2. Existing architecture and evidence map

K1 assigns authority across operational catalogues, curated FFO, user context and application services. K2 defines schemas and validation. K3 owns normalization and typed vocabulary. K4 owns claim evidence, review and scope. K5 owns publication and versioning. K6 covers face and visual effects, K7 hairstyle, K8 beard and grooming, K9 colour, K10 clothing and fit, K11 composition, footwear and accessories, K12 aesthetics and style identity, K13 occasion and practicality, K14 trends and evolution, and K15 adoption and compatibility across consumers. Operational observations, assessed outcomes and trend publication have their own authorities. [K1–K15 architecture](../backend/KNOWLEDGE_ARCHITECTURE.md) · [Application architecture](../ARCHITECTURE.md)

| Capability and source | Inputs → outputs and authority | Evidence and boundary |
| --- | --- | --- |
| [Corpus and schemas](../../backend/app/data/ffo/corpus.py), [domain registry](../../backend/app/data/ffo/knowledge/taxonomy/ffo_domains.json), [envelope](../../backend/app/data/ffo/schemas/knowledge_document.schema.json) | Validated term, alias, relationship and rule documents become indexed IDs, revisions, kinds, typed payloads, canonical edges and evidence content. Provenance includes source class and nullable numeric confidence. Claim attachments carry their own evidence, limits and review. | `test_ffo_corpus`, `test_ffo_evidence_content` and live local inventory in §4. Structure, relevance and numeric confidence alone convey no approval for a specific statement. |
| [Canonical projection and resolution](../../backend/app/data/ffo/corpus.py) · `resolve_concept`, `customer_canonical_index`, `lookup_historical_term` | Raw term and optional kind resolve to a typed match and candidate canonical IDs. Public projection retains published terms and eligible aliases, and canonical edges with both published local endpoints. Historical exact lookup can return deprecated identities. | Corpus tests and probes passed. Historical lookup and concept resolution are inadequate as entity admission checks. Review `is_customer_evidence` separately because its relationship check allows endpoints absent locally, whereas canonical projection requires both. |
| [Lifecycle and trust](../../backend/app/data/ffo/approval_receipts.py), [fixture policy](../../backend/app/data/ffo/eligibility.py), [staging governance](../../backend/app/data/ffo/staging_governance.py) | Purpose-bound approval and release digests cover reviewed rule content and dependencies. Protected staging and isolated fixture admission have separate authority, including scoped withdrawal simulation. | Receipt and fixture tests passed. A staged commit, successful fixture admission or rankable result supplies no public Discovery release. |
| [KnowledgeResolver](../../backend/app/domain/services/knowledge_resolver.py) · `KnowledgeQuery`, `resolve`, `build_combined_input` | Domain, concept, operational code or rule ID, usage purpose, typed context and trusted authorization yield identity, evidence, claims, rules, relationships, eligibility and trace. Combined input goes to decision evaluators. Internal inspection requires isolation for unpublished records. | `test_knowledge_resolver` passed. Existing purpose checks and evidence can be reused. Adding an F08 composer and binding assertions to an exact entity version remain integration work. Rule reference eligibility and evaluated applicability are distinct. |
| [Lexical retrieval](../../backend/app/domain/services/ffo_retrieval.py) · `retrieve`, `EvidencePack`; [semantic retrieval](../../backend/app/domain/services/ffo_semantic.py) | Query, documents and typed filters yield ranked items, match explanations and provenance. Lexical defaults to `published_only=False`; customer callers must opt into publication and verify statement eligibility. Optional semantic/hybrid relevance expands recall. | Retrieval and semantic tests passed locally. No live semantic provider or Discovery route verified. Similarity supplies candidate recall only. |
| [Product bridge](../../backend/app/domain/services/ffo_bridge.py) | Product attributes and curated mappings yield concept candidates, mapping quality, provenance and version. Legacy `canonical_ids` include compatibility projections. | Bridge tests passed. Strict classification must consume typed qualification and matching item evidence. Existing product paths alone give no full nine-template coverage. |
| [Reasoning use case](../../backend/app/application/reasoning.py) · `ReasonFashionQuery` | Requests published-only retrieval, rechecks publication/rankability, filters local evidence dependencies and supplies versioned evidence to a typed reasoner. | Reasoning adapter tests passed offline. A valid evidence reference does not establish entailment. F10 can compose reviewed education deterministically without invoking this reasoner. |
| [Hairstyle](../../backend/app/application/hairstyle_consumer.py) and [grooming](../../backend/app/application/grooming_consumer.py) · `evaluate_hairstyle_internal`, `evaluate_grooming_internal` | Exact reference, structured appearance inputs and policy reach bounded evaluation and trace. [Grooming access](../../backend/app/data/ffo/grooming_access.py) provides domain-specific projections. | Hairstyle profile tests passed. Consumer boundaries were source-inspected. Draft profile construction and personal feasibility remain gated, and legacy catalogue records do not imply public FFO coverage. |
| [Aesthetic adapters](../../backend/app/application/aesthetic_guidance.py) · `evaluate_discovery`, `evaluate_complete_look`; [practical adapters](../../backend/app/application/occasion_practical_guidance.py) · `evaluate_discovery_item`, `evaluate_complete_look` | Typed items and contextual evidence feed K12/K13 findings and projections for Discovery, Stylist and other application surfaces. Adapters can use separately authorized event, wardrobe and profile data. | Source-inspected. Existing naming, internal findings and projections supply reuse candidates. Public claim authority and all-template mounting remain unverified. |
| [Complete Looks](../../backend/app/application/complete_looks.py) · `AssembleCompleteLooks`; [personalization](../../backend/app/application/personalization_evaluation.py) · `evaluate_personalization_internal` | Apparel assembly and scoped personalized findings serve existing application purposes. F03 Full Look admission requires separately verified whole-appearance roles. | Source-inspected. Entity release, required non-apparel roles and F08 composition still need verification. |

### 3. Knowledge program checkpoint

| Workstream | Highest locally evidenced stage | F10 dependency |
| --- | --- | --- |
| KE0–KE4 | Inventory, gap analysis, Master Excel contract, source and review standards, importer verification. KE4 handoff establishes validation and controlled draft ingestion workflow. | Use the established review pipeline for real coverage gaps. [KE4 handoff](../validation/knowledge_expansion/ke4/KE4_2_PILOT_EXECUTION_HANDOFF.md) |
| KP1–KP6 | Representative pilot batches progressed from research to isolated draft staging and consumption evaluation where authorized. Early evaluations reported no demonstrated finding change. KP6 closes shared foundation scope. | Keep research, validation, staging and evidence of actual evaluator use distinct. [KP6 closure](../validation/knowledge_expansion/pilot/kp6/KP6_FINAL_SHARED_FOUNDATION_CLOSURE.md) |
| KE5 and GG2 | Authorized technical closure. Sixteen historical staged hashes and a selected overlay of 15 unique drafts are documented. Overlay has 448 claims and preserves public projection. A10 applicability and Caesar B-C3 retain review flags. Evaluator consumption was undemonstrated. | Face effects require qualification and separate approval for customer use. [KE5 closure](../validation/knowledge_expansion/ke5/KE5_FINAL_CLOSURE_REPORT.md) · [Global operating standard](../validation/global_governance/FANSIVIBE_GLOBAL_OPERATING_STANDARD.md) |
| KE6 and GG3 | KE6.1 reconciled 22 authoritative hairstyle identities. R01 researched eight short-style updates and produced a no-write diagnostic. R02 handoff supersedes the older R01 status text for R02, with eight proposed draft updates, nine no-ops and zero errors. Caesar is held against competing attachment. R02 reports R03 unstarted. Protected fixture operation and launcher work do not establish live operator/bootstrap, signed scope or real staging activation. | K7 construction and upkeep evidence remain subject to domain review, governed staging and separate publication. [R01 handoff](../validation/knowledge_expansion/ke6/KE6_R01_INGESTION_HANDOFF.md) · [R02 handoff](../validation/knowledge_expansion/ke6/KE6_R02_INGESTION_HANDOFF.md) |
| Grooming and facial hair | K8 draft styles and general-care research are present in the authoritative files. No published grooming terms were observed in the local FFO corpus. Existing operational looks serve a different authority. | Publication of professional claims, routine evidence and exact product labels follow existing owners. [Grooming projection](../../backend/app/data/ffo/grooming_access.py) |

The checkpoint reflects repository artifacts. Live operator readiness, production corpus contents and mounted customer exposure were outside the local verification.

### 4. Published, reviewed and draft coverage

The validated local snapshot had **489 documents, 431 structured claim attachments and 28 schemas**. Corpus content digest `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`. Counts cover the file-backed corpus only.

| Lifecycle | Terms | Aliases | Relationships | Rules | Claim attachments |
| --- | ---: | ---: | ---: | ---: | ---: |
| Published | 54 | 10 | 1 | 1 | 0 |
| Reviewed | 0 | 0 | 8 | 1 | 0 |
| Draft | 168 | 1 | 53 | 192 | 431 |
| Deprecated | 0 | 0 | 0 | 0 | 0 |

Published terms by actual `entity_kind` are color 6, textile 6, aesthetic 6, material 6, garment 6, silhouette 5, pattern 4, culture 3, footwear 3, accessory 3, fit 3, bag 2 and jewelry 1. Draft terms are grooming 38, hair 22, occasion 22, garment_construction 15, garment 13, aesthetic 12, color 12, silhouette 8, textile 6, climate 6, pattern 5, fit 5 and material 4. Published terms contain definitions and structured payloads even though there are zero published claim attachments. D04 must identify which existing payloads can substantiate particular rendered statements. The only public canonical edge observed is `denim MADE_FROM cotton`. The published `rule-fitted-wide-balanced` is rankable and candidate evidence for scoped coordination. Its payload records a condition and effect. Rankability and publication provide no proof the ensemble satisfies it.

| Area | Existing structure and coverage | Public retrieval and remaining evidence |
| --- | --- | --- |
| K6–K7 face and Hair | Face effects and hairstyle feasibility research, hair schema, structured hairstyle families and regional construction profiles, conditions and evidence references in drafts. | French Crop matches `hair-french-crop` internally; public probe returned unknown. No published hair terms. Need released construction, applicable maintenance/feasibility clauses and precise exact-reference associations. |
| K8 Beard and Grooming | Grooming schema, typed contour and general-care drafts and conditional knowledge. | Short Boxed Beard and Clean-Shaven resolve internally only. Gentle Cleanser probe returned unknown in both indices. Approved routine roles and exact product labels require independent entity evidence. |
| K9–K13 Outfits and Full Looks | Published colour, aesthetic and silhouette vocabulary, bounded published composition rule, draft colour, layering and contextual rules. Structured occasion and climate drafts with conditional context. | Minimalist resolves publicly. Interview resolves internally only. Composition, palette scope, essential appearance roles, dress context and released exact relationship evidence are separate gates. |
| K10 Clothing | Garment, fit, textile, pattern, material and silhouette vocabulary, construction schema and drafts, denim–cotton canonical edge. | Oxford Shirt and Cotton resolve publicly. General definitions and concept relations do not supply exact percentage, construction, care label or personal physical fit. |
| K10/K11 Footwear | Footwear schema and three published footwear terms, plus shared construction and material vocabulary. | Loafers resolves publicly. Unscoped Oxford and Derby probes returned unknown. Need released subtype/crosswalk evidence, closure, size system and exact variant evidence. |
| K6/K11/K12 Accessories | Published accessory, bag and jewelry terms, subtype schemas and draft contextual guidance. | Leather Briefcase resolves publicly. Need subtype-specific construction and exact physical dimensions. Eyewear visual proportion conditions and physical fit have separate evidence. |
| K14 trends | Observation schemas and separate trend access/consumer contracts. | No trend terms in the snapshot counts. Current public observations and relevance explanations require their own qualified evidence and D03 checks. |

Local structure, publication, canonical projection and selected offline retrieval were exercised. Published status applies per record, while applicability and customer claim eligibility depend on its use and evidence. Mounted retrieval and customer composition remain future acceptance targets for each area.

### 5. Authority, mapping and applicability

| Claim | Permitted authority and scope |
| --- | --- |
| Exact identity and characteristics | Released entity record and verified field-level fact, including its version and relevant variant. F09 media can show verified visible features and views. Hidden construction, measurements and material composition need their own proof. |
| Definition and education | Eligible canonical definition, reviewed wording or eligible supported FFO fact. An exact or approved equivalent mapping qualifies the subject. Merchant language can supply a candidate term; independent verification establishes a strict classification. |
| Conditional guidance | Eligible rule, pinned dependencies, matching subject and evidence of required conditions. A professional statement about a family cannot establish the exact reference's fade, finish or formula. |
| Editorial explanation | Released composition, exact verified component facts/roles and approved interpretation or applicable rule. One garment cannot establish whole-outfit colour, silhouette, climate or occasion. |
| Relationship | Typed, versioned assertion with qualified endpoints, role and direction. Variation, similarity, compatibility, product type and exact identity retain distinct semantics. |
| Manufacturer and commerce | Verified maker label, regional formula/instructions and exact product or variant. Current offer proves scoped price, currency, availability and seller. Generic guidance and verified maker instructions use distinct labels. |
| Personal or wardrobe conclusion | Scoped opt-in, authorized profile/wardrobe facts and Decision Intelligence evaluation. Similarity, an image, a trait inferred from browsing or a general rule gives no assessed outcome. |

Use `exact` and approved `equivalent` results for strict predicates once the entity fact, kind, scope and lifecycle agree. Use rough/approximate, broader, narrower and related matches only for expressly allowed recall and labeled alternatives. Ambiguous mappings require scope refinement or disambiguation and have no strict membership. Unknown concepts leave independent facts intact. An unpublished concept is unavailable on the public path even if internal diagnostics can explain why. Resolve common labels with entity kind and target scope to avoid collisions such as shirt and shoe terminology.

Evaluate a rule against subject kind and family, verified composition/construction and fields, context and relationships, versions, audience and purpose. Use personal inputs only in the authorized flow. Record each condition and status before composing a conclusion.

| Status | Functional result |
| --- | --- |
| Satisfied | Emit the qualified conclusion only when every required condition and dependency is eligible in the same snapshot. |
| Not satisfied | Omit positive conclusion. A negative requires its own approved semantics and evidence. |
| Unknown | Omit application to this reference. A separately eligible general conditional explanation may still identify its prerequisite. |
| Inapplicable | Skip the rule and its fields, such as beard growth for explicitly clean-shaven. |
| Conflicting | Withhold the disputed conclusion and preserve independent claims. |
| Unavailable | Preserve separately current exact facts; qualify or omit the affected section and retry access when appropriate. |
| Withdrawn | Remove dependent assertions and actions, invalidate affected projections, and rerun essential admission if applicable. |

These seven condition outcomes are the proposed Discovery contract. Existing domain evaluators are reusable only within their verified input, purpose and output boundaries. `when` in a rule reference records a condition expression; execution evidence must establish the outcome separately. Unknown is distinct from false, and unsupported absence is never inferred from omission.

### 6. Retrieval, composition and provenance

1. Resolve the exact released F03 entity, requested version and F08 template. Verify entity admission, subtype and required dependencies under one release snapshot.
2. Select the approved section and its allowed claim scopes. Read verified entity fields and relationship pins before interpreting FFO.
3. Resolve canonical IDs by expected kind with the customer projection and existing resolver. Separate strict mappings from candidate recall.
4. Retrieve relevant permitted definitions, facts, claims, rules and edges by identity and purpose. Check publication, approval, source versions, policy applicability, scope and current dependency state independently of ranking.
5. Evaluate conditions, record missing/conflicting inputs and retain only qualified statements. Evaluate relationships against both current endpoints.
6. Compose each section in the approved order from reviewed copy, deterministic subject/field templates and approved conditional wording. Join clauses only when evidence supports the combined conclusion. Use short customer language and documented caveats. Project existing reasoning output only after the same claim checks. F10 requires no runtime generation.
7. Return approved content with per-statement internal trace and supported, partial, unavailable or withdrawn disposition. Recheck active snapshot and entity/request identity at response delivery and action invocation so delayed responses cannot restore old claims.

**Existing trace fields.** Resolver records provide canonical ID, mapping kind, document/rule/relationship IDs and revisions, claim ID and support/review state, local source status/revision and locator, limitations, purpose, customer/explanation eligibility, reason and snapshot digest. A rule reference can supply `when`. A trace can indicate evaluator consumption. Source locators and private evaluation context remain internal.

**Proposed claim binding.** Store or return logical exact entity ID/version and variant scope, section and wording/composer version, claim identity or approved assertion reference, canonical ID and mapping qualification, all supporting entity fact and evidence pins, rule version, evaluated condition outcomes, required dependency pins and release/withdrawal decision. Also retain authority, applicable source version, limitations, request generation and retrieval disposition. Use only public, useful evidence attribution in customer copy. Private profile data, wardrobe inventory, internal reviewer material and raw trace remain protected.

**Failure and version policy.** Draft, reviewed, deprecated and published are the four corpus statuses. Validation, research, staging and isolated inspection are workflow/use distinctions. Qualitative receipts and digest binding govern use; withdrawal/revocation and runtime unavailability are functional outcomes, not additional corpus status values. A superseded or withdrawn version cannot substitute through alias/legacy lookup. Conflicting authoritative claims of equal scope are withheld pending review. A newer record wins only when an authority explicitly supersedes the old version for the same field/scope. Label general care as general, preserve unknown formula fields and possible facts elsewhere, and surface unavailable only where useful. When eligibility cannot be established, fail closed for dependent claims and essential admission.

**Delivery design for D05.** Reuse a validated versioned index and existing purpose-aware resolver. A pre-approved projection gives predictable reads but requires reliable invalidation. A versioned cache can amortize joins but must validate the active release/dependency generation and scope before serving. On-demand resolution supports sparse or contextual requests but should reuse the indexed snapshot and bound work by template, entity and section. Use a common eligibility and mapping contract in any combination. No full-corpus reload per customer request or separate Discovery ontology is needed.

**Change propagation.** Optional withdrawal removes dependent card attributes, facets, gallery captions, recommendations and detail clauses while preserving valid base identity. Required classification withdrawal reruns F03 admission across listing, detail and targets. Removed relationships invalidate membership if essential, alternatives, checklist items and related links. A canonical successor requires a reviewed rebind. Save preserves exact identity and may show unavailable; it cannot resurrect withdrawn content. Refresh open views on the supported freshness signal and recheck barber, recreation, commerce and Stylist inputs before use. An in-flight response must match the current view and eligible dependency generation.

**Personal boundary.** Discovery can explain general starting length, achieved shape, care and trade-offs anonymously. AI Stylist owns explicit handoff and contextual conversation. Module 2 manages authorized observations and missing/uncertain data. Module 4 owns personally achievable results, comparative suitability and action planning. Pass exact public entity and requested goal, resolve private context in the authorized session, and report when individual evidence is missing. Grooming education carries no clinical efficacy or medical suitability conclusions.

### 7. Eight-category knowledge requirements and nine-template section matrix

Grooming has two templates. The nine template matrices retain the F08 section names and order. The section cells give the customer purpose, exact facts, conditional knowledge and disposition. The family and release notes apply to every row in that template, subject to its purpose. Public facts use the §4 inventory and existing resolver where a term qualifies. Draft knowledge identifies coverage gaps. Eligible facts and rules for an exact reference still need a released association. E is verified exact entity evidence, C approved composition, K approved applicable knowledge, V approved visual, R released relationship, M exact maker or offer authority, U authorized personal context, W authorized wardrobe and S the exact save identity. General education is the default. U/W rows use opt-in flows. [F08 authorities](F08_CATEGORY_SPECIFIC_DETAIL_INTELLIGENCE_SPECIFICATION.md) · [D01.3 details](../design/d01-3-discovery-details/README.md)

#### Hair

**Knowledge families.** K7 hair and K6 face effects. **Release requirement.** Released family/variation, construction and upkeep evidence. Use verified exact fields; draft-only concepts contribute no customer text.

Approved sequence: visual and family → title/essential grid → About → optional suitability → Know your hairstyle → variations → Get this haircut → similar styles and save/barber actions. [Rendered Hair](../design/d01-3-discovery-details/screens/french-crop.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Gallery, family and identity | Identify the exact represented cut (**Gate E+V** where visual proof is required). FFO K7 family terms or verified equivalent mappings support classification. A front/side label requires exact angle proof; use approved separate reference captions otherwise. |
| Top length; sides and back | Describe the achieved cut (**Core E, K7 applies only by verified construction**). Top region and stage (e.g. dry rendered state), side/back method and distinct taper/fade evidence. Required starting reach is not achieved cut length. Unknown cut dimensions use supported bands or unavailable; no fabricated measurements or “low fade” from crop family. |
| Styling finish; direction | Describe achieved finish and documented regional styling direction (**Core E**), e.g. matte and forward. Natural hair texture and represented texture are separate inputs; neither proves the finish or personal suitability. Omit unsupported finish explanation; explain unknown in the approved grid. |
| About this style | Give the cut's documented defining shape and arrangement (**Core E+K**). Use general family contrast only where mapping qualifies. Legacy description can seed review, not transcribe old fit/score copy into verified claims. |
| Optional suitability | Show why a check might help, or provide the licensed capability entry (**Conditional U+K**). General references remain readable for guest/no profile; provide no confirmed outcome without evidence. |
| Hair requirements; styling and maintenance; things to consider | Explain general starting length/location, relevant natural texture/density or growth direction, upkeep and contextual trade-offs (**Optional K7+E**). Apply approved construction/feasibility rules to documented item facts; qualify conditions and missing prerequisites. Split factual upkeep from styling suggestions and limit claims to known conditions. |
| Style variations; similar hairs | Compare genuine alternatives (**Optional R+E**). Use verified variation vs similarity edges and exact target versions; a case with neither shows no invented equivalents. |
| Get this haircut; barber reference; Save | Convey a grounded reference/consultation brief (**Conditional E+V+K; S**). Require enough verified identity, construction and appropriate media to safely represent intent. Missing exact measurements yields general consultation copy only where approved. F15 owns execution. |

#### Outfit

**Knowledge families.** K9 colour, K10 clothing, K11 composition, K12 aesthetics, K13 context. **Release requirement.** Verified component roles, palette, fabric/layers, proportions and supported setting. Retain substantiated component facts and evaluate coordination against the whole ensemble.

Approved sequence: gallery and essential grid → About → palette and breakdown → rationale → wardrobe entry → outfit knowledge → variations and similar outfits → actions. [Rendered Outfit](../design/d01-3-discovery-details/screens/effortless.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Editorial identity; worn, flat-lay and detail references | Recognize the coordinated combination (**Gate E+C with qualifying V**). Link only shots proven to show this combination as alternate views; label an editorial interpretation where applicable. Optional angles can be absent. |
| Aesthetic; formality; season/climate; silhouette | Describe the coordinated outfit (**Core C+K9–K13**). Substantiate aesthetics/formality with component composition and setting, climate with fabrics/layers/context and silhouette with overall proportions. One garment's fit/material or a retailer tag is insufficient. Leave unknown rows neutral. |
| About; visual colour palette | Explain the outfit idea and documented overall palette and roles (**Core E+C**, **Optional palette C**). Use approved swatches from verified component colour/roles, distinguish key vs accent and label creative visual approximations. One beige garment does not establish neutral palette. |
| Visual outfit breakdown | Explain exact component roles and required/optional status (**Gate C+R** for essential roles). Show required stable targets and independently verified visuals. Display a missing optional accessory as absent/unavailable without inventing a substitute; fail the exact outfit promise if a required role is unresolved. |
| Why this combination works | Explain coherent colour, silhouette, role, layering and documented formality (**Optional C+K9/K11/K12/K13**). Supported subsets can render with a contextual claim. Do not infer comfort, skin-tone fit or personal success from palette. |
| Wardrobe matching | Compare required roles with authorized exact owned IDs, compatible substitutes and missing pieces (**Conditional W+R**). Similar product or garment does not prove ownership. Without authorization keep outfit education and approved opt-in entry. |
| Occasion; fit and proportions; fabric/season; styling/layering | Help customers adapt the ensemble (**Optional C+K10/K11/K13**). Distinguish garment facts from whole-outfit meaning and verified proportions from guidance. Suppress unknown fabric or dress-code claims. |
| Outfit variations; component variations; similar outfits | Compare genuine alternatives (**Optional R**). An alternate layer or substitute is an explicitly typed edge and does not replace original essential components. No hidden commercial linkage. |
| Save; outfit checklist; recreation/matching | Preserve the reference and prepare action (**Conditional C+R+S; W only for owned matching**). Copy released role list and approved notes. Unknown costs remain unknown. F16/F17 own matching/recreation; no automatic purchase or wardrobe write. |

#### Beard

**Knowledge families.** K8 grooming and K6 face effects. **Release requirement.** Released style, achieved contour and condition-specific maintenance. Keep achieved reference facts; restrict growth to general qualified guidance or an opt-in assessment.

Approved sequence: gallery and essential grid → About → contour → optional growth → named beard knowledge → variations and related styles → Save and Trimming reference. [Rendered Beard](../design/d01-3-discovery-details/screens/boxed-beard.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Identity/family and available gallery | Identify the exact beard or explicit clean-shaven reference (**Gate E+V** when qualifying media is required). FFO K8 terms can inform classification; typed style and exact view still require entity proof. |
| Length; coverage; shape; finish; About | Describe the achieved state and verified boundary geometry (**Core E+K8**). Achieved length/coverage do not prove natural density or customer growth. For clean-shaven use explicitly classified absence where applicable, rather than unknown/zero inferred from a photo or positive growth fields. |
| Understanding the shape | Illustrative cheek line, beard shape/jaw and neckline (**Optional E+K8+V**). General diagram labelled illustrative, no personalized cutting guide. Suppress for clean-shaven when not applicable, and omit unsupported exact contour marks. |
| Optional growth compatibility | Offer evaluation only through scoped personal context (**Conditional U+K**). Unconfirmed regional growth, density or achievable length remains undetermined. For clean-shaven, skip irrelevant beard-growth checks. |
| Growth requirements; trimming/maintenance; cheek line and neckline; things to consider | Document category-appropriate general prerequisites, upkeep and boundary considerations (**Optional K8+E**). Require rule conditions and verified style characteristics. Unknown growth feasibility must be explicit; do not emit positive growth/trimming instructions for a clean-shaven reference without an independently applicable approved shave action. |
| Variations; related styles; trimming reference; Save | Use correct family comparison edges (**Optional R**), exact admission and qualified construction/media for trimming (**Conditional E+V+K; S**). Show availability honestly where reference can't support execution. F15 owns barber/trimming execution integration. |

#### Grooming routine

**Knowledge families.** K8 general grooming. **Release requirement.** Released routine and ordered role/step links, approved cadence and precautions. Show released steps; withhold execution if an essential step or instruction is unavailable.

Approved sequence: routine identity, purpose/cadence and step count → About → ordered step breakdown → routine knowledge → optional personalization and Save. [Rendered Morning Skin Care](../design/d01-3-discovery-details/screens/morning-care.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Identity/care domain, purpose, cadence, step count and hero | Identify an actual routine (**Gate E+C** for purpose and verified ordered steps). Derive count from all approved active steps; show cadence when supported. Approve hero media/representation separately (**V**); a bottle may illustrate the type, not exact product usage. |
| About and ordered routine breakdown | Explain each step's purpose and order (**Gate C** for essential steps and roles). Step can link an approved product type or verified product (**Optional R+E/M** unless essential to the published routine). Wrong type, missing essential step, or required unresolved relationship fails the offered routine definition. No product link can mean “use generic category” if approved. |
| Who this routine is for; How to use | Describe general audience/ordinary use and document approved directions and caveats (**Optional K8+C, M for exact label**). No diagnosis, personal medical assessment or claims of effectiveness from routine intent. |
| Product selection; precautions | Describe suitable product categories and applicable safety/label limitations (**K+C**; **M** for exact instructions). Show only reviewed constraints. If instructions/precautions are essential to the action and unknown, disable execution entry; retain safe general education if valid. |
| Related references, optional personal guidance and Save routine | Show admitted typed related content (**Optional R**), opt-in guidance without pre-decision (**Conditional U+K; S**). Unavailable personal service does not block routine details. |

#### Grooming product and product-type

**Knowledge families.** K8 general grooming. **Release requirement.** Released type and exact regional manufacturer evidence where applicable. Show type-level purpose/usage; suppress formula, exact directions and offers without product evidence.

Approved sequence: exact identity and type/purpose → About → product knowledge → related routines → Save and optional guidance. See the distinct generic cleanser example. [Rendered product type](../design/d01-3-discovery-details/screens/gentle-cleanser.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Generic type vs actual product; type, purpose, visual and facts | Establish which object is being explained (**Gate E**, exact product/variant identity **M**; appropriate **V**). Type examples stay illustrative. Do not label a generic depiction with an invented brand or formulation. |
| About and supported ingredients | Describe type/product purpose at its real scope (**Core E+K**). Ingredients presence/absence, concentration and exclusions need exact regional formula or verified label version (**Optional M**); missing or partial list cannot prove absence, even for a verified product. Generic types omit formula or explain unavailable evidence. |
| Appropriate usage and precautions | Give scoped general instructions only when backed by applicable approved guidance (**Optional K**), and exact directions only from **M**. Unsupported directions, manufacturer-specific effects or personal medical fit are withheld. |
| Related routines | Show approved role/use relations to independently eligible routines (**Optional R**). Similar type ancestry doesn't prove inclusion in a specific routine. |
| Optional guidance, Save and eligible commercial action | Independent exploration and conditional next action (**U+K, S, M** respectively). Generic type has no price, stock, seller or purchase action. Exact product can stay visible if an offer expires; suppress ineligible quote/action. |

#### Full Look

**Knowledge families.** K11 composition, K12 aesthetics, K13 occasion. **Release requirement.** Released context, required outfit and non-apparel appearance roles. Keep outfit under its own identity if whole-appearance admission fails.

Approved sequence: whole appearance and occasion grid → About → visual appearance roles → rationale → preparation → alternative complete looks → optional personalization and Save. [Rendered Full Look](../design/d01-3-discovery-details/screens/interview-ready.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Identity and primary visual | Establish exact complete appearance (**Gate E+C+R and required V**). F03 requires a coordinated outfit and independently resolved essential non-apparel appearance role. A generated apparel assembly is a different identity; it may support a documented apparel component after qualification. |
| Occasion, aesthetic, formality, climate; About | Describe the complete appearance for the stated setting (**Core C+K12/K13**; climate unavailable when unsubstantiated). Whole-look evidence includes context, situation and component roles. Outfit alone cannot support complete preparation, climate or job/venue suitability. |
| Visual appearance breakdown | Give exact typed links for hair, beard or explicit clean-shaven, grooming, outfit, footwear and accessories where applicable (**Gate C+R** for required roles, **Optional R+V** for optional roles). Mark required/optional explicitly and cannot swap a nearby look silently. Essential missing non-apparel role blocks Full Look admission. |
| Why it works; preparation checklist | Explain coordinated roles and verifiable setting trade-offs (**Optional C+K11–K13**), and approved preparation with exact dependencies. If optional prep is unknown, avoid promising completeness; unavailable essential checklist detail withholds its execution action. |
| Alternative complete looks; personalization; Save | Use released complete-appearance targets (**Optional R**). Profile-dependent fit belongs in/through authorized optional **U+K** service. Save exact stable Full Look (**S**). No implied commerce for component photos. |

#### Clothing

**Knowledge families.** K9 colour, K10 clothing, K11 coordination, K13 occasion. **Release requirement.** Released garment subtype and documented fit/construction, matching care label for exact instructions. Use general care wording only where applicable; unknown exact composition stays unknown.

Approved sequence: qualifying gallery and essential grid → About → visual styling examples and matching pieces → practical knowledge → similar garments and actions. [Rendered Clothing](../design/d01-3-discovery-details/screens/oxford-shirt.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Garment or exact product; product/on-model/detail views | Resolve reference or commercial type correctly (**Gate E+V**, exact variant identity **M** where claimed). Do not treat a model/example as a verified view of an offer's variant without association. |
| Garment type, fit, material, colour; About | Explain actual garment silhouette and properties (**Core E; K10 for general vocabulary, M when verified item facts**). Fit describes garment cut and ease, not customer fit. A generic cotton association does not prove fibre percentage/composition. |
| Visual styling examples; compatible pieces | Show actual linked outfits and substantiated coordination (**Optional R+C+V**), distinguish documented outfit membership from conditional pairing. Missing images may use honest fallback if the relation still has meaning. |
| Fit/silhouette; fabric/construction; occasion/season; care | Explain garment details from reviewed sources (**Optional E+K9/K10/K11/K13**, exact maker care **M**). Label general fabric care and test manufacturer instructions against matching garment/variant. Unknown care label cannot be inferred from cotton blend or image. |
| Similar garments; Save; Find similar products; commerce | Exact relations/approved similarity (**R**) and eligible product/offer proof (**M**), Save **S**. Opening a related product is explicit. No availability, price or size from a generic garment reference. |

#### Footwear

**Knowledge families.** K10 construction, K11 footwear, K13 occasion. **Release requirement.** Released subtype and closure/construction, verified variant size/material/care. Keep supported material/closures without upgrading to an unverified subtype or asserting fit.

Approved sequence: gallery and type/material/formality/closure → About → style with and matching pieces → practical knowledge → similar footwear and actions. [Rendered Footwear](../design/d01-3-discovery-details/screens/brown-loafers.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Exact footwear identity and gallery | Match style or exact product/variant and qualifying views (**Gate E+V; M for commerce**). Indicate whether imagery is exact or a coordination example. |
| Type, material, formality, closure; About | Explain actual construction and context (**Core E+K10/K11**, M for known exact materials). Verify classification rather than accept seller's loose label. Lacing alone does not prove Oxford; photo cannot establish universal comfort. |
| Visual outfit coordination; occasions and formality | Link real outfit/component relations and approved contextual pairing (**Optional R+C+K11/K13**). Formality needs documented context, not an unconditional dress code promise. |
| Fit and sizing; materials and construction; care | Separate general style/fit and construction from verified size system, dimensions, variant, region and label instructions (**Optional K/E; M for exact**). Omit unknown dimensions, avoid promising personal fit or cross-size equivalence, disclose care as general where applicable. |
| Similar footwear; Save and verified product options | Related item is its own ID (**R**). Offer uses current eligible same product/variant, currency, availability and freshness (**M**). Different variant prices cannot replace selected variant price. Save exact reference/product (**S**). |

#### Accessories

**Knowledge families.** K11 accessories, K12 aesthetics, K6 facial visual effects. **Release requirement.** Released subtype-specific facts for watches, eyewear, jewellery, bags, belts and headwear. Apply only subtype-specific guidance; unknown measurements and personal fit remain unresolved.

Approved sequence: gallery and subtype grid → About → visual styling examples → practical knowledge → related accessories and actions. [Rendered Accessories](../design/d01-3-discovery-details/screens/leather-watch.png)

| Approved section / fields | Purpose, evidence and disposition |
| --- | --- |
| Identity, exact subtype and views | Identify exact published watch/eyewear/bag/etc. (**Gate E+V** where visual evidence required). Exact product, worn and detail views are separately associated; use representative caption if needed. |
| Essential subtype facts and About | A watch may have display type, strap material, dial/case and aesthetic; eyewear frame type, shape, material and verified dimensions; a bag construction, material, carrying style and dimensions/capacity (**Core E+K11**, **M** for exact dimensions/label). Only subtype-applicable facts, with unknown optional fields suppressed or explicitly unavailable. |
| Visual styling examples; styling and coordination | Show released exact links or reviewed supported coordination (**Optional R+C+K11/K12**). Matching imagery or same-colour items alone cannot prove compatibility. |
| Size and proportions; material and construction; care | Give scoped general proportions, substantiated materials/care and exact dimensions only where verified (**Optional K/E/M**). Unknown bridge measurements or bag capacity remain unknown; general proportion guidance is not confirmed personal fit. |
| Related accessories, Save, commercial action | Use independently admitted related targets and exact seller/variant/offer evidence if commercial (**R/M**, **S** for save). Type/reference remains distinguishable from a verified offer. |

### 8. Shared consumers and integration gaps

| Function | F10 contribution |
| --- | --- |
| [F02](F02_TRENDING_AND_FOR_YOU_SPECIFICATION.md) | Supply qualified relevance facts and evidence-bearing explanation inputs after admission. Ranking signals cannot approve claims; market observations retain K14 authority. |
| [F03](F03_CATEGORY_RETRIEVAL_SPECIFICATION.md) | Supply typed canonical classification and required dependency eligibility for the shared exact-entity read layer. |
| [F04](F04_COLLECTION_INTELLIGENCE_SPECIFICATION.md) | Reuse typed membership predicates and require released rule or composition evidence before counts and ranking. |
| [F05](F05_NATURAL_LANGUAGE_SEARCH_SPECIFICATION.md) | Share scoped IDs, typed aliases and recall distinctions. Strict user constraints require verified exact predicates. |
| [F06](F06_ADVANCED_FILTER_INTELLIGENCE_SPECIFICATION.md) | Evaluate verified field/variant facts with common qualification and snapshot. Missing evidence cannot establish an explicit exclusion. |
| [F07](F07_CARD_INTERACTION_SPECIFICATION.md) | Supply verified concise summary labels and preserve exact detail navigation and save identity. |
| [F08](F08_CATEGORY_SPECIFIC_DETAIL_INTELLIGENCE_SPECIFICATION.md) | Compose reviewed claims into the fixed approved sections and restrict actions to eligible dependencies. |
| [F09](F09_VISUAL_REPRESENTATION_AND_GALLERY_SPECIFICATION.md) | Bind caption/classification claims to approved visual associations and independently verified construction where needed. |
| F11–F12 | Provide versioned typed relationships for alternatives. Saved and revisited references retain exact identity and recheck release against the eventual continuity contract. |
| F13–F14 | Supply released entity and relevant general evidence for opt-in personal relevance and contextual Stylist handoff. |
| F15–F19 | Share qualified construction, wardrobe role, recreation and commercial evidence for barber/trimming, matching, recreation and product actions. Their execution, authority and transaction contracts remain downstream. |
| F20–F23 | Supply traceable claims, availability and coherent version behavior for downstream specifications. Use the eventual feature contracts for surface responsibilities. F01 still needs standalone documentation before D02 closure. |

| Classification | Minimum work and owner |
| --- | --- |
| REUSE | FFO taxonomy, typed canonical mapping, customer canonical projection, domain accessors, resolver reference/trace types, commercial and editorial authorities, Decision Intelligence and isolation controls. D05 selects existing integration seams. |
| IMPROVE | Validate purpose and evidence at each rendered assertion, including rule conditions, strict mapping, dependency lifecycle and wording. D04 defines eligible statements; D05 connects qualifications. |
| CONNECT | Bind published entity versions and facts to eligible concepts and typed relationships. Feed shared F02–F09 reads from equivalent predicates and snapshot semantics. D05 owns wiring; D03 verifies all mounted entry points. |
| BUILD | Section assembly, dependency and release trace, current-version checks and failure/withdrawal propagation where existing paths lack them. Reuse F08 and existing resolvers. D05 owns implementation design. |
| UNVERIFIED | Mounted nine-template composition, cross-surface predicate parity, stale-cache handling, governance around real staging and live released inventory. D03 verifies serving; program operators verify live staging separately. |
| DEFER | Research, new approved claim sets and domain publication through KE/K6–K14 owners and D04; optional semantic services, personalized judgments and infrastructure choices through their existing approval paths. |

### 9. Worked scenarios

The cases are proposed release fixtures using exact example keys or explicitly synthetic IDs. Every row uses the same personal boundary unless it explicitly describes opt-in: general education only, with no inferred customer context. The asserted and omitted content require a versioned entity, knowledge and source trace as in §6. A fallback row continues to use the indicated exact ID wherever it remains admitted.

| Case and customer intention / exact reference | Requested knowledge, available evidence and concept | Rule and eligibility | Supported / withheld customer output | Recovery and mounted acceptance |
| --- | --- | --- | --- | --- |
| 01 Identify style · fixture `hair:released-crop@1` | Approved exact family mapping and matching verified shape | Family definition eligible; no conditional rule needed | Family and exact shape / unrelated fades | Require evidence pins for both; title and About agree. |
| 02 Learn crop · `hair:textured-french-crop@1` | `hair-french-crop` draft, independent reference facts | Draft excluded; essential-classification gate applies | Independent facts if still admitted / draft definition | Show unavailable if that mapping is essential. Recheck approved rebind. Zero draft clauses. |
| 03 Check fade · `hair:textured-french-crop@2` | Released crop family fixture, finish verified, fade unknown | Fade classification evidence absent | Finish and family / low fade | Keep grid available with honest unknown. No low-fade filter membership. |
| 04 Learn upkeep · `hair:maintenance-crop@1` | Reviewed upkeep rule requires known starting length, absent | Unknown prerequisite; application withheld | General approved prerequisite if available / exact upkeep conclusion | Offer consultation or await verified fact. Trace unknown. |
| 05 Learn requirements anonymously · `hair:released-crop@1` | Released general family requirements | General conditions satisfied; no user context required | General starting region/length / customer feasibility | Keep detail available without sign-in or profile. |
| 06 Explain colour · `outfit:effortless-refinement@1` | Released mock palette with component colours/roles and scoped K9 coordination rule | Conditions satisfied in verified composition | Specific palette rationale / guaranteed flattery | Re-evaluate on a role or colour revision. Every sentence has supporting pins. |
| 07 Understand outfit · `outfit:single-garment-evidence@1` | Shirt verified cotton, whole-outfit climate absent | Whole-outfit conditions unknown | Shirt fact / climate and whole palette | Keep admitted ensemble and fetch missing composition evidence. |
| 08 Understand coverage · `beard:short-boxed-beard@1` | Released fixture with achieved cheek coverage; no personal growth data | General rule can describe prerequisites only | Achieved coverage / customer growth ability | Show optional Stylist entry. Require real scoped context before any evaluation. |
| 09 Explore clean-shaven · `beard:clean-shaven@1` | Released explicit absence, beard-growth rule available | Inapplicable | Clean-shaven state / growth and beard trimming | Hide irrelevant diagram and positive growth action. |
| 10 Learn steps · `routine:simple-morning-skin-care@1` | Released cleanse and moisturize role order, purpose, approved generic links | Exact routine eligible | Step order, count and purpose / invented product | Assert two active steps in order; rerun admission if either step is withdrawn. |
| 11 Learn cleanser · `type:gentle-cleanser@1` | Approved generic purpose; formula absent | Type guidance eligible | General purpose / ingredient, brand, exact directions or offer | Keep generic education and require exact variant before label/offer claims. |
| 12 Check label · `product:cleanser-a:region-1@1` | Manufacturer identity and partial directions for exact regional variant | Partial evidence | Verified instructions / invented frequency or product suitability | Withhold usage action if mandatory instruction missing. |
| 13 Prepare whole look · `full:interview-ready@1` | Approved exact outfit and required non-apparel roles, documented setting | Essential role links and applicable preparation qualified | Whole-look explanation and verified preparation / job outcome guarantee | Verify every required role resolves at current versions. |
| 14 Inspect generated assembly · `assembly:apparel-only@1` | Valid apparel roles only | Full Look inadmissible | Apparel assembly facts in appropriate surface / whole appearance | Preserve assembly identity; no Full Look card or substituted target. |
| 15 Check fabric · `clothing:relaxed-oxford-shirt@1` | Verified cotton classification, no complete blend label | Fabric class eligible | Cotton classification / percentage or purity | Add exact percentage only with verified matching label. |
| 16 Learn garment care · `clothing:relaxed-oxford-shirt@2` | Applicable general textile guidance; maker label unavailable | Education only | General care / manufacturer directive | Recheck variant label if obtained. Verify wording explicitly denotes general guidance. |
| 17 Identify shoe · `footwear:merchant-oxford@1` | Seller Oxford label and laces; closure construction missing | Strict subtype unqualified | Laces and any independently verified type / Oxford classification | Require construction proof; no strict Oxford facet match. |
| 18 Check watch · `accessory:leather-strap-watch@1` | Verified leather strap, unknown dimensions | Strap evidence eligible | Material / diameter or fit | Keep supported grid; dimensions upgrade only with verified measurement. |
| 19 Compare frames · `accessory:round-acetate-frames@1` | Frame shape verified, proportion inputs absent | Eyewear rule unknown | Shape and approved general caveat / specific proportion effect or personal fit | Re-evaluate with approved proportion evidence. |
| 20 Browse with approximate alias · `clothing:recall-item@1` | Approved rough alias to nearby canonical concept | Recall only | Qualified related suggestion / strict equality | Retain typed mapping; exact clause returns no strict match. |
| 21 Search exact type · `clothing:verified-oxford@1` | Verified garment kind and equivalent Oxford shirt ID | Exact predicate passes | Exact garment match / shoe or rough peer | Confirm same mapping across search, filter, collection and detail. |
| 22 Open collection · `outfit:layered-set@1` | Released item, withdrawn sole membership rule | Membership ineligible | Item via other valid entry / withdrawn membership | Remove from membership and count atomically for snapshot. |
| 23 Read optional guidance · `footwear:brown-penny-loafers@1` | Verified core facts, care rule temporarily unavailable | Core admitted | Material/type / unavailable care clause | Retry scoped dependency; page remains on same item. |
| 24 Reopen saved detail · `footwear:essential-type@1` | Essential classification revoked | Admission recheck fails | Exact unavailable state / old detail and actions | Hide from new results; saved ID only. |
| 25 Read composition · `clothing:conflicting-blend@1` | Two approved same-scope fibre statements, no authority supersession | Conflict | Independent verified fit / disputed blend | Send trace to evidence review; no newest-wins assumption. |
| 26 Revisit older cached view · `accessory:cached-watch@1` | Cached approved v1, current v2 withdraws strap assertion | Old dependency stale | Current identity and qualified facts / v1 strap claim | Check active snapshot before serving; stale response discarded. |
| 27 Request personal suitability · `hair:released-crop@1` | Exact cut and applicable rule, opt-in present, regional observations missing | Individual condition unknown | General requirements and missing personal observation / confident outcome | Send scoped context to AI Stylist and let Decision Intelligence abstain. |
| 28 Copy barber reference · `hair:partial-barber-cut@1` | Approved identity, unverified side/back construction | Action gate fails | Verified visual and consultation context if approved / actionable technical instructions | Withhold cutting brief until required evidence is verified. |
| 29 Open during outage · `outfit:effortless-refinement@1` | Independently current composition; rule service unavailable | Optional rule cannot be validated | Released facts / unsupported rationale | Retry safely; show unavailable detail if essential gates cannot be verified. |
| 30 Knowledge changes while detail open · `full:interview-ready@1` | Version changes and removes preparation dependency mid-request | New snapshot governs | Current supported roles / obsolete checklist and action | Refresh current view, discard stale response, recheck eligibility when action invoked. |

### 10. Acceptance test matrix

The fixture inputs, exact entity/knowledge identities, evidence and qualification are specified by scenario number. For each row the future mounted assertion must compare rendered output and omission, trace and downstream state. The observation column specifies the additional signal to collect. Existing local tests exercise underlying contracts. These mounted cases remain pending.

| Acceptance dimension | Fixture cases | Required mounted observation | Existing local evidence |
| --- | --- | --- | --- |
| Nine approved templates and no layout redesign | §7, 01, 06, 08, 10–11, 13, 15, 17–18 | Each exact ID selects one template, section order matches D01.3 and required/optional absence disposition is independent of personal context. | Existing D01.3 captures and F08 baseline reviewed as documentary evidence. |
| Verified resolver and projection semantics | 01–03, 20–21 | Compare served labels and trace with versioned canonical output, including scope of aliases and exclusions from strict predicates. | Corpus, bridge and resolver suites plus canonical probes. |
| Draft, research, bare published term and related identity containment | 02–03, 11, 17, 20 | Direct link, search, cards and details yield no unpublished clause, unsupported exact attributes or promoted related IDs. | Resolver and corpus tests, approval and staged fixture tests. |
| Independent exact facts and general education | 03, 05, 07–09, 15–16 | Drive no-profile and guest flows and inspect independent evidence pins. Ensure general statements remain available. | Corpus/evidence tests and source inspection. |
| Applicability and uncertainty | 04, 08–09, 19, 25, 27 | Trace unknown, inapplicable and conflict; verify no positive conclusion and consult scoped individual path only in 27. | Resolver tests and verified profile structures. Domain condition and mounted behavior pending. |
| Whole composition and manufacturer scope | 06–07, 10–17 | Verify role join, total order, material precision and variant-specific formula/directions; exact actions withheld when mandatory facts are missing. | Evidence content and bridge tests cover primitives. |
| Lifecycle, versioning and recovery | 22–26, 29–30 | Revisions and dependency pins remain coherent; compare current and stale rendered claims, saved exact targets, search joins and in-flight responses after revocation. | Corpus, receipt and fixture tests cover eligibility and withdrawal primitives. |
| Cross-surface consistency and action gates | 21–24, 27–30 | Compare exact IDs and same-release counts across search, filters and collections; verify barber and Stylist handoff gates. | Offline typed mapping evidence and F03–F09 prior verification. |
| Governed reuse | 02, 22, 26 and source review | Confirm customer path uses existing eligible projection and resolver semantics, closure includes source/release pins, no writes and no live provider requirement. | Approval receipts, fixture policy, resolver and lexical suites. Check delivery selection in D05. |

**Executed verification.** An isolated, 55-second-bounded pytest selection (project venv, no conftest/cache, dotenv disabled, loopback placeholder DB URL) passed **246 tests in 30.83 seconds**. Modules were `test_knowledge_resolver.py` and `test_ffo_{corpus,retrieval,semantic,bridge,approval_receipts,evidence_content,reasoning_adapter,hairstyle_profiles,eligible_fixture}.py`. A read-only local corpus/index probe produced §4. No production database, provider, staging or mounted Discovery check was executed.

### 11. Knowledge quality and customer success

Measure the first baseline on a version-pinned, reviewed set covering all nine templates, competing aliases, supported/partial/unknown states, guest and opt-in paths, and lifecycle changes. Evaluate by template and authority. D04's reviewed reference outcomes are the judgment standard. D03 runs the mounted cases and records denominators, fixture versions and repeatable observations. Set production targets after measuring the baseline.

| Measure | Measurement |
| --- | --- |
| Claim accuracy and trace coverage | Compare distinct rendered assertions with reviewed expected scope and supporting evidence. Report correct/rendered and complete trace/rendered, plus unsupported/rendered by authority and severity. |
| Canonical and applicability accuracy | Score approved exact mappings and false strict positives against labeled entity pairs; score condition outcomes over satisfied, false, unknown, conflicting, unavailable, withdrawn and inapplicable. |
| Draft/revoked leakage | Count leaked assertions, edge/collection admissions and returned actions per lifecycle probe, including open views and saved re-entry. Expected acceptance is zero for the scripted fixtures. |
| Understanding | Ask customers to identify defining features, explain one general requirement and distinguish two alternatives. Record correct answers, unsupported inferences and understanding of unresolved personal fit. |
| Next-action success | Measure proportion selecting an eligible next action given the available evidence, including choosing consultation or deferring when requirements are unknown. |
| Performance and resilience | Measure cold and warm p50/p95 retrieval and time to first eligible detail by category. Inject an unavailable optional dependency and measure verified detail recovery, valid content preserved and stale clauses suppressed. |

D03 owns mounted verification, including deprecated legacy exact lookup, cross-surface consistency, version races and privacy. D04 owns canonical associations, claim and wording approval, reference and rule evidence, and missing coverage decisions with existing knowledge program owners. D05 owns projection/connector design, invalidation, release generation and online latency. KE5/KE6 staging, review, activation and publication remain separate program decisions. F11 can consume the resulting relationship contract when started.
