# Module 2 V3B synthetic appearance pilot

Executed 2026-12-02 after owner approval of documented synthetic fixtures, the proposed pilot benchmarks, and V3B-owned records on the disposable PostgreSQL database. No human photographs or assets derived from them were used. The existing 17 JPEGs remained excluded.

## Pre-inference manifest

All fixtures were original procedural Pillow drawings on a 512 × 640 RGB canvas exported to PNG. Lighting was flat and synthetic. References below were declared by construction before submitting any fixture. All other category references and geometry tolerances are unknown. Full paths share the prefix `/tmp/fv-v3b-procedural-39/`.

| ID and path suffix | Journey and design | Reference and expected emissions | Expected omissions |
|---|---|---|---|
| F01.png | Initial Scan. Frontal oval face and shoulders, visible and bare beard area. | Oval, beard presence false. | Skin tone. |
| F02.png | Image Hairstyle. Frontal face with a visible drawn beard. | Beard presence true. Beard detail categories unknown. | Skin tone. |
| F03.png | Image Hairstyle. Matched frontal drawing with opaque lower-face cover. | No scored category. | Beard presence and details, skin tone. |
| F04.png | Image Hairstyle. Uniform blank frame with no subject. | No scored category. | Face shape, hair type, beard presence, skin tone. |
| B01.png | Body appearance. Neutral front, head to feet visible, programmed hip width greater than shoulder width. | Triangle silhouette as drawn. Body type unknown. | Skin tone and height. |
| B02.png | Body appearance. Cropped flat clothing-color block, head and limbs absent. | No assessable silhouette. | Body shape, body type and skin tone. |

```text
F01 0d4485a693c6bc17fc86776f60a385d68eda72c28887437309e54853f95234c0
F02 ee9c1d5e0e09f801079b55d5c0827326f627093e9be5aaa517d2cd6373db1934
F03 3af7b8ebf37c520855801e0958e181905cb958d22c74a47027029b3a2f435183
F04 5763ca4142ac849f885a4d19b4969f805b26cfc49bbbdf004ea8529159d2bea5
B01 088a2f610b20abbadbf4b5849fcf08e447b915d1dc607628cc24abb51dcb4958
B02 4dc6b0f5f69e98f53b881e514514d71604650e3b212e08a33097dd147ce31882
```

The drawings provide only design references. They do not establish photographic suitability or anatomical ground truth. Pilot planning fixed six unique fixtures, zero human subjects, 18 fresh submissions, 21 expected model calls and one replay. No matched angle, poor lighting, low resolution, multiple subject, diverse hair/beard or body-type reference cases were available.

## Execution

Executed from `backend/` using the temporary pilot scripts and saved the detailed synthetic observations locally in `/tmp/fv-v3b-procedural-39/results.json`.

```bash
.venv/bin/python /tmp/fv_v3b_fixtures.py
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
  MPLCONFIGDIR=/tmp/fv-v3b-mpl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  .venv/bin/python -u /tmp/fv_v3b_run.py
python3 /tmp/fv_v3b_metrics.py
```

The runner verified fixture hashes and the Ollama digest before starting a temporary loopback FastAPI server. All uploads used the actual application endpoints, then owner polling, foreign-owner polling and the public facial endpoint. Ollama 0.35.1 served qwen3-vl:4b-instruct Q4_K_M, digest `ee4b975b58c17ce268cd19d40db35d5edc64603035d2ffc1fee1968eb0947f7b` with the 60-second vision timeout. MediaPipe used the previously verified CPU asset, 0.10.21, and temporary writable cache. Reasoning and legacy enrichment were disabled, weather and try-on off, media fake, skin reference empty, and HTTP allowed only the temporary loopback backend and loopback Ollama. The database was pinned to loopback and 0041 with history disabled.

## Results by attribute

Counts below distinguish unique designed references, submission-level outcomes and repeatability. When the denominator is zero, agreement, coverage or abstention is not evaluable. Unknown-reference emissions are distinct from emissions on explicit unsuitable controls. Stability includes stable omissions.

| Field | Labeled fixtures | Labeled submissions | Correct | Incorrect | Suitable omissions | Expected omissions met | Unknown-reference emissions | Stable fixtures / tested |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| faceShape | 1 | 3 | 3 | 0 | 0 | 3/3 | 6 | 4/4 |
| hairType | 0 | 0 | 0 | 0 | 0 | 3/3 | 0 | 4/4 |
| hairDensity | 0 | 0 | 0 | 0 | 0 | 0/0 | 0 | 4/4 |
| hairLengthCategory | 0 | 0 | 0 | 0 | 0 | 0/0 | 0 | 4/4 |
| hairColor | 0 | 0 | 0 | 0 | 0 | 0/0 | 0 | 4/4 |
| hairlineBoundaryShape | 0 | 0 | 0 | 0 | 0 | 0/0 | 0 | 4/4 |
| beardPresent | 2 | 6 | 0 | 0 | 6 | 6/6 | 0 | 4/4 |
| beardDensity | 0 | 0 | 0 | 0 | 0 | 3/3 | 0 | 4/4 |
| beardColor | 0 | 0 | 0 | 0 | 0 | 3/3 | 0 | 4/4 |
| beardLengthCategory | 0 | 0 | 0 | 0 | 0 | 3/3 | 0 | 4/4 |
| skinTone | 0 | 0 | 0 | 0 | 0 | 18/18 | 0 | 6/6 |
| bodyType | 0 | 0 | 0 | 0 | 0 | 3/3 | 0 | 2/2 |
| bodyShape | 1 | 3 | 0 | 0 | 3 | 3/3 | 0 | 2/2 |
| heightCm | 0 | 0 | 0 | 0 | 0 | 3/3 | 0 | 2/2 |

Face shape agreement and coverage were both 3/3 on one labeled drawing. Beard-presence coverage was 0/6 on two designed drawings, and body-shape coverage was 0/3 on one. Both missed the 80% pilot target. Their agreement denominators were zero. Hair, beard details and body type have no accuracy estimate from this set. Explicit unsuitable controls met all tabulated abstention expectations. The skin-tone inactivity boundary passed 18/18, without a skin-tone quality score. All repeat series were stable, including systematic omissions.

For F01–F03, the six non-forehead MediaPipe geometry/quality subjects were estimated nine times. The forehead status was insufficient evidence all nine times. Within each three-run fixture series the seven public subject values matched. The blank frame terminated before geometry. MediaPipe also projected estimates on the lower-face-obscured drawing. That is a suitability follow-up for a matched labeled pose/occlusion set. These measurements establish consistency on the drawings, with no anatomical accuracy estimate.

## Application, privacy and reliability

- 18 accepted uploads produced 18 unique runs. Fifteen completed. Three blank-frame runs terminated with `no_face_detected`. Initial Scan's optional garment branch returned `no_garment_detected` three times while the face branch completed. All six body runs completed with `insufficient_evidence`.
- All 21 inference requests returned HTTP 200 from Ollama. No observed timeout, out-of-memory, invalid-response failure, parsing failure or unexpected provider call. The first call recorded 4.667 seconds of model loading. Later calls recorded 1–2 ms of load overhead. Provider latency min/median/max was 0.342/0.850/6.566 seconds. Upload-to-terminal submission response latency min/median/max was 0.384/1.685/8.567 seconds, with immediate status reads confirming terminal state. Peak sampled VRAM was 4,639 MiB, peak sampled GPU utilization 100%, and minimum available RAM 8,404 MiB.
- Foreign-owner run lookups returned 404 on 18/18. Redaction checks passed on 18/18 run payloads and 18/18 public facial-profile payloads. Face evidence carried source, run ID, model, analysis time, uncalibrated confidence and limitations. Capture time was null where unavailable. No Hair/Beard or Skin/Body evidence row was emitted, so their model/algorithm provenance, unknown-confidence projection, acceptance and manual correction could not be verified live.
- Compared the authoritative profiles around every upload. The tracked Hair/Beard, Skin/Body and measurement fields and evidence were unchanged on all 18 runs. Face used its existing reconciliation path. Intentional body replay returned HTTP 202 and the original run ID with zero new provider calls.
- No production defect is confirmed by the sparse output on procedural fixtures. For V5 investigation after representative replication, retain F01/F02 beard-presence omissions and B01 body-shape omission as coverage leads, and F03 geometry on an obscured lower face as a suitability lead. DEF-01 through DEF-03 are preserved.

## Cleanup and disposition

The temporary backend stopped. Both tracked synthetic owners and their dependent rows were removed. Table counts and content checksums matched the pre-run snapshot. The final database remained `fansivibe_module2_verify_0041`, owner and role `fansivibe`, revision 0041, and the 0042 history table was absent. No residual pilot records or migration.

EXT-07 is **partially verified with synthetic live application evidence**. Representative independently labeled human-permitted or higher-fidelity synthetic fixtures, visible Hair/Beard and Body emissions sufficient for live review, geometry suitability and reference tolerances, and the approved skin-tone reference remain open. The bounded pilot is complete. V4 was not started and live V4 quality prerequisites remain open. POL, APP and QA dispositions are preserved.
