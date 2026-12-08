"""Unit test Fase 1 — health, status, error format.

Mock hanya di unit test (diizinkan PRD); tidak ada mock di jalur produksi.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings, safe_config
from app.main import create_app
from app.routes import health as health_module


@pytest.fixture()
def client(monkeypatch):
    # Ollama tidak dipanggil di unit test (hindari jaringan nyata).
    monkeypatch.setattr(health_module, "_ollama_health", lambda request: "unavailable")
    app = create_app()
    with TestClient(app) as c:
        yield c


def _set_neo4j_health(client: TestClient, value: str, monkeypatch):
    monkeypatch.setattr(client.app.state.neo4j, "health", lambda: value)


def test_health_degraded_when_ollama_down(client, monkeypatch):
    """PRD 14.1: Neo4j terhubung tapi Ollama mati → `degraded`, bukan `ok`."""
    _set_neo4j_health(client, "connected", monkeypatch)
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "degraded"
    assert body["services"]["neo4j"] == "connected"
    assert body["services"]["ollama"] == "unavailable"
    assert body["services"]["llm"] in ("configured", "not_configured")


def test_health_ok_when_everything_healthy(client, monkeypatch):
    _set_neo4j_health(client, "connected", monkeypatch)
    monkeypatch.setattr(health_module, "_ollama_health",
                        lambda request: "available")
    monkeypatch.setattr(health_module, "_llm_health",
                        lambda request: "configured")
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok"
    assert body["services"] == {
        "neo4j": "connected", "ollama": "available", "llm": "configured"}


def test_health_degraded_when_llm_not_configured(client, monkeypatch):
    _set_neo4j_health(client, "connected", monkeypatch)
    monkeypatch.setattr(health_module, "_ollama_health",
                        lambda request: "available")
    monkeypatch.setattr(health_module, "_llm_health",
                        lambda request: "not_configured")
    body = client.get("/api/v1/health").json()
    assert body["status"] == "degraded"


def test_health_degraded_when_neo4j_down(client, monkeypatch):
    _set_neo4j_health(client, "unavailable", monkeypatch)
    body = client.get("/api/v1/health").json()
    assert body["status"] != "ok"
    assert body["services"]["neo4j"] == "unavailable"


def test_health_alias_without_prefix(client, monkeypatch):
    _set_neo4j_health(client, "connected", monkeypatch)
    monkeypatch.setattr(health_module, "_ollama_health",
                        lambda request: "available")
    monkeypatch.setattr(health_module, "_llm_health",
                        lambda request: "configured")
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_status_never_exposes_secrets(client, monkeypatch):
    _set_neo4j_health(client, "connected", monkeypatch)
    r = client.get("/api/v1/status")
    assert r.status_code == 200
    text = r.text
    settings = get_settings()
    # Nilai secret apa pun tidak boleh muncul di respons.
    if settings.neo4j_password:
        assert settings.neo4j_password not in text
    if settings.llm_api_key_effective:
        assert settings.llm_api_key_effective not in text
    assert "password\"" not in text.replace("password_configured", "")
    body = r.json()
    # boolean status konfigurasi — bukan nilai secretnya sendiri
    assert isinstance(body["neo4j"]["password_configured"], bool)
    assert body["neo4j"]["password_configured"] == settings.neo4j_password_configured
    assert body["llm"]["configured"] == settings.llm_configured


def test_safe_config_has_no_secret_fields():
    cfg = safe_config()
    flat = str(cfg)
    settings = get_settings()
    assert "harbor_api_key" not in cfg["llm"]
    if settings.neo4j_password:
        assert settings.neo4j_password not in flat


def test_request_id_header_present(client):
    r = client.get("/api/v1/health")
    assert "x-request-id" in {k.lower() for k in r.headers}


def test_404_uses_error_shape_via_request_id(client):
    r = client.get("/api/v1/does-not-exist")
    assert r.status_code == 404
    # Shape error standar untuk rute tidak dikenal (FastAPI default 404 detail),
    # request id tetap tersedia di header.
    assert "x-request-id" in {k.lower() for k in r.headers}
