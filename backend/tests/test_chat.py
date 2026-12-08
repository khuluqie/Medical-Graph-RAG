"""Test endpoint chat (PRD 14 + 15.6: no-evidence, parameterized, tanpa secret).

Menggunakan aplikasi nyata dengan Neo4j (read-only oleh sifat retrieval) dan
LLM yang TIDAK dikonfigurasi pada environment test — memastikan perilaku jujur.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture(scope="module")
def client():
    app = create_app()
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def test_chat_returns_contract(client: TestClient):
    r = client.post("/api/v1/chat", json={"message": "Apa gejala demam berdarah?"})
    assert r.status_code == 200, r.text
    body = r.json()

    # Kontrak PRD 14.
    for key in ("request_id", "conversation_id", "answer",
                "retrieval_status", "sources", "graph", "timings"):
        assert key in body, f"field {key} hilang"
    assert body["retrieval_status"] in (
        "hybrid", "graph_only", "vector_only", "no_evidence")
    assert isinstance(body["answer"], str) and body["answer"].strip()
    assert isinstance(body["sources"], list)
    assert isinstance(body["graph"]["nodes"], list)
    assert isinstance(body["graph"]["edges"], list)


def test_chat_graph_endpoints_are_consistent(client: TestClient):
    r = client.post("/api/v1/chat", json={"message": "Apa gejala demam berdarah?"})
    body = r.json()
    node_ids = {n["id"] for n in body["graph"]["nodes"]}
    for e in body["graph"]["edges"]:
        assert e["source"] in node_ids and e["target"] in node_ids, \
            "edge dengan endpoint di luar node (payload tidak konsisten)"


def test_chat_sources_come_from_neo4j(client: TestClient):
    r = client.post("/api/v1/chat", json={"message": "Apa gejala demam berdarah?"})
    body = r.json()
    if body["retrieval_status"] == "no_evidence":
        return  # tidak ada bukti = tidak ada sources (perilaku jujur)
    assert body["sources"], "status retrieval sukses tapi sources kosong"
    for s in body["sources"]:
        assert s["chunk_id"]
        assert s["excerpt"]  # kutipan asli, bukan kosong


def test_chat_never_exposes_secrets(client: TestClient):
    r = client.post("/api/v1/chat", json={"message": "Apa gejala demam berdarah?"})
    text = r.text
    from app.config import get_settings
    s = get_settings()
    if s.neo4j_password:
        assert s.neo4j_password not in text, "password Neo4j bocor ke respons!"
    if s.llm_api_key_effective:
        assert s.llm_api_key_effective not in text, "API key LLM bocor ke respons!"


def test_chat_no_evidence_question(client: TestClient):
    # Pertanyaan yang tidak punya padanan entitas di graph.
    r = client.post("/api/v1/chat",
                    json={"message": "zzqqxxyy warna bendera negara fiktif?"})
    assert r.status_code == 200, r.text
    body = r.json()
    # Boleh no_evidence; yang penting jawaban tidak mengarang sumber.
    if body["retrieval_status"] == "no_evidence":
        assert body["sources"] == []
        assert body["insufficient_evidence"] is True
        assert "tidak menyediakan informasi" in body["answer"].lower()


def test_chat_rejects_empty_message(client: TestClient):
    r = client.post("/api/v1/chat", json={"message": ""})
    assert r.status_code == 422
