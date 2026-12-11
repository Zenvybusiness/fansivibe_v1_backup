# KE5 Remaining Blockers and Founder Decisions

Status: **Batch 02 is validated but not staged. No founder decision below is recorded as approved except K5-D14's limited first-batch scope.**

> **Governance correction (2026-12-10):** Accepted policy permits isolated technical draft staging before professional review. K5-D7 gates review, publication, and customer eligibility, not staging. The Batch 02 handoff's reviewer-check condition was a batch-local stricter gate, not accepted repository policy. Batch 02 remains unstaged because K5-D1 and a Batch 02-specific scope are absent. See `KE5_FINAL_FOUNDER_APPROVAL_REGISTER.md`.

## 1. Current blocker picture

Batch 02 (`KE5-A10`) is a single draft update to an existing hair rule. It is not a new face entity, schema expansion, suitability rule, visual asset, or identity. Its staging gate is nevertheless unmet:

1. K5-D1 linked-completion confirmation is absent.
2. K5-D14 approved the first KE5.2 batch only; it does not authorize Batch 02 or KE5.3.
3. Professional review (K5-D7) remains a later review/publication gate; it does not block isolated draft staging.

The candidate was therefore exercised only in memory. It is not ingested, reviewed, published, customer-eligible, or consumed.

## 2. Decision register

| ID | Decision | Blocks | Safe default if undecided | Smallest safe resolution |
|---|---|---|---|---|
| K5-D1 | Approve AD-1 linked-completion face route: face rows as attribute completions on existing KE6/KE7 records plus rule-condition refinements; no face entity | All linked face completions; Batch 02 staging; KP4 R1 approval | Collection-only; no face-related proposal | Record approval for descriptive, non-suitability rule text only; keep face entity/retrieval closed |
| K5-D2 | Decide RG-06 detail: fringe, growth direction, top/side/back zones, styling effort/products, eyewear frame/rim/bridge geometry | New payload paths; KE6/KE9C expansion | Claims/text only; no fields | Keep fields out; approve claim text only |
| K5-D3 | Approve anchor-beard reconciliation pattern and merged proposal | A04 anchor completion; anchor claims | Preserve old proposal; no new anchor proposal | Approve one merged proposal from `ca001a24e54c78b3` plus descriptive claims; keep B3-C7 held |
| K5-D4 | Confirm caesar/balbo reconciliation under the same pattern | A11 | Defer; no competing proposals | Reconcile A11 with staged Group B `4a47eb0c50985288`; keep B-C2/B-C5 held |
| K5-D5 | Decide whether a standalone face entity/retrieval is ever needed | Future standalone face queries | Keep linked completion; no entity | Keep AD-1 linked completion; revisit only with evidence |
| K5-D6 | Decide beard record-class split: style vs activity vs attribute | Beard coverage counts; future schema | `record_class` collection-only | Keep collection-only until schema owner decides |
| K5-D7 | Create professional reviewer register and define review capacity | Any review, publication, customer eligibility; not isolated draft staging | 0 reviewed claims; drafts only | Name an accountable reviewer, scope, and review receipt format; review only affected claims |
| K5-D8 | Approve visual rights policy and VisualManifest conversion | Any visual acquisition or display | No images collected, downloaded, or generated | Keep visuals deferred; no scraping/generation |
| K5-D9 | Confirm suitability/compatibility ownership with Module 4 D2 | Any face-shape "best" content; A14 | Exclude from Module 3; held claims stay held | Record Module 4 ownership; no suitability in Module 3 |
| K5-D10 | Confirm skin scope: visible appearance plus self-reported grooming comfort only; no health/medical/diagnosis/ethnicity | A08 skin collection | Collection-only appearance; no medical content | Record written boundary; keep A08 collection-only |
| K5-D11 | Decide validated observation protocol for proportions/symmetry, or keep collection-only | A02/A07 | Collection-only; no claims | Keep collection-only or approve a named protocol with pose/lighting caveats |
| K5-D12 | Resolve identity governance for `hair-long-layered`, `taupe`, `coastal_cool`, formulas (cycles 2+) | New identities, palette/formula proposals; A16 | Identity gate closed; no IDs minted | Keep gate closed; no IDs this cycle |
| K5-D13 | Decide policy for adding claims to already published records, e.g. `term-wayfarer-sunglasses` | Eyewear term claim enrichment | Leave published term reference-only; use draft rules | Keep published terms reference-only this cycle |
| K5-D14 | Approve Batch 02 scope (first KE5.2 batch already recorded as 7 assignments / 12 targets) | Batch 02 staging; KE5.3 if separately scoped | Do not start Batch 02 | Record a separate Batch 02 approval after K5-D1; K5-D7 is not a staging condition |

## 3. Decisions that block the remaining collection

### K5-D1 - linked-completion route

- **Problem:** The repository has draft face-adjacent knowledge but no approved route for linking it to existing records. A standalone face entity is not approved.
- **Blocker:** Batch 02 staging, any new face-linked proposal, and formal KP4 R1 approval.
- **Current representation:** Existing rule `when`/`effect` text and collection-only face descriptors; no face entity.
- **Options:** (a) approve AD-1 linked completion for descriptive rule text; (b) reject and keep collection-only; (c) defer.
- **Smallest safe solution:** Approve AD-1 only for descriptive, non-suitability rule text; keep face entity/retrieval closed and require review before any customer use.
- **Affected:** A10 and future face-linked proposals; A01/A06 remain collection-only.
- **Code/schema:** None for rule text. No new payload keys. A written mapping/approval record is required.
- **Module 4 impact:** Module 4 may later read rule conditions; it receives no face entity or suitability judgment.
- **Approval required:** Founders A + B / architecture.
- **Completes when:** A written decision exists and A10 can pass its staging gate; review still separately required.

### K5-D2 - RG-06 domain-attribute detail

- **Problem:** Fringe, growth direction, top/side/back zones, styling effort/products, and eyewear geometry have no approved payload representation.
- **Blocker:** Payload paths beyond claim text and future KE6/KE9C expansion.
- **Current representation:** Claims/text only; fields kept out.
- **Options:** (a) approve full schema detail; (b) approve claim text only; (c) defer.
- **Smallest safe solution:** Keep fields out; approve claim text only for this cycle.
- **Affected:** A08, A10, future hair/eyewear expansion.
- **Code/schema:** Full approval would require schema/transform work; the safe option requires none.
- **Module 4 impact:** No new attributes are available to Module 4.
- **Approval required:** Joint Module 3/4 schema/transform owner.
- **Completes when:** The field policy is recorded; this batch needs no schema change.

### K5-D3 - anchor reconciliation

- **Problem:** An old anchor-beard proposal exists in Batch 03 staging, but creating a competing proposal is forbidden and the merged pattern is unapproved.
- **Blocker:** A04 anchor completion and anchor claims.
- **Current representation:** Preserved proposal `ca001a24e54c78b3`, SHA-256 `d8c9a78a374e2e63d970b75d56270a5addb70bce646a5ef4f70458236731f4e9`; B3-C7 held.
- **Options:** (a) approve one merged proposal; (b) keep the old proposal and defer; (c) create a new competitor (reject).
- **Smallest safe solution:** Approve a single merged proposal from the existing payload plus descriptive claims, preserving B3-C7.
- **Affected:** A04, anchor, A13 overlap.
- **Code/schema:** None; content reconciliation only. Do not mint a new term.
- **Module 4 impact:** Descriptive jaw/cheek/neck relationships only; no suitability.
- **Approval required:** Founder A plus KE4 reconciliation.
- **Completes when:** One anchor proposal is authoritative and the old proposal is reconciled, not duplicated.

### K5-D4 - caesar/balbo reconciliation

- **Problem:** A11 claims already exist in staged KP5 Group B batch `4a47eb0c50985288`; a second proposal would conflict.
- **Blocker:** A11.
- **Current representation:** Existing Group B staged payload; B-C2/B-C5 held.
- **Options:** (a) reconcile A11 into the existing Group B payload; (b) defer; (c) create a competitor (reject).
- **Smallest safe solution:** Reconcile against the existing payload, retaining held suitability claims.
- **Affected:** A11; A10 does not touch it.
- **Code/schema:** None for text reconciliation.
- **Module 4 impact:** No suitability; descriptive relationships only.
- **Approval required:** Founder A plus Module 3.
- **Completes when:** One caesar/balbo proposal exists and the reconciliation is recorded.

## 4. Review, rights, suitability, privacy, protocol, and identity

### K5-D7 - reviewer register and capacity

- **Problem:** No named reviewer, credential scope, review receipt format, or capacity exists.
- **Blocker:** Any review, publication, or customer eligibility. It does **not** block isolated draft staging.
- **Current representation:** `review_status=not-reviewed`; drafts only; 0 reviewed claims.
- **Options:** (a) create a reviewer register and review scope; (b) keep drafts indefinitely.
- **Smallest safe solution:** Name one accountable reviewer and a bounded review format; review only affected claims; no publication yet.
- **Affected:** All staged drafts, including A10, at the review/publication stage.
- **Code/schema:** No schema change required; review artifacts only.
- **Module 4 impact:** No customer-facing knowledge until review.
- **Approval required:** Founders/governance.
- **Completes when:** A register and capacity decision exist; individual reviews still must occur.

### K5-D8 - visual rights and VisualManifest

- **Problem:** No approved rights policy or conversion path for visual assets.
- **Blocker:** A15 and any image collection/display.
- **Current representation:** `16_Visuals` only; no images collected, downloaded, or generated.
- **Options:** (a) approve rights policy and conversion; (b) keep visuals deferred.
- **Smallest safe solution:** Keep visuals deferred; no scraping, download, or generation.
- **Affected:** A15.
- **Code/schema:** VisualManifest conversion would be required only if approved.
- **Module 4 impact:** No visual evidence or display.
- **Approval required:** Founders/governance.
- **Completes when:** A written rights policy exists or A15 is formally deferred.

### K5-D9 - suitability ownership

- **Problem:** Face-shape "best" content sits between Module 3 knowledge and Module 4 decisions.
- **Blocker:** A14 and any suitability claim.
- **Current representation:** Held claims `B3-C7`, `B-C2`, `B-C5`; no Module 3 suitability rules.
- **Options:** (a) confirm Module 4 D2 ownership; (b) move suitability into Module 3 (reject for this cycle).
- **Smallest safe solution:** Record Module 4 ownership and exclude A14 from Module 3.
- **Affected:** A14; all held suitability claims.
- **Code/schema:** None in Module 3.
- **Module 4 impact:** Module 4 owns compatibility/ranking and must not expect a Module 3 "best face" rule.
- **Approval required:** Founders A + B.
- **Completes when:** Ownership is recorded and A14 is formally excluded.

### K5-D10 - skin privacy boundary

- **Problem:** Visible skin appearance could drift into medical, diagnostic, ethnicity, or sensitivity inference.
- **Blocker:** A08.
- **Current representation:** No skin collection; existing skin-comfort rule text only.
- **Options:** (a) approve appearance-only plus self-reported comfort; (b) keep A08 deferred.
- **Smallest safe solution:** Record the appearance-only boundary; collect no diagnosis, sensitivity, ethnicity, or medical content.
- **Affected:** A08.
- **Code/schema:** None; collection policy only.
- **Module 4 impact:** No medical or inferred skin health inputs.
- **Approval required:** Founders/privacy.
- **Completes when:** A written boundary exists and A08 can be collection-only.

### K5-D11 - proportions/symmetry observation protocol

- **Problem:** Proportions and symmetry depend on pose, lighting, lens, and landmark definition; no validated protocol exists.
- **Blocker:** A02/A07 claims.
- **Current representation:** Collection-only; no claims.
- **Options:** (a) approve a named protocol with caveats; (b) keep collection-only.
- **Smallest safe solution:** Keep collection-only and record that no proportion/symmetry claim will be made.
- **Affected:** A02/A07.
- **Code/schema:** None for collection-only.
- **Module 4 impact:** No automated proportion/symmetry judgment.
- **Approval required:** Architecture plus appearance reviewer.
- **Completes when:** The protocol is approved or collection-only deferral is recorded.

### K5-D12 - identity governance

- **Problem:** `hair-long-layered`, `taupe`, `coastal_cool`, and future formulas lack an approved identity/version process.
- **Blocker:** A16 and any new identity.
- **Current representation:** Identity gate closed; no IDs minted.
- **Options:** (a) approve governance now; (b) keep gate closed.
- **Smallest safe solution:** Keep the gate closed this cycle; A16 remains excluded and KE6 handles it separately.
- **Affected:** A16; future cycles.
- **Code/schema:** Any approval would require identity/schema governance; none now.
- **Module 4 impact:** No new canonical identity inputs.
- **Approval required:** Founders/governance.
- **Completes when:** A written governance decision exists; no ID is minted before it.

### K5-D13 - claims on published records

- **Problem:** Adding claims to already published terms could change their meaning without a reviewed draft path.
- **Blocker:** Eyewear term claim enrichment, e.g. `term-wayfarer-sunglasses`.
- **Current representation:** Published terms remain reference-only; new descriptive work uses draft rules.
- **Options:** (a) allow reviewed enrichment; (b) keep published terms frozen.
- **Smallest safe solution:** Keep published terms reference-only this cycle; use draft rules.
- **Affected:** Eyewear enrichment; not A10.
- **Code/schema:** None under the safe option.
- **Module 4 impact:** No new claims on published term references.
- **Approval required:** Governance/Module 3.
- **Completes when:** The policy is recorded.

### K5-D14 - batch approval scope

- **Problem:** The first KE5.2 batch was approved, but Batch 02 and any further batch are outside that scope.
- **Blocker:** Batch 02 staging; KE5.3.
- **Current representation:** First batch approval only (7 assignments / 12 targets).
- **Options:** (a) approve a new, explicitly scoped batch; (b) keep Batch 02 unstaged.
- **Smallest safe solution:** Record a separate Batch 02 approval after K5-D1; K5-D7 review remains a later gate, not a staging condition.
- **Affected:** A10, remaining collection.
- **Code/schema:** None.
- **Module 4 impact:** No effect until review/publication.
- **Approval required:** Founders.
- **Completes when:** Scope, target, and exclusions for the next batch are recorded.

## 5. Minimum founder decision sequence

1. **K5-D1:** approve or reject descriptive linked completion for rule text.
2. **K5-D14:** if A10 or any further collection is wanted, record a new batch scope.
3. **K5-D7:** name reviewer capacity and review format for later review; this is not a staging precondition.
4. **K5-D3 and K5-D4:** decide the two reconciliation paths; no new competing proposals.
5. **K5-D10 and K5-D11:** either approve boundaries/protocol or record collection-only deferral.
6. **K5-D8, K5-D9, K5-D12, K5-D13:** record deferrals/exclusions so they are not mistaken for missing collection.

## 6. What is not needed for KE5 technical closure

- A new face entity (K5-D5 can remain linked-completion).
- A beard record-class split (K5-D6 can remain collection-only).
- Visual assets (K5-D8 can remain deferred).
- New identities (K5-D12 gate stays closed).
- Suitability rules (A14 remains Module 4's).
- Published-term claim enrichment (K5-D13 can stay frozen).

## 7. No invented approvals

No decision in this document is marked approved except K5-D14's already-recorded first-batch scope. The Batch 02 candidate remains unstaged and unreviewed. K5-D7 does not block staging; it blocks review, publication, and customer eligibility.
