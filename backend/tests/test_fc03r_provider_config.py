"""FC-03R focused regression tests: model config authority, isolated R2 fail-closed,
endpoint whitespace normalization, and VTON-off production startup."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.ai import llm_backend
from app.config.settings import Settings, validate_production_startup
from app.infrastructure.external.storage import (
    StorageConfigurationError,
    create_storage_adapter,
)

_R2_ENV_KEYS = (
    "R2_ACCOUNT_ID",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET_NAME",
    "R2_ENDPOINT_URL",
    "R2_REGION",
    "CLOUDFLARE_R2_ACCOUNT_ID",
    "CLOUDFLARE_R2_ACCESS_KEY_ID",
    "CLOUDFLARE_R2_SECRET_ACCESS_KEY",
    "CLOUDFLARE_R2_BUCKET_NAME",
    "CLOUDFLARE_R2_ENDPOINT_URL",
    "FANSIVIBE_R2_ACCOUNT_ID",
    "FANSIVIBE_R2_ACCESS_KEY_ID",
    "FANSIVIBE_R2_SECRET_ACCESS_KEY",
    "FANSIVIBE_R2_BUCKET_NAME",
    "FANSIVIBE_R2_ENDPOINT_URL",
    "MEDIA_STORAGE_PROVIDER",
)


@pytest.fixture
def clean_r2_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in _R2_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def _staging_settings(**overrides) -> Settings:
    base = dict(
        _env_file=None,
        environment="staging",
        database_url="postgresql+psycopg://staging_user:strong_pw@db.internal:5432/staging_db",
        media_storage_provider="r2",
    )
    base.update(overrides)
    return Settings(**base)


def test_reasoning_model_default_aligned_across_settings_and_llm_backend(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("FANSIVIBE_OLLAMA_MODEL", raising=False)
    monkeypatch.delenv("FANSIVIBE_REASONING_MODEL", raising=False)
    monkeypatch.delenv("FANSIVIBE_VISION_MODEL", raising=False)
    s = Settings(_env_file=None)
    assert s.reasoning_model == "qwen3-vl:4b-instruct"
    assert llm_backend._DEFAULT_MODEL == "qwen3-vl:4b-instruct"
    # Vision setting remains separate from reasoning setting
    assert s.vision_model == "llama3.2-vision"


def test_reasoning_model_env_override_respected(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("FANSIVIBE_OLLAMA_MODEL", "custom-model:latest")
    s = Settings(_env_file=None)
    assert s.reasoning_model == "custom-model:latest"


def test_r2_missing_endpoint_and_account_fails_closed(clean_r2_env):
    with pytest.raises(ValidationError, match="R2_ENDPOINT_URL|R2_ACCOUNT_ID"):
        _staging_settings(
            r2_bucket_name="synthetic-staging",
            r2_access_key_id="synthetic-key",
            r2_secret_access_key="synthetic-secret-do-not-leak",
        )


def test_r2_missing_bucket_fails_closed(clean_r2_env):
    with pytest.raises(ValidationError, match="R2_BUCKET_NAME") as exc:
        _staging_settings(
            r2_account_id="syntheticacct",
            r2_access_key_id="synthetic-key",
            r2_secret_access_key="synthetic-secret-do-not-leak",
        )
    assert "synthetic-secret-do-not-leak" not in str(exc.value)


def test_r2_missing_credentials_fails_closed(clean_r2_env):
    with pytest.raises(ValidationError, match="R2_ACCESS_KEY_ID"):
        _staging_settings(
            r2_account_id="syntheticacct",
            r2_bucket_name="synthetic-staging",
        )


def test_r2_endpoint_leading_whitespace_is_stripped(clean_r2_env):
    s = _staging_settings(
        r2_endpoint_url="  https://syntheticacct.r2.cloudflarestorage.com/  ",
        r2_bucket_name="synthetic-staging",
        r2_access_key_id="synthetic-key",
        r2_secret_access_key="synthetic-secret",
    )
    assert s.effective_r2_endpoint_url == "https://syntheticacct.r2.cloudflarestorage.com"


def test_staging_and_production_forbid_fake_storage(clean_r2_env):
    with pytest.raises(StorageConfigurationError):
        create_storage_adapter(_staging_settings(media_storage_provider="fake"))
    with pytest.raises(ValidationError, match="MEDIA_STORAGE_PROVIDER"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+psycopg://prod_user:strong_pw@db.internal:5432/prod_db",
            media_storage_provider="fake",
            allow_dev_token=False,
            operator_api_key="a" * 36,
            media_upload_hmac_secret="b" * 36,
            auth_secret="c" * 36,
        )


def test_vton_off_allowed_in_production_and_mock_rejected(clean_r2_env):
    r2_kw = dict(
        media_storage_provider="r2",
        r2_account_id="syntheticacct",
        r2_bucket_name="synthetic-prod",
        r2_access_key_id="synthetic-key",
        r2_secret_access_key="synthetic-secret",
    )
    s_off = Settings(
        _env_file=None,
        environment="production",
        database_url="postgresql+psycopg://prod_user:strong_pw@db.internal:5432/prod_db",
        tryon_enabled=False,
        tryon_provider="off",
        allow_dev_token=False,
        operator_api_key="a" * 36,
        media_upload_hmac_secret="b" * 36,
        auth_secret="c" * 36,
        **r2_kw,
    )
    validate_production_startup(s_off)

    s_mock = Settings(
        _env_file=None,
        environment="production",
        database_url="postgresql+psycopg://prod_user:strong_pw@db.internal:5432/prod_db",
        tryon_enabled=True,
        tryon_provider="mock",
        allow_dev_token=False,
        operator_api_key="a" * 36,
        media_upload_hmac_secret="b" * 36,
        auth_secret="c" * 36,
        **r2_kw,
    )
    with pytest.raises(ValueError, match="genlook"):
        validate_production_startup(s_mock)
