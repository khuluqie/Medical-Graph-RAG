"""Perbandingan read-only: baris relations.csv vs relationship aktual di Neo4j.

Tujuan: menjelaskan selisih (CSV 4020 vs DB 3911) secara faktual tanpa
mengubah apapun di database.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

CSV_PATH = ROOT / "data" / "processed" / "relations.csv"


def main() -> int:
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as fh:
        csv_rows = list(csv.DictReader(fh))
    csv_by_id = {r["id_relasi"]: r for r in csv_rows}

    driver = GraphDatabase.driver(
        os.environ["NEO4J_URI"],
        auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
    )
    try:
        with driver.session(database=os.environ.get("NEO4J_DATABASE", "neo4j")) as s:
            db_rows = [dict(r) for r in s.run(
                "MATCH ()-[r]->() RETURN r.id_relasi AS id_relasi, type(r) AS type, "
                "startNode(r).id_node AS src, endNode(r).id_node AS tgt")]
    finally:
        driver.close()

    db_ids = {r["id_relasi"] for r in db_rows if r["id_relasi"]}
    csv_ids = set(csv_by_id)
    missing_in_db = sorted(csv_ids - db_ids)
    extra_in_db = sorted(db_ids - csv_ids)

    print(f"CSV rows        : {len(csv_rows)}")
    print(f"DB relationships: {len(db_rows)}")
    print(f"Missing in DB   : {len(missing_in_db)}")
    print(f"Extra in DB     : {len(extra_in_db)}")

    missing_rows = [csv_by_id[i] for i in missing_in_db]
    print("Missing per type:", dict(Counter(r["jenis_relasi"] for r in missing_rows)))

    # Apakah endpoint (node) dari relasi yang hilang ada di DB?
    node_ids_needed = set()
    for r in missing_rows:
        node_ids_needed.add(r["id_sumber"])
        node_ids_needed.add(r["id_target"])
    driver = GraphDatabase.driver(
        os.environ["NEO4J_URI"],
        auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
    )
    try:
        with driver.session(database=os.environ.get("NEO4J_DATABASE", "neo4j")) as s:
            present = {rec["id"] for rec in s.run(
                "MATCH (n) WHERE n.id_node IN $ids RETURN n.id_node AS id",
                ids=sorted(node_ids_needed))}
    finally:
        driver.close()
    absent = sorted(node_ids_needed - present)
    print(f"Endpoint nodes needed: {len(node_ids_needed)}, absent in DB: {len(absent)}")
    if absent:
        print("Absent node ids (sample):", absent[:10])

    print("Sample missing relations:")
    for r in missing_rows[:5]:
        print(" ", json.dumps(r, ensure_ascii=False))

    out = ROOT / "reports" / "discovery_relations_diff.json"
    out.write_text(json.dumps(
        {
            "csv_rows": len(csv_rows),
            "db_relationships": len(db_rows),
            "missing_in_db": len(missing_in_db),
            "extra_in_db": len(extra_in_db),
            "missing_per_type": dict(Counter(r["jenis_relasi"] for r in missing_rows)),
            "missing_endpoint_nodes_absent_in_db": absent,
            "missing_sample": missing_rows[:20],
            "extra_in_db_sample": extra_in_db[:20],
        }, indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"Saved: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
