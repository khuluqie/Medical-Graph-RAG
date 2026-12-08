"""Audit read-only integritas data Neo4j + kuantisasi seed resolution.

Tidak menulis apa pun ke database (hanya MATCH/CALL/SHOW/RETURN).
Dijalankan: python scripts/audit_data_integrity.py
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import dotenv  # noqa: E402
from neo4j import GraphDatabase  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
dotenv.load_dotenv(ROOT / ".env")

out: dict = {}


def q(session, cypher, params=None):
    return [dict(r) for r in session.run(cypher, params or {})]


# --- CSV -------------------------------------------------------------------
nodes_csv = list(csv.DictReader(open(ROOT / "data/processed/nodes.csv",
                                     encoding="utf-8")))
rels_csv = list(csv.DictReader(open(ROOT / "data/processed/relations.csv",
                                    encoding="utf-8")))
chunks_csv = list(csv.DictReader(open(ROOT / "data/processed/potongan_dokumen.csv",
                                      encoding="utf-8")))
docs_csv = list.DictReader if False else list(csv.DictReader(
    open(ROOT / "data/processed/dokumen.csv", encoding="utf-8")))

driver = GraphDatabase.driver(
    os.environ["NEO4J_URI"],
    auth=(os.environ.get("NEO4J_USERNAME", "neo4j"),
          os.environ["NEO4J_PASSWORD"]))
db = os.environ.get("NEO4J_DATABASE", "neo4j")

with driver.session(database=db) as s:
    out["counts"] = {
        "csv_nodes": len(nodes_csv),
        "csv_relations": len(rels_csv),
        "csv_chunks": len(chunks_csv),
        "csv_docs": len(docs_csv),
        "db_nodes": q(s, "MATCH (n) RETURN count(n) AS c")[0]["c"],
        "db_rels": q(s, "MATCH ()-[r]->() RETURN count(r) AS c")[0]["c"],
        "db_chunks": q(s, "MATCH (c:PotonganDokumen) RETURN count(c) AS c")[0]["c"],
        "db_docs": q(s, "MATCH (d:DokumenMedis) RETURN count(d) AS c")[0]["c"],
    }

    # embedding: jumlah, dimensi, keterhubungan ke chunk CSV
    emb = q(s, """
        MATCH (c:PotonganDokumen) WHERE c.embedding IS NOT NULL
        RETURN count(c) AS n, min(size(c.embedding)) AS dmin,
               max(size(c.embedding)) AS dmax
    """)[0]
    csv_chunk_ids = {r["id_potongan"] for r in chunks_csv}
    emb_ids = {r["c.id_node"] if "c.id_node" in r else r["id"]
               for r in q(s, """
        MATCH (c:PotonganDokumen) WHERE c.embedding IS NOT NULL
        RETURN c.id_node AS id
    """)}
    # id CSV pakai kolom apa? cek
    sample_chunk = chunks_csv[0]
    csv_id_key = "id_potongan" if "id_potongan" in sample_chunk else "id_node"
    csv_chunk_ids = {r[csv_id_key] for r in chunks_csv}
    out["embeddings"] = {
        "nodes_with_embedding": emb["n"],
        "dim_min": emb["dmin"], "dim_max": emb["dmax"],
        "not_in_csv": sorted(emb_ids - csv_chunk_ids)[:5],
        "not_in_csv_count": len(emb_ids - csv_chunk_ids),
        "csv_without_embedding": len(csv_chunk_ids - emb_ids),
    }

    # keterhubungan chunk -> dokumen + konsistensi url_sumber
    out["chunk_doc"] = q(s, """
        MATCH (c:PotonganDokumen)
        OPTIONAL MATCH (c)<-[:MEMILIKI_POTONGAN]-(d:DokumenMedis)
        RETURN count(c) AS chunks,
               sum(CASE WHEN d IS NULL THEN 1 ELSE 0 END) AS orphan,
               sum(CASE WHEN d IS NOT NULL AND
                     coalesce(c.url_sumber,'') <> coalesce(d.url_sumber,'')
                     THEN 1 ELSE 0 END) AS url_mismatch
    """)[0]

    # provenance relasi: id_relasi & sumber_referensi
    out["rel_provenance"] = q(s, """
        MATCH ()-[r]->()
        RETURN count(r) AS total,
               sum(CASE WHEN r.id_relasi IS NULL OR r.id_relasi = ''
                        THEN 1 ELSE 0 END) AS missing_id,
               sum(CASE WHEN r.sumber_referensi IS NULL
                        OR r.sumber_referensi = '' THEN 1 ELSE 0 END)
                   AS missing_source
    """)[0]

    # constraint & index (harus identik dengan discovery: 17 unique, 25 index, 1 vector)
    out["indexes"] = {
        "uniqueness": q(s, """
            SHOW CONSTRAINTS YIELD type, name
            WHERE type = 'NODE_PROPERTY_UNIQUENESS' RETURN count(*) AS c
        """)[0]["c"],
        "all_constraints": q(s, "SHOW CONSTRAINTS YIELD name RETURN count(*) AS c")[0]["c"],
        "vector": q(s, """
            SHOW VECTOR INDEXES YIELD name, state
            RETURN collect({name: name, state: state}) AS v
        """)[0]["v"],
        "total_indexes": q(s, "SHOW INDEXES YIELD name RETURN count(*) AS c")[0]["c"],
    }

    # label teratas (harus 17 label pengetahuan + tidak ada label aneh)
    out["labels"] = q(s, "CALL db.labels() YIELD label RETURN label ORDER BY label")

# --- seed precision proxy --------------------------------------------------
sys.path.insert(0, str(ROOT / "backend"))
from app.config import get_settings  # noqa: E402
from app.retrieval.entity_resolver import EntityResolver  # noqa: E402

resolver = EntityResolver.__new__(EntityResolver)
from app.database.neo4j_connection import Neo4jConnection  # noqa: E402
resolver._conn = Neo4jConnection(get_settings())
resolver._settings = get_settings()

rows = list(csv.DictReader(open(ROOT / "data/processed/pertanyaan.csv",
                                encoding="utf-8")))
precisions, recalls_, resolved_counts = [], [], []
gt_miss_examples = []
for r in rows:
    gt = {t.strip() for t in (r.get("entitas_target") or "").split(";") if t.strip()}
    if not gt:
        continue
    matches = resolver.resolve(r["teks_pertanyaan"])
    resolved = {m.id for m in matches}
    inter = resolved & gt
    precisions.append(len(inter) / len(resolved) if resolved else 0.0)
    recalls_.append(len(inter) / len(gt))
    resolved_counts.append(len(resolved))
    if not inter and len(gt_miss_examples) < 5:
        gt_miss_examples.append({
            "id": r["id_pertanyaan"],
            "q": r["teks_pertanyaan"][:70],
            "gt": sorted(gt)[:3],
            "resolved": sorted(resolved)[:5],
        })

out["seed_resolution"] = {
    "questions_with_gt": len(precisions),
    "mean_seed_precision_vs_gt": (sum(precisions) / len(precisions)
                                  if precisions else None),
    "mean_gt_recall": sum(recalls_) / len(recalls_) if recalls_ else None,
    "mean_resolved_count": (sum(resolved_counts) / len(resolved_counts)
                            if resolved_counts else None),
    "min_seed_precision": min(precisions) if precisions else None,
    "max_resolved": max(resolved_counts) if resolved_counts else None,
    "zero_overlap_count": sum(1 for p in precisions if p == 0),
    "zero_overlap_examples": gt_miss_examples,
}
resolver._conn.close()
driver.close()

print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
