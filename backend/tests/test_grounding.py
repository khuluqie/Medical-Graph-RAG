"""Unit test audit akhir — deteksi rujukan tak terverifikasi & metrik baru.

Mock hanya di unit test (diizinkan PRD); tidak ada panggilan LLM/Neo4j nyata.
"""

from __future__ import annotations

import json

from app.evaluation.run import extract_refs, summarize, token_f1
from app.rag.answer_generator import (
    AnswerGenerator,
    find_unverified_refs,
)


# --- deteksi rujukan (PRD 10.3) -------------------------------------------


def test_find_unverified_refs_flags_foreign_references():
    bad = find_unverified_refs(
        "Gejala dari E1 (benar), lihat REL_000999 dan "
        "https://contoh.example/xyz",
        allowed_e={"E1"},
        allowed_rel={"REL_000712"},
        allowed_urls={"https://medlineplus.gov/dengue.html"},
    )
    assert "REL_000999" in bad
    assert "https://contoh.example/xyz" in bad
    assert "E1" not in bad


def test_find_unverified_refs_empty_when_all_allowed():
    assert find_unverified_refs(
        "Berdasarkan E1 dan REL_000712 pada "
        "https://medlineplus.gov/dengue.html",
        allowed_e={"E1"}, allowed_rel={"REL_000712"},
        allowed_urls={"https://medlineplus.gov/dengue.html"},
    ) == []


def test_answer_generator_reports_unverified_refs_in_text():
    """evidence_ids valid, tapi TEKS jawaban mengutip REL karangan."""
    from unittest.mock import MagicMock

    from app.config import get_settings
    from app.rag.context_builder import ContextBuilder
    from app.rag.query_processor import ProcessedQuery
    from app.retrieval.hybrid_retriever import RetrievalOutcome, FusedChunk

    provider = MagicMock()
    provider.generate_answer.return_value = MagicMock(
        text=json.dumps({
            "answer": "X berkaitan dengan REL_000999 menurut E1.",
            "insufficient_evidence": False,
            "evidence_ids": ["E1"],
        }),
        model="test-model")

    outcome = RetrievalOutcome(
        query=ProcessedQuery(original_question="q", normalized_question="q"),
        status="graph_only", graph_status="ok", vector_status="disabled",
        chunks=[FusedChunk(chunk_id="C1", document_id="D1", title="t",
                           url="https://a.example/x", text="isi",
                           origin="graph")],
    )
    built = ContextBuilder(get_settings()).build(outcome)

    gen = AnswerGenerator(provider, get_settings())
    ans = gen.generate("q", "id", built, ["A -[T]-> B (REL_000712)"])
    assert "REL_000999" in ans.unverified_refs
    assert ans.evidence_ids == ["E1"]          # id valid tetap dipertahankan
    # teks jawaban TIDAK diedit
    assert "REL_000999" in ans.answer


# --- helper metrik evaluasi ----------------------------------------------


def test_context_builder_budget_counts_each_item_once():
    """Audit m1: biaya token dihitung sekali per item (bukan ganda)."""
    from types import SimpleNamespace

    from app.rag.context_builder import ContextBuilder
    from app.rag.query_processor import ProcessedQuery
    from app.retrieval.hybrid_retriever import FusedChunk, RetrievalOutcome

    chunks = [
        FusedChunk(chunk_id=f"C{i}", document_id="D", title="t",
                   url="https://a.example/x", text="x" * 400,
                   origin="vector", score=0.9)
        for i in range(10)
    ]
    outcome = RetrievalOutcome(
        query=ProcessedQuery(original_question="q", normalized_question="q"),
        status="vector_only", graph_status="disabled",
        vector_status="ok", chunks=chunks)
    # 400 karakter ≈ 100 token/item; budget 250 → 2 item (200) lalu break.
    ctx = ContextBuilder(SimpleNamespace(context_max_tokens=250)).build(outcome)
    assert len(ctx.items) == 2
    assert ctx.used_tokens == sum(i.tokens for i in ctx.items) == 200
    assert ctx.used_tokens <= 250
    assert ctx.truncated is True


def test_extract_refs_categories():
    refs = extract_refs("E1 dan REL_000123 di https://x.example/a")
    assert refs["e"] == {"E1"}
    assert refs["rel"] == {"REL_000123"}
    assert "https://x.example/a" in refs["url"]


def test_token_f1_bounds_and_none():
    assert token_f1("", "apa") is None
    assert token_f1("demam berdarah", "demam berdarah") == 1.0
    assert token_f1("abc", "xyz") == 0.0
    v = token_f1("demam tinggi", "demam berdarah")
    assert 0.0 < v < 1.0


def _row(qid, answerable, **kw):
    base = {
        "id": qid, "question": "q", "answerable_gt": answerable,
        "entity_hit": True, "entity_recall": 1.0,
        "retrieval_status": "hybrid", "evidence_count": 5,
        "graph_nodes": 10, "graph_edges": 10, "vector_score_max": 0.7,
        "timings": {"query_understanding_ms": 1, "graph_retrieval_ms": 1,
                    "vector_retrieval_ms": 1, "total_ms": 3},
        "warnings": [],
    }
    base.update(kw)
    return base


def test_summarize_without_llm_nulls_answer_correctness():
    rows = [_row("A", True), _row("B", False,
                                  retrieval_status="no_evidence")]
    s = summarize(rows, with_llm=False)
    assert s["no_answer_correctness"] is None          # jangan klaim tanpa LLM
    assert s["no_answer_detection_rate"] == 1.0        # sisi retrieval


def test_summarize_with_llm_reports_grounding_metrics():
    rows = [
        _row("A", True, answer="jawab", answer_origin="llm",
             citation_compliance=True, citation_correctness=True,
             fabricated_refs=[], insufficient_evidence=False,
             reference_overlap=0.5),
        _row("B", True, answer="jawab", answer_origin="llm",
             citation_compliance=False, citation_correctness=False,
             fabricated_refs=[], insufficient_evidence=True,
             reference_overlap=0.1),
        _row("C", False, answer="jawab", answer_origin="llm",
             citation_compliance=True, citation_correctness=True,
             fabricated_refs=[], insufficient_evidence=True),
    ]
    s = summarize(rows, with_llm=True)
    assert s["citation_compliance_rate"] == 2 / 3
    assert s["citation_correctness_rate_among_cited"] == 1.0
    assert s["answers_with_fabricated_refs"] == 0
    assert s["answerable_marked_insufficient_rate"] == 0.5   # 1 dari 2
    assert abs(s["reference_overlap_mean"] - 0.3) < 1e-9
    assert s["no_answer_correctness"] == 1.0                 # C terdeteksi
    assert s["answer_origin_distribution"] == {"llm": 3}
