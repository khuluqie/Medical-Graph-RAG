"""Pengambilan bukti (chunk) yang terhubung ke entitas hasil graph retrieval.

Dua jalur nyata dari database:
1. chunk yang menyebut entitas      : POTONGAN_MENYEBUTKAN_ENTITAS
2. chunk dari dokumen atas entitas  : DIDOKUMENTASIKAN_DALAM + MEMILIKI_POTONGAN

Skor untuk jalur graph = null (bukan skor vektor); skor vektor hanya datang
dari VectorRetriever. Tidak ada skor karangan.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from ..config import Settings
from ..database.neo4j_connection import Neo4jConnection

logger = logging.getLogger(__name__)

_EVIDENCE_CYPHER = """
MATCH (p:PotonganDokumen)<-[:MEMILIKI_POTONGAN]-(d:DokumenMedis)
WHERE EXISTS {
        MATCH (p)-[:POTONGAN_MENYEBUTKAN_ENTITAS]->(e)
        WHERE e.id_node IN $ids
      }
   OR EXISTS {
        MATCH (e2)-[:DIDOKUMENTASIKAN_DALAM]->(d)
        WHERE e2.id_node IN $ids
      }
RETURN p.id_node AS chunk_id, p.isi AS text, p.nomor_urutan AS ord,
       d.id_node AS document_id, d.judul AS title, p.url_sumber AS url,
       CASE
         WHEN EXISTS {
           MATCH (p)-[:POTONGAN_MENYEBUTKAN_ENTITAS]->(e) WHERE e.id_node IN $ids
         } THEN 'entity_mention'
         ELSE 'document_of_entity'
       END AS matched_via
ORDER BY CASE
           WHEN EXISTS {
             MATCH (p)-[:POTONGAN_MENYEBUTKAN_ENTITAS]->(e) WHERE e.id_node IN $ids
           } THEN 0 ELSE 1
         END, p.nomor_urutan
LIMIT $limit
"""


@dataclass(frozen=True)
class EvidenceChunk:
    chunk_id: str
    document_id: str
    title: str | None
    url: str | None
    text: str
    matched_via: str          # 'entity_mention' | 'document_of_entity'
    score: float | None = None  # hanya diisi jalur vektor


@dataclass
class EvidenceResult:
    chunks: list[EvidenceChunk] = field(default_factory=list)
    entity_ids: list[str] = field(default_factory=list)


class EvidenceFetcher:
    def __init__(self, conn: Neo4jConnection, settings: Settings) -> None:
        self._conn = conn
        self._settings = settings

    def fetch(self, entity_ids: list[str], limit: int = 10) -> EvidenceResult:
        ids = [i for i in dict.fromkeys(entity_ids) if i]
        result = EvidenceResult(entity_ids=ids)
        if not ids:
            return result
        try:
            rows = self._conn.run_read(
                _EVIDENCE_CYPHER, {"ids": ids, "limit": max(1, min(limit, 50))})
        except Exception:  # noqa: BLE001
            logger.exception("Pengambilan evidence graph gagal")
            raise
        seen: set[str] = set()
        for r in rows:
            cid = r.get("chunk_id")
            if not cid or cid in seen:
                continue
            seen.add(cid)
            result.chunks.append(
                EvidenceChunk(
                    chunk_id=cid,
                    document_id=r.get("document_id") or "",
                    title=r.get("title"),
                    url=r.get("url"),
                    text=r.get("text") or "",
                    matched_via=r.get("matched_via") or "",
                    score=None,
                )
            )
        return result
