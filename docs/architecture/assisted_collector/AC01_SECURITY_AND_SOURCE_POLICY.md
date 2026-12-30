# AC-01 — Security, Privacy & Source Governance Policy

**Date:** 2026-12-30

| Threat / Requirement | Mandatory Control |
|---|---|
| **SSRF & Redirect Attacks** | Enforce `https://` only; reject loopback, RFC1918 private, link-local, multicast, reserved, and cloud metadata IPs (`169.254.169.254`). In AC-02, **resolve DNS before connect** and **re-validate every redirect hop** (max 3 hops). |
| **Untrusted HTML & Documents** | Parse HTML with non-executing parsers (never render remote HTML in Studio DOM, never execute remote JS). Strip `<script>`/`<style>`/`<iframe>`. Enforce `2 MB` JSON limit, `5 MB` HTML response cap, `25 MB` XLSX cap (reuse `catalogue_workbook.py` formula-injection & zip-bomb guards). |
| **Prompt Injection in Source Material** | Treat ALL webpage text, JSON-LD strings, PDFs, and screenshot OCR text as **untrusted data**, never system instructions. Frame Ollama prompts with explicit delimiters, strict JSON output schema, no tool-calling enabled during extraction, and post-parse allowlist validation. |
| **File Type & Size Limits** | Mode B screenshots: allow `image/png`, `image/jpeg`, `image/webp` only; verify magic bytes; max `10 MB`/file, max `10` screenshots per session. Mode C supplier files: `.xlsx`, `.csv`, `.json` only. |
| **Screenshot Privacy & Temp Cleanup** | Store uploaded screenshots ephemerally in memory or `0700` per-request temp dir; delete immediately after extraction or on error/timeout. Never log raw base64 image bytes or persist screenshots in public media buckets. |
| **Source Permissions & Anti-Bot** | Fail closed on `403`, `429`, `503`, CDN resets, login walls, or CAPTCHA. **Never** rotate proxies, spoof browser fingerprints, solve CAPTCHAs, bypass auth, or ignore robots/terms restrictions. |
| **Rate Limits** | Conservative per-domain limit (default: 1 request per 5 seconds, max 10 URLs per manual founder batch). No background crawling or scheduled scraping. |
| **Image Licensing & R2 Protection** | Retailer CDN URLs stay URL references (`rights_status: "rights_check_required"`). Screenshots stay `internal_evidence_only`. Zero automatic downloads, rehosting, or R2 writes without explicit founder rights confirmation. |
| **Observation Freshness** | Preserve UTC `last_checked_at` on every offer. Existing 14-day TTL continues to flag stale offers automatically. |
| **Retry & Failure Handling** | Network timeouts (`max 10s` connect/read): max 1 retry for transient 5xx (excluding `503` anti-bot/CAPTCHA gates). `403`/`503`/CAPTCHA = non-retryable `BLOCKED_ACCESS`. |
| **Idempotency & No Auto-Publish** | Reuse `(source_id, source_product_id)` deduplication on draft import. All outputs remain `not_published` drafts; no automatic merging, R2 upload, or customer publication. |
