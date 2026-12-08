"""Pembangun query pencarian vektor memakai klausa Cypher 25 `SEARCH`.

`db.index.vector.queryNodes` ditandai deprecated di Neo4j 2026.04 dan
digantikan klausa `SEARCH` (Cypher Manual → SEARCH; server 2026.09 di repo
ini). Klausa `SEARCH` tidak mengizinkan parameter untuk nama index, sehingga
nama index divalidasi ketat sebagai identifier sebelum dipakai — nilainya
bersumber dari konfigurasi (`VECTOR_INDEX_NAME`), bukan input pengguna.

Skor minimum (`VECTOR_MIN_SCORE`) disaring di sisi aplikasi: subklausa
`WHERE` di dalam `SEARCH` hanya menerima predikat properti, bukan kolom skor.
"""

from __future__ import annotations

import re

# Pola identik dengan validasi DDL di ingestion.generate_embeddings.
_INDEX_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")

_CHUNK_QUERY_TEMPLATE = """
MATCH (p:PotonganDokumen)
  SEARCH p IN (
    VECTOR INDEX {index_name}
    FOR $embedding
    LIMIT {limit}
  ) SCORE AS score
RETURN p.id_node AS chunk_id, p.isi AS text, p.id_dokumen AS document_id,
       p.url_sumber AS url, score AS score
"""

_VERIFY_QUERY_TEMPLATE = """
MATCH (p:PotonganDokumen)
  SEARCH p IN (
    VECTOR INDEX {index_name}
    FOR $embedding
    LIMIT 3
  ) SCORE AS score
RETURN p.id_node AS chunk_id, score, left(p.isi, 60) AS preview
"""


class InvalidIndexName(ValueError):
    """Nama vector index bukan identifier valid — tidak boleh masuk Cypher."""


def _validated(index_name: str) -> str:
    name = (index_name or "").strip()
    if not _INDEX_NAME_RE.fullmatch(name):
        raise InvalidIndexName(
            f"Nama vector index tidak valid: {index_name!r}")
    return name


def build_chunk_search_query(index_name: str, *, limit: int = 5) -> str:
    """Query retrieval chunk: id/isi/dokumen/url + skor kemiripan aktual."""
    return (_CHUNK_QUERY_TEMPLATE
            .replace("{index_name}", _validated(index_name))
            .replace("{limit}", str(max(1, int(limit)))))


def build_verify_search_query(index_name: str) -> str:
    """Query smoke test embedding: 3 hasil teratas + cuplikan teks."""
    return _VERIFY_QUERY_TEMPLATE.replace(
        "{index_name}", _validated(index_name))
