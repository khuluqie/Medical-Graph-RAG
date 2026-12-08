"""Verifikasi: apakah 109 relasi yang hilang di DB semuanya memiliki label sumber
yang tidak cocok dengan definisi tipe relasi (MATCH bernala di import)?"""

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

sys.path.insert(0, str(ROOT / "backend"))
from app.database.schema_mapping import RELATION_SPECS  # noqa: E402

EXPECTED_FROM = {s.type: s.from_labels for s in RELATION_SPECS}


def main() -> int:
    diff = json.loads((ROOT / "reports" / "discovery_relations_diff.json").read_text(encoding="utf-8"))
    missing_ids = [r["id_relasi"] for r in diff["missing_sample"]]  # sample20; hitung penuh di bawah

    with open(ROOT / "data" / "processed" / "relations.csv", encoding="utf-8-sig", newline="") as fh:
        csv_rows = {r["id_relasi"]: r for r in csv.DictReader(fh)}

    report = json.loads((ROOT / "reports" / "discovery.json").read_text(encoding="utf-8"))
    db_ids = set()
    # re-hitung penuh: pakai compare output bila ada; kalau tidak, query DB
    driver = GraphDatabase.driver(
        os.environ["NEO4J_URI"],
        auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
    )
    try:
        with driver.session(database=os.environ.get("NEO4J_DATABASE", "neo4j")) as s:
            db_ids = {r["id"] for r in s.run(
                "MATCH ()-[r]->() WHERE r.id_relasi IS NOT NULL RETURN r.id_relasi AS id")}
            missing = sorted(set(csv_rows) - db_ids)
            src_labels = {}
            for rec in s.run(
                "MATCH (n) WHERE n.id_node IN $ids RETURN n.id_node AS id, labels(n) AS lbls",
                    ids=sorted({csv_rows[i]["id_sumber"] for i in missing})):
                src_labels[rec["id"]] = rec["lbls"]
    finally:
        driver.close()

    mismatch = []
    matched = []
    for rid in missing:
        row = csv_rows[rid]
        expected = EXPECTED_FROM.get(row["jenis_relasi"], ())
        actual = src_labels.get(row["id_sumber"], [])
        if expected and not any(l in expected for l in actual):
            mismatch.append({
                "id_relasi": rid, "type": row["jenis_relasi"],
                "expected_source_label": list(expected),
                "actual_source_label": actual,
                "id_sumber": row["id_sumber"], "id_target": row["id_target"],
            })
        else:
            matched.append({"id_relasi": rid, "type": row["jenis_relasi"],
                            "actual_source_label": actual})

    print(f"Missing total: {len(missing)}")
    print(f"Label sumber TIDAK cocok dengan definisi tipe: {len(mismatch)}")
    print(f"Label sumber cocok (perlu penjelasan lain): {len(matched)}")
    print("Breakdown mismatch per type:", dict(Counter(m['type'] for m in mismatch)))
    if matched:
        print("Contoh yang cocok:", json.dumps(matched[:5], ensure_ascii=False))
    print("Contoh mismatch:", json.dumps(mismatch[:3], ensure_ascii=False, indent=1))

    out = ROOT / "reports" / "discovery_relations_label_mismatch.json"
    out.write_text(json.dumps(
        {"missing_total": len(missing), "label_mismatch": len(mismatch),
         "label_match_but_missing": len(matched),
         "mismatch_breakdown": dict(Counter(m["type"] for m in mismatch)),
         "mismatch_sample": mismatch[:30], "matched_sample": matched[:30]},
        indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
