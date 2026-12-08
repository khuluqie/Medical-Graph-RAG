"""Hybrid retrieval (PRD 9.5–9.6).

Menggabungkan jalur graph (entities → BFS → evidence chunk) dan jalur vector
(embedding → vector index), dengan status jujur:

  hybrid       : kedua jalur menghasilkan evidence
  graph_only   : graph berhasil, vector gagal/kosong  (JANGAN klaim hybrid)
  vector_only  : vector berhasil, graph gagal/kosong
  no_evidence  : keduanya tidak menghasilkan bukti

Skor vektor dipertahankan apa adanya; chunk graph tidak diberi skor karangan.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from ..config import Settings
from ..database.neo4j_connection import Neo4jConnection
from ..embeddings.base import EmbeddingProvider
from ..rag.query_processor import ProcessedQuery, QueryProcessor
from .evidence_fetcher import EvidenceFetcher
from .graph_retriever import GraphResult, GraphRetriever
from .vector_retriever import VectorRetriever

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FusedChunk:
    chunk_id: str
    document_id: str
    title: str | None
    url: str | None
    text: str
    origin: str                 # 'graph' | 'vector' | 'both'
    score: float | None = None  # hanya skor vektor aktual; graph = None
    matched_via: str | None = None


@dataclass
class RetrievalOutcome:
    query: ProcessedQuery
    status: str                       # hybrid|graph_only|vector_only|no_evidence
    graph_status: str                 # ok|no_entities|error
    vector_status: str                # ok|embedding_unavailable|index_missing|no_results|error
    graph: GraphResult = field(default_factory=GraphResult)
    chunks: list[FusedChunk] = field(default_factory=list)
    timings: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


class HybridRetriever:
    def __init__(
        self,
        conn: Neo4jConnection,
        query_processor: QueryProcessor,
        graph_retriever: GraphRetriever,
        evidence_fetcher: EvidenceFetcher,
        vector_retriever: VectorRetriever,
        embedder: EmbeddingProvider,
        settings: Settings,
    ) -> None:
        self._conn = conn
        self._qp = query_processor
        self._graph = graph_retriever
        self._evidence = evidence_fetcher
        self._vector = vector_retriever
        self._embedder = embedder
        self._settings = settings

    def retrieve(self, question: str, graph_enabled: bool = True,
                 vector_enabled: bool = True) -> RetrievalOutcome:
        t0 = time.monotonic()
        processed = self._qp.process(question)
        t1 = time.monotonic()

        graph_result = GraphResult()
        graph_status = "ok"
        evidence_chunks: list[FusedChunk] = []
        warnings: list[str] = []

        # --- jalur graph --------------------------------------------------
        if not graph_enabled:
            graph_status = "disabled"
        elif not processed.entities:
            graph_status = "no_entities"
            warnings.append("Tidak ada entitas yang cocok di graph untuk pertanyaan ini.")
        else:
            try:
                graph_result = self._graph.retrieve(processed.entity_ids)
                evidence = self._evidence.fetch(
                    processed.entity_ids,
                    limit=max(self._settings.vector_top_k * 2, 10),
                )
                for c in evidence.chunks:
                    evidence_chunks.append(FusedChunk(
                        chunk_id=c.chunk_id,
                        document_id=c.document_id,
                        title=c.title,
                        url=c.url,
                        text=c.text,
                        origin="graph",
                        score=None,
                        matched_via=c.matched_via,
                    ))
                if not graph_result.nodes and not evidence_chunks:
                    graph_status = "no_evidence"
            except Exception as exc:  # noqa: BLE001 — Neo4j turun dkk.
                logger.exception("Jalur graph gagal")
                graph_status = "error"
                warnings.append(f"Graph retrieval gagal: {type(exc).__name__}")
        t2 = time.monotonic()

        # --- jalur vector -------------------------------------------------
        vector_status = "disabled"
        vector_hits = []
        if vector_enabled:
            if not self._embedder.is_available():
                vector_status = "embedding_unavailable"
                warnings.append("Ollama tidak tersedia — vector retrieval dilewati.")
            else:
                vres = self._vector.retrieve(question)
                vector_status = vres.status
                vector_hits = vres.hits
                if vres.status != "ok":
                    warnings.append(
                        f"Vector retrieval status={vres.status}"
                        + (f" ({vres.detail})" if vres.detail else ""))
        t3 = time.monotonic()

        # --- fusion --------------------------------------------------------
        fused = self._fuse(evidence_chunks, vector_hits)

        graph_ok = graph_status == "ok" and bool(
            graph_result.nodes or evidence_chunks)
        vector_ok = vector_status == "ok" and bool(vector_hits)

        if graph_ok and vector_ok:
            status = "hybrid"
        elif graph_ok:
            status = "graph_only"
        elif vector_ok:
            status = "vector_only"
        else:
            status = "no_evidence"

        return RetrievalOutcome(
            query=processed,
            status=status,
            graph_status=graph_status,
            vector_status=vector_status,
            graph=graph_result,
            chunks=fused,
            timings={
                "query_understanding_ms": int((t1 - t0) * 1000),
                "graph_retrieval_ms": int((t2 - t1) * 1000),
                "vector_retrieval_ms": int((t3 - t2) * 1000),
                "total_ms": int((t3 - t0) * 1000),
            },
            warnings=warnings,
        )

    # ----------------------------------------------------------------------

    @staticmethod
    def _fuse(graph_chunks: list[FusedChunk], vector_hits) -> list[FusedChunk]:
        """Dedup by chunk_id; skor vektor asli dipertahankan; origin ditandai."""
        by_id: dict[str, FusedChunk] = {}
        for c in graph_chunks:
            by_id[c.chunk_id] = c
        for h in vector_hits:
            existing = by_id.get(h.chunk_id)
            if existing is None:
                by_id[h.chunk_id] = FusedChunk(
                    chunk_id=h.chunk_id,
                    document_id=h.document_id,
                    title=h.title,
                    url=h.url,
                    text=h.text,
                    origin="vector",
                    score=h.score,
                )
            else:
                by_id[h.chunk_id] = FusedChunk(
                    chunk_id=existing.chunk_id,
                    document_id=existing.document_id or h.document_id,
                    title=existing.title or h.title,
                    url=existing.url or h.url,
                    text=existing.text or h.text,
                    origin="both",
                    score=h.score,          # skor vektor aktual dipertahankan
                    matched_via=existing.matched_via,
                )

        # Urutan: 'both' > vector (skor desc) > graph (urutan alami).
        def key(c: FusedChunk):
            rank = {"both": 0, "vector": 1, "graph": 2}[c.origin]
            return (rank, -(c.score or 0.0))

        return sorted(by_id.values(), key=key)
