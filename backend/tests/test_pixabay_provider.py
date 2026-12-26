from __future__ import annotations

import httpx
import pytest

from app.domain.ports.source_adapter import SourceAuthError, SourcePayloadError
from app.infrastructure.external.pixabay_provider import PixabayProviderAdapter


def test_search_normalizes_provenance_and_defaults_to_pending_review() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        assert request.url.params["key"] == "server-only-test-key"
        return httpx.Response(200, json={"totalHits": 1, "hits": [{
            "id": 123,
            "pageURL": "https://pixabay.com/photos/sample-123/",
            "previewURL": "https://cdn.pixabay.com/photo/sample.jpg",
            "user": "creator_name",
            "tags": "hair, haircut",
        }]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = PixabayProviderAdapter(api_key="server-only-test-key", http_client=client)
    batch = adapter.search("hairstyle", category="hair")
    record = batch.records[0]

    assert batch.source == "pixabay"
    assert record.source_record_id == "123"
    assert record.payload["source_page_url"].endswith("sample-123/")
    assert record.payload["creator"] == "creator_name"
    assert record.payload["license"] == "Pixabay Content License"
    assert record.payload["review_status"] == "pending_review"
    assert record.payload["review_tier"] == "standard_review"
    assert len(calls) == 1
    client.close()


def test_response_cache_is_reused_for_same_search() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"totalHits": 0, "hits": []})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = PixabayProviderAdapter(api_key="test", http_client=client)
    adapter.search("hair", category="hair")
    adapter.search("hair", category="hair")

    assert calls == 1
    client.close()


def test_missing_key_and_excluded_queries_fail_closed() -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"hits": []})))
    with pytest.raises(SourceAuthError):
        PixabayProviderAdapter(api_key="", http_client=client).search("hair")

    adapter = PixabayProviderAdapter(api_key="test", http_client=client)
    for query in ("interview outfit", "business casual outfit", "streetwear outfit", "complete outfit gallery"):
        with pytest.raises(SourcePayloadError):
            adapter.search(query)
    with pytest.raises(SourcePayloadError):
        adapter.search("hair", category="full outfit")
    client.close()
