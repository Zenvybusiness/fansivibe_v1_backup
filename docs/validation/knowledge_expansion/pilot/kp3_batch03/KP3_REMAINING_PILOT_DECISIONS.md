# Remaining Pilot Decisions (15 entries) — Consolidated Register

Every item: what is blocked, why, supported alternative, recommended resolution,
approval needed, schema change actually necessary?

## Identity/representation decisions (require founder approval)

**R1 · Face representation (PILOT-01/02/03)** — Blocked: no dedicated face entity; AD-1 pending. Why: personal observations belong to Module 2, general concepts to Module 3. Alternative today: linked completions on existing hair/grooming records (supported by importer). Recommendation: approve AD-1 linked-completion route; collect the three entries as completions; no face entity. Schema extension: only if linked completion proves insufficient.

**R2 · Longer hairstyle identity (PILOT-08)** — Blocked: no representative longer style canonical; new identity needs governance. Alternative: internal profile test via synthetic identity only. Recommendation: approve a new hair term (name + style/profile enum values existing in hair.schema) via collection + identity review. Schema change: no (hair schema supports).

**R3 · Color variant identity (PILOT-16)** — Blocked: identity TBD; alias collision risk. Alternative: complete existing 18 colors. Recommendation: approve one named variant after alias check. Schema change: no (color schema minimal).

**R4 · Palette identity (PILOT-15)** — Blocked: palette is rule payload (`rule-color-palette-vocabulary`), not entity. Alternative: update existing rule payload with a new named palette (AD-2 convention, supported by importer). Recommendation: approve palette name; ingest as rule-payload update. Schema change: no.

**R5 · Outfit formula identities (PILOT-28…32)** — Blocked: formula unit undefined; 5 entries are existing `rule-k11-*` docs. Alternative: extract formulas from `rule-k11-outfit-templates` payload (AD-3 precedent). Recommendation: approve formula naming convention and treat the 5 as rule updates/extractions. Schema change: no for payload convention; new record type only if approved later.

## Supported update paths (no identity decision; can proceed in a final batch)

**U1 · leather-belt (PILOT-25), canvas-tote (PILOT-27)** — supported accessory term updates (material/formality; canvas-tote is published). Note canvas-tote also has an alias doc `alias-tote-bag`; target the term, not the alias.

**U2 · classic (PILOT-33), grunge (PILOT-34)** — supported aesthetic term updates; characteristic-* fields remain RG-06 holds.

## Cross-cutting limitations
- Professional reviewer register absent (all batches).
- Visual rights policy unresolved (DEC-035 requirements).
- Evidence registry persistence (AD-6) and review metadata (AD-7) remain collection-side.
