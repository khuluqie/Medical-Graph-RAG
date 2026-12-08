"""Read-only Neo4j discovery untuk Fase 0.

Skrip ini HANYA menjalankan query baca (MATCH / CALL db.* / SHOW / RETURN).
Sebuah penjaga menolak Cypher yang mengandung kata kunci tulis (CREATE, MERGE,
SET, DELETE, DETACH, REMOVE, DROP, LOAD CSV) agar database pengguna terlindungi.

Hasil: reports/discovery.json (+ ringkasan di stdout).
Tidak ada kredensial yang dicetak ke output.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, ServiceUnavailable, SessionExpired

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

import os  # noqa: E402  (setelah load_dotenv)

# ---------------------------------------------------------------------------
# Penjaga query read-only
# ---------------------------------------------------------------------------
WRITE_KEYWORDS = re.compile(
    r"\b(CREATE|MERGE|SET|DELETE|DETACH|REMOVE|DROP|LOAD\s+CSV|FOREACH|"
    r"ALTER|GRANT|REVOKE|DENY|STOP|START)\b",
    re.IGNORECASE,
)
ALLOWED_START = re.compile(r"^\s*(MATCH|OPTIONAL\s+MATCH|CALL|SHOW|RETURN|WITH|UNWIND)\b", re.IGNORECASE)


def guard_read_only(cypher: str) -> None:
    """Tolak Cypher yang bukan murni baca."""
    if not ALLOWED_START.match(cypher):
        raise ValueError(f"Query tidak diawali klausa baca: {cypher[:80]!r}")
    if WRITE_KEYWORDS.search(cypher):
        raise ValueError(f"Query mengandung kata kunci tulis: {cypher[:80]!r}")


def run_read(tx, cypher: str, **params):
    guard_read_only(cypher)
    return list(tx.run(cypher, **params))


def rows(result) -> list[dict]:
    return [dict(r) for r in result]


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Neo4j discovery")
    parser.add_argument("--out", default=str(ROOT / "reports" / "discovery.json"))
    args = parser.parse_args()

    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USERNAME", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "CHANGE_ME")
    database = os.getenv("NEO4J_DATABASE", "neo4j")

    report: dict = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "uri": uri,
        "database": database,
        "username": user,
        "status": None,
        "findings": {},
        "queries": [],
        "errors": [],
    }

    # Jangan buang percobaan autentikasi (threshold lockout Neo4j) bila
    # password masih placeholder.
    if not password or password == "CHANGE_ME":
        report["status"] = "credentials_not_configured"
        report["errors"].append(
            "NEO4J_PASSWORD masih placeholder. Isi .env secara lokal (jangan lewat chat), "
            "lalu jalankan ulang skrip ini."
        )
        _write(report, args.out)
        print("STATUS: credentials_not_configured — NEO4J_PASSWORD belum diisi di .env")
        return 2

    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        driver.verify_connectivity()
    except AuthError:
        report["status"] = "auth_failed"
        report["errors"].append("Autentikasi ditolak periksa NEO4J_USERNAME/NEO4J_PASSWORD di .env.")
        _write(report, args.out)
        print("STATUS: auth_failed — kredensial ditolak (tidak ada percobaan lagi yang dijalankan)")
        return 3
    except (ServiceUnavailable, SessionExpired, OSError) as exc:
        report["status"] = "unreachable"
        report["errors"].append(f"Neo4j tidak terjangkau: {type(exc).__name__}")
        _write(report, args.out)
        print(f"STATUS: unreachable — {type(exc).__name__}")
        return 4

    report["status"] = "connected"
    f = report["findings"]

    try:
        with driver:
            with driver.session(database=database) as session:
                def q(label: str, cypher: str, **params) -> list[dict]:
                    report["queries"].append({"label": label, "cypher": " ".join(cypher.split())})
                    try:
                        return rows(session.execute_read(run_read, cypher, **params))
                    except Exception as exc:  # noqa: BLE001 — dicatat, bukan crash
                        report["errors"].append(f"{label}: {type(exc).__name__}: {exc}")
                        return []

                # --- 1. Koneksi & versi ---
                q("ping", "RETURN 1 AS ok")
                try:
                    comps = rows(session.execute_read(
                        run_read, "CALL db.components() YIELD name, versions, edition RETURN name, versions, edition"))
                    f["components"] = comps
                except Exception as exc:  # noqa: BLE001
                    report["errors"].append(f"components: {type(exc).__name__}")

                try:
                    info = rows(session.execute_read(
                        run_read,
                        "SHOW DATABASES YIELD name, currentStatus, default, address "
                        "RETURN name, currentStatus, default, address"))
                    f["databases"] = info
                except Exception as exc:  # noqa: BLE001
                    report["errors"].append(f"databases: {type(exc).__name__}")

                # --- 2. Schema: label, relasi, property ---
                f["labels"] = q("labels", "CALL db.labels() YIELD label RETURN label ORDER BY label")
                f["relationship_types"] = q(
                    "relationship_types",
                    "CALL db.relationshipTypes() YIELD relationshipType "
                    "RETURN relationshipType ORDER BY relationshipType")
                f["property_keys"] = q(
                    "property_keys", "CALL db.propertyKeys() YIELD propertyKey RETURN propertyKey ORDER BY propertyKey")

                # --- 3. Jumlah node per label & relasi per type ---
                f["node_counts_per_label"] = q(
                    "node_counts",
                    "MATCH (n) UNWIND labels(n) AS label "
                    "RETURN label, count(*) AS count ORDER BY count DESC")
                f["relationship_counts_per_type"] = q(
                    "relationship_counts",
                    "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS count ORDER BY count DESC")
                f["property_usage_per_label"] = q(
                    "property_usage",
                    "MATCH (n) UNWIND labels(n) AS label UNWIND keys(n) AS key "
                    "RETURN label, key, count(*) AS count ORDER BY label, count DESC")

                # --- 4. Constraint & index ---
                f["constraints"] = q("constraints", "SHOW CONSTRAINTS")
                f["indexes"] = q(
                    "indexes",
                    "SHOW INDEXES YIELD name, type, state, labelsOrTypes, properties, populationPercent "
                    "RETURN name, type, state, labelsOrTypes, properties, populationPercent")
                f["vector_indexes"] = [i for i in f["indexes"] if str(i.get("type", "")).upper() == "VECTOR"]

                # --- 5. Sampel data (bukti properti aktual) ---
                f["sample_nodes"] = q(
                    "sample_nodes",
                    "MATCH (n) RETURN labels(n) AS labels, keys(n) AS keys, properties(n) AS props LIMIT 5")
                f["sample_chunks"] = q(
                    "sample_chunks",
                    "MATCH (p:PotonganDokumen) RETURN properties(p) AS props LIMIT 3")
                f["sample_documents"] = q(
                    "sample_documents",
                    "MATCH (d:DokumenMedis) RETURN properties(d) AS props LIMIT 3")
                f["sample_relationships"] = q(
                    "sample_relationships",
                    "MATCH ()-[r]->() RETURN type(r) AS type, keys(r) AS keys, properties(r) AS props LIMIT 5")

                # --- 6. Integritas ---
                f["integrity"] = {}
                integ = f["integrity"]

                integ["nodes_missing_id_node"] = q(
                    "int_nodes_missing_id",
                    "MATCH (n) WHERE NOT n:PotonganDokumen AND NOT n:DokumenMedis AND NOT n:Pertanyaan "
                    "AND n.id_node IS NULL RETURN count(n) AS count")[0:1]

                integ["duplicate_id_node"] = q(
                    "int_dup_id_node",
                    "MATCH (n) WHERE n.id_node IS NOT NULL "
                    "WITH labels(n) AS lbls, n.id_node AS id, count(*) AS c "
                    "WHERE c > 1 RETURN lbls, id, c LIMIT 20")

                integ["duplicate_id_potongan"] = q(
                    "int_dup_id_potongan",
                    "MATCH (p:PotonganDokumen) WITH p.id_potongan AS id, count(*) AS c "
                    "WHERE c > 1 RETURN id, c LIMIT 20")

                integ["duplicate_id_dokumen"] = q(
                    "int_dup_id_dokumen",
                    "MATCH (d:DokumenMedis) WITH d.id_dokumen AS id, count(*) AS c "
                    "WHERE c > 1 RETURN id, c LIMIT 20")

                integ["relationships_start_node_without_source_id"] = q(
                    "int_rel_start_no_id",
                    "MATCH (a)-[r]->(b) WHERE a.id_node IS NULL AND a.id_potongan IS NULL "
                    "AND a.id_dokumen IS NULL AND a.id_pertanyaan IS NULL "
                    "RETURN count(*) AS count")[0:1]

                integ["relationships_end_node_without_source_id"] = q(
                    "int_rel_end_no_id",
                    "MATCH (a)-[r]->(b) WHERE b.id_node IS NULL AND b.id_potongan IS NULL "
                    "AND b.id_dokumen IS NULL AND b.id_pertanyaan IS NULL "
                    "RETURN count(*) AS count")[0:1]

                integ["duplicate_id_relasi"] = q(
                    "int_dup_id_relasi",
                    "MATCH ()-[r]->() WHERE r.id_relasi IS NOT NULL "
                    "WITH r.id_relasi AS id, count(*) AS c WHERE c > 1 RETURN id, c LIMIT 20")

                integ["chunks_without_parent_document"] = q(
                    "int_chunk_no_parent",
                    "MATCH (p:PotonganDokumen) WHERE p.id_dokumen IS NULL "
                    "OR NOT EXISTS { MATCH (d:DokumenMedis) WHERE d.id_dokumen = p.id_dokumen } "
                    "RETURN count(p) AS count")[0:1]

                integ["documents_missing_url"] = q(
                    "int_doc_missing_url",
                    "MATCH (d:DokumenMedis) WHERE d.url_sumber IS NULL OR trim(coalesce(d.url_sumber, '')) = '' "
                    "RETURN count(d) AS count")[0:1]

                integ["empty_chunks"] = q(
                    "int_empty_chunks",
                    "MATCH (p:PotonganDokumen) WHERE trim(coalesce(p.isi, '')) = '' "
                    "RETURN count(p) AS count")[0:1]

                integ["chunk_length_stats"] = q(
                    "int_chunk_len",
                    "MATCH (p:PotonganDokumen) WITH count(p) AS total, "
                    "min(size(coalesce(p.isi, ''))) AS min_len, "
                    "max(size(coalesce(p.isi, ''))) AS max_len, "
                    "avg(size(coalesce(p.isi, ''))) AS avg_len "
                    "RETURN total, min_len, max_len, avg_len")[0:1]

                integ["chunks_short_lt_100"] = q(
                    "int_chunk_short",
                    "MATCH (p:PotonganDokumen) WHERE size(coalesce(p.isi, '')) < 100 "
                    "RETURN count(p) AS count")[0:1]

                integ["chunks_long_gt_5000"] = q(
                    "int_chunk_long",
                    "MATCH (p:PotonganDokumen) WHERE size(coalesce(p.isi, '')) > 5000 "
                    "RETURN count(p) AS count")[0:1]

                # --- 7. Embedding yang sudah ada ---
                integ["chunks_with_embedding"] = q(
                    "int_embedding_present",
                    "MATCH (p:PotonganDokumen) WHERE p.embedding IS NOT NULL "
                    "RETURN count(p) AS count, head(collect(distinct size(p.embedding))) AS sample_dim")[0:1]

                # --- 8. Pertanyaan evaluasi ---
                f["question_counts"] = q(
                    "questions",
                    "MATCH (q:Pertanyaan) RETURN count(q) AS total")[0:1]
                f["question_counts_by_type"] = q(
                    "questions_by_type",
                    "MATCH (q:Pertanyaan) RETURN q.jenis_pertanyaan AS jenis, count(*) AS count "
                    "ORDER BY count DESC")

    except Exception as exc:  # noqa: BLE001
        report["status"] = "error"
        report["errors"].append(f"{type(exc).__name__}: {exc}")

    _write(report, args.out)
    print(f"STATUS: {report['status']} — laporan tersimpan di {args.out}")
    if report["errors"]:
        print("Errors tercatat:", len(report["errors"]))
    return 0 if report["status"] == "connected" else 1


def _write(report: dict, out_path: str) -> None:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
