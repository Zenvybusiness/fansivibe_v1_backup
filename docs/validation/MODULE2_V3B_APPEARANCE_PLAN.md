# Module 2 V3B appearance quality plan

## Extraction inventory

| Journey and provider | Observations and vocabulary | Suitability and abstention |
|---|---|---|
| Initial Scan and image Hairstyle via Ollama | Face shape `oval`, `round`, `square`, `heart`, `diamond`, `rectangular`. Rectangle normalizes to rectangular. | Single identifiable face, usable image and canonical response with numeric confidence in [0, 1]. No-face and ambiguous labels are explicit failure outcomes. Confidence is provider-reported and uncalibrated. |
| Initial Scan and image Hairstyle via CPU MediaPipe and the interpretation engine | Facial proportions and width/length ratios, forehead-related proxies where observable, jawline/chin and cheek-region proxies, landmark quality/pose and experimental approximate symmetry. These are typed ratios, descriptive estimates and quality/status values. | Valid landmarks, transformation matrix and pose, with subject-specific gates for resolution, geometry and visibility. Missing or unsuitable evidence remains unavailable. True forehead/hairline geometry, anatomical widths and metric dimensions have no supported extraction contract. |
| Initial Scan and image Hairstyle via Ollama | Hair pattern `straight/wavy/curly/coily`, density `sparse/medium/dense`, length `very_short/short/medium/long/very_long`, color, hairline `straight/rounded/m_shaped/other`. Beard presence boolean, density `sparse/medium/dense`, color, length `stubble/short/medium/long`. Colors are `black/dark_brown/brown/light_brown/blonde/red/gray/white/multicolor/other`. | One subject and a clear field. Omit cropped, shadowed, obscured, blurry and ambiguous fields. False beard presence requires a clearly visible bare area. Contradictory false plus details invalidates the beard group. |
| Initial Scan and image Hairstyle via Ollama | Skin-tone reference match is contract-ready for `w00–w05` and `c00–c05`. | Requires independently approved code references and usable light with unobstructed skin. Current reference is empty, so production abstains. |
| Authenticated body appearance via Ollama | Body type `slim/average/curvy/plus` and shape `rectangle/triangle/inverted_triangle/hourglass/oval`. | Trusted full-body route, one subject, clear uncropped silhouette, neutral pose, undistorted perspective and usable light. Omit unsupported or unseen subjects. Dedicated body mode excludes skin. |

Authenticated face journeys use the existing shared facial profile and reconciliation path. Verify protected manual values and explicit clears separately from any observations the ordinary face journey can persist. Internal landmark snapshots are private and public projections redact raw coordinates. Hair, Beard and Skin/Body estimates carry source, model, algorithm, run ID, timestamps and limitations, with unknown confidence. They stay in authenticated run results or ephemeral guest snapshots until explicit owner review. Omitted review fields stay unselected, null accepts the stored estimate and another canonical value records a manual correction. Review uses the current profile version and the provisional 24-hour freshness window. Guest results have no owner review path.

Hair texture as strand thickness, growth patterns, coverage beyond the supported density/presence labels, native hair color, current catalog style matching, independent skin undertone, measurements, BMI, clothing sizes and fit have no supported extraction contract. Existing supported manual fields remain usable.

## Fixture manifest template

Create one manifest row per asset and keep permission documentation in the approved fixture store. Use an independently established reference with reviewer or synthetic generation provenance. Unknown values stay unknown and are excluded from accuracy calculations.

| Fixture ID | File path | Permission or synthetic origin | Capture type | Independent references and source | Reference uncertainty | Expected supported observations | Expected abstentions | Lighting and pose | Occlusion and framing | Limitations |
|---|---|---|---|---|---|---|---|---|---|---|
| F-example | Approved local path | Consent record ID or synthetic generation record | Face frontal / angled / full body / unsuitable | Field labels or numerical references | Known / disputed / unknown | Field list | Field and reason | Conditions | Conditions | Notes |

Start with usable frontal examples spanning canonical face shapes and the four curl patterns, with independent variation in density, length, color and hairline. Pair a subset with angled or expression-changed captures and matched cropping, headwear, blur, shadow and low-light controls. Include bare beard areas, stubble, longer beards and covered beard pairs. Include diverse full-body silhouettes in ordinary clothing with matched loose-clothing, cropped and distorted-perspective examples. Add multiple subjects, no face, low resolution and ambiguous labels. Keep the 17 local JPEGs excluded until the owner approves their use and permission and reference provenance are documented. The approved V3A inputs were the existing synthetic garment JPEG generator and a blank synthetic MediaPipe image.

## Measurements and approval criteria

Use at least three submissions per fixture with fresh idempotency keys to avoid counting a replay as a new inference. Record fixture and asset hashes, model digest, context and quantization, prompt and algorithm versions, response codes, elapsed time and resource state. Keep these fixed across repetitions. Report per field:

| Measure | Calculation |
|---|---|
| Agreement and incorrect observation rate | Correct and incorrect emitted values divided by emissions with independent references on suitable captures. Report counts and uncertainty intervals with percentages. |
| Coverage and inappropriate abstention | Emitted or omitted values divided by suitable opportunities. Report unknown-reference opportunities separately. |
| Appropriate abstention | Omissions divided by unsuitable opportunities, including an explicit tally of erroneous emissions. |
| Repeatability | Per-fixture agreement across at least three distinct runs, including stable omissions. |
| Evidence and failure handling | Required provenance fields present, privacy redaction, honest null confidence, terminal failure reason, latency and timeout count. |

For owner review, use provisional pilot targets of at least 90% agreement for face shape and visible beard presence, at least 85% for hair/beard categories and body type/shape, and at least 90% repeatability and appropriate abstention per field. Propose at least 80% coverage on suitable, independently labeled fixtures, with 100% evidence/privacy and ownership contract compliance. For MediaPipe, require zero raw-coordinate leaks and at least 90% suitability/repeatability on the labeled pilot set, then agree a separate fixture-specific tolerance for each geometric ratio before judging accuracy. Skin tone has no quality threshold or scoring until a reference is approved. These are review proposals, not production acceptance thresholds.

## V3B execution after fixture and data approval

Obtain scoped approval for synthetic accounts, committed run/review records and cleanup before starting. Use only the approved loopback 0041 database. Start without inherited provider credentials. Initial Scan invokes both the garment and appearance adapters against the same configured local model. Keep the separate reasoning, legacy wording enrichment, weather, try-on and cloud paths disabled. MediaPipe runs locally on CPU. A network allowlist should permit only loopback Ollama and PostgreSQL.

From `backend/`, after privately binding `FV_VERIFY_DATABASE_URL` to the approved disposable URL and verifying identity, revision and history-table absence:

```bash
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 \
  DATABASE_URL="${FV_VERIFY_DATABASE_URL:?Approved disposable URL required}" \
  FANSIVIBE_ENV=test FANSIVIBE_DISABLE_DOTENV=1 \
  FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false FANSIVIBE_DISABLE_REASONING=1 \
  FANSIVIBE_DISABLE_LLM=1 FANSIVIBE_DISABLE_VISION=0 \
  FANSIVIBE_VISION_HOST=http://127.0.0.1:11434 \
  FANSIVIBE_VISION_MODEL=qwen3-vl:4b-instruct FANSIVIBE_VISION_TIMEOUT_S=60 \
  FANSIVIBE_VISION_SKIN_REFERENCE='{}' FANSIVIBE_MEDIAPIPE_ENABLED=true \
  FANSIVIBE_MEDIAPIPE_MODEL_PATH=/home/tony/fansivibe-model-tests/face_landmarker/face_landmarker.task \
  FANSIVIBE_MEDIAPIPE_MODEL_VERSION=face_landmarker_v2_0.10.21 \
  MPLCONFIGDIR=/tmp/fansivibe-v3b-mpl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  WEATHER_PROVIDER=off MEDIA_STORAGE_PROVIDER=fake FANSIVIBE_TRYON_PROVIDER=off \
  .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use synthetic owner tokens privately and approved fixtures only. Run one route at a time. Poll each returned run to terminal before moving on.

```bash
base=http://127.0.0.1:8000
# Set route to outfit, hairstyle, or body-appearance as appropriate for the fixture.
curl --noproxy '*' -fsS --max-time 150 \
  -H "Authorization: Bearer $FV_OWNER_TOKEN" \
  -H "Idempotency-Key: $FV_ATTEMPT_KEY" \
  -F "image=@$FV_APPROVED_FIXTURE;type=$FV_APPROVED_MIME" "$base/v1/analysis/$route"
curl --noproxy '*' -fsS -H "Authorization: Bearer $FV_OWNER_TOKEN" \
  "$base/v1/analysis/runs/$FV_RUN_ID"
curl --noproxy '*' -sS -o /dev/null -w '%{http_code}\n' \
  -H "Authorization: Bearer $FV_SECOND_OWNER_TOKEN" "$base/v1/analysis/runs/$FV_RUN_ID"
curl --noproxy '*' -fsS -H "Authorization: Bearer $FV_OWNER_TOKEN" \
  "$base/v1/users/me/facial-profile?journey=hairstyle"
# Point FV_REVIEW_JSON to a local JSON payload with expectedVersion and
# hairBeardReview or skinBodyReview containing runId and selections.
curl --noproxy '*' -fsS -X PATCH -H "Authorization: Bearer $FV_OWNER_TOKEN" \
  -H 'Content-Type: application/json' --data-binary "@$FV_REVIEW_JSON" "$base/v1/users/me"
```

Expect 404 on second-owner run access. Compare ProfileView before the upload, after the run, and after explicit acceptance. Review only estimates actually emitted, check run and source provenance and compare accepted image evidence with manual corrections. Check timestamp presence when available and count absent trusted capture timestamps as missing, not fabricated. Verify raw landmark redaction. Clean up only owned records, stop the temporary backend, and verify revision 0041 with history disabled after the batch.
