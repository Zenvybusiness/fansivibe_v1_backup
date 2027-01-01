"""AFC-05 — Autonomous Product Visual Acquisition, Processing & Intelligence Engine.

Zero migrations, fail-closed, isolated storage by default (ZERO live R2 writes):
  AFC-04 visual_handoff -> source & rights gate -> authorized image acquisition
  -> signature/MIME/size/decompression validation -> SHA-256 & aHash dedup
  -> deterministic role classification -> WP-02 variant ownership check
  -> deterministic primary selection -> Pillow derivative & WebP thumbnail
  -> provenance + storage prep -> AFC-06 visual_package handoff.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import io
from pathlib import Path
from typing import Any, Callable, Optional

from PIL import Image, ImageOps, UnidentifiedImageError

from app.domain.catalogue_contract import ASSET_ROLES, BLOCKED_RIGHTS_STATUSES
from app.domain.services.product_acquisition import validate_url_with_dns

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_IMAGE_PIXELS = 25_000_000  # decompression-bomb ceiling
THUMB_MAX_SIZE = (480, 480)
MIN_SHORT_SIDE_PX = 640
PREFERRED_HIGH_RES_PX = 1024
ALLOWED_FORMATS = {"JPEG": ("image/jpeg", "jpg"), "PNG": ("image/png", "png"), "WEBP": ("image/webp", "webp")}
_PREFERRED_PRIMARY_ROLES = ("primary", "front", "detail", "side", "back", "texture")
_EXCLUDED_PRIMARY_ROLES = frozenset({"size_chart", "lifestyle", "packaging", "swatch"})
_ROLE_KEYWORDS = (
    ("size_chart", ("size_chart", "size-chart", "sizeguide", "chart")),
    ("swatch", ("swatch", "color_chip")),
    ("packaging", ("packaging", "box")),
    ("lifestyle", ("lifestyle", "lookbook")),
    ("back", ("back", "rear")),
    ("side", ("side", "profile")),
    ("detail", ("detail", "closeup", "close-up", "fabric", "texture")),
    ("front", ("front",)),
    ("primary", ("primary", "main", "hero")),
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def validate_visual_rights(
    handoff: dict[str, Any],
    *,
    require_r2_upload: bool = False,
) -> tuple[bool, str]:
    """Fail-closed rights validation requiring evidence (not bare Booleans) and separating local vs R2 permission."""
    rights = str(handoff.get("rights_status") or "").strip().lower()
    if rights in BLOCKED_RIGHTS_STATUSES or rights in ("rights_check_required", "internal_evidence_only", "unknown", "restricted", "withdrawn", ""):
        return False, f"rights_blocked:{rights or 'missing'}"
    if rights != "approved_for_public":
        return False, f"rights_not_approved:{rights}"
    evidence = str(
        handoff.get("rights_evidence_ref")
        or handoff.get("license_label")
        or handoff.get("attribution_text")
        or ""
    ).strip()
    if not evidence:
        return False, "missing_rights_evidence"
    if require_r2_upload and handoff.get("allow_r2_upload") is not True:
        return False, "allow_r2_upload_false"
    return True, "approved_for_public"


def _detect_magic_format(data: bytes) -> Optional[str]:
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "WEBP"
    return None


def _compute_ahash(img: Image.Image) -> str:
    """Lightweight 64-bit average perceptual hash (stdlib + Pillow only)."""
    small = img.convert("L").resize((8, 8), Image.Resampling.BILINEAR)
    pixels = list(small.getdata())
    avg = sum(pixels) / len(pixels)
    bits = 0
    for px in pixels:
        bits = (bits << 1) | (1 if px >= avg else 0)
    return f"{bits:016x}"


def validate_and_process_image(
    data: bytes,
    *,
    max_bytes: int = MAX_IMAGE_BYTES,
    max_pixels: int = MAX_IMAGE_PIXELS,
) -> dict[str, Any]:
    """Validate signature/MIME/size/corruption/decompression and build metadata-stripped WebP thumbnail."""
    if not data or len(data) > max_bytes:
        return {"ok": False, "error": "invalid_image_size"}
    magic_fmt = _detect_magic_format(data)
    if magic_fmt is None:
        return {"ok": False, "error": "invalid_file_signature"}

    sha256 = hashlib.sha256(data).hexdigest()
    prev_max = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = max_pixels
    try:
        with Image.open(io.BytesIO(data)) as img:
            if (img.format or "").upper() != magic_fmt:
                return {"ok": False, "error": "mime_format_mismatch"}
            w, h = img.size
            if w < 1 or h < 1 or w * h > max_pixels:
                return {"ok": False, "error": "decompression_limit_exceeded"}
            if getattr(img, "is_animated", False):
                return {"ok": False, "error": "animated_image_not_allowed"}
            img.load()
            ahash = _compute_ahash(img)
            # Strip EXIF/metadata on customer derivative & build WebP thumbnail
            clean = ImageOps.exif_transpose(img).convert("RGB")
            thumb = clean.copy()
            thumb.thumbnail(THUMB_MAX_SIZE, Image.Resampling.LANCZOS)
            thumb_buf = io.BytesIO()
            thumb.save(thumb_buf, format="WEBP", quality=82, method=4)
            thumb_bytes = thumb_buf.getvalue()
            mime, ext = ALLOWED_FORMATS[magic_fmt]
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        return {"ok": False, "error": f"corrupted_or_unsafe_image:{type(exc).__name__}"}
    finally:
        Image.MAX_IMAGE_PIXELS = prev_max

    short_side = min(w, h)
    long_side = max(w, h)
    if short_side < MIN_SHORT_SIDE_PX:
        resolution_tier = "low_resolution"
    elif long_side >= PREFERRED_HIGH_RES_PX:
        resolution_tier = "high_res"
    else:
        resolution_tier = "acceptable"

    return {
        "ok": True,
        "sha256": sha256,
        "ahash": ahash,
        "mime_type": mime,
        "ext": ext,
        "width": w,
        "height": h,
        "short_side": short_side,
        "long_side": long_side,
        "resolution_tier": resolution_tier,
        "hold_for_review": short_side < MIN_SHORT_SIDE_PX,
        "upscaled": False,
        "byte_size": len(data),
        "thumbnail_bytes": thumb_bytes,
        "thumbnail_sha256": hashlib.sha256(thumb_bytes).hexdigest(),
    }


def classify_image_role(handoff: dict[str, Any], *, source_url: str = "") -> str:
    """Deterministic role classification grounded in existing ASSET_ROLES contract."""
    explicit = str(handoff.get("intended_role") or "").strip().lower()
    if explicit in ASSET_ROLES or explicit in _EXCLUDED_PRIMARY_ROLES:
        return explicit
    hay = (source_url or str(handoff.get("source_url") or "")).lower()
    for role, keywords in _ROLE_KEYWORDS:
        if any(k in hay for k in keywords):
            return role
    return "detail"


def select_primary_image(assets: list[dict[str, Any]]) -> Optional[str]:
    """Deterministically pick primary asset ID (never picks size_chart/lifestyle as default commercial primary)."""
    eligible = [
        a for a in assets
        if a.get("storage_eligible") and a.get("role") not in _EXCLUDED_PRIMARY_ROLES
    ]
    if not eligible:
        return None

    def _rank(a: dict[str, Any]) -> tuple[int, int, int, str]:
        role = str(a.get("role") or "")
        role_rank = _PREFERRED_PRIMARY_ROLES.index(role) if role in _PREFERRED_PRIMARY_ROLES else len(_PREFERRED_PRIMARY_ROLES)
        has_variant = 0 if a.get("variant_id") is None else 1
        pixels = -(int(a.get("width") or 0) * int(a.get("height") or 0))
        return (role_rank, has_variant, pixels, str(a.get("sha256") or ""))

    eligible.sort(key=_rank)
    return str(eligible[0]["asset_id"])


def acquire_visual_package(
    *,
    candidate_id: str,
    product_title: str,
    handoffs: list[dict[str, Any]],
    byte_provider: Optional[Callable[[str], bytes]] = None,
    storage_dir: Optional[Path] = None,
    valid_variant_ids: tuple[str, ...] = (),
    existing_sha256s: tuple[str, ...] = (),
    dns_resolver: Optional[Callable[[str], list[str]]] = None,
    vision_classifier: Optional[Callable[[bytes], dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Run complete AFC-05 visual pipeline into isolated local storage (ZERO live R2 writes)."""
    seen_sha = set(existing_sha256s)
    seen_urls: set[str] = set()
    valid_variants = set(valid_variant_ids)

    processed_assets: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    warnings: list[str] = []
    duplicates = 0
    rights_blocked = 0
    invalid_images = 0
    variant_issues = 0
    now = _utc_now()

    for idx, h in enumerate(handoffs):
        url = str(h.get("source_url") or "").strip()
        source_id = str(h.get("source_id") or "unknown").strip().lower()

        rights_ok, rights_reason = validate_visual_rights(h)
        if not rights_ok:
            rights_blocked += 1
            rejected.append({"source_url": url, "code": "RIGHTS_BLOCKED", "reason": rights_reason})
            continue

        if url in seen_urls:
            duplicates += 1
            rejected.append({"source_url": url, "code": "DUPLICATE_ASSET", "reason": "duplicate_url"})
            continue
        seen_urls.add(url)

        ok_url, url_err = validate_url_with_dns(url, resolver=dns_resolver)
        if not ok_url:
            rejected.append({"source_url": url, "code": "UNSAFE_URL", "reason": url_err or "unsafe_url"})
            continue

        # Variant ownership validation (WP-02 rule: never attach foreign variant_id)
        variant_id = h.get("variant_id")
        if variant_id is not None and valid_variants and str(variant_id) not in valid_variants:
            variant_issues += 1
            rejected.append({"source_url": url, "code": "INVALID_VARIANT_OWNERSHIP", "reason": f"variant_id '{variant_id}' does not belong to candidate"})
            continue

        if byte_provider is None:
            rejected.append({"source_url": url, "code": "SOURCE_BLOCKED", "reason": "no_authorized_byte_provider"})
            continue

        try:
            raw_bytes = byte_provider(url)
        except Exception as exc:
            rejected.append({"source_url": url, "code": "FETCH_FAILED", "reason": str(exc)[:160]})
            continue

        proc = validate_and_process_image(raw_bytes)
        if not proc["ok"]:
            invalid_images += 1
            rejected.append({"source_url": url, "code": "INVALID_IMAGE", "reason": proc["error"]})
            continue

        if proc["sha256"] in seen_sha:
            duplicates += 1
            rejected.append({"source_url": url, "code": "DUPLICATE_ASSET", "reason": "exact_sha256_duplicate", "sha256": proc["sha256"]})
            continue
        seen_sha.add(proc["sha256"])

        role = classify_image_role(h, source_url=url)
        if vision_classifier is not None and role == "detail":
            v_res = vision_classifier(raw_bytes)
            if isinstance(v_res, dict) and v_res.get("ok") and v_res.get("role") in ASSET_ROLES:
                role = v_res["role"]
            elif isinstance(v_res, dict) and not v_res.get("ok"):
                warnings.append(f"vision_classifier_unavailable:{v_res.get('error', 'unknown')}")

        provider_asset_id = f"{candidate_id.lower()}-{proc['sha256'][:12]}"
        orig_key = f"visuals/{source_id}/{provider_asset_id}/original.{proc['ext']}"
        thumb_key = f"visuals/{source_id}/{provider_asset_id}/thumbnail.webp"

        if storage_dir is not None:
            orig_path = Path(storage_dir) / orig_key
            thumb_path = Path(storage_dir) / thumb_key
            orig_path.parent.mkdir(parents=True, exist_ok=True)
            if not orig_path.exists():
                orig_path.write_bytes(raw_bytes)
            if not thumb_path.exists():
                thumb_path.write_bytes(proc["thumbnail_bytes"])

        processed_assets.append({
            "asset_id": provider_asset_id,
            "source_id": source_id,
            "source_url": url,
            "variant_id": str(variant_id) if variant_id is not None else None,
            "role": role,
            "sort_order": idx,
            "mime_type": proc["mime_type"],
            "width": proc["width"],
            "height": proc["height"],
            "byte_size": proc["byte_size"],
            "sha256": proc["sha256"],
            "ahash": proc["ahash"],
            "original_object_key": orig_key,
            "thumbnail_object_key": thumb_key,
            "thumbnail_sha256": proc["thumbnail_sha256"],
            "alt_text": f"{product_title} — {role.replace('_', ' ')}",
            "rights_status": "approved_for_public",
            "rights_evidence_ref": str(
                h.get("rights_evidence_ref") or h.get("license_label") or h.get("attribution_text") or ""
            ).strip(),
            "storage_eligible": True,
            "r2_upload_eligible": bool(h.get("allow_r2_upload") is True),
            "processed_at": now,
        })

    primary_id = select_primary_image(processed_assets)
    for a in processed_assets:
        a["is_primary"] = (a["asset_id"] == primary_id)

    missing_reqs: list[str] = []
    if primary_id is None:
        missing_reqs.append("approved_primary_image")

    if primary_id is not None and not variant_issues:
        status = "VISUAL_READY" if not rejected else "PARTIAL_VISUALS"
    elif rights_blocked > 0 and not processed_assets:
        status = "RIGHTS_BLOCKED"
    elif variant_issues > 0:
        status = "VARIANT_REVIEW_REQUIRED"
    elif invalid_images > 0 and not processed_assets:
        status = "INVALID_IMAGE"
    elif duplicates > 0 and not processed_assets:
        status = "DUPLICATE_ASSET"
    else:
        status = "SOURCE_BLOCKED"

    return {
        "schema_version": "1.0",
        "candidate_id": candidate_id,
        "status": status,
        "primary_asset_id": primary_id,
        "assets": processed_assets,
        "rejected": rejected,
        "warnings": warnings,
        "counts": {
            "processed": len(processed_assets),
            "rights_blocked": rights_blocked,
            "duplicates": duplicates,
            "invalid_images": invalid_images,
            "variant_issues": variant_issues,
        },
        "missing_visual_requirements": missing_reqs,
        "live_r2_written": False,
        "auto_publish_allowed": False,
        "afc06_handoff_ready": primary_id is not None,
    }
