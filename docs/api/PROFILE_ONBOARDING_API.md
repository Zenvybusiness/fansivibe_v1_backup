# Fansivibe — API Contract: Profile, Preferences & Onboarding

## G6 — Integrated owner profile lifecycle

A single versioned PATCH can combine supported manual appearance values, explicit style groups and practical constraints. A structured goal operation uses its own versioned PATCH. Each write returns the effective ProfileView. Flutter mirrors the accepted occasion list, including normalization and explicit empty values, and requires the accepted appearance response version to be at least the submitted version. The [field lifecycle and consumer matrix](../backend/DECISION_ENGINE_ARCHITECTURE.md#g6-field-lifecycle-and-consumer-matrix) maps collection and existing consumers by subject.

## G5 — Discovery evidence and preference review

Discovery product clicks are observational. Incoming Discovery event timestamps require a timezone, and retries retain the original occurrence and receipt times in the owner ledger. The existing suggestion endpoints use active authenticated favorites with current canonical catalog metadata. Products explicitly marked unavailable are excluded. Three distinct eligible products within 90 days are still required. Suggestion review and learning controls preserve G4 profile fields. Accepted preferences remain explicit when support expires, is reversed or becomes unavailable.

## G4 — Goal details, style identity and practical constraints

All fields are optional and owner-authored. Use an authenticated `PATCH /v1/users/me` with the current `expectedVersion`. A stale version returns 409. Omitted fields keep their saved values. An identical normalized update keeps the current version.

- `structuredGoalEdit.fields` accepts `desiredChanges`, `preserveCharacteristics` and `acceptableTradeoffs` on create or edit. Send the goal operation on its own with the version. The new values appear on each `structuredGoals` entry and use the existing goal ID, source, timestamps and removal lifecycle.
- `stylePreferences` accepts `preferredPatterns`, `dislikedPatterns`, `preferredGarmentCategories` and `excludedGarmentCategories`. Read supported IDs and labels in `stylePreferenceOptions`. Patterns use published FFO terms and categories use the FFO wardrobe item schema's canonical wardrobe IDs. Lists are capped at 64 entries and normalized by trimming, lowercasing, deduplicating and sorting. Unknown IDs and overlap between opposite groups return 422. Move a value by patching both groups together. Null or an empty list clears a group and reads back as an empty list.
- `practicalConstraints` accepts `appearanceBoundaries` and `practicalRestrictions`. Read both directly under `preferences`, independently of shopping budgets and recurring time values.
- Each new text field accepts up to 500 characters after trimming. Null or blank text clears the field. Cleared goal values read back as null and cleared practical text is absent from `preferences`.

Storage uses the existing owner-scoped JSONB preference record. The goal details live in `structured_goals`, selections in `explicit_style_preferences`, and the two notes in `appearance_boundaries` and `practical_restrictions`. Preferences exposes these edits in Structured goals, Style identity and Practical constraints. Existing request contracts cover occasion, events and shopping budget in their respective flows. Temporary activity, dress code, styling time and occasion budget require dedicated request semantics and remain open.

## G3 — Optional manual skin and body details

`ProfileView.styleProfile` adds optional manual skin descriptors `skinSurfaceAppearance` (`matte`, `balanced`, `shiny`, `mixed`, `other`), `skinVisibleTexture` (`mostly_smooth`, `visibly_textured`, `mixed`, `other`) and `skinToneEvenness` (`mostly_even`, `varied`, `other`). They are visible self-reports, independent of `skinTone` and `skinUndertone`, with no medical or complexion-scale inference.

It also adds optional manual centimetre measurements `neckCircumferenceCm`, `upperArmCircumferenceCm`, `thighCircumferenceCm`, `inseamCm`, `armLengthCm` and `torsoLengthCm`, plus optional descriptors `torsoLegProportion` (`relatively_longer_torso`, `balanced`, `relatively_longer_legs`, `other`), `shoulderSlope` (`relatively_level`, `moderately_sloped`, `noticeably_sloped`, `other`) and `usualPostureAppearance` (`mostly_upright`, `shoulders_forward`, `variable`, `other`). Measurements require finite positive numbers, use the existing self-reported centimetre evidence and have no new upper bound. Proportion and posture values are clothing-fit/appearance descriptors, not clinical assessments.

All fields use the E3A sparse `styleProfile` PATCH with `expectedVersion`: omission preserves, null clears the field and evidence, and identical normalized updates are no-ops. Unsupported values, booleans used as numbers, nonpositive/nonfinite measurements and stale versions return 422/409 as applicable. Existing skin/body review, ratios, clothing sizes and fit preferences are unchanged. The fields are manual-only, not image-extracted, and no recommendation consumer reads them. External persistence and editor checks remain under EXT-06/08; EXT-07/V3C retain extraction boundaries.

## G2 — Optional manual hair and beard coverage, growth and lengths

`ProfileView.styleProfile` adds seven optional current-appearance fields. `currentAppearanceOptions` supplies the value-to-label maps for the four descriptive fields: `hairCoveragePattern` (`even`, `front_less_dense`, `crown_less_dense`, `temples_less_dense`, `multiple_areas_less_dense`, `other`), `hairGrowthDirection` (`forward`, `backward`, `sideways`, `mixed`, `other`), `beardCoveragePattern` (`even`, `patchy`, `cheeks_less_dense`, `chin_less_dense`, `moustache_less_dense`, `other`) and `beardGrowthDirection` (`downward`, `sideways`, `mixed`, `other`). `cowlickPresent` is nullable boolean. `hairLengthCm` and `beardLengthCm` are optional manual centimetre values with finite positive limits of 300 and 150 respectively. On PATCH, omission preserves the stored value and null clears it to unknown. Boolean false remains an explicit value.

The fields use the E2A sparse `styleProfile` PATCH with `expectedVersion`: omission preserves, `null` clears, and an accepted identical submission preserves version and evidence. Entries carry user provenance, submission time, unknown confidence and no explicit confirmation. Measurement evidence records `measurement_method: "self_reported_cm"`. Booleans, nonpositive values, nonfinite values, unsupported choices and values above the limits return 422. Coverage describes visible appearance only; it is not overall density, a medical finding or a hair-loss diagnosis. Length categories remain independent and are not converted to measurements.

`beardPresent:false` now clears the seven current beard-specific fields atomically, including style, coverage, growth, length, density and colour. A non-null dependent beard value with false presence returns 422, Flutter asks for acknowledgement before clearing populated details; the server requires it for image-review acceptance, while a versioned manual PATCH uses the explicit false value. Desired beard style and unrelated appearance or preference data are preserved. These fields are not image-extracted and no recommendation scoring, filtering, prompt context or completion rule reads them. External persistence and editor checks remain under EXT-06/08; EXT-07/V3C retain the extraction boundary.

## G1 — Optional manual facial details

`ProfileView.styleProfile` adds four optional self-report fields: `foreheadHeightCategory` (`short`, `medium`, `tall`), `jawlineShape` (`rounded`, `angular`, `tapered`, `other`), `chinShape` (`rounded`, `pointed`, `square`, `other`) and `cheekboneProminence` (`low`, `moderate`, `high`). `currentAppearanceOptions` supplies their value-to-label maps. The existing `hairlineBoundaryShape` remains the single hairline field.

The fields use the E2A sparse `styleProfile` PATCH with `expectedVersion`: omission preserves, `null` clears, and an accepted identical submission preserves version and evidence. Entries carry user provenance, submission time, unknown confidence and no explicit confirmation. Unsupported values return 422. They are descriptive self-reports, not measurements, image observations, or changes to `facial_profile`. No scoring or recommendation consumer reads them. External persistence and editor checks remain under EXT-06/08.

## E7C — Learning controls

ProfileView includes `learningControls: {"enabled":true,"evidenceCutoffAt":null}` by default. `POST /v1/users/me/learning-controls` accepts `{"action":"disable","expectedVersion":7}` with `enable`, `disable`, `resetEvidence` or `resetDismissals`. Authenticated owner and expected version are required. The response is the accepted ProfileView. Cutoffs are server-owned UTC, exclusive, and apply to supported behavioral consumers, including the saved-look boost in `GET /v1/looks/for-you`. Reset preserves enabled state. Resetting dismissals is a separate action. Same-state toggles and empty dismissal resets are no-ops. Stale requests return 409 and invalid requests return 422.

Learning controls preserve explicit preferences and operational records. Removing a canonical positive choice through E5A protects that choice from later suggestion, independently of dismissal reset. Explicit empty groups retain their clear marker. Raw learning metadata is private. Old evidence, retries and delayed ingestions cannot cross a reset simply by being read or stored later.

## E7B — Reviewable preference suggestions

`GET /v1/users/me/preference-suggestions` returns an authenticated bounded list with `profileVersion`, `policyVersion` and `evidenceLimitReached`. Each item includes `id`, `group`, `value`, `label`, `distinctTargets`, `evidenceTypes`, `firstObservedAt`, `lastObservedAt` and `limitation`. Identity is stable per owner, canonical preferred group and value. The policy uses at least three distinct present catalog products with recorded active favorites within 90 days, up to the 500-transition read budget. Unattributed feedback is ineligible. Explicit choices, opposites and cleared groups take precedence.

`POST /v1/users/me/preference-suggestions/{id}/review` requires `{"action":"accept","expectedVersion":7}` or `dismiss`. The server reconstructs evidence under the owner profile transaction. Acceptance writes the selected E5A group. Dismissal is durable at `UserState.preferences.dismissed_style_suggestions` and leaves all explicit groups intact. A dismissal replay returns the current ProfileView without another write. Stale or unavailable reviews return 409, unrecognized or foreign IDs return 404, and invalid requests return 422. Successful responses return the normal ProfileView. Flutter refreshes on a conflict and requires the owner to act again.

## E7A — Behavioral evidence

The internal owner-scoped evidence reader projects existing Discovery events, recommendation feedback and retained saved looks. The ProfileView and its PATCH contract stay as documented. Profile hydration records no new behavioral event. The six explicit style preference groups remain authoritative in `UserState.preferences.explicit_style_preferences`, including explicit clears. Existing usage of preference, activity and learning endpoints continues under their current contracts.

Discovery events preserve their original client observation and server receipt times on replay. A queued telemetry retry applies only to the session that sent it. Recommendation feedback preserves its original row and timestamp for matching owner/key payloads, including concurrent duplicates. Feedback saved-look targets are validated against the authenticated owner. A feedback row can survive target removal with unknown attribution. Flutter ignores evidence acknowledgments from a previous session and clears behavioral mirrors at auth boundaries. No internal owner IDs or evidence rows are added to the Flutter API.

## E6C — Authenticated Stylist context

Authenticated text chat reads lifestyle and practical constraints from the current owner's durable profile on each turn. It renders the general shopping range once with declared or unknown currency, labels daily styling and weekly maintenance separately, and keeps qualitative maintenance together with existing preferences. An unset field remains unknown. A cleared lifestyle list remains empty. A zero amount or minute value remains explicit. This is server-side context for Stylist wording. No new profile or recommendation wire fields are required.

Flutter sends no populated durable preference mirror in authenticated text chat. Guest and offline context retain their existing boundaries. An account change discards the previous conversation and its pending responses. Existing current-occasion, event, weather, request INR cap, wardrobe and ranking behavior retain their contracts. No new collection field for situational activity, event dress requirements or request-local styling minutes.

## E6B — Financial and time constraints

Owner ProfileView projects `preferences.minBudget`, the existing `maxBudget`, `budgetCurrency`, `dailyStylingMinutes` and `weeklyMaintenanceMinutes`. `budgetCurrencyOptions` supplies the supported ISO 4217 codes and labels: INR (Indian rupee), USD (US dollar), EUR (Euro), GBP (British pound), CAD (Canadian dollar) and AUD (Australian dollar). Omission means unknown. There is one general shopping range, with no category or period semantics and no currency inference or conversion.

`PATCH /v1/users/me` accepts `{"expectedVersion":7,"practicalConstraints":{"minBudget":0,"maxBudget":125.5,"budgetCurrency":"USD","dailyStylingMinutes":0,"weeklyMaintenanceMinutes":75}}`. This sparse object accepts null for a specific clear. Both bounds accept finite numeric values from 0 to 1,000,000 inclusive, including fractions and zero. If both exist, minimum may equal but may not exceed maximum. Minimum requires a supported currency. Maximum alone may have unknown currency, including legacy values. Currency alone is valid. Clearing currency with a retained minimum is rejected. Adding or changing a non-null currency requires explicitly submitting each retained existing bound in the same request. The Flutter editor asks users to confirm the displayed amounts before resubmitting them. No exchange rates are applied.

Daily styling is integer minutes per day (0–1,440) for preparation. Recurring maintenance is integer minutes per week (0–10,080) for upkeep. Zero is an explicit limit. The existing qualitative maintenance preference remains independent. Structured writes use owner/version guards. The old top-level maxBudget PATCH remains compatible when the merged range is valid. All budget writes validate the merged state under the owner lock, including the legacy path. A stale version returns 409, invalid input returns 422, and identical normalized updates preserve version/timestamps.

The fields use owner UserState.preferences JSONB keys `min_budget`, `max_budget`, `budget_currency`, `daily_styling_minutes` and `weekly_maintenance_minutes`. They represent explicit user input, without separate per-field confidence or history. Existing comfort/dress, material exclusions, dislikes and fit records retain their respective contracts. The established Stylist maximum-budget context and Discovery’s independent request-level INR cap remain separate. Currency, minimum and timing values are displayed and stored for future policy work.

## E6A — Structured lifestyle and everyday requirements

Owner `ProfileView` exposes optional `preferences.lifestyle` (projected from `UserState.preferences.lifestyle`, omitted when unset) and top-level `lifestyleOptions`, a map from each choice field to `{canonicalId: humanLabel}`. These are owner-authored everyday descriptors and do not replace or translate into the FFO, occasion, fit or material taxonomies.

Fields under `preferences.lifestyle`:

- `dailyRoutine` (single canonical ID): `mostly_seated`, `mostly_standing`, `mixed`, `physically_active`, `variable`, `other`
- `workEnvironment` (canonical ID list): `office`, `remote`, `outdoor`, `customer_facing`, `industrial`, `education`, `variable`, `other`
- `regularActivities` (canonical ID list): `commuting`, `walking`, `exercise`, `outdoor_activities`, `social_events`, `travel`, `other`
- `comfortRequirements` (canonical ID list): `freedom_of_movement`, `breathable_clothing`, `lightweight_clothing`, `warmth`, `soft_fabrics`, `non_restrictive_fit`, `other`
- `dressRequirements` (canonical ID list): `casual`, `smart_casual`, `business_casual`, `business_formal`, `uniform_required`, `protective_clothing_required`, `modest_coverage`, `other`
- `lifestyleNote` (optional trimmed string, max 500 characters; blank or `null` clears)

`PATCH /v1/users/me` accepts one sparse `lifestyle` object with required `expectedVersion`:

```json
{
  "expectedVersion": 4,
  "lifestyle": {
    "dailyRoutine": "mixed",
    "workEnvironment": ["office", "remote"],
    "lifestyleNote": "Long days on my feet"
  }
}
```

Omitted fields keep their stored values. `null` clears a field: `dailyRoutine` and `lifestyleNote` remove their key when cleared, while collection fields store `[]` so an explicit clear stays distinguishable from an unset field. Collection values are trimmed, lower-cased (spaces/hyphens normalized to underscores), deduplicated and sorted. Unknown fields, wrong types, oversized notes (> 500 chars) and unsupported identifiers return `422` atomically without writing. Stale `expectedVersion` returns `409` with the existing stale-profile conflict. Identical normalized updates preserve `version` and row timestamp.

The write is owner-scoped and atomic with the existing guarded `UserState` write, preserving style profile, `stylePreferences`, occasions, maintenance, budget, goals, fits, settings and appearance evidence. No migration, parallel table, inference, attribute-history activation or consumer scoring is introduced in E6A.

## E5A — Explicit style preferences

Owner ProfileView exposes the optional object `preferences.stylePreferences` with six collections: `preferredAesthetics`, `dislikedAesthetics`, `preferredColors`, `dislikedColors`, `preferredMaterials` and `excludedMaterials`. Absent groups are omitted; an explicit clear is stored as an empty list. Preferred, disliked and excluded are distinct: an empty list means "nothing selected", never "dislike everything". Values are canonical identifiers, never free text. Colors and materials reuse the existing FFO `color` and `material` schemas; aesthetics reuse published aesthetic terms and the shared vibe identifiers already used by recommendation scoring.

ProfileView also exposes `stylePreferenceOptions`, a top-level map from each of the six field names to `{canonicalId: humanLabel}`. The client renders these labels and submits the canonical IDs, so no client-side taxonomy is required.

`PATCH /v1/users/me` accepts one sparse `stylePreferences` object with `expectedVersion`:

```json
{
  "expectedVersion": 7,
  "stylePreferences": {
    "preferredColors": ["black", "navy"],
    "excludedMaterials": ["suede"]
  }
}
```

Omitted groups keep their stored values. `[]` or `null` clears only the named group. Arrays are trimmed, lower-cased, deduplicated and sorted before storage; each patch field is bounded to 64 submitted items. Unknown fields, non-string or unsupported identifiers return 422. A value held in both sides of a pair (`preferred`/`disliked` or `preferred`/`excluded`) is rejected atomically with 422, but one update may move a value by clearing one side and setting the other. Stale `expectedVersion` returns 409 with the existing stale-profile conflict. An identical normalized update preserves version and row timestamp.

The write is owner-scoped and atomic with the existing guarded UserState write, stored under `preferences.explicit_style_preferences`. It preserves the style profile, legacy dislikes note, occasions, maintenance, budget, appearance goals, structured goals, fits, weather/settings and appearance evidence. There is no inference, fabricated confidence, provenance history or attribute-history activation: every value is user-selected. Other preference writes retain their prior version behavior. No migration, parallel table or second User Model is introduced.

## E5B — Consumer consumption of explicit style preferences

The six E5A groups are consumed through one shared read view, `ExplicitStylePreferences` in `app/domain/style_preferences.py`. It distinguishes three states per group: unknown (the key is absent), explicitly cleared (an empty tuple), and selected values (a tuple of canonical IDs). Consumers must not fall back to legacy or inferred values for a cleared group.

Authenticated consumers read the owner's authoritative `UserState`; guest requests never query user repositories and keep request/local-session values only. The AI Stylist server path resolves the six groups from `UserState.preferences` into `ProfilePreferences` (`preferredAesthetics`, `dislikedAesthetics`, `preferredColors`, `dislikedColors`, `preferredMaterials`, `excludedMaterials`) and overrides client-supplied preference values for authenticated turns. The prompt names each group from the server-side catalog labels; unknown values are omitted rather than echoed.

Discovery/Home personalization (`GET /v1/discovery/for-you`) already scores preferred colors, materials and aesthetics through its existing metadata-grounded terms, so E5A selections now feed those terms. Disliked and excluded groups are carried in the applied context but are **not** scored and are **not** hard filters: a product matching a disliked color or excluded material can still be returned. Enforcement policy for those groups remains unapproved.

Other consumers do not read explicit style preferences. Outfit/Today scoring keeps its existing occasion, palette, fit, ownership, feedback and weather inputs; Hairstyle, Beard, General Grooming, Skin/Body and facial geometry never read clothing color, material or aesthetic preferences; Style Journey reads its own records. Precedence and the field-level matrix are recorded in `docs/backend/DECISION_ENGINE_ARCHITECTURE.md`.

## E4 — Structured appearance goals

Owner ProfileView, including the auth-embedded profile, exposes optional `structuredGoals` (empty list when unset) and `structuredGoalSubjects` (category-to-allowed-subject vocabulary). The category determines permitted optional subject keys. Categories are `personal_style`, `hair`, `beard`, `skin_appearance`, `clothing_fit`, `wardrobe`, `occasion` and `other`. Subject keys reuse supported profile concepts and do not read, infer or change the subject's value.

Each record includes server-owned `goalId`, `createdAt`, `updatedAt` and `source: "user"`. The user supplies category and `desiredOutcome` and may supply `targetSubject`, `priority`, `targetDate` and `successCriteria`. Priority is `low`, `medium` or `high`. Status is `planned`, `in_progress`, `completed` or `paused`. New goals default to planned. All status transitions are user-controlled, including reopening. Completion records the user's assessment. Dates are ISO calendar dates and may be in the past. Required outcome text is trimmed and non-empty. Outcome and criteria each allow up to 500 Unicode code points after trimming. Blank optional criteria clear. There are at most 20 goals per owner.

`PATCH /v1/users/me` accepts one standalone `structuredGoalEdit` with `expectedVersion`:

```json
{
  "expectedVersion": 7,
  "structuredGoalEdit": {
    "action": "create",
    "fields": {"category": "hair", "targetSubject": "hairType", "desiredOutcome": "Find a low-maintenance cut"}
  }
}
```

Edit uses `{"action":"edit","goalId":"<server UUID>","fields":{...}}` with omitted fields preserved and explicit null clearing optional values. Remove uses `{"action":"remove","goalId":"<server UUID>"}`. There is no collection replacement operation. Category changes must keep or choose a valid subject or clear it in the same edit. A missing or other-owner goal returns 404. Stale versions return 409, requiring a fresh owner read and explicit retry. Invalid input returns 422. Identical normalized edits preserve version and timestamps. The existing guarded UserState write stores `preferences.structured_goals` and changes no unrelated preferences or appearance. No separate history, attestation or confidence fields.

In Preferences, **Manage structured goals** sits beside the existing **Appearance goals** note. The note remains independent as `preferences.appearance_goals`, and AI Stylist continues to use it under the existing contract. The new collection is available to future Decision Engine work. Precedence, automated learning or completion, revision history and ranking consumption remain outside E4.

### E4 external acceptance

Use the authorized disposable revision 0041 backend with history disabled. Record `python -m alembic current` before and after from `backend`. Run the deterministic preflight `python -m pytest -q -p no:cacheprovider tests/test_structured_goals.py tests/test_current_hair_beard.py tests/test_update_preferences.py tests/test_authenticated_assistant_authority.py -k 'not postgresql and not test_patch_persists_and_get_reflects_db and not test_patch_requires_auth_db'`. Prepare two owners. Seed owner A's free-text goal, budget zero, appearance evidence and an unrelated preference.

```powershell
# Supply $fansivibeBase, $ownerHeaders and $secondOwnerHeaders in the authorized runner.
$profileUrl = "$fansivibeBase/v1/users/me"
function Set-StructuredGoal($version, $edit, $headers) {
    $body = @{expectedVersion = $version; structuredGoalEdit = $edit} | ConvertTo-Json -Depth 6
    Invoke-RestMethod -Method Patch -Uri $profileUrl -Headers $headers -ContentType 'application/json' -Body $body
}
$initial = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
$first = Set-StructuredGoal $initial.version @{action = 'create'; fields = @{category = 'hair'; desiredOutcome = 'Find a low-maintenance cut'; priority = 'high'}} $ownerHeaders
$goalId = $first.structuredGoals[-1].goalId
$second = Set-StructuredGoal $first.version @{action = 'create'; fields = @{category = 'wardrobe'; desiredOutcome = 'Organize work outfits'}} $ownerHeaders
$edited = Set-StructuredGoal $second.version @{action = 'edit'; goalId = $goalId; fields = @{priority = $null; status = 'completed'}} $ownerHeaders
$same = Set-StructuredGoal $edited.version @{action = 'edit'; goalId = $goalId; fields = @{status = 'completed'}} $ownerHeaders
$removed = Set-StructuredGoal $same.version @{action = 'remove'; goalId = $goalId} $ownerHeaders
```

Expect independent goals with server IDs, preserved creation timestamp, explicit completion, identical version/timestamp for the no-op and individual removal. After restart verify durable state and the untouched legacy note, budget, appearance evidence and unrelated preferences. Repeat a previous version for 409 and use owner B's current version to edit owner A's ID for 404. Submit two creates concurrently at one version and expect one accepted operation and one conflict. EXT-06/08 repeat create, edit, reopen, remove, failed-save draft retention and conflict reload through the authenticated client/browser, and check that guest actions do not write goals. No migration or model inference is required.

## E3B.1 — Authenticated body appearance analysis

`POST /v1/analysis/body-appearance` accepts one multipart `image` and an optional `Idempotency-Key`. Returns 202 with `run_id`. The dedicated endpoint selects full-body analysis on the server. Invalid image payloads return 422. The owner polls `GET /v1/analysis/runs/{run_id}`. Completed snapshots identify `analysisKind: bodyAppearance`, provide `observationStatus` as `estimated` or `insufficient_evidence`, and include only available `bodyType` and `bodyShape` E3B evidence in `skinBodyObservations`. Provider failures are terminal failed runs with safe reasons. Missing and different-owner runs return 404. Estimates remain run-scoped and ProfileView retains its existing authority.

## E3B — Run-scoped skin and body estimates

Owner image run results and ephemeral image snapshots can carry an optional `skinBodyObservations` map with the E2B evidence shape and contract version `skin-body-vision-v1`. Missing estimates are omitted. Current face-mode paths can emit `skinTone` only with approved reference configuration and suitable evidence. `bodyType` and `bodyShape` require a separate trusted full-body capture mode that is currently adapter-only. E3B adds no ProfileView fields and never fills legacy `appearance.skinTone` or `appearance.bodyType` with these estimates. Existing clients can ignore the additive member.

## E3A — Versioned skin, body and contextual clothing updates

`PATCH /v1/users/me` uses the E2A version guard for E3A writes. The physical fields are optional `styleProfile` members, including the G3 skin, proportion, posture and additional measurement fields. Omit an attribute to preserve it, send null to clear it, or send its canonical value. Numeric fields require finite positive centimetres without a unit suffix or string coercion. No physiological limit or clamping is applied. ProfileView adds the read-only `bodyProportions` projection and returns physical evidence through `attributeEvidence`.

Top-level `clothingSizes` accepts sparse row edits with `category`, `sizeSystem`, `sizeLabel` and optional `brand`. Category uses `tops`, `bottoms`, `outerwear`, `footwear` or `accessories`. The supported systems are `alpha` (XXS through XXXL) and `us`, `uk`, `eu` (whole or decimal numeric labels as printed). These labels are stored as strings. They have no conversion semantics. The key combines category, system and normalized case-insensitive brand. Duplicate keys in one request are rejected. Null label deletes that key. Top-level null clears all size records. Read back the collection through `preferences.clothingSizes`.

Top-level `preferredFits` accepts sparse category keys and the existing FFO fit values `compression`, `fitted`, `regular`, `relaxed`, `loose` and `oversized`. Null removes the category choice, and top-level null clears all category choices. ProfileView exposes them as `preferences.preferredFitsByCategory`. They extend the preference boundary alongside the legacy global fit contract. Storage uses `preferences.clothing_sizes` and `preferences.preferred_fits_by_category`. Contextual writes reconcile under the same version guard as physical fields and preserve other preferences.

### E3A external acceptance

Use EXT-13's authorized disposable revision 0041 backend with history disabled. From `backend` run `python -m alembic current` before and after. The deterministic preflight is `python -m pytest -q -p no:cacheprovider tests/test_current_hair_beard.py tests/test_update_preferences.py tests/test_ephemeral_analysis.py tests/test_authenticated_grooming_repair.py` with the test database unset. Prepare two owners and give owner A face, hair and beard evidence, a goal, a budget of zero and a saved look.

```powershell
$profileUrl = "$fansivibeBase/v1/users/me"
$initial = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
$body = @{
    expectedVersion = $initial.version
    styleProfile = @{
        skinUndertone = 'neutral'; bodyShape = 'triangle'; heightCm = 175
        shoulderWidthCm = 42.5; chestCircumferenceCm = 96
        waistCircumferenceCm = 80; hipCircumferenceCm = 100
    }
    clothingSizes = @(@{category = 'tops'; sizeSystem = 'alpha'; sizeLabel = 'M'; brand = 'Sample'})
    preferredFits = @{tops = 'relaxed'}
}
$accepted = Invoke-RestMethod -Method Patch -Uri $profileUrl -Headers $ownerHeaders -ContentType 'application/json' -Body ($body | ConvertTo-Json -Depth 5)
$reloaded = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
```

Expect version increment, three ratios, user provenance for all seven fields, and unchanged unrelated data. Repeat at the new version for an identical version and evidence timestamp. Clear waist and expect both waist ratios to disappear. Remove the size with a null label and fit with `@{tops = $null}`. Submit a stale version for 409, nonnumeric centimetres and duplicate case-insensitive brand contexts for 422. Repeat GET after restart and under owner B. EXT-06/08 repeat via the Flutter editor, including omitted measurements, size add/edit/clear, independent fit, failure feedback, account switch and stale response checks. No live provider or migration is required.

## E3C — Explicit owner review of skin and body estimates

`PATCH /v1/users/me` accepts this standalone body, submitted separately from other preference fields:

```json
{
  "expectedVersion": 7,
  "skinBodyReview": {
    "runId": "0f4a1c2e-6f1e-4c6b-9d2b-2a9e1b7c5d44",
    "selections": {"bodyType": null, "bodyShape": "hourglass"}
  }
}
```

`selections` holds one to three of `skinTone`, `bodyType` and `bodyShape`. Omit an unselected observation. Null accepts the stored estimate. A different canonical value corrects it manually. Run evidence is read only from a completed owner-scoped `outfit` or `hairstyle` result whose `skinBodyObservations` mapping is present, with `analysisKind` absent or `bodyAppearance`. Per field the stored value must be canonical, `source_run_id` must equal the submitted run, `source` must be `ollama-vision-v1`, `algorithm_version` must be `skin-body-vision-v1`, `status` must be `estimated`, `model_version` must be non-empty, and the analysis timestamp must be well formed. Guest correlation IDs are ineligible. Missing and other-owner runs both return 404. Unsupported, absent, malformed, cross-run and contradictory selections return 422. The applicable time is capture time when present, otherwise analysis time. Estimates over 24 hours old and stale profile versions return 409. Reload the profile and review again after a version conflict.

The version check, active evidence update and write share the existing locked UserState update with `review_confirmed_beard_clear=False`, so no six-scalar attestation or attribute history entry is recorded. The authoritative ProfileView returns `attributeEvidence.accepted_at` for an unchanged image estimate, alongside its original source, run, timing and model evidence. Confidence remains null. A manual correction replaces active evidence with user provenance. Existing run evidence is retained. Unselected observations, explicit clears, measurements, ratios, clothing sizes, fit, goals and `facial_profile` remain unchanged. `skinTone` acceptance never invents a reference: only codes a run actually produced are offered, and `FANSIVIBE_VISION_SKIN_REFERENCE` still defaults to abstention.

`currentAppearanceOptions` now exposes `skinTone` and `bodyType` value-to-label maps alongside the six existing scalars.

### E3C external acceptance

Use the EXT-13 revision-pinned 0041 harness with `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false`. From `backend` record `python -m alembic current` before and after. Run `python -m pytest -q -p no:cacheprovider tests/test_skin_body_review.py tests/test_current_hair_beard.py tests/test_vision_appearance_adapter.py` with the isolated test DB unset for the deterministic preflight. Seed two owners, a fresh completed deterministic owner body-appearance run with `bodyType` and `bodyShape`, accepted measurements, clothing sizes, fit, a goal, budget 0 and a saved look.

```powershell
$profileUrl = "$fansivibeBase/v1/users/me"
$profile = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
$review = @{
    expectedVersion = $profile.version
    skinBodyReview = @{
        runId = $runId
        selections = @{bodyType = $null; bodyShape = 'hourglass'}
    }
}
$accepted = Invoke-RestMethod -Method Patch -Uri $profileUrl -Headers $ownerHeaders -ContentType 'application/json' -Body ($review | ConvertTo-Json -Depth 5)
$reloaded = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
```

Expect 200 and durable accepted values with source-run evidence on body type and user provenance on corrected shape. Measurements, sizes, fit, goals and unrelated profile state remain intact. Repeat the PATCH with the old version for 409 and with owner B's authentication for 404. Send an unsupported key, an absent observation, an unrelated `analysisKind` and an extra `confirmBeardClear` key for 422. Replay with an expired fixture for 409 and an ephemeral ID for 404. Restart and verify the active fields, evidence and raw run observation independently. EXT-06/08 repeat partial acceptance, correction, cancel, failed-save reload, stale-version reload and account switching in the Flutter body workflow. Verify guest Save retains its existing behavior. No live provider is needed.

## E2C — Explicit owner review of image estimates

`PATCH /v1/users/me` accepts this standalone body:

```json
{
  "expectedVersion": 7,
  "hairBeardReview": {
    "runId": "a536ba7b-5fe2-4f16-9f8d-81c3424c32f0",
    "selections": {"hairType": null, "hairColor": "brown"},
    "confirmBeardClear": false
  }
}
```

Omit an unselected observation. Null in `selections` accepts the stored estimate. A different canonical value corrects it manually. Run evidence is read only from a completed owner-scoped Initial Scan or image Hairstyle result. Guest correlation IDs are ineligible. Missing and other-owner runs both return 404. Unsupported, absent, malformed and contradictory selections return 422. The applicable time is capture time when available, otherwise analysis time. Estimates over 24 hours old and stale profile versions return 409. Reload the profile and review again after a version conflict. Expired observations require a new scan.

The version check, active evidence update and beard consistency check share the existing locked UserState update. When selected false beard presence would remove existing current beard details, `confirmBeardClear: true` is required. The authoritative ProfileView returns `attributeEvidence.accepted_at` for an unchanged image estimate, alongside its original source, run, timing and model evidence. Confidence remains null. A manual correction replaces active evidence with user provenance. Existing run evidence is retained. Neither action records six-scalar attestation or history.

### E2C external acceptance

Use the EXT-12 E2A/E2B revision 0041 harness with history disabled. From `backend` record `python -m alembic current` before and after. Run `python -m pytest -q -p no:cacheprovider tests/test_current_hair_beard.py tests/test_ephemeral_analysis.py tests/test_vision_appearance_adapter.py` with the isolated test DB unset for the deterministic preflight. Seed two owners and a fresh completed deterministic owner image run with `hairType`, `hairColor` and `beardPresent=false`. Seed current beard density, facial evidence, a goal, budget 0 and a saved look.

```powershell
$profileUrl = "$fansivibeBase/v1/users/me"
$profile = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
$review = @{
    expectedVersion = $profile.version
    hairBeardReview = @{
        runId = $runId
        selections = @{hairType = $null; hairColor = 'brown'}
        confirmBeardClear = $false
    }
}
$accepted = Invoke-RestMethod -Method Patch -Uri $profileUrl -Headers $ownerHeaders -ContentType 'application/json' -Body ($review | ConvertTo-Json -Depth 5)
$reloaded = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
```

Expect 200 and durable accepted values with source-run evidence on hair type and user provenance on corrected color. Beard and unrelated profile state remain intact. Repeat the PATCH with the old version for 409 and with owner B's authentication for 404. Clear the accepted color at the current version and retry the old review to verify the clear survives. Change the selection to `@{beardPresent = $null}` at the latest version. Expect 422 without acknowledgement and 200 with acknowledgement. Restart and verify the active fields, evidence and raw run observation independently. Repeat with an expired fixture for 409 and an ephemeral ID for 404. EXT-06/08 repeat partial acceptance, correction, cancel, beard removal, failed-save reload and account switching in both Flutter result workflows. Verify guest Save retains its existing behavior. No live provider is needed.

## E2B — Run-scoped hair and beard estimates

Owner reads of `GET /v1/analysis/runs/{run_id}` may include `result.hairBeardObservations` for image Hairstyle or Initial Scan. Their synchronous guest endpoints return it at the snapshot root. Keys use the existing camelCase appearance field names. Each entry contains `value`, `status: "estimated"`, `source`, `source_run_id`, `capture_timestamp`, `analysis_timestamp`, `model_version`, `algorithm_version`, `evidence_quality`, `confidence`, `confirmed_by_user` and `limitations`. Unknown fields are omitted. Explicit false is distinct from absence of an observation. Confidence stays null, and capture time is null for current uploads.

ProfileView continues to expose accepted, owner-edited hair and beard fields. Run observations do not restore clears, override manual values, clear beard details or enter the profile through guest Save.

## E2A — Current hair and beard profile fields

`ProfileView.styleProfile` adds the seventeen optional fields in the E2A appearance contract, including the seven G2 fields. `currentAppearanceOptions` supplies value-to-label maps for descriptive and catalog selectors. `beardPresent` and `cowlickPresent` use nullable booleans. `hairLengthCm` and `beardLengthCm` use manual centimetres. `attributeEvidence` represents the effective scalar value, including boolean false, with source, observation time, confidence and confirmation metadata.

`PATCH /v1/users/me` takes a sparse `styleProfile` and requires the last accepted top-level `expectedVersion` when a current hair or beard key is supplied. Omission preserves existing fields, explicit null clears, and an accepted identical submission preserves version and evidence. The response is the authoritative ProfileView. Invalid values and contradictory beard updates return 422. A mismatched version returns 409 and leaves the write unapplied. Legacy updates retain their existing request format. The existing six-scalar explicit attribute action and history contracts keep their established scope. Corrections to the current appearance fields are versioned manual submissions, with no explicit attestation flag.

Sending `beardPresent:false` with a non-null current beard style, coverage, growth, length, density or colour is invalid. An accepted false report removes all seven fields and their provenance atomically. An existing false report also rejects dependent values unless presence is changed to true or unknown in the same request. Desired journey choices and historic saved looks use independent contracts.

### E2A external acceptance at revision 0041

Use an authorized disposable backend already at 0041, with `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false`. Record the read-only revision before and after the sequence with `python -m alembic current` from `backend` using the authorized external configuration. Use two disposable accounts and seed owner A with facial evidence, a goal, budget 0, and a saved look. Use the sample field values and assertions in `backend/tests/test_current_hair_beard.py`. Run the DB-free runner first with `python -m pytest -q -p no:cacheprovider tests/test_current_hair_beard.py tests/test_ephemeral_analysis.py tests/test_authenticated_grooming_repair.py`. Use deterministic adapters for the journey checks.

Run the real HTTP sequence in PowerShell with `$fansivibeBase` and `$ownerHeaders` supplied by the authorized runner. Read a second account through the same GET command using its own headers.

```powershell
$profileUrl = "$fansivibeBase/v1/users/me"
$initial = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
$currentHair = $initial.currentAppearanceOptions.currentHairstyleId.PSObject.Properties.Name | Select-Object -First 1
$allFields = @{
    hairTexture = 'fine'; hairLengthCategory = 'very_short'; hairColor = 'dark_brown'
    hairCoveragePattern = 'even'; hairGrowthDirection = 'forward'; cowlickPresent = $false
    hairLengthCm = 12.5; hairlineBoundaryShape = 'm_shaped'; currentHairstyleId = $currentHair
    beardPresent = $true; currentBeardStyleId = 'classic_stubble'
    beardCoveragePattern = 'patchy'; beardGrowthDirection = 'downward'; beardLengthCm = 2.5
    beardDensity = 'sparse'; beardColor = 'gray'; beardLengthCategory = 'stubble'
}
function Set-CurrentAppearance($version, $fields) {
    Invoke-RestMethod -Method Patch -Uri $profileUrl -Headers $ownerHeaders `
        -ContentType 'application/json' -Body (@{expectedVersion = $version; styleProfile = $fields} | ConvertTo-Json -Depth 4)
}
$accepted = Set-CurrentAppearance $initial.version $allFields
$identical = Set-CurrentAppearance $accepted.version $allFields
$cleared = Set-CurrentAppearance $accepted.version @{beardPresent = $false; hairColor = $null}
$after = Invoke-RestMethod -Uri $profileUrl -Headers $ownerHeaders
```

Use the original version for a stale request and expect 409. At the current version send `@{beardPresent = $false; beardColor = 'gray'}` and expect 422. At the same version send `@{beardPresent = $null; beardDensity = 'dense'}` and expect unknown presence with accepted density. Use the false report with the earlier accepted version for a concurrent duplicate request and expect only one version-changing writer. Check all response values and per-field evidence, the identical version and timestamps, continued face/goal/budget/saved-look data, owner B isolation, and the final state after reloading the service and Flutter client. The false transition must remove all seven dependent beard details and their evidence atomically. The browser acceptance steps are tracked under EXT-08.

> **STEP 6 — API CONTRACT DESIGN.** Defines the **field-level API contract for
> the user-profile, preferences, goals, style-preferences and appearance-
> capability surface** — the operations that seed (onboarding), read, and
> update a user's style profile and preferences. It is the focused companion
> to `API_CONTRACT_RULES.md` (§12 catalog + §13.2 profile sketches) and
> `API_INVENTORY.md` (§5.3 users): it fixes the wire shapes, validation, and
> security posture of the profile/preferences surface only.
>
> **Status: contract design only. Profile/preferences are NOT implemented.**
> No code, no `deps.py`, no routers, no SQL, no Flutter changes, no
> dependencies. The live contract (`GET /health`,
> `POST /v1/assistant/chat`) is preserved unchanged; the assistant stays
> unauthenticated until the auth decision lands (F-5).
>
> **Source of truth:** the real Fansivibe repository and the accepted docs —
> STEP 2 `ACTION_API_INVENTORY.md` (actions 28, 32), STEP 3
> `FANSIVIBE_DOMAIN_MODEL_V1.md` (E1 `User`, E1.1 `UserState`), STEP 4
> `TABLE_DEFINITIONS.md` (`users`, `user_state`), `TRANSACTION_BOUNDARIES.md`
> (TRX-3/TRX-6 sync), `APPLICATION_USE_CASES.md` (UC-5…UC-9),
> `AUTH_AUTHORIZATION_ARCHITECTURE.md` (OW-1, 404-not-403), STEP 5
> `ERROR_HANDLING.md` (12-category taxonomy), STEP 6 `API_CONTRACT_RULES.md`
> (canonical catalog §12 + §13.2 sketches) + `API_INVENTORY.md`, and the
> sibling contract `AUTH_API.md` (which defines the auth operations this doc
> references).

---

## 1. Purpose and scope

This document defines, for every **required** profile / preferences /
onboarding operation, the ten contract attributes the STEP 6 design task
asks for:

1. **method**
2. **path**
3. **request schema**
4. **response schema**
5. **validation rules**
6. **authentication requirements**
7. **authorization**
8. **errors**
9. **side effects**
10. **domain entities involved**

(plus, where meaningful, the security considerations each operation must
honor).

It also **selects the operation set**: of the candidate operations (update
profile, update preferences, update settings, sync, and the three "topics" in
the task — **goals**, **style preferences**, **appearance capability
progress**), only those the actual Fansivibe product and the accepted
inventory support are defined here. Nothing is invented beyond the
feature/data inventory.

**What it does not do:** implement the profile module, write schemas or
routers, modify Flutter, or change the live assistant contract. The profile
module (M2) is P0 but its write endpoints wait on the auth seam (D-AUTH-1);
this doc fixes the contract and seams so the adapter is replaceable.

### 1.1 Grounding facts (re-verified)

- **Onboarding is entirely optional-input.** The real flow is
  `splash → entry → vibe-select → (camera-permission → photo-capture →
  ai-analysis → your-analysis) → account-creation → home`
  (`SCREEN_DATA_INVENTORY.md` §2, `FEATURE_INVENTORY.md` §1). **Both the vibe
  and the AI analysis are skippable**: the entry screen offers "Analyze My
  Style" **or** "Explore Without Scanning" (`photoPath: false`), and
  vibe-select offers "I'm not sure — skip for now" which proceeds with
  `vibe: null` (`vibe_select_screen.dart:90-96`). The product therefore must
  not force an analysis or a photo; the contract below must support
  completing onboarding with **no style data at all**.
- **Today the app persists nothing from onboarding.** `FEATURE_INVENTORY.md`
  §1: "onboarding outcome not persisted into … any store; analysis results are
  simulated". The backend has **no profile endpoints at all** — the only live
  endpoint is unauthenticated `POST /v1/assistant/chat` (+ `GET /health`).
- **`StyleVibe` is a value object / preference reference** (`VALUE_OBJECTS.md`
  row 7) with exactly 6 values: `minimalist`, `bold`, `classic`, `trendy`,
  `natural`, `edgy` (`onboarding_data.dart:3-20`). It maps to the persisted
  `StyleProfile.styleType`.
- **Analysis output is display-only and not persisted.** `AnalysisResult`
  (`score`, `silhouetteLabel`, `observations`, `palette: List<PaletteSwatch>`,
  `formalityLabel`) is a simulated, on-device result
  (`onboarding_data.dart:33-53`). The canonical `StyleProfile`
  (`API_CONTRACT_RULES.md` §13.2) has **no palette/color field** — there is no
  stored "color palette", and the onboarding swatch display is derived output.
- **`styleType` (vibe) is self-reported; the rest of the profile is
  analysis-derived.** The persisted model today (`UserModel`,
  `learning/models.dart`) holds `face` (`FaceProfile`: optional `faceShape`,
  `skinTone`, `bodyType`, `styleType`), `styleType`, and `preferredOccasions`
  — the profile edit (action 28) is a stub ("ephemeral widget state"). The
  profile mock shows the same DNA as free-form display values
  (`profile_mock_data.dart:47-52`: skinTone "Warm Medium", faceShape "Oval",
  bodyType "Athletic", styleType "Modern Minimalist").
- **Style preferences are mostly display-only mock.** `PreferencesScreen`
  renders four chip groups — Style Vibe, Color Palette, Fit Preference,
  Occasion Focus (`profile_mocks.dart:76-113`) — with **no save API wired**
  (`ACTION_API_INVENTORY.md` action 28 = "stub (ephemeral widget state)").
  Of the four, only **Occasion Focus → `preferences.preferredOccasions`**
  (vocab codes) and **Style Vibe → `styleProfile.styleType`** have persisted
  fields today. Color Palette and Fit Preference have **no persisted key**.
- **Goals do not exist as a product concept.** The only occurrence anywhere
  is `StyleStreakData.weeklyGoal` (int, mock value `7`) — a **static constant
  in the home streak card** (`home_mock_data.dart:239-244`), classified
  **"UI-only, Historical"** (`DATA_MODEL_INVENTORY.md` line 307). There is no
  goals entity in E1.1 `UserState`, no goals table in the 23-table set, no use
  case, no action, and no endpoint in the 48-endpoint inventory.
- **Appearance capability progress is system config, not user data.** The
  capability grid (`YourAnalysisScreen` + home) renders `allCapabilities` — a
  **static const of 7 capabilities, 2 marked active**
  (`onboarding_data.dart:79-120`). `APPEARANCE_DOMAIN_MODEL.md` row 7: **SYSTEM
  CONFIGURATION**, "No per-user state; do not model rows";
  `HISTORY_AND_VERSIONING.md` §5.12: config-only, availability is a derived
  view over config × subscription; a Color Profile is **PLANNED** — "capability
  config + palette config only" (`APPEARANCE_DOMAIN_MODEL.md` row 5).
- **The write paths that exist in the inventory are**: `PATCH /v1/users/me`
  (UC-7 UpdateProfile, action 28), `PUT /v1/users/me/preferences` (UC-8
  UpdatePreferences, action 28), `PUT /v1/users/me/settings` (endpoint 09,
  action 28), and `POST /v1/users/me/sync` (UC-9 SyncLocalData / UC-5
  onboarding completion, action 32, P7.1) — the **post-account-merge path**
  that upserts the full local `UserModel` blob in one transaction.
- **`ProfileView`** (read, §13.2) = `{ displayName*, styleProfile,
  preferences, settings, flags, version* }`; `StyleProfile = { faceShape?,
  skinTone?, bodyType?, styleType?, sourceRunId? }`; `Preferences` is **sparse
  JSONB** whose only sketch-defined key is `preferredOccasions?: string[]`
  (vocab codes).
- **Naming note:** the canonical catalog names the PATCH profile field
  **`styleDna`** (`API_CONTRACT_RULES.md` §12.6; `API_INVENTORY.md` §5.3 item
  07), while the read/wire entity is **`styleProfile`** (§13.2). Both refer to
  the same `StyleProfile` value; the naming reconciliation is an open decision
  (§8.2).

---

## 2. Source of truth and inputs

| Input | Role |
| --- | --- |
| `API_CONTRACT_RULES.md` | Canonical catalog §12.6 (users: PATCH `/users/me`, PUT `/preferences`, PUT `/settings`, POST `/users/me/sync`), §13.2 ProfileView/StyleProfile/Preferences/SyncRequest/SyncReceipt sketches, §5 Bearer/authz, §9 error contract, API-2 additive-only, API-12 no-fake-200. |
| `API_INVENTORY.md` | Endpoints 06–10 (§5.3 users) — GetProfile, UpdateProfile, UpdatePreferences, UpdateSettings, SyncLocalData; UC-5 onboarding → endpoint 10 (line 1205). |
| `AUTH_API.md` | Sibling STEP 6 contract; owns register/social/login/logout/`GET /v1/users/me`/`DELETE /v1/users/me`. This doc references it instead of re-defining. |
| `AUTH_AUTHORIZATION_ARCHITECTURE.md` | D-AUTH-1 seam, current-user resolution (`deps.py`), OW-1, 404-not-403. |
| `APPLICATION_USE_CASES.md` | UC-5 `CompleteOnboarding`, UC-6 `GetProfile`, UC-7 `UpdateProfile`, UC-8 `UpdatePreferences`, UC-9 `SyncLocalData`. |
| `TABLE_DEFINITIONS.md` | `users` (display_name CHECK 1..100), `user_state` (JSONB projection: styleProfile, preferences, settings, flags, version). |
| `TRANSACTION_BOUNDARIES.md` | TRX-3/TRX-6 sync transaction; version guard on writes. |
| `ERROR_HANDLING.md` | 12-category taxonomy: VALIDATION_ERROR (422), AUTHENTICATION_ERROR (401), NOT_FOUND (404), CONFLICT (409, `details.kind`), RATE_LIMITED (429 + `Retry-After`), MEDIA_FAILURE (413). |
| `APPEARANCE_DOMAIN_MODEL.md` / `HISTORY_AND_VERSIONING.md` | Capability progress = config-only, no per-user rows (§5.12); Color Profile planned, config-only. |
| `DATA_MODEL_INVENTORY.md` | `StyleStreakData` (weeklyGoal) classified UI-only display; no goals entity. |
| `VALUE_OBJECTS.md` | StyleVibe = value object / preference ref (row 7); Occasion = config ref (row 8). |

---

## 3. Operation selection (define only the required operations)

The candidate operations were each evaluated against the product requirements
and the accepted inventory. **Five are required and defined/referenced in §5;
three "topics" from the task are deliberately NOT defined as APIs today** and
are evaluated in §3.1–§3.3.

| # | Candidate operation | Decision | Justification |
| --- | --- | --- | --- |
| P-1 | **Get profile (read)** | **Required** — `GET /v1/users/me` | UC-6, endpoint 06. **Defined in `AUTH_API.md` §5.5**; §5.1 here adds the profile-field semantics (styleProfile/preferences/flags) it serves. |
| P-2 | **Update profile** | **Required** — `PATCH /v1/users/me` | UC-7, endpoint 07, action 28. Carries displayName + `styleDna` (incl. onboarding vibe → `styleType`). §5.2. |
| P-3 | **Update preferences** | **Required** — `PUT /v1/users/me/preferences` | UC-8, endpoint 08, action 28. Sparse JSONB, vocab-validated (incl. `preferredOccasions`). §5.3. |
| P-4 | **Sync local data (onboarding completion)** | **Required** — `POST /v1/users/me/sync` | UC-9 / UC-5 onboarding → endpoint 10, action 32 (post-account merge, P7.1). Full `UserModel` blob in one transaction. §5.4. |
| P-5 | **Update settings** | **Required (referenced, not re-defined)** — `PUT /v1/users/me/settings` | Endpoint 09, action 28. Controlled keys only; out of this step's scope, defined with the M2 module. §5.5. |
| — | **Goals** | **NOT required now** | §3.1. |
| — | **Onboarding swatch / color-palette endpoint** | **NOT required now** | §3.2. |
| — | **Appearance capability progress API** | **NOT required now** | §3.3. |

### 3.1 Goals — not required today

The task asked for a "goals" contract. The product has **no goals feature**:
`weeklyGoal` is a static display constant in the home streak card
(`home_mock_data.dart:239-244`, mock value `7`), classified **UI-only**
(`DATA_MODEL_INVENTORY.md` line 307). There is no goals entity, table, use
case, action, or endpoint. **No goals API is defined.**

**Forward contract (only if a user-set goal ships):** a user-authored goal
would be an explicit user preference (DOMAIN_MODEL_RULES row 7) and would fold
into the existing sparse `preferences`/`settings` JSONB (written via P-3/P-5)
— **no new endpoint and no goals table** (PR-12: no speculative tables/rows).
It is **not** placed in `flags`: `flags` is a server-derived projection, and no
trusted-server goal computation can be confirmed from the real app today. This
is recorded as an open decision (§8.3), never invented now (API-2).

### 3.2 Onboarding "swatches" / color-palette endpoint — not required

A dedicated onboarding swatch-write endpoint was evaluated and **rejected**:

- There is **no swatch picker** in onboarding — the user picks a **vibe**
  (StyleVibe → `styleType`); the color palette shown on `your-analysis` is the
  **simulated analysis output** (`AnalysisResult.palette`,
  `onboarding_data.dart:37`) and is display-only.
- `StyleProfile` and `Preferences` (§13.2) have **no palette/color field**, and
  a Color Profile is at most **PLANNED config** (`APPEARANCE_DOMAIN_MODEL.md`
  row 5) — storing palette swatches would create data no accepted table has.
- The vibe is captured by P-2 (`styleDna.styleType`, self-reported, **no
  `sourceRunId` needed** — see §5.2), so the offline/instant path works through
  the existing `PATCH /v1/users/me` without a full-blob write or a new path.

Adding `POST /v1/users/me/swatches` would be an **invented API** (no inventory
support) and is excluded — recorded as an open decision (§8.4).

### 3.3 Appearance capability progress — config-only, no API

The task asked for an "appearance capability progress" contract. The product
surface is real (`YourAnalysisScreen` + home capability grid), but the
backing data is **static system config**: `allCapabilities` = 7 capabilities,
2 marked active (`onboarding_data.dart:79-120`); `HISTORY_AND_VERSIONING.md`
§5.12 and `APPEARANCE_DOMAIN_MODEL.md` row 7 classify it **SYSTEM
CONFIGURATION** with **no per-user rows and no progress log**. **No capability
endpoint and no capability table is defined.**

**Contract decision:** capability status is **client-computed and
server-transparent** — the client derives active/locked from its local config
× the user's own data signals (e.g. has a face analysis → Face Analysis /
Color Analysis active; wardrobe items exist → Wardrobe Intelligence; an event
exists → Event Styling; entitlement → Shopping Assistant), with unlock hints
from config. `ProfileView` **does not** include a `capabilities` field (it is
not a stored field — API-2 forbids adding storage-driven fields speculatively).

**Forward contract (only if the catalog becomes server-served):** the catalog
is knowledge/content and belongs under `/v1/knowledge/*` (M5, additive, per
K9.1) — still with **no per-user rows**; derivation stays a read-time view.
Recorded as an open decision (§8.5).

---

## 4. Shared semantics (apply to every operation below)

### 4.1 Base URL, headers, format

- All endpoints under `/v1` (API-1); JSON bodies `application/json;
  charset=UTF-8`; keys camelCase; timestamps ISO-8601 UTC (API-19).
- Protected endpoints send `Authorization: Bearer <token>` (API-5). Missing /
  invalid / expired / revoked → `401 AUTHENTICATION_ERROR` +
  `WWW-Authenticate: Bearer` (API-7, ERROR_HANDLING §5.2).
- `POST /v1/users/me/sync` requires `Idempotency-Key` (C-12, API-33); `PATCH`
  and `PUT` are naturally idempotent (no key).
- Every response echoes `X-Request-Id` (OBSERVABILITY §4.1).

### 4.2 Optimistic versioning (P-2)

`user_state.version` is the optimistic-concurrency guard (inventory 07,
"guarded by optimistic version"). P-2 carries the client's current `version`
via the **`If-Match` header**; on mismatch the server returns
`409 CONFLICT` with `details.kind="version"` and the client must re-fetch
(`GET /v1/users/me`), reconcile, and retry. Reads and the full-blob sync
(P-4) do not use `If-Match` — P-4 resolves conflicts instead (see §5.4).

### 4.3 Error body (frozen, API-28)

```
{ "error": { "code": "<one of the 12>", "message": "<safe client message>", "details": {...} } }
```

`details` is allow-listed only (ER-1): field errors + allowed values (422),
`kind` (`version`, `sync`, 409), `maxBytes` (413). **Never** the user's
appearance data, analysis internals, or provider details (C-7/C-8, ER-0/ER-2).

### 4.4 Public vs auth, ownership, sensitivity

| Requirement | Endpoints |
| --- | --- |
| **Auth** (Bearer → `user_id`) | `GET /v1/users/me`, `PATCH /v1/users/me`, `PUT /v1/users/me/preferences`, `PUT /v1/users/me/settings`, `POST /v1/users/me/sync`. |
| **Public** | none in this surface (register/login live in `AUTH_API.md`). |

Authorization is **owner-only (OW-1)** with **404-not-403** (API-10): every
endpoint here reads/writes only the caller's own `user_state`. `styleProfile`
is **CRITICAL-sensitivity** appearance data (SECURITY_PRIVACY_DESIGN §3):
HTTPS only, owner-only, never cached on shared storage, never logged
(ER-4, MS10.3). Preferences and settings are lower-sensitivity but follow the
same owner-only path.

---

## 5. Operation contracts

### 5.1 P-1 — Get profile (`GetProfile`, UC-6) — reference

- **Method / path:** `GET /v1/users/me` — **fully defined in `AUTH_API.md`
  §5.5**; not re-defined here.
- **Profile semantics served by this doc:**
  - `styleProfile.styleType` — the chosen vibe (`StyleVibe` code or absent);
    self-reported, no run required.
  - `styleProfile.faceShape / skinTone / bodyType` — analysis-derived; present
    only when an analysis run exists (`sourceRunId` set).
  - `preferences.preferredOccasions` — vocab-coded occasion list (P-3).
  - `flags` — server-derived projection flags; **not** a goals store (§3.1).
  - `version` — optimistic-concurrency counter (P-2 `If-Match`).
- **Errors:** `200`; `401 AUTHENTICATION_ERROR`; `404 NOT_FOUND` (token valid
  but account gone). Owner-only; never an existence oracle on another user.
- **Side effects:** none — a pure read; it does not refresh or modify
  `user_state`, create audit/learning rows, or rotate any token.
- **Domain entities involved:** E1 `User` (displayName); E1.1 `UserState`
  (StyleProfile, Preferences, Settings, Flags, version).

---

### 5.2 P-2 — Update profile (`UpdateProfile`, UC-7)

- **Method / path:** `PATCH /v1/users/me`
- **Request schema** (`application/json`):

```
{
  "displayName": "Alex",                // optional, trimmed, 1..100 chars
  "avatarMediaRef": { ... },            // optional, MediaRef — GATED (see below)
  "styleDna": {                         // optional partial; catalog name (§12.6)
    "styleType":   "minimalist",        // self-reported vibe; StyleVibe allow-list; NO run required
    "sourceRunId": "4f0d…",             // run id; REQUIRED when any analysis-derived field is set
    "faceShape":   "oval",              // analysis-derived → requires sourceRunId
    "skinTone":    "warm_medium",       // analysis-derived → requires sourceRunId
    "bodyType":    "athletic"           // analysis-derived → requires sourceRunId
  }
}
```

  - The `styleDna` object is a **merge patch**: omitted keys are unchanged;
    `null` clears a key. Written into `user_state.styleProfile` (the §13.2
    entity; naming note §1.1 / §8.2).
  - Carried with the client's `If-Match: <version>` header (§4.2).

- **Response schema:** `200 OK` — the updated `ProfileView` (bare, no
  envelope, identical shape to `AUTH_API.md` §5.5).
- **Authentication requirements:** **auth** (Bearer). Authorization: **owner**
  — only the caller's own profile (OW-1, 404-not-403).
- **Validation:**
  - `displayName` — trimmed, 1–100 chars (BC-9).
  - `styleType` ∈ {`minimalist`, `bold`, `classic`, `trendy`, `natural`,
    `edgy`} (StyleVibe allow-list, API-14) — self-reported, settable **without**
    `sourceRunId` (this is the onboarding offline/instant path).
  - Analysis-derived fields (`faceShape`, `skinTone`, `bodyType`) **require
    `sourceRunId`** — they are the normalized outcome of an analysis run; a
    derived field without a run id → **422**. Values are vocab-validated
    (allowed values in `details`; codes finalized with the knowledge layer,
    §8.6). "Retake analysis" = a new run → P-2 replaces the derived fields +
    `sourceRunId` in one patch.
  - Version mismatch → **409** `details.kind="version"` (no silent overwrite).
  - Unknown keys → **422**; `styleDna` must stay within the §13.2 entity
    (no palette/color field exists — §3.2).
  - `avatarMediaRef` — **gated**: accepted only when M16 media uploads are
    live (MS10.3 seal, API-12); sending it before then → **422** (unsupported
    field), never silently ignored.
- **Errors:** `200`; `401`; `404 NOT_FOUND` (account gone); `422
  VALIDATION_ERROR` (field errors + allowed values, derived-without-run,
  unsupported avatar); `409 CONFLICT` (`details.kind="version"`); `429
  RATE_LIMITED`.
- **Security considerations:**
  - `styleDna` (appearance) is **CRITICAL** — HTTPS, owner-only, never logged
    (ER-4, MS10.3); the analysis-derived fields are never a client-authored
    "truth" — the `sourceRunId` pins them to a server-verified run
    (C-16/BAR-0).
  - Optimistic concurrency prevents lost updates from two devices; no
    full-profile read-modify-write is required for a single field (the
    offline path writes `styleType` alone without a full blob).
  - 404-not-403: a valid token for a deleted account gets `404`, not a
    per-field existence leak.
- **Side effects:**
  - **Write:** merges the patch into `user_state.styleProfile` (+
    `displayName` on E1 `User`) and bumps `user_state.version`; a partial
    patch never touches other profile/preference keys.
  - **No cross-write:** this endpoint never changes `preferences`,
    `settings`, `flags`, or relational rows (those belong to P-3/P-5/P-4).
  - **Retake-analysis path:** a P-2 with new analysis-derived fields +
    `sourceRunId` *replaces* the previous derived fields and run reference —
    it does not append history rows (analysis provenance lives on the run
    entity, E6, via its own write path, TRX-5).
  - **No side effects on failure:** a `409`/`422`/`401` writes nothing.
- **Domain entities involved:** E1 `User` (displayName; `avatarMediaRef` is a
  MediaRef value, M16-gated); E1.1 `UserState.styleProfile` (StyleProfile:
  styleType / faceShape / skinTone / bodyType / sourceRunId); E6 `AnalysisRun`
  (referenced via `sourceRunId` — read-only pin, not written here).

---

### 5.3 P-3 — Update preferences (`UpdatePreferences`, UC-8)

- **Method / path:** `PUT /v1/users/me/preferences`
- **Request schema:** `Preferences` — **sparse JSONB, merge semantics**
  (inventory 08: "merge changed preference key/values into the `user_state`
  JSONB document"). Keys not present are left unchanged; only vocabulary-
  validated keys are accepted.

```
{
  "preferredOccasions": ["smart_casual", "business"]   // optional; vocab occasion codes (K9.1)
  // other keys: none defined today (controlled allow-list; §3.1 goals, §3.3 capability NOT keys)
}
```

- **Style-preferences mapping (PreferencesScreen, 4 sections):** of the four
  chip groups rendered (`profile_mocks.dart:76-113`), only two map to a
  persisted field; the other two are **display-only mock with no server key**
  (PR-12 — no speculative preference fields):

| PreferencesScreen section | Persisted location | Notes |
| --- | --- | --- |
| **Style Vibe** | `styleProfile.styleType` (via P-2, not here) | persisted; `StyleVibe` value object |
| **Occasion Focus** | `preferences.preferredOccasions` (this endpoint) | persisted; vocab occasion codes |
| **Style identity (E5A)** | `preferences.stylePreferences` (via PATCH `stylePreferences`) | persisted; canonical color/material/aesthetic IDs |
| **Color Palette** | *(none)* | display-only; derived from analysis (§3.2) |
| **Fit Preference** | *(none)* | display-only mock; no field today |

- **Response schema:** `200 OK` — the updated `Preferences` (sparse object,
  bare, no envelope).
- **Authentication requirements:** **auth** (Bearer). Authorization: **owner**
  (OW-1, 404-not-403).
- **Validation:**
  - Every key ∈ controlled allow-list; unknown keys → **422** with `details`
    (allowed keys).
  - `preferredOccasions` — array of **vocab occasion codes** (K9.1); a code
    not in the knowledge vocabulary → **422** with allowed values.
  - Values are trimmed; arrays are deduplicated server-side.
- **Errors:** `200`; `401`; `404`; `422 VALIDATION_ERROR` (unknown keys,
  invalid vocab codes); `429 RATE_LIMITED`.
- **Security considerations:**
  - Preferences are owner-only and low-sensitivity; they are **not** stored as
    free text — vocab codes only (no free-form inputs, no injection surface).
  - Never logged; merge semantics mean a partial write never wipes other
    preferences.
  - No goals or capability keys are accepted here today (§3.1, §3.3).
- **Side effects:**
  - **Write:** merges the sparse keys into `user_state.preferences` JSONB
    (e.g. replaces `preferredOccasions`); omitted keys are untouched (merge,
    not replace — inventory 08).
  - **No cross-write:** never touches `styleProfile`, `settings`, or
    relational rows; the Style Vibe chip maps to `styleType` **via P-2**, not
    here.
  - **No side effects on failure:** a `422`/`401` writes nothing.
- **Domain entities involved:** E1.1 `UserState.preferences` (sparse JSONB;
    occasion vocab references — the only owned entity). Style Vibe ↔
    `StyleProfile.styleType` (E1.1) is read by the client but written via P-2.

---

### 5.4 P-4 — Sync local data / onboarding completion (`SyncLocalData`, UC-9; UC-5 onboarding)

- **Method / path:** `POST /v1/users/me/sync` — `Idempotency-Key` **required**
  (C-12): a retried sync must not duplicate rows.
- **Purpose:** the **post-account-merge path** (action 32, P7.1): upload the
  full local `UserModel` snapshot built during onboarding/offline usage and
  split it into relational rows (wardrobe / events / saved-looks) + the
  `user_state` projection in **one true transaction** (TRX-3/TRX-6), resolving
  server-vs-device conflicts.
- **Request schema:**

```
{
  "wardrobe":        [ ...WardrobeItem ],   // required, full local list
  "savedLooks":      [ ...SavedLookRef ],   // required, full local list
  "events":          [ ...UserEvent ],      // optional
  "preferences":     { ...Preferences },    // optional, sparse (P-3 rules)
  "styleProfile":    { ...StyleProfile },   // optional, as in §13.2
  "flags":           { ...Flags },          // derived-flags container (server-validated)
  "clientTimestamp": "2026-08-10T…Z"        // required, ISO-8601 UTC
}
```

- **Response schema:** `200 OK` — `SyncReceipt` (bare, no envelope):

```
{
  "mergedProfile": { /* ProfileView */ },
  "conflicts":     [ { "resource": "wardrobe", "kind": "latest-wins" } ],   // latest-wins | append | needs-review
  "syncedAt":      "2026-08-10T…Z"
}
```

- **Authentication requirements:** **auth** (Bearer). Authorization: **owner**
  (OW-1, 404-not-403). Until auth lands (F-5), the client keeps its local
  `UserModel` and syncs later once the account exists — the endpoint is
  **designed now, not mounted** until the auth seam (D-AUTH-1) + sync pipeline
  exist (API-12; same convention as the sealed modules).
- **Validation:**
  - Full-schema validation of every embedded DTO (same field rules as their
    individual endpoints); any invalid item → **422** with field errors (the
    whole transaction rolls back — no partial merge).
  - `clientTimestamp` is the conflict-ordering clock; server-validated.
  - `styleProfile` follows the §13.2 entity and the §5.2 rules (analysis-derived
    fields require `sourceRunId`).
  - `flags` — derived flags are **recomputed server-side**, not trusted from
    the client; user-authored flag values (if any) are allow-listed.
  - Payload size guard → **413** `details.maxBytes` (oversized blobs rejected
    whole, TRX-safe).
- **Errors:** `200`; `401`; `404`; `409 CONFLICT` (`details.kind="sync"` — a
  conflict resolution the merge cannot auto-solve; client reviews and
  re-syncs); `413 MEDIA_FAILURE` (too large); `422 VALIDATION_ERROR`; `429
  RATE_LIMITED`.
- **Security considerations:**
  - The payload is the user's **own** full state incl. CRITICAL appearance
    data — owner-only, HTTPS, never logged (ER-4).
  - Idempotency-keyed: a retry never duplicates wardrobe/saved-look rows.
  - The single transaction (TRX-3/6) means sync either fully lands or fully
    rolls back — no half-merged profile.
  - Conflicts are returned to the client with an explicit `kind`; the server
    never silently drops user data.
- **Side effects (all in the one true transaction, TRX-3/TRX-6):**
  - **Upserts relational rows** from the blob: E2 `WardrobeItem`, E3
    `UserEvent`, E4 `SavedLook` (deduped by client ids / Idempotency-Key).
  - **Rewrites the `user_state` projection** (styleProfile, preferences,
    settings, flags) and bumps `version`.
  - **Recomputes server-side flags** and persists a `SyncReceipt`-level
    conflict decision where the merge can auto-resolve (`latest-wins` /
    `append`); only unsolvable cases return `409 kind="sync"`.
  - **Learning-signal merge (E7):** sync applies any queued local
    `LearningSignal`s so derived signals are not lost on device change —
    signals remain owned/aggregated server-side, never accepted verbatim as
    profile truth.
  - **Failure = rollback:** any invalid embedded item (`422`), oversized
    payload (`413`), or unsolvable conflict (`409`) rolls the whole
    transaction back — no partial merge.
- **Domain entities involved:** E1 `User` (account resolution); E1.1
  `UserState` (projection rewrite); E2 `WardrobeItem`; E3 `UserEvent`;
  E4 `SavedLook`; E7 `LearningSignal`; E6 `AnalysisRun` (referenced via
  `styleProfile.sourceRunId`, read-only pin); E5 `Look` (catalog — as the
  reference target of saved-look refs, never written).

---

### 5.5 P-5 — Update settings (`UpdateSettings`, endpoint 09) — reference

- **Method / path:** `PUT /v1/users/me/settings` — **referenced, not
  re-defined** in this step (out of scope; controlled app-toggle keys live in
  `user_state.settings` and are defined with the M2 module). Same auth/owner/
  validation posture as P-3 (sparse, controlled keys, vocab-validated → 422).
  The Flutter `SettingsScreen` mock toggles (Notifications, Sound, Haptics,
  Theme, Units, Data Saver — `profile_mocks.dart:234-269`) are the display
  surface; persistence is out of this step's scope.
- **Side effects:** merge-controlled `user_state.settings` keys only (same
  merge semantics as P-3); never touches preferences/styleProfile/flags.
- **Domain entities involved:** E1.1 `UserState.settings`.

---

### 5.6 Onboarding flow (a sequence of the above — no new endpoint)

Onboarding is **not** an endpoint; it is the orchestration of P-2/P-3/P-4 over
the account from `AUTH_API.md`. Both required paths accept a **zero-data
onboarding** (no vibe, no analysis, no photo — the "Explore Without Scanning"
/ "skip for now" reality, §1.1):

**Path A — targeted writes (online):**
`POST /v1/auth/register` (AUTH_API §5.1) → optional `PATCH /v1/users/me`
with `styleDna.styleType` (vibe; no run needed) and, if analysis was run, the
derived fields + `sourceRunId` → optional `PUT /v1/users/me/preferences`
(occasions) → confirm with `GET /v1/users/me`.

**Path B — post-account merge (offline-first, UC-9 / UC-5):**
build the full local `UserModel` during onboarding/offline use → after the
account exists, one `POST /v1/users/me/sync` (Idempotency-Key) → `SyncReceipt`
carries the merged profile + conflicts.

**Completion semantics:** onboarding-complete is a **client-side** concern —
the router dispatches `FirstTimeHomeScreen` vs home from a local session flag
(`SCREEN_DATA_INVENTORY.md`); there is **no server "onboarding complete"
flag or endpoint**. The server only ever reflects whatever style data the user
actually provided.

---

## 6. Validation reference (shared)

| Field | Rules | Source |
| --- | --- | --- |
| `displayName` | trimmed, 1–100 chars | `users` CHECK BC-9 |
| `styleType` | ∈ {`minimalist`, `bold`, `classic`, `trendy`, `natural`, `edgy`}; self-reported, no run | StyleVibe allow-list (API-14), VALUE_OBJECTS row 7 |
| `faceShape` / `skinTone` / `bodyType` | vocab-validated (allowed values in `details`); **require `sourceRunId`** | K9.1 vocab (codes at §8.6); run pinning C-16 |
| `sourceRunId` | UUID of an owned, completed analysis run | `analysis_runs` ownership |
| `preferredOccasions` | array of vocab occasion codes (K9.1); deduplicated | VOCAB occasion codes (VALUE_OBJECTS row 8) |
| `version` | `If-Match` header on PATCH; mismatch → 409 | user_state.version |
| `clientTimestamp` | ISO-8601 UTC; conflict-ordering clock | sync |
| Field errors | `422` + `details: [{field, error, allowed?}]` | API-30, ERROR_HANDLING §5.1 |

All validation is **server-side** (Flutter never enforces security) and returns
the **safe client message**, never internal details (ER-2).

---

## 7. Error reference for this surface

| `error.code` | HTTP | When | Notes |
| --- | --- | --- | --- |
| `VALIDATION_ERROR` | 422 | bad displayName/styleType/derived-without-run/vocab code/unknown preference key/unsupported avatar | field errors + allowed values in `details` |
| `AUTHENTICATION_ERROR` | 401 | missing/expired/revoked token | + `WWW-Authenticate: Bearer` |
| `NOT_FOUND` | 404 | `/users/me` when the account is gone | 404-not-403; never another user |
| `CONFLICT` | 409 | PATCH version mismatch (`kind="version"`); sync merge unsolvable (`kind="sync"`) | `details.kind` |
| `RATE_LIMITED` | 429 | any write endpoint | + `Retry-After` |
| `MEDIA_FAILURE` | 413 | sync payload too large | `details.maxBytes`; whole-transaction rollback |

---

## 8. Open decisions (carried forward, unchanged where already recorded)

1. **D-AUTH-1 — auth provider** — unchanged; gates mounting P-2…P-4 (they wait
   on the auth seam; the sync endpoint is designed but **NOT mounted** until the
   sync pipeline exists — API-12).
2. **`styleDna` vs `styleProfile` naming** — the PATCH request field is
   `styleDna` (§12.6 / inventory 07) while the entity/view is `styleProfile`
   (§13.2). Same value; reconcile to one name at M2 implementation.
3. **Goals** — no goals feature in the product; `weeklyGoal` is UI-only display
   copy (§3.1). If a user-set goal ships, it becomes a controlled
   `preferences`/`settings` key (P-3/P-5), **no new endpoint or table**.
4. **Onboarding swatches** — explicitly excluded (§3.2); the palette is derived
   analysis output with no stored field. A Color Profile (palette config) stays
   **PLANNED config** only.
5. **Appearance capability catalog** — client config today; forward server-serve
   under `/v1/knowledge/*` (M5, additive) if ever decided; **never per-user
   rows** (PR-12, HISTORY_AND_VERSIONING §5.12).
6. **Analysis-derived vocab codes** — `faceShape`/`skinTone`/`bodyType` value
   codes are finalized with the knowledge layer (K9.1); until then the contract
   pins them to runs and rejects free text.
7. **Avatar media** — `avatarMediaRef` is accepted only after M16 media uploads
   unseal (MS10.3); gated 422 before then.
8. All other open decisions from `API_CONTRACT_RULES.md` §16 and
   `AUTH_API.md` §8 remain open and are unaffected.

---

## 9. Report, assumptions, constraints

**What changed (this step):** added `docs/api/PROFILE_ONBOARDING_API.md` — the
field-level API contract for the profile / preferences / onboarding surface:
UpdateProfile (PATCH `/v1/users/me`), UpdatePreferences (PUT
`/v1/users/me/preferences`), SyncLocalData (POST `/v1/users/me/sync`), with
GetProfile and UpdateSettings referenced (AUTH_API §5.5 / M2) and an onboarding
sequence that requires **zero forced input**. Every operation carries the full
required attribute set — method, path, request schema, response schema,
validation, authentication, authorization, errors, **side effects**, and
**domain entities involved** (§5). Three task topics — **goals,
onboarding swatches, appearance capability progress** — were evaluated and
deliberately **NOT defined as APIs** (§3.1–§3.3), each with a forward contract.
Profile/preferences are **not** implemented.

**Skills used:** repository + documentation analysis (ACTION_API actions 28/32,
domain E1/E1.1, `TABLE_DEFINITIONS` `users`/`user_state`, TRX-3/6 sync, UC-5…9,
ERROR_HANDLING 12-category taxonomy, API_INVENTORY §5.3/§6, APPEARANCE_DOMAIN_
MODEL + HISTORY_AND_VERSIONING §5.12 config-only capability, DATA_MODEL_
INVENTORY `StyleStreakData` UI-only, live `onboarding_data.dart` /
`profile_mocks.dart` / `home_mock_data.dart` / `learning/models.dart`) —
documentation only.

**Files changed:** `docs/api/PROFILE_ONBOARDING_API.md` (new);
`CURRENT_STATE.md` (status).

**Validation run:**
- **Every defined operation traces 1:1 to the accepted inventory** — P-1→UC-6 /
  endpoint 06, P-2→UC-7 / 07, P-3→UC-8 / 08, P-4→UC-9 + UC-5 onboarding / 10,
  P-5→09. No invented endpoints: goals, swatches, and capability progress are
  explicitly excluded (§3.1–§3.3); paths/methods/auth/UC/errors identical to
  `API_CONTRACT_RULES.md` §12.6 and `API_INVENTORY.md` §5.3; the per-operation
  **domain-entity and side-effect** attributes are consistent with the
  inventory's §5.3 "related domain entities" and TRX-3/TRX-6 transaction
  boundaries.
- **Wire shapes match the P0 sketches (§13.2)** — `ProfileView`,
  `StyleProfile`, `Preferences`, `SyncRequest`, `SyncReceipt`, `Conflict`
  identical to the sketch; `ProfileUpdateRequest` uses the catalog's literal
  `styleDna` field name (§12.6) with the naming reconciliation recorded (§8.2).
  No field removed, renamed, or retyped; the only additions are documented
  gating notes (avatar media, derived-without-run), not new stored data (API-2).
- **Product grounding re-verified against the real repo** — vibe + analysis
  are optional and skippable (`vibe_select_screen.dart:90-96`, entry-screen
  "Explore Without Scanning"); `weeklyGoal` is a UI-only streak-card constant
  (`home_mock_data.dart:239-244`, DATA_MODEL_INVENTORY line 307); capability
  progress is static config with no per-user rows (APPEARANCE_DOMAIN_MODEL
  row 7, HISTORY_AND_VERSIONING §5.12); `preferredOccasions` + `styleType` are
  the only persisted style fields in `UserModel`.
- **Auth/authorization consistent** — all write endpoints auth + owner-only
  (OW-1, 404-not-403); `If-Match` version guard (409 `kind="version"`);
  Idempotency-Key on sync; frozen 12-category error codes; 401 +
  `WWW-Authenticate`, 429 + `Retry-After`.
- **`git status --short`:** `docs/api/` holds API_CONTRACT_RULES.md,
  API_INVENTORY.md, AUTH_API.md, PROFILE_ONBOARDING_API.md (untracked) +
  `CURRENT_STATE.md`; no code, directories, or files created.
- No `pytest` run needed: no code changed.

**Remaining issues / follow-ups:**
- P-2…P-4 are **not mounted** until the auth seam (D-AUTH-1) and the sync
  pipeline exist; the sync endpoint is designed now but must not return fake
  success before then (API-12).
- Naming reconciliation `styleDna` vs `styleProfile` (§8.2) and the
  analysis-derived vocab codes (§8.6) are decided at M2 with the knowledge
  layer.
- Goals and capability progress remain **open decisions**, not features — no
  speculative tables, rows, or endpoints (PR-12).
- Other open decisions unchanged: auth provider (D-AUTH-1) incl. refresh-
  session conditional, User fields, Today'sLookRecord (P1),
  RecommendationHistory (P3), conversation retention, K9.1 knowledge shape,
  media-privacy (MS10.3), feedback design.

**Assumptions recorded:**
- The vibe (`styleType`) is self-reported and may exist without an analysis
  run; analysis-derived fields are always pinned to a `sourceRunId`.
- `weeklyGoal` is display copy, not user data; no goals API until the product
  adds user-set goals (then a preference key, still no endpoint/table).
- Capability status is client-computed from config × the user's own data; the
  server is transparent and stores no capability state.
- Onboarding completion is client-side; the server only persists what the user
  actually provided (vibe, occasions, analysis-derived profile).

**Constraints honored:** no implementation (profile/preferences NOT created),
the live assistant contract untouched (F-5), no invented APIs (goals/swatches/
capability excluded; sync is the inventory's own UC-9/UC-5 path), scope limited
to `docs/api/PROFILE_ONBOARDING_API.md` + `CURRENT_STATE.md`.
## M5 addendum — implemented goal and structured-goal proposal

The implemented contract supersedes the earlier investigation's no-goal baseline. Profile → Preferences → Appearance goals collects one optional free-text note. Authenticated `PATCH /v1/users/me` trims the note before applying the 500 Unicode code point limit. Blank or `null` removes it and omission preserves it. The authoritative key is `UserState.preferences.appearance_goals`. ProfileView and auth-embedded ProfileView return `preferences.appearanceGoals`. Edits preserve budget, appearance evidence, and unrelated preferences. Repeating the same normalized value is a no-op under the existing profile write guard. Guest editing uses the existing device-local preference path.

| Surface | Current goal behavior |
|---|---|
| Profile and Preferences | Collect, hydrate, replace, and clear the explicit note. |
| AI Stylist chat | Uses the note as prompt context. Authenticated chat reads the owner row and ignores a stale client goal. Guest chat can carry local context. Chat requests are transient. |
| Onboarding and Home | Vibe, occasion and context are separate. No persistent goal collection or goal-based rule. |
| Hairstyle, Beard and Grooming | Face and temporary journey inputs remain separate. Desired Beard style is a run-local preference. Results and completion do not establish goal completion. |
| Discovery, Wardrobe and Outfit | Existing filters, fit and occasion requests are separate inputs. No goal-based eligibility, ranking or filtering. |
| Style Journey | Activity and saved looks track activity. They do not create or complete the goal note. |

### Proposed structured contract — owner decision required

Retain the free-text note and its current behavior while evaluating an optional, owner-authored structured contract. Establish field definitions, accepted values, optionality and cardinality before implementation. No taxonomy, priority, dates, completion or conversion is implied by existing notes.

| Proposed dimension | Decision needed |
|---|---|
| Desired outcome and optional target subject/category | Define what each expresses, which categories are useful, and which values remain free text. |
| Priority and time horizon | Decide whether users may explicitly order goals or attach time context. Define optionality and date units only if required. |
| Success criteria and status | Decide what evidence and explicit user action justify completion, reopening or removal. |
| Constraints, trade-offs and context | Define how goals reference existing dislikes, maintenance and budget. Approve conflict handling before deterministic decision use. |
| Ownership and lifecycle | Decide whether multiple goals, history, deletion and consented promotion from journeys are needed. Specify privacy, retention, versioning and merge behavior. |

The proposal requires explicit owner approval before API, storage or UI changes. Goal-based recommendation behavior requires separate Decision Engine validation. No automatic inference or persistence from chat, saved looks or completed analyses is proposed.

## M6 addendum — lifecycle and context boundaries

| Input | Collection, validation and lifetime | Actual consumers |
|---|---|---|
| Preferred occasions | Optional owner list in `UserState.preferences.preferred_occasions`. Preferences PATCH trims and deduplicates. Explicit `[]` or `null` saves an empty list. The existing R36 event feed remains an approved additive sync. | Home Today, wardrobe/outfit scoring, Discovery For You where catalog metadata matches, and authenticated Stylist context. Recorded empty list wins over a stale snapshot. |
| Current occasion, event, activity and fit | Request options and owner-scoped dated events are distinct from long-term preferences. Today uses eligible event context and a UTC date boundary. Event times are wall-clock values with no implicit conversion. | Home and outfit scoring use occasion and current request context under existing rules. Events and saved looks remain separate from inferred lifestyle. |
| Saved weather city and timezone | Weather city picker writes `settings.weather_location`. Existing coordinate aliases validate numeric ranges and reads round valid coordinates to two decimals. Canonical `null` clears the active location even if a legacy alias remains. Optional timezone is IANA-validated settings data. Guest city is local. | Home Today and authenticated Stylist resolve weather using their existing paths. An explicitly supplied valid current request location wins over saved settings. A missing location or provider result omits weather. No implicit timezone-based derivation was added. |
| Observed weather | Optional external context through the existing Open-Meteo adapter when configured. Timestamped forecast and configurable in-memory TTL, 30 minutes by default. No owner-profile write. | Home/Outfit weather compatibility and Stylist context. Discovery, Hairstyle and Grooming do not use this path. |
| Maintenance and dislikes | Optional owner preferences. Maintenance uses `low`, `medium`, `high`; dislikes use existing trimmed text. `null` clears the active key. | Stylist prompt context. Hairstyle and grooming maintenance labels describe results and do not implement personal maintenance-time filtering. |
| Budget | Optional profile `maxBudget`, finite `0`–`1,000,000`; null clears, missing remains unknown, zero is explicit. Separate Discovery Complete Looks request `max_budget` applies to catalog totals in INR. | Profile budget is Stylist context. The request-specific INR filter is deterministic and independent. |
| Wardrobe availability and exclusions | Owner wardrobe rows and explicit request fit, locks, or exclusions have item/request lifetime. | Existing eligibility and scoring rules where those inputs are supported. A temporary request does not overwrite the long-term preference profile. |

Style Journey activity and saved outcomes do not establish a routine, occupation or an inferred constraint. Current appearance and the optional goal note keep their own user-authored lifecycles. Device-local weather hints and mirrored location settings clear on authenticated session transitions, including legacy hints whose provenance cannot be established. This prevents them from carrying an account's city into Guest mode.

### Proposed M6 extension — owner approval required

| Decision | Proposed boundary |
|---|---|
| POL-16 — Routine, occupation, work environment and regular activities | Define purpose, optional user-authored vocabulary, validation and edit/clear semantics before introducing persistent data. Avoid appearance-based inference or occupation-based budget assumptions. |
| POL-17 — Comfort, dress requirements, personal fit, maintenance time and styling effort | E6B stores owner-authored daily styling and weekly upkeep in minutes. Comfort, dress and fit retain their existing contracts. Enforcement and compatibility policy remain open. |
| POL-18 — Context and constraint precedence | Approve explicit relationships among current requests, durable preferences, goals, exclusions and environmental data before implementing a cross-feature priority policy. Any future richer location or season contract needs a separate purpose, consent and retention decision. |

The proposed fields and cross-feature decision rules require implementation after approval. Converting calendar or weather data into inferred lifestyle, background location, generalized geocoding, and unapproved season inference remain outside the current provider contract.

## M7 addendum — style identity and consolidated expansion review

`styleType` is optional trimmed free text in `UserState.style_profile.style_type`. The Profile and Preferences editor presents existing archetype choices. Omission retains the current value and the scalar PATCH can explicitly clear it. M2 review and correction retain their existing meanings. Onboarding Vibe is an explicit local/context choice. A fetched archetype updates the app mirror without creating a learning event. Clearing a previously mirrored value removes it from the associated Vibe and learning mirrors. Authenticated Stylist takes archetype from the server, while the guest path can use its own request context. An explicit Home request Vibe remains an existing override.

| Feature | Shared information and actual use |
|---|---|
| Home | Style DNA, request Vibe, owned wardrobe, current occasion/event and weather. Existing fit, occasion and weather scoring only. |
| Discovery | Style archetype and supported product preference signals ground metadata-based ranking. The separate request INR cap filters Complete Looks. |
| AI Stylist | Owner profile, goal, constraints and wardrobe as context. Existing tools retain their own ranking boundaries. Explicit empty occasions and zero budget retain their meanings. |
| Wardrobe and Outfit | Owned inventory, request constraints, saved looks and existing feedback influence eligible items or ranking. No write to style identity. |
| Profile and Preferences | Explicit editing, evidence, clearing and settings. No ranking. |
| Initial Scan and Hairstyle | New image observations omit archetype. Profile-only Hairstyle uses accepted data and existing geometry reuse checks. Face shape ranks; skin/body/archetype contribute to completeness. |
| Beard and Grooming | Shared face reuse, run-local desired Beard style and existing soft preference rule. Density/color are not ranking inputs. |
| Style Journey | Owner activity and saved outcomes. Neither establishes a new goal or profile archetype. |

### Consolidated expansion index for owner review

Every row requires approval before expansion. Existing detailed appearance proposals retain field-level purpose, evidence, feasibility, storage and privacy in `docs/implementation/APPEARANCE_SCAN_DATA_CONTRACT.md`. Earlier goal and lifestyle proposals above remain the source for their detailed terms. Optional manual collection means explicitly user-authored data with an unknown state, owner-scoped storage and edit/clear/delete semantics. Inference, when proposed, requires independent validation and consent. The current implementation remains the authority for existing fields.

| Proposal | Existing implementation and missing capability | Proposed means, evidence, lifecycle and dependency |
|---|---|---|
| Additional personal baseline | Account identity and current scalars exist. G1 adds four optional manual facial descriptors through the existing style-profile lifecycle; other baseline fields remain unapproved. | Manual opt-in only after field/purpose selection, validation and privacy review. No image inference. POL-10 remains open for additional fields. |
| Detailed face | Shared experimental facial evidence exists. G1 adds manual forehead-height, jawline, chin and cheekbone-prominence descriptions; true forehead/hairline observation and anatomical cheekbone measurement remain missing. | Use the approved self-report values as descriptors only. Extend measurement or scoring only after calibration and a separate decision. Keep raw landmarks private. APP-01–04. |
| Detailed hair | E2A/G1/G2 add optional current type, density, texture, length category, color, hairline, coverage pattern, growth direction, cowlick and centimetre length plus current style. Extraction and scoring remain unsupported. | Use the implemented manual semantics only. Separate observed current state from desired look. Validate consented image proxies only after approval. POL-11 local collection implemented; APP-05/07 and EXT-07 remain open. |
| Durable beard | E2A/G1/G2 add optional persistent presence, current style, coverage pattern, growth direction, centimetre length, density, color and length category. Extraction and scoring remain unsupported. | Use the implemented manual semantics with unknown distinct from no beard. Image feasibility unverified. Keep desired journey values out of authoritative current state. POL-12 local collection implemented; APP-06/07 and EXT-07 remain open. |
| Independent skin | Manual shade codes exist. Undertone, complexion and visible characteristics lack a separate contract or extraction. | User-authored vocabulary first. Any image proposal needs calibrated evidence, explicit consent and no sensitive inference. POL-13, APP-08. |
| Detailed body | Manual body category and separate fit metadata exist. Measurement/size conversion and extraction are unsupported. | Approve optional measurement units, size provenance and privacy rules. No precise measurement from uncalibrated photos. POL-14, APP-08. |
| Structured goals | E4 adds explicit owner-authored multiple goals and status. G4 adds desired changes, characteristics to preserve and acceptable tradeoffs. The legacy note remains independent. | POL-15 remains open for history, automatic learning, precedence and Decision Engine consumption. |
| Detailed preferences and style identity | E5A adds optional explicit preferred/disliked/excluded aesthetics, colors and materials using existing vocabularies, with versioned sparse PATCH and a ProfileView options map. E5B wires preferred aesthetics, colors and materials into existing Discovery/Home scoring and all six groups into the authenticated AI Stylist context; disliked and excluded groups remain context-only. G4 adds explicit pattern and garment category groups for profile collection. | Aliases, richer provenance and negative-group enforcement remain open. POL-19 remains partial. |
| Lifestyle and practical constraints | E6A and E6B implement manual lifestyle and practical constraints. POL-07/08 store currency and bounds. | POL-09 affordability and POL-18 precedence remain pending. |
| Situational context | Existing event, request and coarse weather context work. Richer location/time and comparison policies unapproved. | Prefer request lifetime. Require purpose, consent, validation and retention approval before collecting richer data. POL-18. |
| Learning and update policy | POL-20 partial. E7C owner controls, evidence cutoff, removal protection, separate dismissal reset and the `/v1/looks/for-you` saved-look gate are implemented and locally verified. | EXT-06/08 confirmation remains pending. Retention, permanent erasure, historical provenance and broader evidence policies remain open. |

Suggested order: verify existing approved scope externally in parallel with owner contract review. Implement approved collection and evidence next, then the corresponding ownership, lifecycle and learning controls. Validate knowledge, candidate metadata and decision relevance before scoring. Keep unrelated defects, including the previously known Profile on-device layout failures, outside this integration.
