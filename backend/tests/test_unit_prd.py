"""Unit test wajib PRD 15.6: context fusion, graph serializer, no-evidence,
provider adapter dengan mock, dan jaminan parameterized Cypher.

Semua mock HANYA di unit test (PRD: mock tidak boleh ada di production path).
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from app.llm.base import LLMError
from app.llm.providers.harbor import HarborProvider
from app.rag.answer_generator import AnswerGenerator, parse_llm_json
from app.rag.context_builder import ContextBuilder
from app.retrieval.entity_resolver import EntityMatch
from app.retrieval.graph_retriever import GraphEdge, GraphNode, GraphResult
from app.retrieval.hybrid_retriever import FusedChunk, HybridRetriever
from app.schemas.chat import ChatOptions, ChatRequest
from app.visualization.graph_serializer import serialize_graph
from app.config import get_settings


def _chunk(cid: str, origin: str, score: float | None) -> FusedChunk:
    return FusedChunk(chunk_id=cid, document_id=f"DOC_{cid}", title=cid,
                      url=f"https://example.org/{cid}", text=f"teks {cid}",
                      origin=origin, score=score)


# --- context fusion ---------------------------------------------------------


def test_fuse_deduplicates_by_chunk_id():
    graph = [_chunk("C1", "graph", None)]
    vector = [MagicMock(chunk_id="C1", document_id="DOC_C1", title="C1",
                        url="https://example.org/C1", text="teks C1", score=0.9)]
    fused = HybridRetriever._fuse(graph, vector)
    assert len(fused) == 1
    assert fused[0].origin == "both"
    assert fused[0].score == 0.9          # skor vektor aktual dipertahankan


def test_fuse_marks_origin_and_keeps_vector_score():
    fused = HybridRetriever._fuse(
        [_chunk("G1", "graph", None)],
        [MagicMock(chunk_id="V1", document_id="D", title=None, url=None,
                   text="x", score=0.42)],
    )
    origins = {c.chunk_id: c.origin for c in fused}
    assert origins == {"G1": "graph", "V1": "vector"}
    vector_chunk = next(c for c in fused if c.chunk_id == "V1")
    assert vector_chunk.score == 0.42


def test_fuse_graph_chunk_never_gets_fake_score():
    fused = HybridRetriever._fuse([_chunk("G1", "graph", None)], [])
    assert fused[0].score is None


def test_fuse_orders_both_first_then_vector_then_graph():
    fused = HybridRetriever._fuse(
        [_chunk("G1", "graph", None), _chunk("G2", "graph", None)],
        [MagicMock(chunk_id="V1", document_id="d", title=None, url=None,
                   text="t", score=0.1),
         MagicMock(chunk_id="G1", document_id="d", title=None, url=None,
                   text="t", score=0.99)],
    )
    order = [c.chunk_id for c in fused]
    assert order[0] == "G1"               # 'both' menang
    assert order[1] == "V1"               # vector (skor 0.1) > graph murni
    assert order[2] == "G2"


# --- graph serializer -------------------------------------------------------


def test_serializer_only_emits_real_nodes_and_consistent_edges():
    result = GraphResult(
        nodes=[GraphNode(id="N1", label="Penyakit", name="Dengue",
                         description="viral infection"),
               GraphNode(id="N2", label="Gejala", name="demam")],
        edges=[GraphEdge(id="R1", source="N1", target="N2",
                         type="MEMILIKI_GEJALA"),
               GraphEdge(id="R2", source="N1", target="GHOST",
                         type="TERKAIT")],   # endpoint tak ada -> dibuang
    )
    payload = serialize_graph(result)
    ids = {n.id for n in payload.nodes}
    assert ids == {"N1", "N2"}
    assert [e.id for e in payload.edges] == ["R1"]
    assert payload.edges[0].source in ids and payload.edges[0].target in ids
    # properti hanya dari data nyata
    n1 = next(n for n in payload.nodes if n.id == "N1")
    assert n1.properties["deskripsi"] == "viral infection"


def test_serializer_deduplicates_nodes_and_edges():
    result = GraphResult(
        nodes=[GraphNode(id="N1", label="L", name="a"),
               GraphNode(id="N1", label="L", name="a")],
        edges=[GraphEdge(id="R1", source="N1", target="N1", type="T"),
               GraphEdge(id="R1", source="N1", target="N1", type="T")],
    )
    payload = serialize_graph(result)
    assert len(payload.nodes) == 1
    assert len(payload.edges) == 1


# --- no-evidence behavior ---------------------------------------------------


def test_no_evidence_never_calls_llm():
    provider = MagicMock()
    gen = AnswerGenerator(provider, get_settings())
    from app.retrieval.hybrid_retriever import RetrievalOutcome
    from app.rag.query_processor import ProcessedQuery

    outcome = RetrievalOutcome(
        query=ProcessedQuery(original_question="q", normalized_question="q"),
        status="no_evidence", graph_status="no_entities",
        vector_status="no_results")
    ctx = ContextBuilder(get_settings()).build(outcome)

    ans = gen.generate(question="?", language="id", context=ctx, graph_facts=[])
    provider.generate_answer.assert_not_called()
    assert ans.insufficient_evidence is True
    assert ans.origin == "fallback_no_evidence"
    assert "tidak menyediakan informasi" in ans.answer


def test_parse_llm_json_tolerates_code_fence():
    raw = '```json\n{"answer": "ya", "insufficient_evidence": false,\n "evidence_ids": ["E1"]}\n```'
    data = parse_llm_json(raw)
    assert data["answer"] == "ya"
    assert data["evidence_ids"] == ["E1"]


def test_parse_llm_json_returns_none_for_garbage():
    assert parse_llm_json("bukan json sama sekali") is None


def test_answer_generator_drops_foreign_evidence_ids():
    provider = MagicMock()
    provider.generate_answer.return_value = MagicMock(
        text=json.dumps({"answer": "jawab", "insufficient_evidence": False,
                         "evidence_ids": ["E1", "E999", "PALSU"]}),
        model="test-model")
    gen = AnswerGenerator(provider, get_settings())

    from app.retrieval.hybrid_retriever import RetrievalOutcome, FusedChunk
    from app.rag.query_processor import ProcessedQuery
    from app.rag.context_builder import ContextBuilder

    outcome = RetrievalOutcome(
        query=ProcessedQuery(original_question="q", normalized_question="q"),
        status="graph_only", graph_status="ok", vector_status="disabled",
        chunks=[_chunk("C1", "graph", None)])
    ctx = ContextBuilder(get_settings()).build(outcome)

    ans = gen.generate("q", "id", ctx, [])
    assert ans.evidence_ids == ["E1"]      # E999/PALSU dibuang
    assert "E999" not in ans.evidence_ids


# --- provider adapter dengan mock ------------------------------------------


def test_harbor_adapter_requires_config():
    s = get_settings()
    if s.llm_configured:
        pytest.skip("HARBOR_API_KEY terisi — lewati test ini")
    p = HarborProvider(s)
    with pytest.raises(LLMError):
        p.generate_answer([{"role": "user", "content": "hi"}])


def test_harbor_adapter_success_with_mock_client():
    s = get_settings()
    client = MagicMock()
    resp = MagicMock(status_code=200)
    resp.json.return_value = {
        "model": "deepseek-v4.1-flash:free",
        "choices": [{"message": {"content": '{"answer":"ok"}'}}],
        "usage": {"total_tokens": 10},
    }
    client.post.return_value = resp

    # key tiruan untuk test — bukan secret asli, tidak dicetak ke mana pun.
    s2 = s.model_copy(update={"harbor_api_key": "thk_test_dummy"})
    p = HarborProvider(s2, client=client)
    out = p.generate_answer([{"role": "user", "content": "hi"}])
    assert out.text == '{"answer":"ok"}'
    assert out.usage == {"total_tokens": 10}

    # header memakai key konfigurasi, endpoint sesuai dokumentasi.
    _, kwargs = client.post.call_args
    assert kwargs["headers"]["Authorization"] == "Bearer thk_test_dummy"
    assert kwargs["headers"]["Authorization"].startswith("Bearer ")
    assert str(kwargs["json"]["model"]) == s2.llm_model
    url = str(client.post.call_args[0][0])
    assert url.endswith("/chat/completions")


def test_harbor_adapter_maps_auth_error_without_leaking_key():
    s = get_settings().model_copy(update={"harbor_api_key": "thk_secret_xyz"})
    client = MagicMock()
    client.post.return_value = MagicMock(status_code=401)
    p = HarborProvider(s, client=client)
    with pytest.raises(LLMError) as exc:
        p.generate_answer([{"role": "user", "content": "hi"}])
    assert "thk_secret_xyz" not in str(exc.value)


# --- parameterized Cypher ---------------------------------------------------


def test_retrieval_queries_are_parameterized():
    """Tidak ada interpolasi string pada Cypher retrieval (PRD 16)."""
    import re
    from app.retrieval import entity_resolver, evidence_fetcher
    from app.retrieval import graph_retriever, vector_retriever

    for mod in (entity_resolver, evidence_fetcher, graph_retriever,
                vector_retriever):
        for name in dir(mod):
            value = getattr(mod, name)
            if isinstance(value, str) and "MATCH" in value.upper():
                # placeholder $param harus dipakai; '{user_text}' dilarang.
                assert "$" in value, \
                    f"{mod.__name__}.{name} tanpa parameter binding"
                # tidak ada f-string / .format yang menyisipkan teks user
                assert "{" + "user" not in value
                assert not re.search(r"%\s*\(", value), \
                    f"{mod.__name__}.{name} memakai % formatting"


def test_chat_request_options_defaults():
    req = ChatRequest(message="halo")
    assert req.options.graph_enabled is True
    assert req.options.vector_enabled is True
    assert req.conversation_id is None
