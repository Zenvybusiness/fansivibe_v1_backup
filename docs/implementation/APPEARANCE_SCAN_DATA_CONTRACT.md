# REAL Appearance Scan Data Contract

## G6 — Combined appearance and owner preferences

G6 verifies G1 facial details, G2 current hair and beard, and G3 skin and body values alongside explicit goals and preferences. A versioned profile update can change one physical value while preserving independent evidence and unrelated information. The manual, image-estimate, accepted/corrected, run-snapshot and saved-recommendation lifecycles remain distinct. See the [integrated matrix](../backend/DECISION_ENGINE_ARCHITECTURE.md#g6-field-lifecycle-and-consumer-matrix) and [external workflows](../../CURRENT_STATE.md#consolidated-external-verification-register-module-2-g6).

## G3 — Optional manual skin and body details

| Profile wire field | Storage key | Accepted self-report |
|---|---|---|
| `skinSurfaceAppearance` | `skin_surface_appearance` | `matte`, `balanced`, `shiny`, `mixed`, `other`. Visible appearance only. |
| `skinVisibleTexture` | `skin_visible_texture` | `mostly_smooth`, `visibly_textured`, `mixed`, `other`. |
| `skinToneEvenness` | `skin_tone_evenness` | `mostly_even`, `varied`, `other`. |
| `neckCircumferenceCm` | `neck_circumference_cm` | Manual centimetres, finite and positive. Around the base of the neck. |
| `upperArmCircumferenceCm` | `upper_arm_circumference_cm` | Manual centimetres, finite and positive. Around the fullest upper arm. |
| `thighCircumferenceCm` | `thigh_circumference_cm` | Manual centimetres, finite and positive. Around the fullest thigh. |
| `inseamCm` | `inseam_cm` | Manual centimetres, finite and positive. Crotch seam to desired trouser hem. |
| `armLengthCm` | `arm_length_cm` | Manual centimetres, finite and positive. Shoulder point to wrist. |
| `torsoLengthCm` | `torso_length_cm` | Manual centimetres, finite and positive. Base of neck to natural waist. |
| `torsoLegProportion` | `torso_leg_proportion` | `relatively_longer_torso`, `balanced`, `relatively_longer_legs`, `other`. |
| `shoulderSlope` | `shoulder_slope` | `relatively_level`, `moderately_sloped`, `noticeably_sloped`, `other`. |
| `usualPostureAppearance` | `usual_posture_appearance` | `mostly_upright`, `shoulders_forward`, `variable`, `other`. |

These fields reuse the owner-scoped `UserState.style_profile` JSONB object, per-field evidence, `currentAppearanceOptions`, versioned sparse PATCH, explicit clear and no-op semantics. Measurements use the existing `positive_cm` validation and `self_reported_cm` evidence; no new upper bound or derived ratio is introduced. Omission preserves, null clears, and identical normalized updates preserve version and evidence. Unsupported values, booleans used as numbers, nonpositive/nonfinite measurements and stale versions are rejected.

Skin descriptors are subjective visible self-reports, independent of skin tone and undertone. They do not infer disease, ethnicity, health conditions or causes, and do not duplicate a complexion scale. Proportion and posture descriptors are clothing-fit/appearance self-reports, not clinical or anatomical assessments, and do not infer posture disorders, disability or health conditions. All fields are manual-only, not image-extracted, and no current recommendation consumer reads them. POL-13/POL-14 local manual collection is implemented; APP-08 extraction, scoring and broader collection remain open. E3B/E3C selective review and existing ratios, sizes and fit rules are unchanged. Local coverage is in `backend/tests/test_skin_body_review.py` and `test/skin_body_editor_test.dart`; revision-0041 and browser durability remain under EXT-06/08 and extraction remains under EXT-07/V3C.

## G2 — Optional manual hair and beard details

| Profile wire field | Storage key | Accepted self-report |
|---|---|---|
| `hairCoveragePattern` | `hair_coverage_pattern` | `even`, `front_less_dense`, `crown_less_dense`, `temples_less_dense`, `multiple_areas_less_dense`, `other`. Visible pattern, independent of overall density. |
| `hairGrowthDirection` | `hair_growth_direction` | `forward`, `backward`, `sideways`, `mixed`, `other`. Visible natural or styled direction. |
| `cowlickPresent` | `cowlick_present` | Boolean. False is confirmed absence. Null is unknown. |
| `hairLengthCm` | `hair_length_cm` | Optional manual centimetres, finite and greater than zero, maximum 300. Approximate representative strand from root to tip. |
| `beardCoveragePattern` | `beard_coverage_pattern` | `even`, `patchy`, `cheeks_less_dense`, `chin_less_dense`, `moustache_less_dense`, `other`. Visible pattern, independent of overall density. |
| `beardGrowthDirection` | `beard_growth_direction` | `downward`, `sideways`, `mixed`, `other`. Visible direction the beard lies. |
| `beardLengthCm` | `beard_length_cm` | Optional manual centimetres, finite and greater than zero, maximum 150. Approximate representative hair from skin to tip. |

These fields reuse the owner-scoped `UserState.style_profile` JSONB object, per-field evidence, `currentAppearanceOptions`, versioned sparse PATCH, explicit clear and no-op semantics. Accepted measurements record `measurement_method: "self_reported_cm"`. Omission and null stay unknown; boolean false is distinct. Unsupported choices, booleans used as numbers, nonpositive or nonfinite values and values above the limits return 422. Length limits are input bounds, not biological thresholds.

An accepted `beardPresent:false` atomically clears all seven current beard-specific fields and evidence; a contradictory non-null dependent value returns 422. Flutter confirms removal of populated details. The server requires an acknowledgement flag for image review that removes existing details; manual PATCH uses the explicit versioned false value. Desired beard style and unrelated profile data are preserved. Coverage and growth are descriptive visible self-reports, not medical findings, cause, speed or hair-loss inference. Length categories and measurements remain independent; there is no automatic conversion.

The fields are not image-extracted and no current recommendation consumer reads them. E2B/E2C remain limited to their existing nine fields, and E2A editors expose the seven fields manually. Local coverage is in `backend/tests/test_current_hair_beard.py` and `test/current_appearance_editor_test.dart`; revision-0041 and browser durability remain under EXT-06/08 and extraction remains under EXT-07/V3C.

## E3C — Owner review of skin and body observations

E3B/E3B.1 extraction remains run-scoped. Authenticated Preferences → Skin and body details → Analyze body appearance offers an optional review of the three available estimates. Each observation can be accepted unchanged, left unaccepted, or corrected with the existing canonical selectors. Nothing is written until the owner saves a selection.

`PATCH /v1/users/me` takes a standalone `skinBodyReview {runId, selections}` with the required `expectedVersion`, submitted separately from other preference fields. `selections` holds one to three of `skinTone`, `bodyType` and `bodyShape`. Omit an unselected observation. Null accepts the stored estimate; a different canonical value corrects it manually. Eligibility reuses the E2C owner-scoped policy: completed `outfit` or `hairstyle` run, a `skinBodyObservations` mapping present, `analysisKind` absent or `bodyAppearance`, per-field `source_run_id` match, `ollama-vision-v1` source, `skin-body-vision-v1` contract, `estimated` status, a non-empty model version, a well-formed analysis timestamp and a twenty-four hour window measured from capture time when present, otherwise analysis time. Missing and other-owner runs return 404, unsupported/absent/malformed selections return 422, and stale profiles or expired observations return 409.

The version check, active evidence update and write share the existing locked UserState update with `review_confirmed_beard_clear=False`, so the six-scalar attestation and attribute history registry are not expanded. An accepted unchanged value keeps the original image provenance with a separate `accepted_at` and unknown confidence. A correction replaces active evidence with user provenance and no `accepted_at`. Unselected observations, explicit clears, measurements, ratios, clothing sizes, preferred fit, goals and `facial_profile` remain untouched. `skinTone` acceptance is contract-ready but never enabled by an invented reference: the canonical `w00`–`w05`/`c00`–`c05` codes are only offered when a run actually produced one, and `FANSIVIBE_VISION_SKIN_REFERENCE` still defaults to abstention. Guest snapshots have no acceptance path. Recommendation use and extraction scope retain the E3B boundaries.

`currentAppearanceOptions` now also exposes `skinTone` and `bodyType` from the E3C review registry, alongside the existing six scalars. Analysis history labels body runs as "Body appearance" in the list row, semantics label, icon and detail header; `analysisKind` lives in `result`, which the PR-5 summary projection omits, so the already-projected `engine_version == body-appearance-v1` marker is the compatible list discriminator.

### E3C external acceptance

Use the EXT-13 revision-pinned `0041` harness with history disabled and `python -m alembic current` recorded before and after. From `backend`, run the deterministic preflight `python -m pytest -q -p no:cacheprovider tests/test_skin_body_review.py tests/test_current_hair_beard.py tests/test_vision_appearance_adapter.py` with the test DB unset. Seed two owners, a fresh completed deterministic owner body-appearance run carrying `skinBodyObservations`, accepted measurements, clothing sizes, fit, a goal and a saved look.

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

Expect 200, durable accepted values with source-run evidence on `bodyType`, user provenance on corrected `bodyShape`, and unchanged measurements, sizes, fit and `facial_profile`. Repeat the PATCH with the old version for 409 and with owner B's authentication for 404. Send an unsupported field, an absent observation, an unrelated `analysisKind` and an extra `confirmBeardClear`-style key for 422. Replay with an expired fixture for 409. Restart and verify the active fields, evidence and raw run observation independently. EXT-06/08 repeat partial acceptance, correction, cancel, failed-save reload, stale-version reload and account switching in the Flutter body workflow. Verify guest Hairstyle and Initial Save retain their existing behaviour. No live provider is needed.

## E3B.1 — Optional full-body capture

Authenticated Preferences → Edit skin and body details → Analyze body appearance opens optional gallery selection, local preview, replacement and submission. Guidance asks for a clearly framed full body, adequate lighting, neutral standing pose where practical, level perspective and ordinary clothing with a visible silhouette. No exposed skin or readable face is required.

`POST /v1/analysis/body-appearance` validates JPEG, PNG or WebP using the existing bounded format/dimension checks and normalization. The server selects the dedicated body-only prompt on the existing Ollama adapter. One normalized image call evaluates the existing independent `bodyType` and `bodyShape` codes. It abstains without a single unambiguous subject, usable lighting and sufficient field-specific framing, visibility, silhouette, pose and perspective. These suitability declarations come from the provider. Decode checks establish image integrity and bounds. Live evaluation must establish actual capture suitability and classification quality.

The owner run uses existing `analysis_runs` persistence with seeded `outfit` run type, engine `body-appearance-v1`, and result `analysisKind: bodyAppearance`. The separate marker avoids a new run-type migration and distinguishes it from the outfit recommendation workflow. No raw photo is persisted. Existing media metadata and retention boundaries apply. The workflow has no UserState, learning or ranking write. Closing the dialog stops local handling. An already submitted run can finish under the same owner. No guest submit or transfer is added.

### Skin-tone reference decision

The existing approved artifacts define the twelve code labels and manual selectors. They supply no approved visual reference for classification. The adapter accepts an owner-approved JSON map from canonical codes to reviewed visual reference descriptions in `FANSIVIBE_VISION_SKIN_REFERENCE`. Keep the setting empty until the owner approves reference sources and rights, code-to-reference correspondence, allowed lighting and color controls, and acceptance criteria. Assign each approved reference set an identifier and revision, record it with the model, prompt/contract version and fixture manifest, and carry it in observation provenance before a production release. Re-evaluate after any reference, model or capture-protocol change. Use consented diverse examples and matched unsuitable controls to measure code agreement, abstention and repeatability. This path does not establish independent undertone. The dedicated body workflow excludes skin tone even when a reference is configured.

### E3B.1 external acceptance

Use revision 0041 with `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false` and record `python -m alembic current` before and after. From `backend` first run `python -m pytest -q -p no:cacheprovider tests/test_vision_appearance_adapter.py tests/test_ephemeral_analysis.py tests/test_current_hair_beard.py tests/test_hairstyle_image_router.py` with the test DB unset. EXT-07 then uses the existing authorized local `qwen3-vl:4b-instruct` configuration and consented fixtures. No skin reference is needed.

```powershell
# Set $fansivibeBase, $ownerToken, $secondOwnerToken, $fixture and a unique $attemptKey.
curl.exe -sS -H "Authorization: Bearer $ownerToken" -H "Idempotency-Key: $attemptKey" -F "image=@$fixture;type=image/jpeg" "$fansivibeBase/v1/analysis/body-appearance"
# Set $runId to the returned run_id and poll until completed or failed.
curl.exe -sS -H "Authorization: Bearer $ownerToken" "$fansivibeBase/v1/analysis/runs/$runId"
curl.exe -sS -H "Authorization: Bearer $secondOwnerToken" "$fansivibeBase/v1/analysis/runs/$runId"
curl.exe -sS -H "Authorization: Bearer $ownerToken" "$fansivibeBase/v1/users/me"
```

Test diverse silhouettes and ordinary clothing under good light, then matched examples with loose clothing, poor light, head/feet cropping, face-only framing, multiple people, atypical pose and perspective distortion. Require abstention on unsuitable captures, including face-only and ambiguous subjects. Report field-specific reference agreement, abstention and repeatability over at least three submissions per fixture. Record model build and the fixture protocol. E3B.1 local tests validate routing and evidence with simulated outputs.

For EXT-13, seed manual values and clears, measurements, ratios, sizes, and fit. Submit with a deterministic provider, restart and check persistent owner results, second-owner 404 and unchanged ProfileView. Repeating a key with identical bytes returns the original run. EXT-06/08 exercise browser gallery selection, replacement, cancel, failure/retry, partial/empty results, late response after account switch and return to manual editing. Verify guest initial and Hairstyle paths retain face-only behavior.

## E3B — Skin and body image observations

| Field | Manual authority | Provider integration and reachable workflow |
|---|---|---|
| `skinTone` | Existing M1 shade code and explicit lifecycle | Initial Scan and image Hairstyle can request a reference match in their existing appearance call when an approved visual reference is configured. The repository supplies code labels only. With no configured reference, the adapter abstains. The code carries no independent undertone finding. |
| `bodyType` | Existing M1 category | Requires explicit full-body mode. E3B.1 connects the existing four categories to the dedicated body capture. |
| `bodyShape` | E3A descriptive silhouette | Requires explicit full-body mode. E3B.1 connects the existing five silhouettes, assessed independently of body type. |

The existing Ollama adapter accepts a server-approved JSON code-to-reference map via `FANSIVIBE_VISION_SKIN_REFERENCE`. A code must be in the canonical registry and in the configured map. This is an integration seam for approved visual reference descriptions. Release requires independent validation of the mapping and lighting protocol. Skin estimates require visible unobstructed skin and usable lighting. Full-body estimates need uncropped, clear silhouette, a neutral pose and undistorted perspective. Clothing, occlusion, pose and perspective can require abstention. Provider declarations remain unverified. The existing face gate still applies. No extra provider request is made per existing image.

The additive `skinBodyObservations` snapshot member uses the E2B evidence projection with model, source-run identifier, `skin-body-vision-v1`, analysis time, limitations and unknown confidence. Current uploads supply no trusted capture timestamp. Authenticated results are owner-run scoped and guest results ephemeral. Estimates stay outside the legacy scalar `appearance` values and their reconciliation. Legacy adapters retain the established scalar behavior. ProfileView, E3A measurements and ratios, preferences, saves and ranking receive no new estimate inputs. Flutter's existing result maps tolerate the additive member. E3C acceptance is recorded in the E3C entry above.

Independent undertone, exact height, measurements, derived proportions, clothing sizes, preferred fit, weight, BMI, ethnicity, medical characteristics, health and attractiveness are excluded from extraction. Complexion, visible skin characteristics, posture and additional anatomy remain unresolved.

### E3B external acceptance

Use the existing EXT-07 configured local provider `qwen3-vl:4b-instruct` and revision 0041, history disabled, for EXT-13 persistence. Record the model build and use the existing Ollama host and timeout settings. From `backend`, run the deterministic preflight `python -m pytest -q -p no:cacheprovider tests/test_vision_appearance_adapter.py tests/test_ephemeral_analysis.py tests/test_current_hair_beard.py tests/test_hairstyle_image_router.py` with the test DB unset. Record the external database revision before and after using `python -m alembic current`. Run the existing live transport smoke `python -m pytest -q tests/test_image_analysis_e2e.py::test_live_ollama_vision_model_verification` separately.

Run the existing E2B authenticated and ephemeral curl commands with consented face JPEGs. With default configuration expect `skinBodyObservations` to be absent. Repeat on the authorized verification backend with `FANSIVIBE_VISION_SKIN_REFERENCE` set to approved JSON reference descriptions and expect only referenced, canonical skin codes where skin and lighting meet the agreed protocol. Require abstention on body fields even when a full-body image is submitted through a face-mode endpoint. For adapter-only full-body verification set `$env:FANSIVIBE_E3B_FIXTURE` to a consented image path and, from `backend` in the external environment, run:

```powershell
python -c "import os; from pathlib import Path; from uuid import uuid4; from app.ai.vision_appearance_adapter import OllamaVisionAppearanceAdapter; p = OllamaVisionAppearanceAdapter().analyze(media_ref={}, user_id=uuid4(), image_bytes=Path(os.environ['FANSIVIBE_E3B_FIXTURE']).read_bytes(), capture_scope='full_body'); print(p.skin_body_observations.to_wire('external-fixture') if p.skin_body_observations else {})"
```

Test diverse skin tones and self-described silhouettes with agreed reference labels, clear neutral-light captures and matched samples with filters, makeup, shadows, occlusion, cropping, loose clothing, distorting pose or perspective. Record per-field reference agreement, false emission on unsuitable captures, abstention rates and label repeatability over at least three repetitions per image. Record unknown confidence separately. When using production provider calls, split face-gate failures from field abstentions.

For EXT-13, persist a deterministic E3B estimate in an authenticated run, restart and verify the owner still sees it and a second owner gets 404. Seed accepted tone/type, silhouette, measurements, ratios, clothing sizes and fit, then clear tone while a conflicting image run is in flight. Verify the accepted profile and explicit clear remain unchanged. Guests receive no owner rows. EXT-06/08 repeat current Flutter result hydration, guest Save and editor reads without estimate promotion.

## E3A — Self-reported skin and body information

| Wire field | Authoritative key | Self-report instructions and validation |
|---|---|---|
| `skinUndertone` | `skin_undertone` | Choose `warm`, `cool` or `neutral` from descriptive guidance. Independent of the existing skin tone codes. |
| `bodyShape` | `body_shape` | Choose a descriptive silhouette: `rectangle`, `triangle`, `inverted_triangle`, `hourglass` or `oval`. Independent of body type and measurements. |
| `heightCm` | `height_cm` | Standing height without shoes. |
| `shoulderWidthCm` | `shoulder_width_cm` | Measure between the outer shoulder points. |
| `chestCircumferenceCm` | `chest_circumference_cm` | Measure around the fullest chest area. |
| `waistCircumferenceCm` | `waist_circumference_cm` | Measure around the natural waist. |
| `hipCircumferenceCm` | `hip_circumference_cm` | Measure around the fullest hip area. |

The five measurements require a finite positive JSON number in centimetres. Each physical field is optional, independently nullable and stored in owner `UserState.style_profile` with `_provenance_<key>`. Manual evidence has user source, observation time, unknown confidence and no attestation flag. Measurements also record `self_reported_cm`. Identical normalized writes preserve time and version. Null removes active data and evidence. Flutter collection is in Preferences → Edit skin and body details. The same ProfileView returns the accepted values and evidence.

`bodyProportions` computes waist-to-hip circumference, chest-to-waist circumference and shoulder-width-to-height from valid manual inputs. These dimensionless values are read-only projections with input field references and method `manual_cm_ratio_v1`. Clearing either input removes the ratio. Clothing sizes and category fits are separate preference records. They use the existing garment categories and FFO fit vocabulary. The new preferences have no recommendation consumers.

E3B needs a typed, abstaining adapter contract with approved evidence, capture/source metadata and consented quality validation for each eligible field. Undertone needs lighting and color-reference validation. Silhouette classification needs an approved capture protocol and repeatability across pose, framing, clothing and occlusion. Start with run-scoped observations and preserve manual authority, clears and owner isolation. Any promotion requires an explicit policy. Uncalibrated images cannot supply precise height or measurements or seed these ratios. Complexion, visible skin characteristics, posture and additional anatomical contracts remain unresolved. No image extraction was added in E3A.

## E2C — Owner-controlled acceptance

E2B extraction remains run-scoped. The authenticated image Hairstyle and Initial Scan results offer optional review of the nine E2B fields. The editor compares the image estimate against the current accepted profile and exposes canonical corrections. The versioned review PATCH resolves evidence from the owner's fresh completed run and writes only explicitly selected fields into the existing UserState storage.

An accepted estimate retains its image source, run, model and timing with a separate `accepted_at` timestamp and unknown confidence. A different selected value takes manual provenance and replaces active image evidence. The retained run remains the source for the original observation. Explicitly chosen beard absence needs acknowledgement before removing current beard details. Guest snapshots have no acceptance path. See the profile API contract for freshness, validation and external acceptance checks. Recommendation use and extraction scope retain the E2B boundaries.

## E2B — Image hair and beard observations

| Attribute | Manual input | Ollama observation when the feature is clearly visible |
|---|---|---|
| `hairType` | Existing M1 | Canonical curl pattern |
| `hairDensity` | Existing M1 | Apparent density, independently of length |
| `hairLengthCategory` | E2A | Descriptive visible length |
| `hairColor` | E2A | Visible color under usable lighting |
| `hairlineBoundaryShape` | E2A | Visible contour |
| `beardPresent` | E2A | Strict boolean. False requires a clear, bare beard area |
| `beardDensity` | E2A | Apparent density |
| `beardColor` | E2A | Visible color |
| `beardLengthCategory` | E2A | Descriptive visible length |
| `hairTexture`, `currentHairstyleId`, `currentBeardStyleId` | E2A | Unsupported. Strand thickness and reliable catalog matching need separate evidence |

The existing Ollama appearance chat requests the observations in the same image call as face shape. `hair_beard` is optional. Each candidate requires the canonical field value and `visibility: "clear"`. Omitted, obscured, cropped, poorly lit, ambiguous, malformed and unsupported fields abstain. A validated false beard presence with validated beard details drops the beard group. Existing face analysis failure handling is preserved. The provider's visibility claim and classifications require external evaluation.

All nine fields share the same lifecycle. Authenticated Initial Scan and image Hairstyle place estimates in `analysis_runs.result.hairBeardObservations`. Their guest endpoints return the same shape ephemerally. The typed projection includes the field value, estimated status, adapter, model, contract version, analysis time, source run identifier, limitations and nullable capture time. The upload contract supplies no trusted capture timestamp. Evidence quality remains unknown and confidence is null. Raw model output and images are excluded. Beard and Grooming currently submit profile or request inputs and perform no image inference.

Accepted values retain the existing UserState lifecycle. The image path writes no hair or beard value into UserState, including on conflict, absence or stale completion. E2C adds separate explicit owner review for eligible runs. Profile hydration and the E2A editor continue to consume accepted values. There is no automatic promotion or recommendation use.

Coverage patterns, growth direction, cowlick, exact measurements, image strand thickness and unsupported current-style catalog matching remain outside E2B extraction; G2 supplies their optional manual lifecycle only. Local transport and pathway coverage is in `test_vision_appearance_adapter.py` and `test_ephemeral_analysis.py`. External quality is pending EXT-07 and durable owner-run persistence is pending EXT-12.

### E2B external acceptance

For EXT-07, use a disposable authorized backend with `FANSIVIBE_VISION_MODEL=qwen3-vl:4b-instruct`, configured local `FANSIVIBE_VISION_HOST`, `FANSIVIBE_VISION_TIMEOUT_S=60.0`, and vision enabled. Record the model build, settings and fixture references. From `backend` run `python -m pytest -q -p no:cacheprovider tests/test_vision_appearance_adapter.py tests/test_ephemeral_analysis.py` for deterministic checks and `python -m pytest -q tests/test_image_analysis_e2e.py::test_live_ollama_vision_model_verification` for the existing live provider smoke. The smoke checks transport and existing face behavior. Evaluate E2B fields by submitting the additional consented fixture set below.

```powershell
# Set $fansivibeBase, $ownerToken, $secondOwnerToken and $fixture in the external runner.
curl.exe -sS -F "image=@$fixture;type=image/jpeg" "$fansivibeBase/v1/analysis/hairstyle/ephemeral"
curl.exe -sS -F "image=@$fixture;type=image/jpeg" "$fansivibeBase/v1/analysis/outfit/ephemeral"
curl.exe -sS -H "Authorization: Bearer $ownerToken" -F "image=@$fixture;type=image/jpeg" "$fansivibeBase/v1/analysis/hairstyle"
curl.exe -sS -H "Authorization: Bearer $ownerToken" -F "image=@$fixture;type=image/jpeg" "$fansivibeBase/v1/analysis/outfit"
# Set $runId to each returned run_id in turn, and poll until terminal.
curl.exe -sS -H "Authorization: Bearer $ownerToken" "$fansivibeBase/v1/analysis/runs/$runId"
curl.exe -sS -H "Authorization: Bearer $secondOwnerToken" "$fansivibeBase/v1/analysis/runs/$runId"
curl.exe -sS -H "Authorization: Bearer $ownerToken" "$fansivibeBase/v1/users/me"
```

Use consented single-subject photos with reference labels for each visible field, including clear bare face, clear stubble and longer beard, several curl patterns and lengths, color variation, and visible hairline contours. Pair each with a suitable obscured or difficult counterpart such as headwear, out-of-frame hair, low light, partial hairline and covered beard area. Include no-face and multiple-face fixtures for the existing face gates. Compare each emitted canonical value with reference labels, record disagreements and abstentions per field, and repeat each image at least three times to report label and abstention repeatability. Require abstention on unobservable fields, particularly beard presence with an obscured beard area. Retain unknown confidence and report accuracy separately from coverage. Do not infer accuracy from the provider confidence field.

For EXT-12, use revision 0041 with history disabled and verify the revision via `python -m alembic current` before and after. Use the E2A versioned PATCH fixture to seed conflicting manual values, an explicit no-beard report or accepted beard details, and an explicitly cleared field. Delay a deterministic image result until after the clear. Verify both owner image runs persist their separate estimates across restart. The second owner sees 404, the profile retains accepted values and clears, and guest requests produce no owner rows. Verify no evidence is promoted by Save. For EXT-06/08, repeat through the Flutter client and browser, checking that existing analysis results hydrate, accepted editor values survive reload/account switching, and profile-only Beard and Grooming flows remain unchanged.

## E2A — Approved manual current hair and beard

| Profile wire field | Storage key | Accepted self-report |
|---|---|---|
| `hairTexture` | `hair_texture` | Strand thickness: `fine`, `medium`, `coarse`. Hair type still describes curl pattern. |
| `hairLengthCategory` | `hair_length_category` | Descriptive current length: `very_short`, `short`, `medium`, `long`, `very_long`. |
| `hairColor` | `hair_color` | Visible color: `black`, `dark_brown`, `brown`, `light_brown`, `blonde`, `red`, `gray`, `white`, `multicolor`, `other`. |
| `hairlineBoundaryShape` | `hairline_boundary_shape` | Visible contour: `straight`, `rounded`, `m_shaped`, `other`. Shared hairline field. |
| `currentHairstyleId` | `current_hairstyle_id` | Active hairstyle catalog code. Leave unset if no catalog cut describes the current cut. |
| `beardPresent` | `beard_present` | Boolean. False is explicit absence. Null clears to unknown. |
| `currentBeardStyleId` | `current_beard_style_id` | Active code in the existing beard look catalog. Separate from the run-local desired style. |
| `beardDensity` | `beard_density` | Current visible density: `sparse`, `medium`, `dense`. |
| `beardColor` | `beard_color` | Same visible color vocabulary as `hairColor`. |
| `beardLengthCategory` | `beard_length_category` | Descriptive current length: `stubble`, `short`, `medium`, `long`. |

The ten E2A fields and seven G2 additions have optional manual controls in Preferences → Edit current appearance, including the seven G2 fields. They use the owner-scoped `UserState.style_profile` JSONB object with per-field `_provenance_<field>` metadata. PATCH omission preserves state. Null removes the value and its evidence. A changed manual entry gets user provenance, submission time, unknown confidence and no explicit confirmation. Identical submissions preserve both time and version. A version-guarded false beard update atomically clears conflicting current beard details and their evidence. Flutter asks before removing set details. The owner API and auth-embedded profile expose accepted values and evidence, with no provider diagnostics or images.

The catalog covers a limited set of recommendation looks. It may omit a user's current cut or beard style. The selector offers an unset option. Saved looks and desired styles remain separate. The manual-only G2 fields have no extraction or recommendation consumers. E2B/E2C support separate run estimates and selective acceptance on the approved subset of E2A and baseline fields. G2 coverage, growth and centimetre measurements are manual only; extraction remains unsupported. Visible color carries no natural/dyed classification. Coverage and hairline contour carry no health interpretation.

E2B requires an adapter result with optional typed observations, canonical per-field validation, explicit abstention, independent capture and source-run metadata, and evidence-based confidence only where supported. A reconciliation path must protect user values and reviewed clears against stale results and enforce beard consistency without promoting desired styles, guest observations or saved looks. Validate partial and malformed output with deterministic fixtures before running a separate consented live extraction quality check under EXT-07. E2A introduces no extraction writes. Local acceptance uses `tests/test_current_hair_beard.py` and `test/current_appearance_editor_test.dart`. External persistence and client acceptance are tracked in EXT-12, EXT-06 and EXT-08.

## G1 — Optional manual facial descriptors

| Profile wire field | Storage key | Accepted self-report |
|---|---|---|
| `foreheadHeightCategory` | `forehead_height_category` | `short`, `medium`, `tall`. Relative visible proportion, not a measurement. |
| `jawlineShape` | `jawline_shape` | `rounded`, `angular`, `tapered`, `other`. |
| `chinShape` | `chin_shape` | `rounded`, `pointed`, `square`, `other`. |
| `cheekboneProminence` | `cheekbone_prominence` | `low`, `moderate`, `high`. Self-reported visible prominence, not cheekbone width. |

These four optional values use the established `UserState.style_profile` JSONB storage, `currentAppearanceOptions`, versioned sparse PATCH, per-field evidence and clear semantics. Omitted fields remain unknown, explicit `null` removes the value and evidence, and identical submissions are no-ops. A changed value records user provenance, submission time, unknown confidence and no explicit confirmation. `hairlineBoundaryShape` is reused rather than duplicated.

The descriptors are explicit self-report only. They do not write `facial_profile`, infer measurements from geometry, alter scan output or feed scoring, ranking, prompt context or completion rules. Flutter exposes them in the existing Current appearance editor under a Facial details section. Local coverage is in `backend/tests/test_current_hair_beard.py` and `test/current_appearance_editor_test.dart`; revision-0041 and browser persistence remain under EXT-06/08.

**Repository:** fansivibe_v1_backup
**Stage:** STEP 10 — Data design only
**Date:** 2026-08-15
**Rule:** DO NOT modify application code, database, API contracts, dependencies, AI models, or UI.

---

## STEP 1 — APPEARANCE DOMAIN DATA

Based strictly on the audit and existing domain model, the appearance information Fansivibe actually needs is derived from the existing `AppearanceProfile` value object, the `AnalysisRun` model, and the decision engine. No new attributes are invented.

### 1.1 Separated Attribute Taxonomy

| Category | Attribute | Type | Nullable | Allowed Values | Confidence | Source | Persisted | User-Editable | Inferred | Used by Decision Engine |
|---|---|---|---|---|---|---|---|---|---|---|
| **OBSERVED** | `faceShape` | str | nullable | vocab: `oval`, `round`, `square`, `heart`, `diamond`, `rectangular` | derived | image analysis (or profile) | yes (in `result`) | no (system-derived) | yes | yes |
| **OBSERVED** | `skinTone` | str | nullable | vocab: warm/cool + level codes | derived | image analysis (or profile) | yes (in `result`) | no | yes | yes |
| **OBSERVED** | `bodyType` | str | nullable | vocab: `slim`, `average`, `curvy`, `plus` | derived | image analysis (or profile) | yes (in `result`) | no | yes | yes |
| **OBSERVED** | `styleType` | str | nullable | vocab: 6 `StyleVibe` codes from onboarding | user-pref + derived | user selection + image | yes (in `result`) | yes (user-chosen) | yes | yes |
| **INFERRED** | `sourceRunId` | str (UUID) | nullable | any valid run UUID | n/a | producing run | yes (in `result` + `style_profile`) | no | yes | yes |
| **USER-PROVIDED** | `styleType` override | str | nullable | any `StyleVibe` code | n/a | user PATCH `/users/me` | yes (in `style_profile`) | yes | no | yes |
| **DERIVED** | `confidence` | float [0,1] | not nullable | computed | computed | decision engine | yes (in `result`) | no | yes | yes |
| **DERIVED** | `needs_more_data` | bool | not nullable | true/false | computed | decision engine | yes (in `result`) | no | yes | yes |
| **DERIVED** | `appearance` snapshot | dict | not nullable | structured | computed | decision engine + `HairstyleResult`/`GroomingResult` | yes (in `analysis_runs.result`) | no | yes | yes |

### 1.2 Attribute Origin Summary

- **OBSERVED** (`faceShape`, `skinTone`, `bodyType`): Extracted from captured image via image analysis pipeline (P1). These are the primary "observed" attributes that justify the appearance scan.
- **OBSERVED** (`styleType`): User-selected from onboarding `StyleVibe` options; can be updated via `PATCH /v1/users/me`. Also reinforced by image analysis.
- **INFERRED** (`sourceRunId`): The `run_id` of the analysis run that produced these attributes. Provenance link — never client-supplied.
- **USER-PROVIDED** (`styleType` override): The only user-editable attribute; flows through `PATCH /v1/users/me` with `sourceRunId` requirement (C-16, BAR-0).
- **DERIVED** (`confidence`, `needs_more_data`): Deterministic engine output — 50% data completeness + 50% top-pick decisiveness. Never fabricated.
- **DERIVED** (`appearance` snapshot): Serialized `AppearanceProfile` + engine output (`top`, `alternatives`, `confidence`, `needs_more_data`). Immutable once written (PR-6).

### 1.3 Key Design Decisions

1. **No biometric or sensitive attributes** beyond face-shape/vocab codes and skin-tone/vocab codes. These are the only appearance attributes supported by the existing domain model (`FaceProfile` value object).
2. **`confidence` and `needs_more_data`** are derived deterministically from the `AppearanceProfile` completeness — no LLM or external model required.
3. **`sourceRunId`** is the sole provenance mechanism — links the persisted profile back to the producing analysis run.
4. **`styleType`** is the only user-editable attribute; all other appearance fields are system-derived from images or profile.
5. **All appearance data lives inside `analysis_runs.result` JSONB** as the `AppearanceProfile` snapshot — no separate table. The `user_state.style_profile` also carries `face_shape`, `skin_tone`, `body_type`, `style_type` + `source_run_id`.
6. **`HairstyleResult` and `GroomingResult`** both embed an `AppearanceProfile`; the image-derived appearance populates this snapshot when the analysis run completes.

### 1.4 Observed vs Inferred vs User-Provided vs Derived Matrix

| Attribute | Observed | Inferred | User-Provided | Derived |
|---|---|---|---|---|
| `faceShape` | ✓ (from image) | | | ✓ (engine completeness) |
| `skinTone` | ✓ (from image) | | | ✓ (engine completeness) |
| `bodyType` | ✓ (from image) | | | ✓ (engine completeness) |
| `styleType` | ✓ (from profile/image) | | ✓ (PATCH /users/me) | |
| `sourceRunId` | | ✓ (producing run) | | |
| `confidence` | | | | ✓ (deterministic engine) |
| `needs_more_data` | | | | ✓ (deterministic engine) |
| `appearance` snapshot | | | | ✓ (HairstyleResult/GroomingResult) |

---

## STEP 2 — DATABASE DESIGN

The existing PostgreSQL schema already supports the required data. No new tables or columns are needed beyond what exists for `analysis_runs` and `user_state`. The existing structures safely represent all required information.

### 2.1 Existing Tables — Already Sufficient

| Table | Column | Type | Nullable | FK | Ownership | Index | Reason |
|---|---|---|---|---|---|---|---|
| `analysis_runs` | `id` | UUID | NOT NULL | PK | owner (user_id) | PK index | Primary scan/analysis record |
| `analysis_runs` | `user_id` | UUID | NOT NULL | FK → users | owner | index | Owner scoping (OW-1) |
| `analysis_runs` | `run_type` | text | NOT NULL | FK → run_types | system | CHECK constraint | `outfit`/`hairstyle`/`grooming` |
| `analysis_runs` | `status` | text | NOT NULL | CHECK | system | CHECK constraint | `pending`/`completed`/`failed` |
| `analysis_runs` | `engine_version` | text | NOT NULL | none | system | — | Provenance (PR-6) |
| `analysis_runs` | `input_media` | jsonb | NULL | none | system | — | `MediaRef` to source image (PR-8) |
| `analysis_runs` | `result` | jsonb | NULL | none | system | — | `AppearanceProfile` + engine snapshot (PR-6) |
| `analysis_runs` | `created_at` | timestamptz | NOT NULL | none | system | — | Run start |
| `analysis_runs` | `completed_at` | timestamptz | NULL | none | system | — | Run end |
| `user_state` | `style_profile` | jsonb | NOT NULL | FK → users (1:1) | owner | index | `face_shape`, `skin_tone`, `body_type`, `style_type`, `source_run_id` |
| `run_types` | `code` | text | NOT NULL | PK | system | PK index | `outfit`/`face`/`hairstyle`/`grooming` |

### 2.2 No New Tables Required

The audit confirms that all required data can be stored in existing structures:

1. **`analysis_runs.result` (jsonb)** — Already stores `AppearanceProfile.to_snapshot()` which includes `faceShape`, `skinTone`, `bodyType`, `styleType`, `sourceRunId`, plus `confidence`, `needs_more_data`, and recommendation data. No column addition needed.

2. **`analysis_runs.input_media` (jsonb)** — Already stores `MediaRef` (path/hash/mime/type). No column addition needed.

3. **`user_state.style_profile` (jsonb)** — Already stores `face_shape`, `skin_tone`, `body_type`, `style_type` as sparse keys plus `source_run_id`. No column addition needed.

4. **No duplicate tables** — The domain model explicitly states: "No SQL, no tables" for appearance attributes beyond what exists. The `AppearanceProfile` value object is the canonical schema; it is serialized to JSONB and stored in `analysis_runs.result` and `user_state.style_profile`.

### 2.3 Migration Assessment

**No migration is required.** The existing schema safely represents all required information because:

- The `analysis_runs.result` JSONB column already accepts the `AppearanceProfile` snapshot structure.
- The `analysis_runs.input_media` JSONB column already accepts `MediaRef` structures.
- The `user_state.style_profile` JSONB column already stores the four appearance attributes plus provenance.
- The `run_types` vocabulary already includes `outfit`/`hairstyle`/`grooming` (and reserved `face`).
- The `status` CHECK constraint already enforces `pending`/`completed`/`failed`.

**Only if image upload is added:** The `input_media` column would receive a `MediaRef` from the upload-then-insert flow (TRX-1), but the column structure already exists.

### 2.4 Index Recommendation

No new indexes required. Existing indexes on `analysis_runs(user_id, run_type, status)` and `user_state(user_id)` are sufficient for owner-scoped queries.

---

## STEP 3 — ANALYSIS RUN CONTRACT

The existing `analysis_runs` lifecycle supports the Appearance Scan. No second scan/run lifecycle is needed.

### 3.1 Run Type

- **`run_type`** ∈ {`outfit`, `hairstyle`, `grooming`} — the `face` code is reserved, no endpoint.
- For Appearance Scan: `run_type = "outfit"` (image-based scan producing appearance attributes) or `run_type = "hairstyle"` (face image → appearance + recommendations in one run).
- The `run_types` vocabulary already supports these codes (TABLE_DEFINITIONS.md §5.7).

### 3.2 Initial Status

- **`status = "pending"`** — run row created, job queued. Both CREATED and PROCESSING surface as `pending` on the wire (no separate in-flight state).

### 3.3 Processing States

- **`pending`** → job queued, not yet started, or in flight (status derived from row, no stored flag).
- **`completed`** → `result` + `engine_version` written once (TRX-5 guard).
- **`failed`** → typed `error` written, no `result`. Immutable historical record.

### 3.4 Completion State

- **`status = "completed"`** — `result` and `engine_version` written atomically. The `result` is an immutable snapshot (PR-6: never overwritten in place).
- The completed `result` contains: `AppearanceProfile` snapshot + `confidence` + `needs_more_data` + recommendations (top/alternatives).

### 3.5 Failure State

- **`status = "failed"`** — `error` body written, no `result`. The failure is itself part of history (reproducible). Not retried in place; a new submission creates a new run.

### 3.6 Retry Behavior

- **Server-side**: 1 automatic retry on transient failures (timeout, 5xx, network) in the job runner. A job that fails twice is marked `failed` permanently.
- **Client-initiated**: Re-submission creates a **new run** — never a mutation of the failed one. The failed run stays as auditable history.

### 3.7 Ownership

- Every `analysis_run` is **owner-scoped** (OW-1): `user_id` FK → `users.id`, enforced via `404-not-403` on read/detail.
- The `input_media` `MediaRef` is owner-scoped: `users/{user_id}/scans/{run_id}/input.{ext}`.

### 3.8 Input / Context Snapshot

At run creation, the following is captured:

| Field | Source | Stored As |
|---|---|---|
| `user_id` | Auth token → `deps.py` | `analysis_runs.user_id` |
| `run_type` | Endpoint path (`/outfit`/`/hairstyle`/`/grooming`) | `analysis_runs.run_type` |
| `input_media` | Inline `multipart/form-data` `image` part → `MediaRef` (TRX-1) | `analysis_runs.input_media` (jsonb) |
| `engine_version` | Fixed string (e.g. `"vision-v1"` or `"rules-v1"`) | `analysis_runs.engine_version` |
| `status` | `"pending"` | `analysis_runs.status` |
| `created_at` | `now()` | `analysis_runs.created_at` |

### 3.9 Result Reference

After completion, `analysis_runs.result` carries:

```json
{
  "appearance": {
    "faceShape": "oval",
    "skinTone": "W30",
    "bodyType": "average",
    "styleType": "casual",
    "sourceRunId": "7a2b3c..."
  },
  "confidence": 0.78,
  "needs_more_data": false,
  "recommendations": {
    "top": {...},
    "alternatives": [...]
  }
}
```

The `result` is the **single source of truth** for the appearance data — it feeds the decision engine and persists the profile. The `sourceRunId` within the appearance snapshot links back to the producing run.

### 3.10 Lifecycle Mapping

| Task Vocabulary | Wire Status | When |
|---|---|---|
| CREATED | `pending` | Run row exists; job queued |
| PROCESSING | `pending` | Job in flight (derived from row) |
| COMPLETED | `completed` | `result` + `engine_version` written once |
| FAILED | `failed` | Typed `error`; no `result` |

---

## STEP 4 — MEDIA CONTRACT

Design how the captured image moves through the system.

### 4.1 Flutter → Upload

| Step | Description |
|---|---|
| **Capture** | `CameraController.takePicture()` saves to temporary local path. May also use `image_picker` from gallery. |
| **Local temp path** | Image lives in Flutter's temporary directory only — no persistent storage. |
| **Upload request** | `multipart/form-data` POST to `POST /v1/analysis/outfit` (or `/hairstyle`/`/grooming`). The `image` part contains the file bytes. |
| **Media reference** | Backend performs **upload-then-insert** (TRX-1): blob → object storage → `MediaRef` → `analysis_runs.input_media`. The Flutter side never sees the `MediaRef`. |
| **Ownership** | `user_id` from auth token — owner-scoped. The signed URL is scoped to `users/{user_id}/scans/{run_id}/`. |
| **Temporary vs persistent** | Image is **temporary** on Flutter side (local temp path). On the backend, the blob is stored in object storage with **auto-expiry** unless the user saves the run as a saved look. Unsaved scan media auto-expires (retention job). |
| **Allowed media type** | `image/jpeg`, `image/png`, `image/webp` — validated at `/complete` (M16) and pre-upload (S-1/S-2). |
| **Size constraints** | Pre-upload check: `413/422 MEDIA_FAILURE` if `maxBytes` exceeded. Limit aligned with vision model input (e.g. ≤ 20 MB). |
| **Lifecycle** | - Capture → upload → run creation → processing → completion → result retrieval - unless user saves the look, unsaved scan media auto-expires after analysis/30 days. |
| **Deletion expectations** | No user-facing DELETE for scan media. Auto-expire by retention job. Only account erasure (TRX-8) removes scan blobs cascaded from `users` delete. |

### 4.2 Media Reference Structure (`MediaRef`)

The `input_media` column stores a `MediaRef` value object:

```json
{
  "key": "users/u1/scans/7a2b3c/input.jpg",
  "mediaType": "image/jpeg",
  "width": 1024,
  "height": 1024,
  "sizeBytes": 1572864,
  "contentHash": "sha256-...",
  "isGenerated": false,
  "uploadedAt": "2026-08-15T12:00:00Z"
}
```

- **`key`**: Owner-scoped object storage path (`users/{user_id}/scans/{run_id}/input.{ext}`).
- **`mediaType`**: MIME type of the original image.
- **`width`/`height`**: Optional display metadata.
- **`sizeBytes`**: Optional file size.
- **`contentHash`**: SHA-256 hash for integrity verification — never logged or echoed.
- **`isGenerated`**: `false` for captured images; `true` for AI-generated visuals.
- **`uploadedAt`**: Timestamp of upload completion.

### 4.3 Ownership and Privacy

- **Image bytes never logged** — only the `MediaRef` travels in API responses/errors.
- **Image bytes never echoed** in error responses — only `MediaRef` fields (MS10.3, ER-4).
- **HTTPS only** for all image transmission.
- **Owner-only access** — every run is scoped to the caller's `user_id`; another user's `run_id` → `404`.
- **No permanent image retention** unless the user saves the run as a `SavedLook` (which snapshots the `result`, not the raw image).

---

## STEP 5 — API CONTRACT

Design the minimum API required for the REAL Appearance Scan. Prefer existing endpoints and patterns.

### 5.1 Existing Endpoints — Reused

| Endpoint | Method | Purpose | Reuse |
|---|---|---|---|
| `GET /v1/analysis/runs/{run_id}` | auth | Read one run | Reads appearance scan run status/result |
| `GET /v1/analysis/runs` | auth | List runs | Lists user's appearance scan history |
| `POST /v1/analysis/hairstyle` | auth | Create hairstyle run | **Extended** to accept image + produce appearance attributes (faceShape/skinTone/bodyType/styleType) in result |
| `POST /v1/analysis/grooming` | auth | Create grooming run | Accepts options JSON (no image needed) |
| `POST /v1/auth/*` | public/auth | Auth | Required for owner scoping |

### 5.2 New Endpoint — Required

| Field | Specification |
|---|---|
| **METHOD** | `POST` |
| **PATH** | `/v1/analysis/outfit` |
| **AUTHENTICATION** | Bearer token → `user_id` via `deps.py` (auth-required) |
| **REQUEST** | `multipart/form-data`:
  - `image` (required): file — outfit/capture photo
  - `faceProfileRef?` (optional): UUID — run recommendation-only pass over stored FaceProfile (profile-only mode, no image)
  - typed context fields (optional) — per catalog §12.11, finalized at M2/P2 |
| **RESPONSE** | `202 Accepted` — `{ "run_id": "UUID" }` (AsyncAccepted, no envelope) |
| **ERRORS** | `401` (AUTHENTICATION_ERROR), `413/422 MEDIA_FAILURE` (image too large/unsupported), `422 VALIDATION_ERROR` (no image, invalid faceProfileRef), `503 EXTERNAL_SERVICE_FAILURE` (provider), `429 RATE_LIMITED` |
| **OWNERSHIP** | `user_id` from auth token; owner-scoped (OW-1); 404-not-403 on run read |
| **IDEMPOTENCY** | **Never idempotent** — each submission creates a new run (API-11/§11: analysis submissions are never idempotent). A retry is a new submission. |
| **STATUS CODES** | `202` (accepted, poll), `401` (auth), `404` (not found/account gone), `413` (payload too large), `422` (validation), `429` (rate limited), `503` (external service) |

### 5.3 API Contract — Image Submission (S-1)

```
POST /v1/analysis/outfit
multipart/form-data

Request body:
- image: <file> (required; outfit photo; the evidence)
- faceProfileRef?: <UUID> (optional; profile-only pass)
- [typed context fields] (optional; catalog §12.11)

Response: 202 { "run_id": "7a2b3c..." }
```

The backend:
1. Validates `image` content-type/size → `413/422 MEDIA_FAILURE` if invalid.
2. Performs **upload-then-insert** (TRX-1): blob → object storage → `MediaRef` → `analysis_runs.input_media`.
3. Creates `analysis_run` row: `user_id`, `run_type="outfit"`, `status="pending"`, `engine_version="vision-v1"`, `input_media=<MediaRef>`.
4. Returns `202 {run_id}`.

### 5.4 API Contract — Hairstyle with Image (S-2)

The existing `POST /v1/analysis/hairstyle` is extended to accept an `image` part in addition to the optional `faceProfileRef`:

```
POST /v1/analysis/hairstyle
multipart/form-data

Request body:
- image: <file> (required for image-based pass; mutually exclusive with faceProfileRef)
- faceProfileRef?: <UUID> (optional; profile-only pass over stored face attributes)

Response: 202 { "run_id": "..." }
```

- **With image**: The run does face analysis → appearance attributes (faceShape/skinTone/bodyType/styleType) → hairstyle recommendations in one async run. Completion applies attributes to `styleProfile` via TRX-6.
- **Without image (profile-only, faceProfileRef present)**: Recommendation pass over already-stored current profile (no new face attributes). Same endpoint, different input.

### 5.5 API Contract — Polling and Result Retrieval (S-5/S-6)

```
GET /v1/analysis/runs/{run_id}
```

- **While `pending`**: returns `{run_id, run_type, status, created_at}` — no `result`, no `error`.
- **When `completed`**: returns full `AnalysisRun` DTO with `result` (immutable snapshot) + `engine_version`.
- **When `failed`**: returns `{run_id, run_type, status, created_at, completed_at, error}` — no `result`.

```
GET /v1/analysis/runs
```

- **List runs** for the authenticated user, paged, with optional `?run_type=` filter.
- **Summary rows** omit `result`/`error` (PR-5, no history detail leak).

### 5.6 API Contract — Grooming (S-3)

```
POST /v1/analysis/grooming
application/json

Request body:
{
  "options": {
    "faceShape": "oval",       // from GroomingOption vocab
    "beardStyle": "full_beard",
    "density": "medium",
    "color": "dark_brown"
  }
}

Response: 202 { "run_id": "..." }
```

- No image required — grooming options are user preferences (vocab ids only).
- Result carries recommendations only (no profile projection change by default).

### 5.7 Alignment with Existing Conventions

- **Naming**: `/v1/analysis/outfit` follows the existing `analysis/` prefix pattern (endpoints 36–40 in API_INVENTORY.md).
- **Response shape**: `202 {run_id}` matches the existing `AsyncAccepted` pattern (API-41/42).
- **Error codes**: Consistent with the 12-category taxonomy (VALIDATION_ERROR=422, MEDIA_FAILURE=413/422, etc.).
- **Auth**: Bearer → user_id via deps.py (OW-1, 404-not-403).
- **Async pattern**: `202 + run_id` → poll `GET /analysis/runs/{run_id}` (C-10, API-40).
- **Idempotency**: Never idempotent for analysis submissions (§11).

---

## STEP 6 — APPEARANCE RESULT CONTRACT

Define the structured result returned after analysis, separating Analysis Result from Persisted User Profile from Recommendation Input.

### 6.1 Analysis Result (from analysis run completion)

The `analysis_runs.result` JSONB contains the **Analysis Result** — the immutable snapshot written at completion (TRX-5). It is the structured output of the analysis pipeline.

```json
{
  "appearance": {
    "faceShape": "oval",
    "skinTone": "W30",
    "bodyType": "average",
    "styleType": "casual",
    "sourceRunId": "7a2b3c..."
  },
  "confidence": 0.78,
  "needs_more_data": false,
  "recommendations": {
    "top": {
      "id": "leather-jacket-formal",
      "name": "Leather Jacket Formal",
      "description": "A classic leather jacket for formal occasions",
      "matchScore": 0.92,
      "reasons": ["Strong face shape match", "Formal style vibe"],
      "stylingTips": "Keep accessories minimal",
      "maintenance": "Wipe clean regularly",
      "bestFor": "Daily wear"
    },
    "alternatives": [
      {
        "id": "cotton-blazer-business",
        "name": "Cotton Blazer Business",
        "description": "A crisp cotton blazer",
        "matchScore": 0.78,
        "reasons": ["Good color harmony"],
        "stylingTips": "Pair with a white shirt",
        "maintenance": "Dry clean only",
        "bestFor": "Work environment"
      }
    ]
  }
}
```

### 6.2 Analysis Result — Field Details

| Field | Type | Nullable | Description |
|---|---|---|---|
| `appearance.faceShape` | str | nullable | Vocab code: `oval`, `round`, `square`, `heart`, `diamond`, `rectangular` |
| `appearance.skinTone` | str | nullable | Vocab code (warm/cool + level) |
| `appearance.bodyType` | str | nullable | Vocab code: `slim`, `average`, `curvy`, `plus` |
| `appearance.styleType` | str | nullable | `StyleVibe` code (6 values from onboarding) |
| `appearance.sourceRunId` | str (UUID) | nullable | The `run_id` that produced these attributes — provenance |
| `confidence` | float [0,1] | not nullable | Deterministic: 50% completeness + 50% top-pick decisiveness |
| `needs_more_data` | bool | not nullable | True if completeness < 1.0; honestly signals sparse profile |
| `recommendations.top` | dict | not nullable | Single best recommendation (HairstyleRecommendation/GroomingRecommendation snapshot) |
| `recommendations.alternatives` | list[dict] | nullable | Alternate recommendations |

### 6.3 Persisted User Profile (separate from result)

The **Persisted User Profile** is `user_state.style_profile` — the current face profile projection. It is updated at completion via TRX-6 (separate transaction from run completion).

```json
{
  "face_shape": "oval",
  "skin_tone": "W30",
  "body_type": "average",
  "style_type": "casual",
  "source_run_id": "7a2b3c..."
}
```

- **Distinct from `analysis_runs.result`**: The profile is **mutable** (latest-wins acceptance), the run result is **immutable** (never overwritten).
- **`source_run_id`** in the profile links to the producing run — enables "retake analysis" = new run, never mutation of old.
- **Written by TRX-6** after the run is completed (TRX-5). The profile may be edited later via `PATCH /v1/users/me` (R-2), but derived fields require `sourceRunId`.

### 6.4 Recommendation Input (from result)

The **Recommendation Input** is the `HairstyleResult` or `GroomingResult` extracted from the `analysis_runs.result`. It feeds the decision engine and card UI.

```json
// Extracted from result.recommendations
{
  "top": {
    "id": "leather-jacket-formal",
    "name": "Leather Jacket Formal",
    "description": "A classic leather jacket for formal occasions",
    "matchScore": 0.92,
    "reasons": ["Strong face shape match", "Formal style vibe"],
    "stylingTips": "Keep accessories minimal",
    "maintenance": "Wipe clean regularly",
    "bestFor": "Daily wear"
  },
  "alternatives": [...],
  "confidence": 0.78,
  "needs_more_data": false
}
```

- **Flow**: `analysis_runs.result` → extract `recommendations` + `confidence` → `recommend_hairstyle()` or `recommend_grooming()` engine → `HairstyleResult`/`GroomingResult` → `SuggestionCard` UI.
- **Do not expose** internal model implementation details (engine version, raw signals) through the public API — only the serialized snapshot.

### 6.5 Versioning

- **`engine_version`** on the `analysis_run` row (e.g. `"vision-v1"`, `"rules-v1"`). This is the only version field — it provides reproducibility trace (PR-6).
- **No appearance schema version field** needed in the result — the `engine_version` on the run suffices for reproducibility.
- If the appearance schema changes, a new `engine_version` is used; old runs remain reproducible from `input_media` + `engine_version`.

### 6.6 Provenance / Source

Every `analysis_runs.result` carries:

- `appearance.sourceRunId` → the producing `run_id`
- `analysis_runs.engine_version` → the model/engine version
- `analysis_runs.created_at` → when the run was submitted

This enables full reproducibility: given the same inputs + engine version, the result can be re-derived.

### 6.7 Nullable Behavior

- **`appearance.*` fields**: nullable — if the image analysis fails to detect an attribute, the field is omitted (not set to `null` string; the key may be absent).
- **`confidence`**: always present (computed deterministically, minimum 0.0).
- **`needs_more_data`**: always present (computed deterministically).
- **`recommendations.top`**: always present (even if the catalog has only one look).
- **`recommendations.alternatives`**: may be `[]` (empty list) if only one candidate remains after filtering.

### 6.8 Model/Knowledge Version

- The `analysis_runs.engine_version` field serves as the model/knowledge version.
- Currently: `"rules-v1"` (deterministic rules engine) or `"vision-v1"` (if an FFI/Vision model is integrated).
- This version is exposed in the `AnalysisRun` DTO and echoed in poll/result reads — enables clients to know which model produced the result.

---

## STEP 7 — DECISION ENGINE INTEGRATION

Define how the appearance result becomes Decision Engine context.

### 7.1 Target Pipeline

```
Appearance Analysis
    ↓
Structured Appearance Data (AppearanceProfile)
    ↓
Context Builder
    ↓
Existing Decision Engine
    ↓
Recommendation
```

### 7.2 Wiring the Appearance Result

1. **After analysis run completion**, `analysis_runs.result` contains the `AppearanceProfile` snapshot + confidence + needs_more_data + recommendations.

2. **Extract the `AppearanceProfile`** from the result:
   ```python
   appearance = AppearanceProfile(
       faceShape=result["appearance"]["faceShape"],
       skinTone=result["appearance"]["skinTone"] or "",
       bodyType=result["appearance"]["bodyType"] or "",
       styleType=result["appearance"]["styleType"] or "",
       sourceRunId=result["appearance"]["sourceRunId"],
   )
   ```

3. **Feed into Context Builder** (existing function `build_context()`):
   ```python
   context = build_context(
       appearance=appearance,
       knowledge_version=run.engine_version,
   )
   ```

4. **Pass to decision engine** (existing `recommend_hairstyle()` or `recommend_grooming()`):
   ```python
   result = recommend_hairstyle(knowledge, appearance, preferences)
   # Returns HairstyleResult with top/alternatives/confidence/needs_more_data
   ```

5. **The engine itself requires NO structural change** — it accepts `AppearanceProfile` as input, exactly as the profile-based flows do. The only change is the **source of the `AppearanceProfile`** — image-derived instead of profile-derived.

### 7.3 Where the Integration Happens

The integration occurs in the **application use case** layer, not in the engine:

- **`CreateHairstyleRun`** (or new `CreateOutfitRun`) is the use case that wires the image-derived `AppearanceProfile` into the engine.
- The **engine functions** (`recommend_hairstyle`, `recommend_grooming`) are **reused-as-is** — no changes to `analysis_rules.py` or `grooming_rules.py`.
- The `AppearanceProfile` value object is the same; only the data population changes (from `user_state.style_profile` to the image-derived result snapshot).

### 7.4 Decision Engine Reuse

| Engine Component | Reused? | Notes |
|---|---|---|
| `ContextBuilder` | ✓ | Identical — takes `AppearanceProfile` + optional `HairstylePreferences` |
| `CandidateGeneration` | ✓ | Same `KnowledgeSource` port (catalog) |
| `Filtering` | ✓ | Same hard exclusion rules (excludedLookIds) |
| `Scoring` | ✓ | Same weighted signal composition (seed + face_boost + preference_boost) |
| `Ranking` | ✓ | Same score-descending order, stable tie-breaking |
| `Explanation` | ✓ | Same grounded reasons from catalog |
| `Recommendation` | ✓ | Same `HairstyleResult`/`GroomingResult` output type |
| `derive_confidence` | ✓ | Same deterministic formula (50% completeness + 50% decisiveness) |

### 7.5 What Changes vs What Stays

- **Changes**: The `AppearanceProfile` data source — instead of reading from `user_state.style_profile`, read from the completed `analysis_runs.result` appearance snapshot.
- **Stays identical**: The entire decision engine pipeline, confidence formula, result schema, and recommendation cards.

### 7.6 Profile Projection Update (TRX-6)

After the run completes and the engine produces recommendations, TRX-6 applies the face attributes to the current profile:

```sql
-- TRX-6: Update user_state.style_profile with image-derived attributes
UPDATE user_state 
SET style_profile = jsonb_build_object(
    'face_shape', result.appearance.faceShape,
    'skin_tone', result.appearance.skinTone,
    'body_type', result.appearance.bodyType,
    'style_type', result.appearance.styleType,
    'source_run_id', run_id
)
WHERE user_id = :user_id;
```

This is a **separate transaction** from TRX-5 (run completion). The run row is untouched — it remains immutable history. The profile is the "current state" that may be overridden by a newer run's TRX-6.

### 7.7 Learning Signal

TRX-6 also emits a learning signal:
```python
self._learning_signal.insert_look_saved(
    user_id=user_id,
    label="analysis_updated",
    context={"run_id": str(run_id), "run_type": run.run_type},
)
```
This signals that the profile was updated from an analysis run — feeds the derived score/streak records.

---

## STEP 8 — VERSIONING

### 8.1 Appearance Schema

- **No version field** on the `AppearanceProfile` value object or in the `analysis_runs.result` JSONB.
- **Reproducibility** is achieved through: `input_media` (source image) + `engine_version` (on the run) + `analysis_runs.created_at`.
- If the appearance schema changes (new attribute added), a new `engine_version` is used; old runs remain reproducible from their original inputs + old engine version.

### 8.2 Analysis Result

- **No version field** on the result snapshot itself.
- **`engine_version` on the `analysis_run` row** serves as the model version for reproducibility.
- The result is immutable — once written, it is never overwritten. A new run produces a new result with potentially a new `engine_version`.

### 8.3 Model

- **`engine_version`** on `analysis_runs` is the model version.
- Currently: `"rules-v1"` (deterministic rules engine) or `"vision-v1"` (if vision model integrated).
- This is the only version field — it is exposed in the `AnalysisRun` DTO and echoed in poll/result reads.

### 8.4 Knowledge

- **No knowledge version field** required in the appearance result.
- Vocabulary codes (`faceShape`, `skinTone`, `bodyType`, `styleType`) are from the K9.1 knowledge layer — stable, versioned system knowledge. Changes to vocabularies are additive (new codes, never remove existing).

### 8.5 Recommendation Context

- **No version field** on recommendations — they are regenerated from the run result on each read.
- The `engine_version` on the run provides the provenance for why recommendations were generated with a particular model version.

### 8.6 Versioning Conclusion

- **Only `engine_version`** on `analysis_runs` requires versioning — all other fields are derived reproducibly from inputs + engine version.
- No unnecessary version fields are introduced.

---

## STEP 9 — ERROR CONTRACT

Define behavior for all failure paths, using the existing Fansivibe API error architecture.

### 9.1 Error Taxonomy (12 categories, frozen)

| `error.code` | HTTP | When | Details |
|---|---|---|---|
| `VALIDATION_ERROR` | 422 | bad image / no face detected (S-1/S-2); invalid grooming option (S-3); bad UUID/filter (S-5/S-9); derived-without-run (R-2) | field errors + allowed values in `details` |
| `MEDIA_FAILURE` | 413/422 | image too large / unsupported content-type (S-1/S-2, S-4) | `details.maxBytes`; pre-run check |
| `AUTHENTICATION_ERROR` | 401 | missing/expired/revoked token | + `WWW-Authenticate: Bearer` |
| `NOT_FOUND` | 404 | run not owned / never existed; account gone | 404-not-403, no existence leak |
| `EXTERNAL_SERVICE_FAILURE` | 502/503 | AI provider/submission failure; object storage | C-8: no provider internals |
| `PROCESSING_FAILURE` | 500 (sync) / run `failed` | analysis pipeline failure (after 1 automatic retry) | `details.run_id`; the run is historical failure |
| `RATE_LIMITED` | 429 | any endpoint | + `Retry-After` |
| `INSUFFICIENT_USER_DATA` | 422 | decision needs more user data (profile-only pass without face attributes) | `details.missing` |

### 9.2 Specific Error Paths for Appearance Scan

| Path | Endpoint | Error Code | HTTP | Details |
|---|---|---|---|---|
| **Invalid image** | `POST /v1/analysis/outfit` | `MEDIA_FAILURE` | 413/422 | `image` missing, wrong content-type, or `sizeBytes > maxBytes` |
| **Unsupported format** | `POST /v1/analysis/outfit` | `MEDIA_FAILURE` | 413/422 | Content-type not in allow-list: `image/jpeg`, `image/png`, `image/webp` |
| **Upload failure** | `POST /v1/analysis/outfit` (TRX-1) | `MEDIA_FAILURE` | 413/422/503 | Blob upload to object storage failed; `details.kind` |
| **Authentication failure** | All scan endpoints | `AUTHENTICATION_ERROR` | 401 | Missing/expired/revoked token; `WWW-Authenticate: Bearer` |
| **Unauthorized media** | `GET /v1/analysis/runs/{run_id}` | `NOT_FOUND` | 404 | run_id not belonging to caller (or never existed) — 404-not-403 |
| **Analysis failure** | `POST /v1/analysis/outfit` (job failure) | `PROCESSING_FAILURE` | 500 (sync) / run `failed` | Transient failure after 1 automatic retry; run marked `failed` |
| **Timeout** | `POST /v1/analysis/outfit` (job timeout) | `EXTERNAL_SERVICE_FAILURE` | 502/503 | AI provider timeout; `details.run_id` |
| **Model unavailable** | `POST /v1/analysis/outfit` | `EXTERNAL_SERVICE_FAILURE` | 502/503 | Vision model / rules engine unavailable; fallback to rules-v1 |
| **Malformed model result** | `analysis_runs.complete()` | `DATABASE_FAILURE` | 500 | Result serialization failure; `details.request_id` only |
| **Run not found** | `GET /v1/analysis/runs/{run_id}` | `NOT_FOUND` | 404 | run_id does not exist or not owned by caller |

### 9.3 Error Response Shape

All errors follow the frozen envelope:
```json
{
  "error": {
    "code": "<one of the 12>",
    "message": "<safe client message>",
    "details": {...}
  }
}
```

- `details` is **allow-listed only** (ER-1): field errors + allowed values (422), `maxBytes` (413), `run_id` (own run only), `request_id` (500).
- **Never** the user's scan image, run `result` content, prompts, provider/model names, or analysis internals (C-7/C-8, ER-0/ER-2, AI-0).

### 9.4 Failure Behavior Summary

| Failure Path | Run Status | Result Written? | Error in DB? | Client Visible |
|---|---|---|---|---|
| Transient failure (timeout/5xx) | `failed` (after 1 retry) | No | Yes (`error` body) | `503` on poll, or automatic retry then `failed` |
| No face detected / no clothing | `failed` (immediate) | No | Yes | `422 VALIDATION_ERROR` on submit; run marked `failed` |
| Invalid image format/size | `failed` (immediate) | No | Yes | `413/422 MEDIA_FAILURE` on submit |
| Pipeline exception | `failed` (immediate) | No | Yes | `500`/`503`; run marked `failed` |
| Success | `completed` | Yes (immutable) | No | `200` with `result` + `engine_version` |

### 9.5 Run Not Found / Ownership

- `GET /v1/analysis/runs/{run_id}` where `run_id` does not exist or belongs to another user → **404** (never 403, no existence leak, OW-1).
- The `run_id` is treated as owner-scoped only — no public existence hint.

### 9.6 Polling Failure Paths

| Poll Scenario | Response | Action |
|---|---|---|
| Run still `pending` | `{run_id, run_type, status, created_at}` | Client retries poll |
| Run `completed` | Full `AnalysisRun` with `result` + `engine_version` | Client reads result |
| Run `failed` | `{run_id, run_type, status, created_at, completed_at, error}` | Client shows failure UI + retry option |
| Malformed `run_id` | `422 VALIDATION_ERROR` | Client fixes run_id |

---

## STEP 10 — SECURITY / PRIVACY

Define behavior (design only; do not implement yet).

### 10.1 User Ownership

- Every `analysis_run` is **owner-scoped**: `user_id` FK → `users.id`, enforced via `404-not-403` (OW-1).
- The `user_id` is derived from the **Bearer token** via `deps.py` — never client-supplied.
- Cross-user access returns `404` (no existence leak).

### 10.2 Image Access

- **Image bytes** are never transmitted in API responses or errors — only the `MediaRef` travels (MS10.3, ER-4).
- **Object storage paths** are owner-scoped: `users/{user_id}/scans/{run_id}/input.{ext}`.
- Images are **HTTPS only**; no mixed content.
- **No raw image URLs** are exposed in any response envelope.

### 10.3 Retention Expectations

- **Unsaved scan media auto-expires** — face scans expire after analysis unless saved; outfit scans e.g. after 30 days unless attached to a saved look (`STORAGE_INVENTORY.md` §1.2/§1.3).
- **Retention is a background job** — not a user-facing delete call.
- If the user **saves the look** (via `POST /v1/looks/today/save` or saved look surface), the `result` snapshot is persisted in `saved_looks.snapshot`; the raw scan image may still auto-expire unless separately saved.
- **Account erasure** (TRX-8) cascades to delete scan blobs + `analysis_runs` rows.

### 10.4 Deletion Behavior

- **No user-facing DELETE endpoint** for analysis runs (append-only history, PR-5/PR-6).
- **No user-facing DELETE endpoint** for scan media — auto-expire by retention job.
- **`DELETE /v1/users/me`** (account erasure) triggers cascade: delete `analysis_runs` rows + sweep object storage blobs.
- **M16 media deletion** (when unsealed) supports logical tombstone + async byte sweep.

### 10.5 Authentication

- **Bearer tokens** issued by `POST /v1/auth/*` (D-AUTH-1 placeholder today → `DEV_TOKEN` in dev).
- Missing/invalid/expired/revoked → `401 AUTHENTICATION_ERROR` + `WWW-Authenticate: Bearer`.
- Protected endpoints (all scan endpoints) require valid token; public endpoints (`GET /health`, `GET /knowledge/*`, `POST /v1/assistant/chat`) are unauthenticated today.

### 10.6 Authorization

- **Owner-only (OW-1)**: every user-owned endpoint scopes to the caller's `user_id`.
- **404-not-403**: a `run_id` that is not yours (or never existed) returns `404`, never `403` and never an existence hint.
- **No admin paths** for scan operations — all gated by owner scoping.

### 10.7 Logging Restrictions

- **Image bytes never logged** — only `MediaRef` fields (key, mediaType, contentHash) may be logged for observability, never the raw bytes.
- **Run `result` content never logged** — only the fact of completion/failure, never the structured appearance data.
- **Provider/model names never logged** — only `engine_version` may be logged for reproducibility.
- **`details` in errors** is allow-listed only: never SQL, prompts, stack traces, tokens, provider/model names, or user content (ER-0/ER-2).

### 10.8 Privacy by Design

- **Minimal data retention**: scan images stored only as `MediaRef` reference + metadata; raw bytes auto-expire.
- **User control**: user can save the appearance result as a `SavedLook` (which snapshots the profile, not the raw image). Unsaved scans auto-expire.
- **No permanent image database**: no table stores image bytes; only `MediaRef` JSONB columns in `analysis_runs` and `saved_looks`.
- **Provenance tracked**: `sourceRunId` + `engine_version` enable reproducibility without retaining sensitive data indefinitely.

---

## STEP 11 — TEST CONTRACT

Define tests required for the Appearance Scan data and API contract.

### 11.1 Backend Tests

| Test Category | Required Tests |
|---|---|
| **Upload** | - `POST /v1/analysis/outfit` with valid image → `202 {run_id}`<br>- `POST /v1/analysis/outfit` with invalid content-type → `413/422 MEDIA_FAILURE`<br>- `POST /v1/analysis/outfit` with oversized image → `413/422 MEDIA_FAILURE` |
| **Run creation** | - `POST /v1/analysis/outfit` creates run with `status=pending`<br>- Run is owner-scoped (404 for wrong user)<br>- `input_media` stored as `MediaRef` in `analysis_runs` |
| **Ownership** | - `GET /v1/analysis/runs/{run_id}` returns run only for owner<br>- `GET /v1/analysis/runs` lists only user's runs<br>- Cross-user run read → `404` |
| **Analysis result** | - Completed run returns `result` with `AppearanceProfile` snapshot<br>- Completed run includes `confidence` and `needs_more_data`<br>- Failed run returns `error` but no `result` |
| **Polling** | - `GET /v1/analysis/runs/{run_id}` while `pending` → no `result`/no `error`<br>- Poll until `completed` → returns full `AnalysisRun`<br>- Poll until `failed` → returns `error`, no `result` |
| **Failure paths** | - Invalid image → `413/422 MEDIA_FAILURE`<br>- No face detected → `422 VALIDATION_ERROR`<br>- Pipeline exception → run marked `failed`<br>- Retry creates new run, failed run stays immutable |
| **Idempotency** | - Second submission creates new run (never idempotent)<br>- Failed run re-submission → distinct new run history |

### 11.2 Flutter Tests

| Test Category | Required Tests |
|---|---|
| **Capture** | - Camera capture produces valid image file<br>- Gallery picker alternative works<br>- Test mode shortcut navigates directly to processing |
| **Upload** | - Upload starts from capture path<br>- `multipart/form-data` with `image` part<br>- Upload progress/cancellation handling |
| **Processing** | - Polling for run status from Flutter<br>- UI shows `pending` → `completed`/`failed` transition<br>- Timeout handling (user cancels/navigates away) |
| **Result** | - Display `AppearanceProfile` fields from completed run result<br>- Show recommendations from engine output<br>- Show `needs_more_data` when profile sparse |
| **Failure states** | - Upload failure → Snackbar + retry<br>- Analysis failure → Snackbar + retry new scan<br>- Invalid image format → validation error UI |
| **Polling** | - Polling loop with exponential backoff<br>- Handle `401` auth expiration during poll<br>- Handle `404` run not found |

### 11.3 Integration Tests

| Test Scenario | Description |
|---|---|
| **Image → run → analysis → profile → recommendation** | 1. Capture image from camera<br>2. Upload → `POST /v1/analysis/outfit` → `202 {run_id}`<br>3. Poll `GET /v1/analysis/runs/{run_id}` → `completed`<br>4. Read `result` → `AppearanceProfile` + recommendations<br>5. Profile updated via TRX-6 (check `user_state.style_profile`)<br>6. Engine produces recommendations → `SuggestionCard` UI |
| **Profile persistence** | - After appearance scan, `user_state.style_profile` has `face_shape`, `skin_tone`, `body_type`, `style_type`, `source_run_id`<br>- Subsequent profile-based hairstyle scan works without image (uses stored profile)<br>- `source_runId` provenance links back to the original scan |
| **Retry flow** | - Failed run stays as history (immutable)<br>- Client re-POST → new run created<br>- Original failed run remains with `error` body, no `result` |
| **Media auto-expire** | - Unsaved scan media auto-expires after retention window<br>- User-saved look retains the `result` snapshot independently |
| **End-to-end with gallery** | - Image picked from gallery → same upload → run → result path as camera capture |

### 11.4 Test Data Factories

| Factory | Fields |
|---|---|
| `AnalysisRunRecord` | `id`, `user_id`, `run_type`, `status`, `engine_version`, `input_media`, `result`, `created_at`, `completed_at`, `error` |
| `AppearanceProfile` | `faceShape`, `skinTone`, `bodyType`, `styleType`, `sourceRunId` |
| `MediaRef` | `key`, `mediaType`, `sizeBytes`, `contentHash`, `isGenerated`, `uploadedAt` |
| `HairstyleResult` | `appearance`, `top`, `alternatives`, `confidence`, `needs_more_data` |
| `GroomingResult` | `appearance`, `top`, `alternatives`, `confidence`, `needs_more_data` |

### 11.5 Test Constraints (per strict rules)

- **DO NOT modify application code** — tests are design-only specification
- **DO NOT modify database** — test data uses existing schema
- **DO NOT add dependencies** — use existing test infrastructure
- **DO NOT implement AI models** — tests mock the analysis pipeline
- **DO NOT modify existing Hairstyle/Grooming behavior** — tests reuse existing engine functions

---

Now let me create the Implementation Plan document.
<tool_call>
<function=todowrite>
<parameter=todos>
[{"content": "Read and understand all source documentation files", "priority": "high", "status": "completed"}, {"content": "Step 1-11: Design Appearance Domain Data, Database, Analysis Run, Media, API, Result, Decision Engine Integration, Versioning, Error, Security, Test Contracts", "priority": "high", "status": "completed"}, {"content": "Create APPEARANCE_SCAN_DATA_CONTRACT.md", "priority": "high", "status": "completed"}, {"content": "Create APPEARANCE_SCAN_API_CONTRACT.md", "priority": "high", "status": "completed"}, {"content": "Create APPEARANCE_SCAN_IMPLEMENTATION_PLAN.md", "priority": "high", "status": "in_progress"}, {"content": "Final review and validation", "priority": "medium", "status": "pending"}]
## M4A implementation addendum — personal baseline and shared facial subjects

The established account identity stays in the account model. The existing optional `faceShape` is editable through the M2 scalar lifecycle. No separate M4A registry of personal baseline fields was found. The other M1 scalars retain their existing collection and validation paths. Detailed hair, beard, skin and body work belongs to later milestones.

| Subject | Existing producer and interpretation | Current use |
|---|---|---|
| `face_shape` | Manual scalar input and Ollama face-shape estimate. Uses the six M1 labels and the `rectangle` alias. MediaPipe geometry alone cannot classify it. | Initial, Hairstyle, Beard and Grooming reuse. Existing recommendation rules use the accepted shape. |
| `face_proportions` | MediaPipe image-space estimate. Vertical thirds are dimensionless positive fractions. Width and jaw ratios use their named reference widths. | Required for Hairstyle reuse. No recommendation scoring input. |
| `face_width_length` | MediaPipe face width divided by face height, expressed as a dimensionless ratio with an experimental interpretation. | Required for Hairstyle reuse. No scoring input. |
| `forehead` | True hairline and forehead height are unavailable from the adapter. The internal upper-face width proxy does not establish a forehead observation. | Insufficient evidence. No scoring input. |
| `jawline_chin` | Experimental MediaPipe jaw-to-face width and lower-third ratios. | Collected subject. No scoring input. |
| `cheekbones` | Experimental MediaPipe cheek-region-to-face width ratio. Anatomical cheekbone width is unsupported. | Collected subject. No scoring input. |
| `facial_landmarks` | MediaPipe capture quality and pose interpretation. Unusable image quality yields insufficient evidence and unknown confidence. | Required for Hairstyle reuse. Public pose suitability is available. Raw landmark and matrix data are internal. |
| `facial_symmetry` | Experimental image-space midline deviation proxy with stricter pose requirements. | Collected subject. No scoring input. |

`UserState.style_profile.facial_profile` stores independent subject evidence and the internal reprocessing snapshot. Existing owner and version guards, manual face-shape protection, partial merge behavior, and scalar clearing still apply. Capture time takes precedence over interpretation time for freshness when present. Confirmed face shape does not establish geometry. Geometry confidence is evidence-derived and experimental. Missing or malformed confidence stays unknown. The interpreter version `facial-interpretation-v1.0.1` corrects the upper-face width ratio. Wire reads omit that ratio for `v1.0.0` history until reprocessing or a new observation supplies a corrected value.

`GET /v1/users/me`, `GET /v1/users/me/facial-profile`, and facial analysis results expose the interpreted values and their applicable source, timestamps, quality, confidence, limitations, versions and confirmation status. Previously stored run and saved-look responses use the same projection. Internal numerical snapshots, raw measurements and evidence diagnostic strings stay outside these responses. Flutter continues to read the existing subject and assessment structures. Guest analysis produces an ephemeral projection. Reuse and journey completion do not create observations.

## M4B implementation addendum — hair and beard inputs

| Attribute | Collection and validation | Evidence, storage and retrieval | Existing decision use |
|---|---|---|---|
| `hairType` / `hair_type` | Optional manual Profile/Preferences entry. M1 permits `straight`, `wavy`, `curly`, and `coily`. | `UserState.style_profile`, ProfileView, and M2 evidence. Existing confirmation, correction, and clear apply. Current scan adapters supply no hair type. | No Hairstyle, Beard, or Grooming engine input. |
| `hairDensity` / `hair_density` | Optional manual Profile/Preferences entry. M1 permits `sparse`, `medium`, and `dense`. | Same scalar lifecycle and storage as hair type. Current scan adapters supply no density or visible-coverage measurement. | No eligibility, completeness, or ranking input. |
| `beardStyle` / `beard_style` | Beard journey choice. Whitespace is trimmed and known aliases resolve through the existing grooming catalog. Blank or unknown strings yield no explicit style preference. | A desired style for the request. Guest sends it without authentication or persistence. Authenticated runs and saved looks contain results, with no authoritative beard attribute write. | Existing preferred-look ranking weight for Beard. Explicit Grooming ignores the Beard request inputs. |
| `beardDensity` / `beard_density` | Beard UI offers `sparse`, `medium`, `dense`. Authenticated API accepts the existing optional string aliases. | Journey context, with no observation confidence or profile persistence. The UI can show the selection on the result. | Contributes to legacy authenticated Beard request eligibility. No engine completeness or ranking effect. |
| `beardColor` / `beard_color` | Beard UI offers its existing color choices. Authenticated API accepts the existing optional string aliases. | Journey context, with no observation confidence or profile persistence. The UI can show the selection on the result. | Contributes to legacy authenticated Beard request eligibility. No engine completeness or ranking effect. |
| `faceShape` | Existing M1 scalar or transient manual request. Authenticated analysis retains accepted server precedence. | Existing face evidence in the owner profile. Guest manual face data is ephemeral and attributed to the user, with unknown confidence and no confirmation. | Existing face-shape scoring and journey reuse. |

E2A, G1 and G2 now implement the optional manual hair texture, length category and centimetre length, color, hairline, coverage pattern, growth direction, cowlick, current hairstyle, and durable beard presence, style, density, coverage, growth, colour and length fields. They have no supported image extraction or recommendation consumer. Desired beard journey inputs remain separate from current appearance. Missing beard input represents unknown information. Current adapters provide no supported live hair or beard extraction case.

## M4C implementation addendum — skin and body

| Field | Approved collection and validation | Evidence, storage and lifecycle | Consumption and verification |
|---|---|---|---|
| `skinTone` / `skin_tone` | Optional manual shade code from `w00`–`w05` or `c00`–`c05`. New scan adapter values are trimmed, lowercased and checked against the same registry. Invalid or missing observations remain empty in the run. | Existing `UserState.style_profile`, field provenance, ProfileView and explicit confirm/correct/clear. No undertone inference. | Profile and Home Style DNA display, AI Stylist context, and appearance completeness. Deterministic local coverage. EXT-13 covers durability and real HTTP. |
| `bodyType` / `body_type` | Optional manual category: `slim`, `average`, `curvy`, `plus`. New adapter observations use the same registry. The categorical field is independent of body measurements and clothing size. | Same authoritative store, independent evidence and existing update lifecycle. Unknown confidence remains unknown. | Same display, prompt context and completeness use. Neither scalar is a deterministic ranking or filtering signal in the existing Outfit, Discovery, Hairstyle or Grooming rules. EXT-13 is pending. |
| Wardrobe fit and requested fit | Existing per-item fit observations and separate request/preference fields. | Item metadata or preference context. No body measurement or size conversion. | Existing fit filtering/scoring where supported. |

The production vision prompt requests face shape only. MediaPipe supplies facial geometry. Development hash output and mocked observations test data flow and cannot establish extraction accuracy. The existing stored profile, transient manual journey inputs and saved recommendation snapshots keep their separate meanings. Home projects the scalars into Style DNA. Discovery product matching does not use them. Stylist uses accepted server values when present and retains the existing transient request fallback for missing attributes. Hairstyle and Grooming use skin tone and body type for completeness, not their ranking rules.

G3 adds optional manual skin surface, visible texture and tone-evenness descriptors, six additional body measurements, and torso/leg proportion, shoulder slope and usual posture appearance. They are visible self-reports or manual centimetre inputs with no extraction, medical inference or new derived ratio. Independent undertone, complexion, anatomical body shape, proportions, height, measurements, sizes and posture otherwise lack approved image contracts. Additional collection requires a decision on definitions, units where applicable, sources, validation, evidence, and lifecycle. No medical or sensitive classification is introduced.

## M4D shared appearance integration and proposed expansion

The six optional M1 scalars are the persistent appearance contract. `faceShape`, `skinTone`, `bodyType`, `hairType`, and `hairDensity` describe the current profile. `styleType` is an archetype preference. New image scans normalize face shape, skin tone and body type, including the existing rectangle alias and warm/cool shade codes. Scan adapters cannot supply an archetype. Profile-only reuse, authenticated Save and journey completion create no new appearance evidence. Beard style is a desired, run-local choice. Density and color are transient Beard inputs. Guest results and saved recommendation snapshots are separate from current owner state.

Initial Scan and Hairstyle clients keep scan-result archetypes out of device-local face memory. Archetype editing and hydration continue through the existing preference and profile paths.

The eight facial subjects retain separate evidence in `UserState.style_profile.facial_profile`. Only face shape connects to a canonical scalar. Hairstyle reuse also requires usable, fresh proportions, width-to-length and landmark evidence. Forehead remains insufficient and anatomical cheekbone measurement is unsupported. Existing wire projection exposes interpreted values and evidence metadata while withholding the internal reprocessing snapshot. Historical run and saved-look reads apply the same boundary. M4A–M4C delivered the existing slice with expansion pending. M4D closes local integration of that slice. It does not establish extraction quality or broader attribute coverage.

### Current consumption

| Feature | Actual appearance use |
|---|---|
| Profile and Preferences | Display and editing of the scalar profile and applicable evidence. No ranking. |
| Home | Style DNA projection uses face, skin, body and archetype. Existing Vibe context can affect outfit fit/palette handling. |
| Discovery For You | `styleType` can match catalog aesthetics. Skin/body and detailed geometry are unused by ranking. |
| AI Stylist | Scalar appearance is prompt context. The Hairstyle and Grooming tools reuse their existing rules. |
| Wardrobe and Outfit | Item fit and fit preferences are separate inputs. Skin/body and detailed geometry have no deterministic filtering role. |
| Hairstyle | Shape affects ranking. Skin/body/archetype contribute to completeness. Core facial geometry gates reuse. Hair type/density do not drive ranking. |
| Beard and Grooming | Shape affects ranking and reuse. Skin/body/archetype contribute to completeness. Beard desired style uses the existing preferred-look weight. Density/color do not drive ranking. |

### Proposed expansion matrix for owner review

The rows below are proposals. Every expansion or new use requires owner approval. Existing proxy collection is identified where applicable. Image feasibility means what the current adapters support, with untested proposals and calibrated measurement work explicitly identified. Proposed persistence is optional and owner-scoped, with source and timestamp, an unknown state, correction, clear, and deletion. Collect only the minimum useful data. Keep desired outcomes in preference or journey context. Additional evidence and privacy conditions appear by row. Proposed decision uses require separate Decision Engine validation. No scientific thresholds are proposed.

| Proposed field and purpose | Contract, manual source and validation | Image capability and evidence dependency | Proposed lifecycle and use | Privacy and approval dependency |
|---|---|---|---|---|
| Additional baseline context for profile reuse | G1 adds optional manual forehead height, jawline, chin and cheekbone prominence. Other additional fields remain unapproved. | No inference proposed. User-supplied provenance. | Optional owner fields using the existing style-profile lifecycle. | POL-10 remains open for additional fields. Avoid duplicating account identity or collecting sensitive classifications. |
| Face proportions and width-to-length for hairstyle suitability | Existing experimental dimensionless ratios. No manual estimation proposed. | MediaPipe proxies exist. Validate repeatability, pose and resolution effects. | Retain independent subject evidence. Candidate reuse/ranking input after validation. | APP-03/04. Keep raw capture data private. |
| Forehead and hairline for fringe choices | G1 implements optional manual forehead-height categories; `hairlineBoundaryShape` remains the shared manual contour. True measurement is unapproved. | Hairline is unobserved by the current adapter. Needs consented reference data and occlusion handling. | Separate self-report and experimental proxy evidence. Potential fringe compatibility only after a scoring decision. | APP-01/04 and POL-11. Avoid diagnostic or hair-loss inference. |
| Jawline and chin for style compatibility | G1 implements optional manual jawline and chin shape categories. Existing jaw proxy remains separate. | MediaPipe proxy exists. Anatomical claims require separate evidence. | Keep self-report, estimated proxy and source independent. Potential style compatibility after validation. | APP-03/04. Minimize retained geometry. |
| Cheekbone width and prominence for style compatibility | G1 implements optional manual prominence categories. Cheekbone width remains without manual anatomical entry. | Anatomical measurement unsupported. Needs validated references and units if approved. | Keep self-report separate from the existing cheek-region proxy. Assess relevance before ranking. | APP-02/03/04. Keep raw geometry private. |
| Landmark quality and symmetry for capture suitability | Existing pose/quality and approximate symmetry. No manual entry proposed. | MediaPipe proxy exists. Validate reliability and pose sensitivity. | Keep as capture-quality evidence unless a separate relevance decision approves use. | APP-03/04. Avoid exposing raw landmarks or appearance judgments. |
| Hair texture for styling compatibility | E2A implements optional manual strand thickness, distinct from hair type. | No supported extraction. Require reference labels and uncertainty. | Implemented manual field with independent evidence. No consumer. | POL-11 local collection implemented; APP-05/07 and EXT-07 open. Avoid sensitive inference. |
| Hair length for feasible cuts | E2A implements a manual length category; G2 adds optional manual centimetres up to 300. | Unsupported. Image estimate is unverified. | Implemented manual fields. No cut eligibility or conversion. | POL-11 local collection implemented; APP-05/07 and EXT-07 open. Keep images private. |
| Hair color for color coordination | E2A implements optional manual visible colour. Natural/dyed semantics remain unapproved. | Unsupported. Needs lighting/color validation. | Implemented current colour distinct from desired colour. No palette consumer. | POL-11 local collection implemented; APP-05/07 and EXT-07 open. Avoid inference beyond visible color. |
| Hair density or visible coverage for styling | E2A implements manual density. G2 adds a separate visible coverage pattern. | Unsupported. Needs pose, lighting and occlusion evidence. | Implemented independent manual fields. No styling consumer. | POL-11 local collection implemented; APP-05/07 and EXT-07 open. Avoid medical or hair-loss claims. |
| Hair growth pattern for styling | G2 implements optional manual growth direction and cowlick presence. | Unsupported and feasibility unverified. | Implemented manual field with independent evidence. No consumer. | POL-11 local collection implemented; APP-05/07 and EXT-07 open. Minimize scalp-image retention. |
| Current hairstyle for change planning | E2A implements optional current catalog style, separate from desired/saved looks. | Unsupported. Requires validated classification labels. | Implemented manual current field. No consumer. | POL-11 local collection implemented; APP-05/07 and EXT-07 open. Avoid treating a chosen recommendation as observed. |
| Beard presence and current style for grooming options | E2A/G2 implement optional manual presence and current style; unknown stays distinct from no beard. | Unsupported. Needs validation across partial visibility and grooming styles. | Implemented manual current state separate from desired Beard selection. No consumer. | POL-12 local collection implemented; APP-06/07 and EXT-07 open. Keep temporary selections separate. |
| Beard density and coverage for styling feasibility | E2A/G2 implement separate optional manual density and coverage pattern. | Unsupported. Requires lighting, pose and occlusion evidence. | Implemented independent manual fields. No feasibility consumer. | POL-12 local collection implemented; APP-06/07 and EXT-07 open. Avoid medical or ancestry inference. |
| Beard color for coordination | E2A implements optional manual current colour. | Unsupported. Needs color and lighting validation. | Implemented current colour separate from desired colour. No palette consumer. | POL-12 local collection implemented; APP-06/07 and EXT-07 open. Minimize image retention. |
| Beard length and growth pattern for grooming | E2A implements a manual length category; G2 adds optional centimetres up to 150, growth direction and coverage. | Unsupported. Precise measurements need validated calibration. | Implemented manual fields. No grooming eligibility or conversion. | POL-12 local collection implemented; APP-06/07 and EXT-07 open. Avoid diagnostic claims. |
| Independent undertone for palette context | No approved independent vocabulary. Self-report feasible after scope and validation approval. | Unsupported. Shade code is insufficient evidence. Needs calibrated lighting reference if explored. | Separate optional attribute, with known source. Potential palette context. | POL-13 and APP-08. Avoid ethnicity inference. |
| Complexion and visible skin characteristics for styling context | No approved definitions. Manual input only for an explicitly approved, nonmedical workflow. | Unsupported. Requires validated evidence and consent. | Avoid persistence without demonstrated benefit. | POL-13 and APP-08. High privacy sensitivity. No health inference. |
| Body shape and proportions for fit guidance | Existing body type is categorical. Separate units and labels require approval. Manual input may be feasible. | Unsupported. Uncalibrated images cannot establish precise dimensions. | Independent optional fields. Potential fit guidance. | POL-14 and APP-08. Avoid weight or health inference. |
| Height and shoulder, waist and hip dimensions for fit | Manual measurement feasible after units, landmarks, validation, and update rules are approved. | Unsupported. Require validated calibration before any image estimate. | Independent optional measurements. Potential sizing context. | POL-14 and APP-08. Sensitive data, collection by explicit consent. |
| Clothing size for shopping | Manual brand/region/category size feasible after schema approval. | No supported extraction or body conversion. | Optional size context separate from dimensions. Potential catalog filtering. | POL-14. Requires catalog unit and brand mappings. |
| Fit preference for outfit selection | Existing request/item fit concepts. New durable profile field requires an approved preference contract. | No extraction proposed for a preference. User-provided provenance. | Optional preference, separate from measurements. Existing fit rules could consume it after approval. | POL-14. Keep preferences owner-controlled. |
| Posture for fit or capture guidance | No approved personal posture field. Manual reporting only if a nonmedical use is approved. | Unsupported. Needs evidence and purpose review. | Prefer transient guidance if approved. | POL-14 and APP-08. No health inference or persistent diagnostic labels. |

### Remaining work and priority

1. **A — Implemented, externally unverified.** Run EXT-11 through EXT-13 on an authorized, revision-pinned `0041` setup, then the corresponding EXT-06 HTTP and EXT-08 browser checks. Supported provider quality remains under EXT-07.
2. **C — Unapproved contracts.** Review purpose, privacy, definitions and evidence requirements before collecting or modeling any new attribute.
3. **B — Missing extraction.** Develop and evaluate only owner-approved capabilities. Unsupported hair, beard, skin and body observations, true forehead/hairline and anatomical cheekbone measurements require new capability work, separate from external verification.
4. **D — Missing decision consumption.** Validate relevance and define decision rules only after the required input contracts and evidence are ready. Hair type/density, skin/body, detailed geometry, and beard density/color remain outside deterministic ranking.
