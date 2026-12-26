"""Regression checks for hardened staging Docker Compose and Nginx routing."""

from pathlib import Path

import yaml

BACKEND = Path(__file__).resolve().parents[1]


def test_staging_compose_exposes_only_reverse_proxy_ports():
    data = yaml.safe_load((BACKEND / "docker-compose.staging.yml").read_text(encoding="utf-8"))
    services = data["services"]

    assert services["reverse-proxy"]["ports"] == ["80:80", "443:443"]
    for internal in ("api", "postgres", "ollama"):
        assert "ports" not in services[internal], f"{internal} must not publish host ports"
        assert "expose" in services[internal]
        assert "fansivibe-staging-network" in services[internal]["networks"]


def test_staging_compose_requires_db_password_secret_file():
    raw = (BACKEND / "docker-compose.staging.yml").read_text(encoding="utf-8")
    data = yaml.safe_load(raw)

    assert "fansivibe_dev" not in raw
    pg = data["services"]["postgres"]
    assert pg["environment"]["POSTGRES_PASSWORD_FILE"] == "/run/secrets/db_password"
    assert "POSTGRES_PASSWORD" not in pg["environment"]
    assert "db_password" in pg["secrets"]
    assert "db_password" in data["secrets"]


def test_staging_nginx_routes_to_internal_api_service():
    conf = (BACKEND / "deploy/nginx/staging.conf").read_text(encoding="utf-8")
    assert "server api:8000;" in conf
    assert "server 127.0.0.1:8000;" not in conf
