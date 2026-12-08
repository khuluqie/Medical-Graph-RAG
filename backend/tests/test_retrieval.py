"""Unit test Fase 4 — entity resolver, graph retriever, evidence fetcher.

Mock connection hanya di unit test (diizinkan PRD). Tidak ada query nyata;
tujuan: memverifikasi batas, parameterisasi, dan mapping hasil.
"""

from __future__ import annotations

import pytest

from app.config import Settings
from app.retrieval import entity_resolver
from app.retrieval.entity_resolver import EntityResolver, extract_terms
from app.retrieval.evidence_fetcher import EvidenceFetcher
from app.retrieval.graph_retriever import GraphRetriever


class FakeConn:
    """Membalas baris berdasarkan pola query; mencatat semua parameter."""

    def __init__(self, hop_rows=None, detail_rows=None, evidence_rows=None,
                 entity_rows=None):
        self.hop_rows = hop_rows or []
        self.detail_rows = detail_rows or []
        self.evidence_rows = evidence_rows or []
        self.entity_rows = entity_rows or []
        self.calls: list[tuple[str, dict]] = []

    def run_read(self, cypher: str, params: dict | None = None) -> list[dict]:
        params = params or {}
        self.calls.append((cypher, params))
        if "startNode(r)" in cypher:
            return self.hop_rows.pop(0) if self.hop_rows else []
        if "n.deskripsi AS description" in cypher and "UNWIND" not in cypher:
            return self.detail_rows
        if "matched_via" in cypher:
            return self.evidence_rows
        if "UNWIND $terms" in cypher:
            return self.entity_rows
        raise AssertionError(f"Query tak dikenal: {cypher[:60]}")


def make_settings(**over) -> Settings:
    base = dict(
        graph_max_hops=2, graph_max_nodes=10, graph_max_edges=20,
        graph_query_timeout_seconds=15, vector_top_k=5,
    )
    base.update(over)
    return Settings(**base)


# --- entity resolver -------------------------------------------------------

def test_extract_terms_filters_stopwords_and_builds_bigrams():
    terms = extract_terms("Apa saja gejala demam berdarah pada anak?")
    assert "demam berdarah" in terms          # bigram lebih dulu
    assert "gejala" in terms or "demam" in terms
    assert "apa" not in terms
    assert "pada" not in terms
    assert len(terms) <= 12


def test_entity_resolver_maps_and_dedupes():
    conn = FakeConn(entity_rows=[
        {"id": "PENYAKIT_x", "label": "Penyakit", "name": "X",
         "description": "d", "score": 1.0, "matched_term": "x"},
        {"id": "PENYAKIT_x", "label": "Penyakit", "name": "X",
         "description": "d", "score": 0.8, "matched_term": "x"},
        {"id": "GEJALA_y", "label": "Gejala", "name": "Y",
         "description": None, "score": 0.6, "matched_term": "y"},
    ])
    resolver = EntityResolver(conn, make_settings())
    matches = resolver.resolve("gejala x dan y")
    # Dedupe id per kandidat; kandidat "contains"-murni (skor 0.6) dibuang
    # oleh ambang default 0.8 (keputusan audit M7 — terukur terhadap GT di
    # scripts/audit_resolver_threshold.py: hit tidak turun, seed −40%).
    assert [m.id for m in matches] == ["PENYAKIT_x"]
    assert all(m.score >= 0.8 for m in matches)
    # Parameterisasi: teks pengguna tidak pernah muncul sebagai Cypher mentah.
    cypher, params = conn.calls[0]
    assert "$terms" in cypher and isinstance(params["terms"], list)
    assert params["max_results"] == entity_resolver.MAX_RESULTS
    assert entity_resolver.MAX_RESULTS >= 20  # batas aman untuk seed panjang


def test_entity_resolver_min_score_threshold_configurable():
    """Ambang bisa dilonggarkan lewat konfigurasi (audit M7)."""
    rows = [
        {"id": "A", "label": "Penyakit", "name": "alpha", "description": None,
         "score": 0.6, "matched_term": "alpha"},
        {"id": "B", "label": "Penyakit", "name": "bravo", "description": None,
         "score": 0.8, "matched_term": "bravo"},
    ]
    # ambang nonaktif (0.0) → semua kandidat lolos
    loose = EntityResolver(FakeConn(entity_rows=[dict(r) for r in rows]),
                           make_settings(entity_min_score=0.0))
    assert [m.id for m in loose.resolve("alpha bravo")] == ["A", "B"]
    # ambang default 0.8 → hanya starts-with/exact yang lolos
    strict = EntityResolver(FakeConn(entity_rows=[dict(r) for r in rows]),
                            make_settings())
    assert [m.id for m in strict.resolve("alpha bravo")] == ["B"]


def test_entity_resolver_empty_text_no_query():
    conn = FakeConn()
    resolver = EntityResolver(conn, make_settings())
    assert resolver.resolve("???") == []
    assert conn.calls == []


# --- graph retriever -------------------------------------------------------

def test_graph_retriever_bfs_and_bounds():
    hop1 = [
        {"src": "A", "tgt": "B", "type": "MEMILIKI_GEJALA", "rel_id": "REL_1",
         "new_id": "B", "new_label": "Gejala", "new_name": "B", "new_desc": None},
        {"src": "A", "tgt": "C", "type": "DIPICU_OLEH", "rel_id": "REL_2",
         "new_id": "C", "new_label": "FaktorRisiko", "new_name": "C", "new_desc": None},
    ]
    hop2 = [
        {"src": "B", "tgt": "D", "type": "GEJALA_PADA_ORGAN", "rel_id": "REL_3",
         "new_id": "D", "new_label": "Organ", "new_name": "D", "new_desc": None},
    ]
    detail = [
        {"id": "A", "label": "Penyakit", "name": "A", "description": None},
        {"id": "B", "label": "Gejala", "name": "B", "description": None},
        {"id": "C", "label": "FaktorRisiko", "name": "C", "description": None},
        {"id": "D", "label": "Organ", "name": "D", "description": None},
    ]
    conn = FakeConn(hop_rows=[hop1, hop2], detail_rows=detail)
    retriever = GraphRetriever(conn, make_settings())
    result = retriever.retrieve(["A"])

    assert [n.id for n in result.nodes] == ["A", "B", "C", "D"]
    assert [e.id for e in result.edges] == ["REL_1", "REL_2", "REL_3"]
    assert result.hops_run == 2
    assert result.truncated is False
    # Parameterisasi + batch sesuai budget.
    _, params = conn.calls[0]
    assert params["ids"] == ["A"]
    assert params["batch"] == 10  # max_nodes(10) - 0 node terkumpul saat hop1


def test_graph_retriever_stops_at_max_edges():
    hops = []
    for i in range(5):
        hops.append([
            {"src": f"S{j}", "tgt": f"T{j}", "type": "X", "rel_id": f"REL_{i}{j}",
             "new_id": f"T{j}", "new_label": "L", "new_name": None, "new_desc": None}
            for j in range(4)
        ])
    conn = FakeConn(hop_rows=hops, detail_rows=[])
    retriever = GraphRetriever(conn, make_settings(graph_max_edges=6, graph_max_nodes=50))
    result = retriever.retrieve(["S0"])
    assert len(result.edges) <= 6
    assert result.truncated is True


def test_graph_retriever_skips_relations_without_id():
    hop = [{"src": "A", "tgt": "B", "type": "X", "rel_id": "",
            "new_id": "B", "new_label": "L", "new_name": None, "new_desc": None}]
    conn = FakeConn(hop_rows=[hop], detail_rows=[
        {"id": "A", "label": "Penyakit", "name": "A", "description": None}])
    result = GraphRetriever(conn, make_settings()).retrieve(["A"])
    assert result.edges == []          # id karangan tidak dibuat
    assert result.truncated is True


def test_graph_retriever_no_seeds_no_query():
    conn = FakeConn()
    result = GraphRetriever(conn, make_settings()).retrieve([])
    assert result.nodes == [] and result.edges == []
    assert conn.calls == []


# --- evidence fetcher ------------------------------------------------------

def test_evidence_fetcher_maps_rows():
    conn = FakeConn(evidence_rows=[
        {"chunk_id": "C1", "text": "isi", "ord": 1, "document_id": "D1",
         "title": "Judul", "url": "http://x", "matched_via": "entity_mention"},
        {"chunk_id": "C1", "text": "isi", "ord": 1, "document_id": "D1",
         "title": "Judul", "url": "http://x", "matched_via": "entity_mention"},
        {"chunk_id": "C2", "text": "isi2", "ord": 2, "document_id": "D1",
         "title": "Judul", "url": "http://x", "matched_via": "document_of_entity"},
    ])
    ev = EvidenceFetcher(conn, make_settings()).fetch(["A"], limit=10)
    assert [c.chunk_id for c in ev.chunks] == ["C1", "C2"]  # dedupe
    assert ev.chunks[0].score is None                        # skor graph = null
    assert ev.chunks[0].matched_via == "entity_mention"


def test_evidence_fetcher_no_ids_no_query():
    conn = FakeConn()
    ev = EvidenceFetcher(conn, make_settings()).fetch([], limit=10)
    assert ev.chunks == []
    assert conn.calls == []


def test_graph_retriever_seed_has_priority_in_detail_params():
    """Bug PERTANYAAN_009: seed prioritas tidak boleh terpotong saat batas
    node tercapai — detail diurutkan seed dulu."""
    hop1 = {"src": "SEED_A", "tgt": "X", "type": "T", "rel_id": "R1",
            "new_id": "X", "new_label": "L", "new_name": "nx",
            "new_desc": None}
    detail = [
        {"id": "SEED_A", "label": "Penyakit", "name": "A", "description": None},
        {"id": "X", "label": "L", "name": "nx", "description": None},
    ]
    conn = FakeConn(hop_rows=[[hop1]], detail_rows=detail)
    retriever = GraphRetriever(conn, make_settings())
    result = retriever.retrieve(["SEED_A"])

    # param detail: seed pertama, lalu node hasil hop
    detail_calls = [c for c in conn.calls if "labels(n)" in c[0]]
    assert detail_calls, "query detail tidak terpanggil"
    assert detail_calls[0][1]["ids"][0] == "SEED_A"
    # seed selalu tampil sebagai node hasil
    assert result.nodes[0].id == "SEED_A"
    assert result.nodes[0].name == "A"


def test_graph_retriever_seed_visible_even_without_relations():
    """Seed tanpa relasi tetap muncul (detail mengisi nama/labelnya)."""
    conn = FakeConn(hop_rows=[[]], detail_rows=[
        {"id": "SEED_B", "label": "Gejala", "name": "B", "description": None},
    ])
    retriever = GraphRetriever(conn, make_settings())
    result = retriever.retrieve(["SEED_B"])
    assert [n.id for n in result.nodes] == ["SEED_B"]
    assert result.nodes[0].name == "B"
