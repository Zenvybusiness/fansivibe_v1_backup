# DA-01 governed release checklist

**Prepared, not approved or released.** Use the existing FFO corpus, qualified K4 review and K6.3C1/K15.3 receipt verification. No parallel approval path; no automatic K8–K13 activation.

## Human decisions

- [ ] Qualified grooming/barber reviewer is registered under existing K4 controls; review each claim, condition, source locator and limitation, and all candidate facts.
- [ ] Resolve French Crop edge/side/back variants and texture/direction/length facts; resolve Short Boxed Beard cheek/jaw/chin coverage and whether moustache connection is invariant.
- [ ] Review all four views per candidate. Resolve the beard face-feature mismatch before any use under a faceless-mannequin requirement.
- [ ] Rights reviewer assesses source-tool terms and records separate usage decision by scope. AI disclosure is included in any approved customer display.
- [ ] Keep unsupported combined appearance, footwear pairing and K9–K13 work excluded.

## Exact existing FFO inputs

For each rule, use bundle `format_version: 1`, `doc_id`, current document `version`, the exact approved purpose, and `state: active`. Receipt schema v1 remains valid for `ranking` and `explanation`; schema v2 adds `conditional_guidance`. The receipt `usage_purpose` must equal its purpose. A v1 receipt declaring `conditional_guidance` is rejected. Current selected and dependency IDs/versions are in `DA01_SELECTED_LAUNCH_RULES.json`.

Each `ApprovalReceipt` needs:

1. `review`: `decision: approved`; digest from `corpus.qualitative_rule_digest(doc, by_id, release=False)`; claim bindings for every claim (`claim_id`, K4 reviewer, `reviewed_at`, qualification reference, approval event).
2. `usage`: `decision: approved`; same review digest; trusted usage approver, timestamp, exact purpose/scope, source bindings, approval event. The `usage_purpose` must match receipt purpose.
3. `release`: separate `decision: authorized`; release digest from `qualitative_rule_digest(..., release=True)`; trusted release authorizer, timestamp and event. Release authority must be separate from reviewer and usage approver.
4. Current `corpus_digest` binding and bundle attestation accepted by the production trust configuration.

The supported JSON bundle shape is `{format_version: 1, bundle_id, receipts: [...]}`. `load_receipt_bundle()` / `verify_receipt_bundle_data()` fail closed. Verified receipt purpose is carried into M3: ranking receipts can authorize ranking only when every claim satisfies `is_rankable`; explanation receipts can authorize explanation only and always return `rankable: false`; conditional-guidance receipts are explicitly marked conditional and remain ineligible to ordinary evaluator outputs. A receipt for one purpose cannot be reused for another. Candidate exclusion and alternative selection are not receipt purposes in this contract. Production `TrustAnchor` is currently absent. Do not create one here: existing governance owners must establish the approved reviewer/usage/release registers, repo protections and CI/artifact provenance, then provision the authorized trust root through their established controls. `sign_bundle_for_tests()` and test-only anchors are not production approval.

**K8/M3/M4 integration boundary:** optional conditional-guidance receipt resolution is now composed into the existing K8 response as an explanation sidecar and into the existing ephemeral hairstyle response after recommendation assembly. Conditional claims do not enter evaluation or ranking. The K8 admission provider and FFO receipt providers remain `None` in production; the current FFO corpus lacks the selected Short Boxed Beard rule records, and the French Crop term remains draft. These response paths therefore remain disabled for customers until real review, published knowledge, purpose-matched receipts, authorized trust configuration and release authorization exist. No gate is activated by this checklist.

**Important readiness limit:** `corpus.is_rankable()` requires all claims in a qualitative rule to have `support: supported`. Several selected rules include limited or unknown claims and therefore cannot rank as written, even after a reviewer signs the current scope. A content revision must be versioned, evidence-backed and reviewed again. The existing verifier rejects explanation-purpose receipts for ranking; do not route explanatory content into ranking.

Candidate terms (`term-hair-french-crop` v1 and `term-grooming-short-boxed-beard` v1) are draft structured records, not qualitative rule receipts. They require existing content review/versioning and publication controls. Receipts do not create candidate facts or authorize images.

## Acceptance before a release proposal

- [ ] Exact current candidate version and relevant facts resolve; unrelated domains remain unchanged.
- [ ] Unknown regional coverage, texture, direction, length, tools and routine remain unknown; explicit customer constraints remain respected.
- [ ] Descriptive/practical rules do not become hard constraints. Only verified current construction conflicts can conditionally block the exact requested version.
- [ ] No fabricated length, density threshold, maintenance duration, growth forecast, suitability score or availability claim.
- [ ] Alternatives are independently supported and evaluated; goatee/Van Dyke comparison explicitly notes removed cheek coverage; customer approves the tradeoff.
- [ ] Generated-image usage is rights-approved for the exact scope, clearly disclosed, and the face-feature mismatch is resolved for any faceless reference use.
- [ ] Existing targeted retrieval/eligibility/receipt/fail-closed suites pass on the exact reviewed corpus snapshot. Missing, untrusted, stale, test-only or digest-mismatched bundle remains rejected.
- [ ] After review, source usage, receipt verification and release authorization, connect only the approved receipt bundle through existing authorized DI. Confirm the selected knowledge is present and published before enabling the K8/hairstyle sidecars. K9–K14 remain untouched. This checklist does not activate a gate.

## Still pending

Professional review, content-specific usage decision, separate usage approval, separate release authorization, production trusted-bundle verification, candidate-term review/publication and authorized K8/hairstyle integration decisions. No receipt, trust anchor, publication, customer release, R2 write, Flutter edit, commit, push or deployment was made.
