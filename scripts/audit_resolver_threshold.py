"""Ukur pengaruh ambang skor entity resolver terhadap GT (read-only).

Untuk tiap ambang: hit@1 entitas GT, recall GT, jumlah seed rata-rata.
Menjawab: apakah menaikkan ambang (mis. 0.8) memangkas seed TANPA
kehilangan hit — sebelum keputusan perubahan kode.

Dijalankan: python scripts/audit_resolver_threshold.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import get_settings  # noqa: E402
from app.database.neo4j_connection import Neo4jConnection  # noqa: E402
from app.retrieval.entity_resolver import EntityResolver  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

resolver = EntityResolver.__new__(EntityResolver)
resolver._conn = Neo4jConnection(get_settings())
resolver._settings = get_settings()

rows = list(csv.DictReader(open(ROOT / "data/processed/pertanyaan.csv",
                                encoding="utf-8")))
THRESHOLDS = [0.0, 0.6, 0.8, 0.9, 1.0]
stats = {t: {"hits": 0, "recall_sum": 0.0, "n": 0, "seeds": 0}
         for t in THRESHOLDS}
zero_hit = {t: [] for t in THRESHOLDS}

try:
    for r in rows:
        gt = {t.strip() for t in
              (r.get("entitas_target") or "").split(";") if t.strip()}
        if not gt:
            continue
        matches = resolver.resolve(r["teks_pertanyaan"])
        for t in THRESHOLDS:
            kept = [m for m in matches if m.score >= t]
            ids = {m.id for m in kept}
            inter = ids & gt
            s = stats[t]
            s["n"] += 1
            s["seeds"] += len(kept)
            if inter:
                s["hits"] += 1
            else:
                if len(zero_hit[t]) < 5:
                    zero_hit[t].append(r["id_pertanyaan"])
            s["recall_sum"] += len(inter) / len(gt)
finally:
    resolver._conn.close()

out = {}
for t in THRESHOLDS:
    s = stats[t]
    out[str(t)] = {
        "questions": s["n"],
        "hit_at_1": s["hits"] / s["n"] if s["n"] else None,
        "mean_recall": s["recall_sum"] / s["n"] if s["n"] else None,
        "mean_seeds": s["seeds"] / s["n"] if s["n"] else None,
        "zero_hit_examples": zero_hit[t],
    }
print(json.dumps(out, ensure_ascii=False, indent=2))
