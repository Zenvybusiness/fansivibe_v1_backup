# Customer Privacy & Legal Readiness Register (`FC-05F` / `FC-05G`)

Date: 2026-12-28 | **Legal Sign-Off (`FDR-11`): `PENDING`** | *Draft inventory only — NOT legal advice or compliance approval.*

## 1. Factual Data-Processing Inventory (Actual Implementation)

| Data Category | Purpose | Storage | Controls Verified Locally |
|---|---|---|---|
| Account & Auth (`email`, `display_name`, Argon2 password hash, session tokens) | Authentication & ownership | PostgreSQL (`users`, auth/session tables) | Register/login/logout, rate limits, `401` post-delete |
| Profile, Preferences & Mandatory Exclusions | Personalized styling & hard constraints | PostgreSQL (`user_profiles` / `preferences`) | Customer edit, export, mandatory exclusion enforcement |
| Wardrobe Items, Saved/Selected Looks, Wear Events | Outfit generation, history & Style Progress | PostgreSQL | Owner isolation (`404`), save/select/try/wear kept distinct (`DEC-061`) |
| Uploaded Outfit / Garment Photos | Scan My Outfit & wardrobe extraction | Local/dev storage (prod target: private R2, **blocked**) | Owner-scoped access, size/MIME limits, `DEC-054` boundaries |
| AI Prompts / Responses | Conversational & vision assistance | Local Ollama in dev/staging (`qwen3-vl:4b-instruct`); prod provider TBD | Prompt-injection refusal (`S6` PASS), no fabricated weather/prices |
| **NOT Collected in V1** | Location (live weather deferred), audio (`RECORD_AUDIO` removed), external VTON (`off`), social OAuth | N/A | Verified in `AndroidManifest.xml`, `DEC-071`, `DEC-072`, `DEC-077` |

## 2. Verified Technical Privacy Controls

- `GET /v1/users/me/export` → **`200` (`6,227 bytes`)** (`fc01r_perf_security.log`)
- `DELETE /v1/users/me` → **`204`**; subsequent `GET /v1/users/me` → **`401`** (`fc01r_perf_security.log`)
- Cross-user `GET /v1/looks/saved/{id}` & `DELETE /v1/wardrobe/items/{id}` → **`404`**

## 3. Missing Founder-Supplied Legal Information (Placeholders Required)

Before drafting final public Privacy Policy & Terms of Service, founder must supply:
- `[LEGAL_ENTITY_NAME]` & registered business address
- `[PRIVACY_CONTACT_EMAIL]` & `[SUPPORT_EMAIL]` / Grievance Officer (India DPDP Act 2023 if launching in India)
- `[TARGET_JURISDICTIONS]` & minimum user age (`13+` / `18+` per jurisdiction)
- `[PUBLIC_PRIVACY_POLICY_URL]` & `[PUBLIC_ACCOUNT_DELETION_URL]` (Play Store & App Store requirement)
- `[PROCESSOR_DPA_LIST]` (hosting, DB, Cloudflare R2, and final production AI provider)
