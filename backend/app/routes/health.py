"""Endpoint health dan status (kontrak PRD bagian 14.1 dan 14.4)."""

from __future__ import annotations

import httpx
from fastapi import APIRouter, Request

from ..config import safe_config

router = APIRouter(tags=["system"])

_OLLAMA_CACHE_SECONDS = 15.0
_OLLAMA_PROBE_TIMEOUT = 1.0


def _ollama_health(request: Request) -> str:
    """available | unavailable | not_configured."""
    settings = request.app.state.settings
    if not settings.ollama_base_url:
        return "not_configured"
    cache = getattr(request.app.state, "_ollama_health_cache", None)
    import time

    if cache and time.monotonic() - cache[0] < _OLLAMA_CACHE_SECONDS:
        return cache[1]
    try:
        resp = httpx.get(
            f"{settings.ollama_base_url.rstrip('/')}/api/tags", timeout=_OLLAMA_PROBE_TIMEOUT
        )
        result = "available" if resp.status_code == 200 else "unavailable"
    except Exception:  # noqa: BLE001 — Ollama memang boleh tidak ada
        result = "unavailable"
    request.app.state._ollama_health_cache = (time.monotonic(), result)
    return result


def _llm_health(request: Request) -> str:
    """configured | not_configured (tanpa mengekspos key)."""
    return "configured" if request.app.state.settings.llm_configured else "not_configured"


@router.get("/health")
def health(request: Request) -> dict:
    neo4j_status = request.app.state.neo4j.health()
    services = {
        "neo4j": neo4j_status,
        "ollama": _ollama_health(request),
        "llm": _llm_health(request),
    }
    # PRD 14.1: jangan mengembalikan `ok` bila dependency wajib untuk
    # request tertentu tidak tersedia. Neo4j = wajib mutlak; Ollama (vector)
    # dan LLM (generation) wajib untuk chat penuh → bila salah satu tidak
    # sehat saat Neo4j terhubung, status = `degraded` (bukan `ok`).
    if services["neo4j"] == "connected":
        overall = ("ok"
                   if services["ollama"] == "available"
                   and services["llm"] == "configured"
                   else "degraded")
    elif services["neo4j"] in ("not_configured", "unavailable"):
        overall = "degraded"
    else:
        overall = "error"
    return {"status": overall, "services": services}


@router.get("/status")
def status(request: Request) -> dict:
    """Status koneksi + konfigurasi aman. Tidak pernah mengembalikan secret."""
    cfg = safe_config(request.app.state.settings)
    cfg["services"] = {
        "neo4j": request.app.state.neo4j.health(),
        "ollama": _ollama_health(request),
        "llm": _llm_health(request),
    }
    return cfg
