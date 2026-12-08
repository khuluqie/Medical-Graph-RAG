"""Vector retrieval (PRD bagian 9.4) — query ke vector index Neo4j.

Status jalur vektor selalu eksplisit agar tidak pernah mengklaim hybrid sukses
bila jalur ini gagal:
  ok | embedding_unavailable | index_missing | no_results | error

Skor = skor aktual dari vector index (cosine similarity), bukan karangan.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from ..config import Settings
from ..database.neo4j_connection import Neo4jConnection
from ..database.vector_search import build_chunk_search_query
from ..embeddings.base import EmbeddingError, EmbeddingProvider

logger = logging.getLogger(__name__)

# Query dibangun via klausa Cypher 25 `SEARCH` (pengganti `db.index.vector.queryNodes`
# yang deprecated di Neo4j 2026.04). Nama index divalidasi sebagai identifier;
# skor minimum difilter di bawah, di sisi aplikasi.

_DOC_META_CYPHER = """
MATCH (p:PotonganDokumen)<-[:MEMILIKI_POTONGAN]-(d:DokumenMedis)
WHERE p.id_node IN $ids
RETURN p.id_node AS chunk_id, d.id_node AS document_id, d.judul AS title
"""


@dataclass(frozen=True)
class VectorHit:
    chunk_id: str
    document_id: str
    title: str | None
    url: str | None
    text: str
    score: float


@dataclass
class VectorResult:
    status: str = "ok"          # ok|embedding_unavailable|index_missing|no_results|error
    hits: list[VectorHit] = field(default_factory=list)
    detail: str | None = None   # pesan teknis ringkas untuk log/status (bukan untuk karangan)


class VectorRetriever:
    def __init__(self, conn: Neo4jConnection, embedder: EmbeddingProvider,
                 settings: Settings) -> None:
        self._conn = conn
        self._embedder = embedder
        self._settings = settings

    def retrieve(self, query_text: str) -> VectorResult:
        # 1) embedding — gagal = status jujur, bukan hasil kosong palsu.
        try:
            embedding = self._embedder.embed_one(query_text)
        except EmbeddingError as exc:
            return VectorResult(status="embedding_unavailable", detail=str(exc))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Embedding tak terduga gagal")
            return VectorResult(status="error", detail=type(exc).__name__)

        min_score = self._settings.vector_min_score
        params = {"embedding": embedding}
        try:
            query = build_chunk_search_query(
                self._settings.vector_index_name,
                limit=max(1, self._settings.vector_top_k))
            rows = self._conn.run_read(query, params)
        except Exception as exc:  # noqa: BLE001
            msg = str(exc).lower()
            if ("indexnotfound" in msg
                    or "does not exist" in msg
                    or "no such vector schema index" in msg
                    or "unknown index" in msg
                    or "there is no matching index" in msg):
                return VectorResult(status="index_missing",
                                    detail=f"Vector index '{self._settings.vector_index_name}' tidak ada")
            logger.exception("Vector query gagal")
            return VectorResult(status="error", detail=type(exc).__name__)

        # Skor minimum disaring di sini — klausa `SEARCH` tidak menerima
        # predikat WHERE pada kolom skor.
        if min_score is not None:
            rows = [r for r in rows
                    if r.get("score") is not None
                    and float(r["score"]) >= float(min_score)]

        if not rows:
            return VectorResult(status="no_results")

        # 2) metadata dokumen (judul) — tanpa mengubah skor.
        chunk_ids = [r["chunk_id"] for r in rows if r.get("chunk_id")]
        titles: dict[str, tuple[str | None, str | None]] = {}
        try:
            for m in self._conn.run_read(_DOC_META_CYPHER, {"ids": chunk_ids}):
                titles[m["chunk_id"]] = (m.get("document_id"), m.get("title"))
        except Exception:  # noqa: BLE001
            logger.warning("Metadata dokumen untuk vector hit gagal diambil")

        hits: list[VectorHit] = []
        for r in rows:
            cid = r.get("chunk_id")
            if not cid:
                continue
            score = r.get("score")
            if score is None:
                continue  # jangan tampilkan hit tanpa skor aktual
            doc_id, title = titles.get(cid, (r.get("document_id"), None))
            hits.append(VectorHit(
                chunk_id=cid,
                document_id=doc_id or "",
                title=title,
                url=r.get("url"),
                text=r.get("text") or "",
                score=float(score),
            ))
        if not hits:
            return VectorResult(status="no_results")
        return VectorResult(status="ok", hits=hits)
