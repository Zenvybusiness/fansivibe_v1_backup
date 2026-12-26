"""Development-stage Pixabay discovery provider adapter.

Search responses are cached in process for Pixabay's required 24-hour window.
Results are review candidates only; this adapter does not persist or publish
assets and does not fetch image bytes.
"""

from __future__ import annotations

import time
from typing import Any, Optional

import httpx

from app.config.settings import get_settings
from app.domain.ports.source_adapter import (
    RawSourceRecord,
    SourceAuthError,
    SourceBatch,
    SourcePayloadError,
    SourceRateLimitError,
    SourceTransientError,
)

SOURCE_PIXABAY = "pixabay"
PIXABAY_SEARCH_URL = "https://pixabay.com/api/"
CACHE_TTL_S = 24 * 60 * 60
MAX_PAGE_SIZE = 200
ALLOWED_CATEGORIES = {"hair", "accessories", "footwear", "grooming"}
MANUAL_REVIEW_CATEGORIES = {"beard", "male_office_fashion", "full_body_menswear"}
BLOCKED_QUERY_PHRASES = (
    "interview outfit",
    "business casual outfit",
    "streetwear outfit",
    "complete outfit gallery",
)


class PixabayProviderAdapter:
    """Search Pixabay behind the shared discovery source adapter contract."""

    source_id = SOURCE_PIXABAY

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        http_client: Optional[httpx.Client] = None,
        search_url: str = PIXABAY_SEARCH_URL,
        timeout_s: float = 10.0,
        default_query: Optional[str] = None,
        default_category: Optional[str] = None,
    ) -> None:
        self._api_key = (api_key or get_settings().pixabay_api_key or "").strip() or None
        self._client = http_client or httpx.Client(timeout=timeout_s)
        self._owns_client = http_client is None
        self._search_url = search_url
        self._default_query = default_query
        self._default_category = default_category
        self._cache: dict[tuple[str, str, int, int], tuple[float, dict[str, Any]]] = {}

    @property
    def is_configured(self) -> bool:
        return self._api_key is not None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> PixabayProviderAdapter:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def fetch_batch(self, *, continuation: Optional[str] = None, limit: int = 50) -> SourceBatch:
        if not self._default_query:
            raise SourcePayloadError("Pixabay fetch_batch requires a configured default_query")
        page = 1
        if continuation:
            try:
                page = int(continuation)
            except ValueError as exc:
                raise SourcePayloadError("invalid Pixabay page continuation") from exc
        return self.search(self._default_query, category=self._default_category, page=page, per_page=limit)

    def search(
        self, query: str, *, category: Optional[str] = None, page: int = 1, per_page: int = 50
    ) -> SourceBatch:
        if not self._api_key:
            raise SourceAuthError("Pixabay credentials not configured (PIXABAY_API_KEY)")
        if not isinstance(query, str) or not query.strip() or len(query) > 100:
            raise SourcePayloadError("Pixabay query must contain 1 to 100 characters")
        query = query.strip()
        normalized_query = " ".join(query.lower().split())
        if any(phrase in normalized_query for phrase in BLOCKED_QUERY_PHRASES):
            raise SourcePayloadError("query is excluded from automatic Pixabay collection")
        if category is not None and category not in ALLOWED_CATEGORIES | MANUAL_REVIEW_CATEGORIES:
            raise SourcePayloadError("unsupported Pixabay visual category")
        if (
            not isinstance(page, int) or isinstance(page, bool) or page < 1
            or not isinstance(per_page, int) or isinstance(per_page, bool) or per_page < 1
        ):
            raise SourcePayloadError("Pixabay page and per_page must be positive integers")
        per_page = min(per_page, MAX_PAGE_SIZE)

        cache_key = (query.lower(), category or "", page, per_page)
        now = time.monotonic()
        cached = self._cache.get(cache_key)
        if cached and now - cached[0] < CACHE_TTL_S:
            payload = cached[1]
        else:
            self._cache.pop(cache_key, None)
            try:
                response = self._client.get(
                    self._search_url,
                    params={
                        "key": self._api_key,
                        "q": query,
                        "image_type": "photo",
                        "safesearch": "true",
                        "page": str(page),
                        "per_page": str(per_page),
                    },
                )
            except httpx.RequestError as exc:
                raise SourceTransientError("Pixabay request failed") from exc
            if response.status_code == 429:
                raise SourceRateLimitError("Pixabay API rate limit reached")
            if response.status_code in (401, 403):
                raise SourceAuthError("Pixabay API authentication failed")
            if response.status_code >= 500:
                raise SourceTransientError(f"Pixabay server error (HTTP {response.status_code})")
            if response.is_error:
                raise SourcePayloadError(f"Pixabay rejected request (HTTP {response.status_code})")
            try:
                payload = response.json()
            except ValueError as exc:
                raise SourcePayloadError("Pixabay returned malformed JSON") from exc
            if not isinstance(payload, dict) or not isinstance(payload.get("hits"), list):
                raise SourcePayloadError("Pixabay response is missing the hits array")
            self._cache[cache_key] = (now, payload)

        records = tuple(
            record for hit in payload["hits"]
            if isinstance(hit, dict) and (record := self._normalize_hit(hit, category)) is not None
        )
        next_page = page + 1 if page * per_page < int(payload.get("totalHits", 0) or 0) else None
        return SourceBatch(source=self.source_id, records=records, continuation=str(next_page) if next_page else None)

    @staticmethod
    def _normalize_hit(hit: dict[str, Any], category: Optional[str]) -> Optional[RawSourceRecord]:
        image_id = hit.get("id")
        if image_id is None:
            return None
        creator = hit.get("user") if isinstance(hit.get("user"), str) else None
        raw_tags = hit.get("tags") if isinstance(hit.get("tags"), str) else ""
        review_tier = "manual_review" if category in MANUAL_REVIEW_CATEGORIES else "standard_review"
        return RawSourceRecord(
            source=SOURCE_PIXABAY,
            source_record_id=str(image_id),
            payload={
                "provider": SOURCE_PIXABAY,
                "provider_id": str(image_id),
                "source_page_url": hit.get("pageURL"),
                "creator": creator,
                "license": "Pixabay Content License",
                "tags": [tag.strip() for tag in raw_tags.split(",") if tag.strip()],
                # These URLs are for temporary search previews only. Never persist them as app media.
                "preview_url": hit.get("previewURL"),
                "category": category,
                "review_tier": review_tier,
                "review_status": "pending_review",
            },
        )
