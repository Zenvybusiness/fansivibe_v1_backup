"""Explicitly loaded local visual metadata, using FFO's canonical index."""

from datetime import date
from pathlib import Path
from types import MappingProxyType
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, StringConstraints

from app.data.ffo.visual_assets import ImageFile, ManifestModel, VisualError, inspect_local

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
Viewpoint = Literal["front", "left", "right", "back", "three_quarter", "detail", "top", "other"]
Lifecycle = Literal["draft", "reviewed", "published", "withdrawn"]
Clearance = Literal["unknown", "pending", "granted", "denied"]
Review = Literal["unreviewed", "pending", "accepted", "rejected"]
REQUIRED_VIEWS = {"hairstyle": frozenset({"front", "left", "right", "back"})}


class KnowledgePin(ManifestModel):
    doc_id: Identifier
    revision: int = Field(gt=0)
    claim_id: Identifier | None = None


class VisualClaimPin(KnowledgePin):
    relevance: Literal["illustrates_visible_feature", "context_only"]


class Provenance(ManifestModel):
    source_type: Literal["real_photograph", "synthetic_illustration"]
    source_or_tool: Text
    creator: Text | None
    date: date
    inputs: tuple[Text, ...] = Field(min_length=1)
    masters: tuple[ImageFile, ...] = ()
    permission: Literal["unknown", "internal_only", "licensed", "denied"]
    internal_use: Clearance
    publication: Clearance
    training: Clearance


class PhotoSource(ManifestModel):
    source_url: HttpUrl
    original_url: HttpUrl | None = None
    platform: Text
    creator: Text | None
    accessed: date
    license: Text
    license_evidence: HttpUrl
    attribution: Text
    subject_rights: Text
    internal_use: Clearance
    commercial_display: Clearance
    optimization: Clearance
    training: Clearance


class SourceCandidate(ManifestModel):
    canonical_id: Identifier
    source_url: HttpUrl
    platform: Text
    creator: Text | None
    accessed: date
    disposition: Literal["permission_needed", "research_only", "rejected"]
    viewpoint: Viewpoint | None = None
    license: Text | None = None
    license_evidence: HttpUrl | None = None
    notes: Text


class VisualAsset(ManifestModel):
    asset_id: Identifier
    viewpoint: Viewpoint
    file: ImageFile
    thumbnail: ImageFile | None = None
    original: ImageFile | None = None
    status: Lifecycle = "draft"
    observations: tuple[Text, ...] = ()
    unknown: tuple[Text, ...] = ()
    annotation_review: Review
    claim_pins: tuple[VisualClaimPin, ...] = ()
    photo_source: PhotoSource | None = None
    variation: Text | None = None


class VisualQuality(ManifestModel):
    resolution: Literal["meets_target", "below_target", "unknown"]
    consistency: Literal["consistent", "uncertain", "inconsistent", "unreviewed", "not_applicable"]
    construction_review: Review
    professional_review: Review
    limitations: tuple[Text, ...] = ()


class VisualReferenceSet(ManifestModel):
    set_id: Identifier
    canonical_id: Identifier
    category: Literal["hairstyle", "beard", "grooming", "eyewear", "garment", "accessory", "outfit", "discovery"]
    variation: Text
    matched: bool
    status: Lifecycle
    concept_pin: KnowledgePin
    provenance: Provenance
    quality: VisualQuality
    assets: tuple[VisualAsset, ...] = Field(min_length=1)
    capture_evidence: Text | None = None


class VisualManifest(ManifestModel):
    version: Literal[1]
    sets: tuple[VisualReferenceSet, ...]
    source_candidates: tuple[SourceCandidate, ...] = ()


def _validate_pin(pin: KnowledgePin, index: dict) -> dict:
    doc = index["by_id"].get(pin.doc_id)
    if doc is None:
        raise VisualError(f"Unknown document: {pin.doc_id}")
    if doc["version"] != pin.revision:
        raise VisualError(f"Stale revision: {pin.doc_id}")
    if pin.claim_id and not any(claim["claim_id"] == pin.claim_id for claim in doc.get("claims", ())):
        raise VisualError(f"Unknown claim: {pin.claim_id}")
    return doc


def _validate_set(record: VisualReferenceSet, index: dict) -> None:
    term = index["by_canonical"].get(("term", record.canonical_id))
    if term is None:
        raise VisualError(f"Unknown canonical concept: {record.canonical_id}")
    if record.concept_pin.claim_id or _validate_pin(record.concept_pin, index) != term:
        raise VisualError("Concept pin must identify the canonical term")
    if record.category == "hairstyle" and term["entity_kind"] != "hair":
        raise VisualError("Hairstyle reference requires a hair concept")
    real = record.provenance.source_type == "real_photograph"
    if record.matched:
        if record.quality.consistency == "not_applicable":
            raise VisualError("Matched set requires a cross-view consistency status")
        if real and not record.capture_evidence:
            raise VisualError("Real matched set requires capture evidence")
        views = {asset.viewpoint for asset in record.assets}
        if len(views) != len(record.assets):
            raise VisualError(f"Duplicate viewpoint: {record.set_id}")
        if missing := REQUIRED_VIEWS.get(record.category, frozenset()) - views:
            raise VisualError(f"Missing required viewpoints: {', '.join(sorted(missing))}")
    elif not real or record.capture_evidence:
        raise VisualError("Independent collections require real photos without a matched capture claim")
    elif record.quality.consistency != "not_applicable":
        raise VisualError("Independent collections have no cross-view consistency assessment")
    if not real and not record.provenance.masters:
        raise VisualError("Synthetic reference requires a master")
    if (
        len({asset.file.sha256 for asset in record.assets}) != len(record.assets)
        or len({(asset.original or asset.file).sha256 for asset in record.assets}) != len(record.assets)
    ):
        raise VisualError(f"Duplicate image content: {record.set_id}")
    profile = term["payload"].get("profile", {})
    profile_pins = {
        (pin["doc_id"], pin["revision"], pin["claim_id"])
        for pin in profile.get("claim_references", ())
    }
    for asset in record.assets:
        if real and (asset.photo_source is None or asset.original is None):
            raise VisualError("Real photograph requires individual source provenance and original")
        if not real and asset.photo_source:
            raise VisualError("Synthetic asset cannot carry photograph provenance")
        for pin in asset.claim_pins:
            _validate_pin(pin, index)
            if pin.claim_id is None:
                raise VisualError("Asset claim pin must identify a claim")
            if record.category == "hairstyle" and (pin.doc_id, pin.revision, pin.claim_id) not in profile_pins:
                raise VisualError("Claim is outside the hairstyle profile")


class LocalVisualReferences:
    """Validated internal draft access. This component has no trusted release authority."""

    def __init__(self, manifest: VisualManifest, index: dict, root: Path):
        records = {}
        asset_ids = set()
        files = {}
        for candidate in manifest.source_candidates:
            if ("term", candidate.canonical_id) not in index["by_canonical"]:
                raise VisualError(f"Unknown candidate canonical concept: {candidate.canonical_id}")
        self._source_candidates = manifest.source_candidates
        for record in manifest.sets:
            if record.set_id in records:
                raise VisualError(f"Duplicate reference-set ID: {record.set_id}")
            records[record.set_id] = record
            _validate_set(record, index)
            images = list(record.provenance.masters)
            for asset in record.assets:
                if asset.asset_id in asset_ids:
                    raise VisualError(f"Duplicate asset ID: {asset.asset_id}")
                asset_ids.add(asset.asset_id)
                if asset.status != "withdrawn" and record.status != "withdrawn":
                    images.extend(image for image in (asset.file, asset.thumbnail, asset.original) if image)
            if record.status != "withdrawn":
                for image in images:
                    if image.key not in files:
                        files[image.key] = inspect_local(root, image.key)
                    if files[image.key] != image:
                        raise VisualError(f"File integrity mismatch: {image.key}")
        self._records = MappingProxyType(records)

    @classmethod
    def load(cls, manifest_path: Path, index: dict, root: Path) -> "LocalVisualReferences":
        return cls(VisualManifest.model_validate_json(manifest_path.read_bytes()), index, root)

    def get_internal(self, set_id: str) -> VisualReferenceSet | None:
        record = self._records.get(set_id)
        if (
            record is None or record.status == "withdrawn"
            or record.provenance.internal_use != "granted"
            or record.provenance.permission not in ("licensed", "internal_only")
            or any(asset.status == "withdrawn" for asset in record.assets)
            or any(
                asset.photo_source is not None and (
                    asset.photo_source.internal_use != "granted"
                    or (
                        (asset.thumbnail is not None or asset.file.sha256 != asset.original.sha256)
                        and asset.photo_source.optimization != "granted"
                    )
                )
                for asset in record.assets
            )
        ):
            return None
        return record

    def list_internal(self, canonical_id: str) -> tuple[VisualReferenceSet, ...]:
        return tuple(
            record for set_id in self._records
            if (record := self.get_internal(set_id)) is not None and record.canonical_id == canonical_id
        )

    def get_internal_view(self, set_id: str, viewpoint: Viewpoint) -> VisualAsset | None:
        views = self.list_internal_views(set_id, viewpoint)
        return views[0] if len(views) == 1 else None

    def list_internal_views(self, set_id: str, viewpoint: Viewpoint) -> tuple[VisualAsset, ...]:
        record = self.get_internal(set_id)
        return tuple(asset for asset in record.assets if asset.viewpoint == viewpoint) if record else ()

    def list_source_candidates(self, canonical_id: str) -> tuple[SourceCandidate, ...]:
        return tuple(candidate for candidate in self._source_candidates if candidate.canonical_id == canonical_id)

    def customer_eligible(self, set_id: str) -> bool:
        return False

    def training_eligible(self, set_id: str) -> bool:
        return False
