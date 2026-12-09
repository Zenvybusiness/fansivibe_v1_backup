# D1.3 — Snapshot, Receipt Binding, and Lifecycle Isolation Report

## 1. Snapshot, Receipt, and Version Consistency

- **K15.3 Boundary Preserved:** `approval_receipts.py` (`verify_receipt_bundle_data`, `load_receipt_bundle`) and `knowledge_gates.py` (`resolve_verified_domain_gate`) remain unmodified. No production `TrustAnchor` or approval bundle is configured.
- **Confirmed Shared Contract Observation (Contained in Module 4):** In `approval_receipts.py`, `ApprovalReceipt.corpus_digest` is optional (`str | None = None`), and `ReceiptBundleResult` does not expose `corpus_digest` or `purpose` at bundle level. In `KnowledgeResolver`, Module 4 enforces strict snapshot/digest, document version, and usage-purpose binding:
  - `expected_corpus_digest` mismatch against `snapshot_digest` fails closed (`snapshot_digest_mismatch`).
  - `expected_doc_version` mismatch fails closed (`document_version_mismatch`).
  - `ReceiptDiagnostic` statuses `withdrawn`, `expired`, or `rejected` fail closed.
  - `purpose` mismatch fails closed (`usage_purpose_mismatch`).
  - `bundle.test_only=True` without `allow_test_only=True` fails closed (`test_only_receipt_outside_isolated_scope`).
- **Non-Authoritative Metadata:** `KnowledgeMetadataSnapshot` flags (`receipt_verified`, `customer_guidance_eligible`, `published_only_enforced=False`) are never trusted for eligibility; any attempt logs a warning in `KnowledgeResolutionResult.metadata_warnings`, and a mismatched `corpus_digest` forces receipt-backed authorization to fail closed.

## 2. KP3.1R Lifecycle Isolation & Five Staged Batches

- **View A (Authoritative Corpus):** 489 documents (66 published, 9 reviewed, 414 draft, 28 schemas, 431 claims); published digest `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083`, full digest `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`. Unchanged.
- **View B (Isolated Inspection):** Constructed in-memory only; `usage_purpose="internal_inspection"` with `isolated_inspection=True` allows inspection while keeping `customer_eligible=False`.
- **View C (Staged Drafts Non-Eligible):** All five staging batches (`932a938a4d95f755`, `de370fcf6137573a`, `ca001a24e54c78b3`, `5855f391319b9591`, `4a47eb0c50985288`) verified draft-only and customer-ineligible.
