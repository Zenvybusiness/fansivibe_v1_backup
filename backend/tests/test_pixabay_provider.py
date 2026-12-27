from __future__ import annotations

import logging
from datetime import datetime, timezone
from types import SimpleNamespace

import httpx
import pytest

from app.domain.ports.source_adapter import SourceAuthError, SourcePayloadError, SourceRateLimitError, SourceTransientError
from app.infrastructure.external import pixabay_provider
from app.infrastructure.external.pixabay_provider import CACHE_TTL_S, PixabayProviderAdapter


TEST_KEY = "pixabay-test-key-do-not-log"


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_api_key_is_loaded_from_backend_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pixabay_provider, "get_settings", lambda: SimpleNamespace(pixabay_api_key=TEST_KEY))
    client = _client(lambda request: httpx.Response(200, json={"totalHits": 0, "hits": []}))

    adapter = PixabayProviderAdapter(http_client=client)
    assert adapter.is_configured
    adapter.search("hair", category="hair")
    client.close()


def test_missing_api_key_fails_safely() -> None:
    client = _client(lambda request: pytest.fail("request must not be sent"))
    with pytest.raises(SourceAuthError, match="credentials not configured"):
        PixabayProviderAdapter(api_key="", http_client=client).search("hair", category="hair")
    client.close()


def test_search_normalizes_provenance_urls_query_timestamp_and_review_status() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["key"] == TEST_KEY
        return httpx.Response(200, json={"totalHits": 2, "hits": [
            {
                "id": 123,
                "pageURL": "https://pixabay.com/photos/sample-123/",
                "previewURL": "https://cdn.pixabay.com/photo/preview.jpg",
                "webformatURL": "https://pixabay.com/get/sample_640.jpg",
                "largeImageURL": "https://pixabay.com/get/sample_1280.jpg",
                "user": "creator_name",
                "tags": "hair, haircut",
            },
            {"id": 124, "pageURL": "https://pixabay.com/photos/sample-124/", "user": "creator_two"},
        ]})

    client = _client(handler)
    batch = PixabayProviderAdapter(api_key=TEST_KEY, http_client=client).search("hairstyle", category="hair")

    assert batch.source == "pixabay"
    assert len(batch.records) == 2
    for record in batch.records:
        assert record.source == "pixabay"
        assert record.payload["provider"] == "pixabay"
        assert record.payload["provider_id"] == record.source_record_id
        assert record.payload["source_page_url"].startswith("https://pixabay.com/")
        assert record.payload["creator"]
        assert record.payload["license"] == "Pixabay Content License"
        assert record.payload["query"] == "hairstyle"
        assert datetime.fromisoformat(record.payload["fetched_at"]).tzinfo == timezone.utc
        assert record.payload["review_status"] == "pending_review"
    assert batch.records[0].payload["tags"] == ["hair", "haircut"]
    assert batch.records[0].payload["image_urls"] == {
        "previewURL": "https://cdn.pixabay.com/photo/preview.jpg",
        "webformatURL": "https://pixabay.com/get/sample_640.jpg",
        "largeImageURL": "https://pixabay.com/get/sample_1280.jpg",
    }
    assert batch.records[0].payload["url_policy"] == "temporary_search_preview_only"
    client.close()


def test_beard_search_is_manual_review_only() -> None:
    client = _client(lambda request: httpx.Response(200, json={"totalHits": 1, "hits": [{"id": 1}]}))
    batch = PixabayProviderAdapter(api_key=TEST_KEY, http_client=client).search("men beard style", category="beard")
    assert batch.records[0].payload["review_tier"] == "manual_review"
    assert batch.records[0].payload["review_status"] == "pending_review"
    client.close()


def test_httpx_request_log_does_not_expose_api_key(caplog: pytest.LogCaptureFixture) -> None:
    client = _client(lambda request: httpx.Response(200, json={"totalHits": 0, "hits": []}))
    caplog.set_level(logging.INFO, logger="httpx")
    PixabayProviderAdapter(api_key=TEST_KEY, http_client=client).search("hair", category="hair")
    assert TEST_KEY not in caplog.text
    assert "key=" not in caplog.text
    client.close()


def test_identical_searches_use_24_hour_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0
    now = 100.0
    monkeypatch.setattr(pixabay_provider.time, "monotonic", lambda: now)

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"totalHits": 0, "hits": []})

    client = _client(handler)
    adapter = PixabayProviderAdapter(api_key=TEST_KEY, http_client=client)
    adapter.search("hair", category="hair")
    now += CACHE_TTL_S - 1
    adapter.search("hair", category="hair")
    assert calls == 1
    now += 1
    adapter.search("hair", category="hair")
    assert calls == 2
    client.close()


@pytest.mark.parametrize("query", [
    "interview outfit", "business casual outfit", "complete outfit", "streetwear outfit",
])
def test_excluded_outfit_queries_are_rejected(query: str) -> None:
    client = _client(lambda request: pytest.fail("excluded query must not be sent"))
    adapter = PixabayProviderAdapter(api_key=TEST_KEY, http_client=client)
    with pytest.raises(SourcePayloadError, match="excluded"):
        adapter.search(query, category="hair")
    client.close()


def test_only_initial_categories_are_allowed() -> None:
    client = _client(lambda request: pytest.fail("unsupported category must not be sent"))
    adapter = PixabayProviderAdapter(api_key=TEST_KEY, http_client=client)
    for category in (None, "male_office_fashion", "full_body_menswear", "outfits"):
        with pytest.raises(SourcePayloadError, match="category"):
            adapter.search("style", category=category)
    client.close()


@pytest.mark.parametrize(("status", "error_type"), [
    (401, SourceAuthError), (403, SourceAuthError), (429, SourceRateLimitError),
    (500, SourceTransientError), (400, SourcePayloadError),
])
def test_pixabay_http_errors_are_sanitized(status, error_type, caplog) -> None:
    client = _client(lambda request: httpx.Response(status, text="upstream error"))
    adapter = PixabayProviderAdapter(api_key=TEST_KEY, http_client=client)
    with pytest.raises(error_type) as caught:
        adapter.search("hair", category="hair")
    assert TEST_KEY not in str(caught.value)
    assert TEST_KEY not in caplog.text
    client.close()


def test_transport_error_does_not_leak_key_in_traceback_or_logs(caplog) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"failed request {request.url}", request=request)

    client = _client(handler)
    adapter = PixabayProviderAdapter(api_key=TEST_KEY, http_client=client)
    with pytest.raises(SourceTransientError) as caught:
        adapter.search("hair", category="hair")
    assert TEST_KEY not in str(caught.value)
    assert caught.value.__cause__ is None
    assert TEST_KEY not in caplog.text
    client.close()
