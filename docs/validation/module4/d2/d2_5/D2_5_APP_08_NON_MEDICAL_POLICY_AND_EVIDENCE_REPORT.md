# D2.5 — APP-08 Non-Medical Policy and Evidence Report

## 1. APP-08 Scope & Fail-Closed Enforcement

- **Policy Status:** `APP-08` ("Non-medical skin & general grooming boundaries") remains **open/blocked** (`status: Blocked` in `D2_C1_POLICY_EVIDENCE_AND_AUTHORIZATION_DEPENDENCIES.csv`).
- **D2.5 Enforcement (`_evaluate_non_medical_boundary`):**
  - Any request containing medical, dermatological, allergy, sensitivity, or treatment terms (`PROHIBITED_MEDICAL_TERMS`) or `requested_medical_or_treatment=True` fails closed with `status=POLICY_BLOCKED`, `rule_id="policy:APP-08_medical_outside_scope"`, and `policy_blockers=("APP-08", "non_medical_boundary")`.
  - Real-mode skin evaluation fails closed on `non_medical_boundary` with `status=POLICY_BLOCKED`, `rule_id="policy:APP-08_unresolved"`, `policy_blockers=("APP-08",)`.
  - Isolated synthetic fixtures mark `non_medical_boundary` as `SUPPORTED_CONSTRAINT` (`is_synthetic=True`) while still blocking any medical/treatment query under `APP-08`.

## 2. Distinction of Evaluation States

D2.5 explicitly separates:
1. Personal information available (`SUPPORTED_FEASIBLE` on info dimensions).
2. Personal information reliably resolved (`confirmed_by_user`, `is_stale`, `has_conflict`, `confidence`).
3. Non-medical evaluation authorized (blocked under `APP-08` in real mode).
4. Medical interpretation outside scope (`POLICY_BLOCKED` with `non_medical_boundary`).
5. Supported fashion relationship available vs ineligible (`INELIGIBLE_KNOWLEDGE`) vs missing (`UNSUPPORTED_KNOWLEDGE`).
