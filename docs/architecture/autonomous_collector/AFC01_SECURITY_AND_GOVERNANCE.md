# AFC-01 — Security, Privacy & Governance Policy

**Date:** 2026-12-30

| Domain | Mandatory Control |
|---|---|
| **SSRF & Redirect Safety** | HTTPS only; reject loopback, RFC1918 private, link-local, reserved, multicast, and metadata IPs (`169.254.169.254`); resolve DNS prior to connect and re-validate every redirect hop (max `3`). |
| **Untrusted Content & HTML** | Non-executing HTML parser only; strip scripts/styles/iframes; never inject remote HTML into Admin Studio DOM; `5 MB` HTML cap, `2 MB` JSON cap, `25 MB` XLSX cap (reuse `catalogue_workbook.py` zip-bomb & formula guards). |
| **Prompt Injection & Untrusted AI** | All webpage text, JSON-LD, feeds, and screenshot OCR are **untrusted data**. Strict JSON output schema, zero tool-calling during extraction, quote-grounded post-validation; local AI output is always a *candidate observation* until validated/approved. |
| **File & Decompression Limits** | Mode B screenshots: PNG/JPEG/WebP magic-byte check, max `10 MB`/file, max `10`/session. Temp files in `0700` dir, deleted immediately after inference or on failure. |
| **Source Access & Anti-Bot** | Fail closed on `403`, `429`, `503`, CDN resets, login walls, CAPTCHAs. Zero proxy rotation, fingerprint spoofing, or ToS bypass. |
| **Image Licensing & R2** | Zero rehosting without explicit license. Screenshots tagged `internal_evidence_only` (blocked from customer UI/R2). Rights takedown overrides galleries immediately (`DEC-079`). |
| **Secrets & Data Minimization** | All credentials strictly outside Git (`~/.config/fansivibe/*.env`, `0600`). Never log secrets, session cookies, or raw image base64. No personal user data scraped. |
| **Auth, Publication & Audit** | Local HMAC-signed `founder` session + CSRF protection on all mutating endpoints. Mode 3 auto-publish stays disabled until founder approval. Every campaign, approval, match decision, unpublish, and takedown logs to `catalogue_audit_events`. |
| **Resource Exhaustion** | Max `1` concurrent Ollama vision call, bounded `num_ctx` (`4096–8192`), max `2` HTTP metadata workers, per-domain rate limit (`1 req / 5s`). |
| **Retention & Recovery** | Failed/expired temp payloads purged immediately; persistent DB backups via `pg_dump -Fc` + SHA-256 verification before schema upgrades. |
