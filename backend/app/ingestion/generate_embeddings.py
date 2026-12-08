"""Fase 3 — embedding chunk (idempoten) + vector index.

Sifat perubahan database (semua ADDITIVE, dicatat di docs/implementation-status.md):
1. Menambahkan properti `embedding` pada node PotonganDokumen yang belum punya
   (TIDAK pernah mengubah/menghapus properti lain, teks, atau ID).
2. Membuat vector index `medical_chunk_index` bila belum ada (dicek dulu).

Perintah:
  python -m app.ingestion.generate_embeddings status
  python -m app.ingestion.generate_embeddings run          # embed yang belum ada
  python -m app.ingestion.generate_embeddings create-index
  python -m app.ingestion.generate_embeddings verify        # vector search smoke test

Keamanan: tidak ada DELETE/MERGE/CREATE node; hanya SET p.embedding + pembuatan
index setelah memastikan tidak ada konflik.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

if __package__ in (None, ""):  # dijalankan langsung: python scripts/...
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.config import get_settings  # noqa: E402
from app.database.neo4j_connection import Neo4jConnection  # noqa: E402
from app.database.vector_search import build_verify_search_query  # noqa: E402
from app.embeddings.base import EmbeddingError  # noqa: E402
from app.embeddings.ollama_embedder import OllamaEmbedder  # noqa: E402

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("embeddings")

MISSING_CYPHER = """
MATCH (p:PotonganDokumen)
WHERE p.embedding IS NULL OR size(p.embedding) <> $dim
RETURN p.id_node AS id, p.isi AS text
ORDER BY p.id_node
"""

COUNT_CYPHER = """
MATCH (p:PotonganDokumen)
RETURN count(p) AS total,
       sum(CASE WHEN p.embedding IS NOT NULL THEN 1 ELSE 0 END) AS with_embedding,
       head(collect(CASE WHEN p.embedding IS NOT NULL
                         THEN size(p.embedding) END)) AS sample_dim
"""

# ADDITIVE SAATI: hanya menambahkan properti embedding pada node itu sendiri.
SET_EMBEDDING_CYPHER = """
MATCH (p:PotonganDokumen {id_node: $id})
SET p.embedding = $embedding
RETURN p.id_node AS id
"""

# Smoke test query dibangun lewat klausa Cypher 25 `SEARCH` (pengganti
# db.index.vector.queryNodes yang deprecated) — lihat vector_search.py.


def cmd_status(conn: Neo4jConnection, embedder: OllamaEmbedder, dim: int) -> int:
    row = conn.run_read(COUNT_CYPHER)[0]
    missing = conn.run_read(MISSING_CYPHER, {"dim": dim})
    idx = conn.run_read(
        "SHOW INDEXES YIELD name, type, state, labelsOrTypes "
        "WHERE type = 'VECTOR' RETURN name, state, labelsOrTypes")
    print(f"chunk total            : {row['total']}")
    print(f"chunk dengan embedding : {row['with_embedding']}")
    print(f"dimensi contoh         : {row['sample_dim']}")
    print(f"perlu di-embed         : {len(missing)}")
    print(f"vector index           : {idx if idx else 'BELUM ADA'}")
    print(f"ollama available       : {embedder.is_available()} "
          f"(model {embedder.model}: {embedder.has_model()})")
    return 0


def cmd_run(conn: Neo4jConnection, embedder: OllamaEmbedder, dim: int) -> int:
    todo = conn.run_read(MISSING_CYPHER, {"dim": dim})
    if not todo:
        print("Semua chunk sudah memiliki embedding valid. Tidak ada yang dikerjakan.")
        return 0
    print(f"Chunk belum ter-embed: {len(todo)} — mulai (idempoten, additive)...")
    batch_size = get_settings().embedding_batch_size
    done = 0
    t0 = time.monotonic()
    for start in range(0, len(todo), batch_size):
        batch = todo[start:start + batch_size]
        try:
            vectors = embedder.embed([b["text"] or "" for b in batch])
        except EmbeddingError as exc:
            logger.error("Embedding batch %s gagal: %s", start, exc)
            return 2
        for item, vec in zip(batch, vectors):
            if len(vec) != dim:
                logger.error("Dimensi tak terduga %s (expected %s) — berhenti.",
                             len(vec), dim)
                return 3
            conn.run_write(SET_EMBEDDING_CYPHER, {"id": item["id"], "embedding": vec})
            done += 1
        elapsed = time.monotonic() - t0
        rate = done / elapsed if elapsed else 0
        print(f"  {done}/{len(todo)} selesai ({rate:.1f} chunk/dtk)")
    print(f"SELESAI: {done} chunk ter-embed dalam {time.monotonic() - t0:.1f} dtk.")
    return 0


def cmd_create_index(conn: Neo4jConnection, name: str, dim: int) -> int:
    existing = conn.run_read(
        "SHOW INDEXES YIELD name, type WHERE type = 'VECTOR' RETURN name")
    names = [r["name"] for r in existing]
    if name in names:
        print(f"Index '{name}' sudah ada — tidak dibuat ulang.")
        return 0
    # Pastikan semua chunk sudah ter-embed dulu (index butuh properti).
    row = conn.run_read(COUNT_CYPHER)[0]
    if row["with_embedding"] != row["total"]:
        print(f"BLOCKED: baru {row['with_embedding']}/{row['total']} chunk "
              "ter-embed. Jalankan 'run' dulu.")
        return 4
    # Nama index berasal dari konfigurasi (bukan input pengguna) — divalidasi
    # ketat sebelum dipakai dalam DDL (DDL tidak mendukung parameter).
    import re
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", name):
        print(f"BLOCKED: nama index tidak valid: {name!r}")
        return 6
    print(f"Membuat vector index '{name}' (dim={dim}, cosine, label "
          "PotonganDokumen, properti embedding)...")
    # Neo4j 2026.09: pembuatan vector index via DDL (prosedur lama
    # db.index.vector.createNodeIndex sudah tidak terdaftar).
    conn.run_write(
        f"CREATE VECTOR INDEX IF NOT EXISTS {name} FOR (n:PotonganDokumen) "
        "ON (n.embedding) OPTIONS {"
        f"`vector.dimensions`: {int(dim)}, "
        "`vector.similarity_function`: 'cosine'}")
    # Verifikasi state ONLINE (tunggu sebentar bila masih populating).
    for _ in range(10):
        rows = conn.run_read(
            "SHOW INDEXES YIELD name, type, state WHERE type = 'VECTOR' "
            "RETURN name, state")
        state = next((r["state"] for r in rows if r["name"] == name), None)
        if state == "ONLINE":
            print(f"Index '{name}' ONLINE.")
            return 0
        time.sleep(1)
    print(f"Index '{name}' state={state} — periksa manual.")
    return 5


def cmd_verify(conn: Neo4jConnection, embedder: OllamaEmbedder, name: str) -> int:
    vec = embedder.embed_one("gejala demam berdarah")
    rows = conn.run_read(build_verify_search_query(name), {"embedding": vec})
    if not rows:
        print("Tidak ada hasil vector search — GAGAL.")
        return 6
    print("Vector search smoke test OK:")
    for r in rows:
        print(f"  score={r['score']:.4f} chunk={r['chunk_id']} "
              f"preview={r['preview']!r}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Embedding chunk + vector index")
    parser.add_argument("command",
                        choices=["status", "run", "create-index", "verify"])
    parser.add_argument("--dim", type=int, default=1024,
                        help="Dimensi bge-m3 (default 1024)")
    args = parser.parse_args()

    settings = get_settings()
    conn = Neo4jConnection(settings)
    embedder = OllamaEmbedder(settings)
    try:
        if conn.health() != "connected":
            print("Neo4j tidak terhubung.")
            return 1
        if args.command == "status":
            return cmd_status(conn, embedder, args.dim)
        if args.command == "run":
            return cmd_run(conn, embedder, args.dim)
        if args.command == "create-index":
            return cmd_create_index(conn, settings.vector_index_name, args.dim)
        if args.command == "verify":
            return cmd_verify(conn, embedder, settings.vector_index_name)
        return 1
    finally:
        embedder.close()
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
