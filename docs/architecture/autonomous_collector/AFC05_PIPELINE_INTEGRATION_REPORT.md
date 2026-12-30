# AFC-05 — Pipeline Integration Report (`AFC-02 → AFC-03 → AFC-04 → AFC-05`)

**Date:** 2026-12-30  
**Test:** `test_05_end_to_end_afc02_to_afc05_synthetic_pipeline` (**SYNTHETIC FIXTURES ONLY**).

- **Default unapproved AFC-04 handoff:** Properly blocked as **`RIGHTS_BLOCKED`**, `afc06_handoff_ready=False`, zero files written.
- **Authorized synthetic test assets (`5` shirts):** All `5/5` flowed end-to-end without manual intervention into isolated `tmp_path` storage (`VISUAL_READY`, `afc06_handoff_ready=True`, `live_r2_written=False`, `auto_publish_allowed=False`, original + WebP thumbnail created).
