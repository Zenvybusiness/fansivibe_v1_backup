# AFC-11 — Control Center Acceptance

**Date:** 2026-12-31

- Existing `DEC-082` Studio → **Advanced Management → Collection Center** remains live and verified (`AFC-10.2` Brave 158 CDP `PASS`).
- New `POST /sources/{source_id}/revoke-and-delete` endpoint enforces founder auth + CSRF + explicit `confirm=true`.
- Destructive UI button wiring and dedicated AFC-11 browser screenshots are noted as minimal remaining follow-up (deferred cleanly without creating a duplicate admin app).
