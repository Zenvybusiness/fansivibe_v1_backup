# AFC-04 — Visual Handoff Contract (for AFC-05)

**Date:** 2026-12-30  
**Safety invariant:** AFC-04 performs **`0` image downloads** and **`0` live R2 writes**.

```json
{
  "source_url": "https://synth.example.com/img/sh-1.jpg",
  "source_id": "research_package",
  "candidate_id": "CAND-...",
  "variant_id": null,
  "intended_role": "primary",
  "rights_status": "rights_check_required",
  "allow_r2_upload": false
}
```
- AFC-05 may only fetch, hash (SHA-256), generate thumbnails, and store objects in `fansivibe-media-dev` once `rights_status == "approved_for_public"` and `allow_r2_upload == true`.
- Mode B screenshots are strictly tagged `internal_evidence_only` and excluded from customer media eligibility.
