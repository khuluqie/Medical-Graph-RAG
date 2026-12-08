"""Unit test migrasi vector query → klausa Cypher 25 `SEARCH`.

`db.index.vector.queryNodes` deprecated di Neo4j 2026.04; query kini dibangun
oleh `app.database.vector_search`. Tidak ada query nyata di sini — hanya
bentuk query, validasi nama index, dan penyaringan skor minimum.
"""

from __future__ import annotations

import pytest

from app.config import Settings
from app.database.vector_search import (
    InvalidIndexName,
    build_chunk_search_query,
    build_verify_search_query,
)
from app.retrieval.vector_retriever import VectorRetriever


def make_settings(**over) -> Settings:
    base = dict(graph_max_hops=2, graph_max_nodes=10, graph_max_edges=20,
                graph_query_timeout_seconds=15, vector_top_k=5)
    base.update(over)
    return Settings(**base)


# --- bentuk query ----------------------------------------------------------

def test_chunk_query_uses_search_clause_not_deprecated_procedure():
    q = build_chunk_search_query("medical_chunk_index", limit=5)
    assert "SEARCH p IN (" in q
    assert "VECTOR INDEX medical_chunk_index" in q
    assert "FOR $embedding" in q
    assert "LIMIT 5" in q
    assert "db.index.vector.queryNodes" not in q
    assert "$embedding" in q          # parameterisasi tetap dipakai
    assert "AS score" in q            # skor aktual dari index


def test_verify_query_returns_preview_and_top3():
    q = build_verify_search_query("medical_chunk_index")
    assert "SEARCH p IN (" in q
    assert "LIMIT 3" in q
    assert "preview" in q


def test_limit_is_coerced_to_positive_int():
    assert "LIMIT 1" in build_chunk_search_query("idx", limit=0)
    assert "LIMIT 1" in build_chunk_search_query("idx", limit=-2)


# --- validasi nama index --------------------------------------------------

@pytest.mark.parametrize("bad", [
    "", "  ", "bad name", "idx'; DROP INDEX x", "a;b", "a-b", "1abc",
    "idx) YIELD n", 'x"y', "x\ny", "a" * 65,
])
def test_invalid_index_name_rejected(bad):
    with pytest.raises(InvalidIndexName):
        build_chunk_search_query(bad, limit=3)


@pytest.mark.parametrize("good", [
    "medical_chunk_index", "idx", "_x1", "A" * 64,
])
def test_valid_index_name_accepted(good):
    assert f"VECTOR INDEX {good}" in build_chunk_search_query(good, limit=3)


# --- retriever: filter skor minimum di sisi aplikasi ----------------------

class FakeEmbedder:
    def embed_one(self, text: str):  # noqa: ANN001
        return [0.0] * 8


class FakeConn:
    def __init__(self, rows):
        self.rows = rows
        self.calls: list[tuple[str, dict]] = []

    def run_read(self, cypher: str, params: dict | None = None) -> list[dict]:
        self.calls.append((cypher, params or {}))
        if "SEARCH p IN" in cypher:
            return list(self.rows)
        if "MEMILIKI_POTONGAN" in cypher:
            return []
        raise AssertionError(f"Query tak dikenal: {cypher[:60]}")


def _hit(cid: str, score: float) -> dict:
    return {"chunk_id": cid, "text": "isi", "document_id": "D1",
            "url": None, "score": score}


def test_min_score_filters_hits_app_side():
    conn = FakeConn([_hit("a", 0.9), _hit("b", 0.5)])
    r = VectorRetriever(conn, FakeEmbedder(), make_settings(vector_min_score=0.7))
    res = r.retrieve("gejala demam")
    assert res.status == "ok"
    assert [h.chunk_id for h in res.hits] == ["a"]
    # query memakai SEARCH, tanpa prosedur deprecated
    cypher = conn.calls[0][0]
    assert "db.index.vector.queryNodes" not in cypher


def test_no_min_score_keeps_all_hits():
    conn = FakeConn([_hit("a", 0.9), _hit("b", 0.5)])
    r = VectorRetriever(conn, FakeEmbedder(), make_settings(vector_min_score=None))
    res = r.retrieve("gejala demam")
    assert res.status == "ok"
    assert len(res.hits) == 2


def test_missing_index_maps_to_honest_status():
    class MissingConn(FakeConn):
        def run_read(self, cypher: str, params: dict | None = None):
            if "SEARCH p IN" in cypher:
                raise RuntimeError(
                    "22N69: The index 'medical_chunk_index' does not exist.")
            return super().run_read(cypher, params)

    res = VectorRetriever(MissingConn([]), FakeEmbedder(),
                          make_settings()).retrieve("x")
    assert res.status == "index_missing"
