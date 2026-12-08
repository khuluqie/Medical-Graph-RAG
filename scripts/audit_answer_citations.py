"""Audit read-only: scan jawaban LLM untuk referensi yang mungkin dikarang.

- Ekstrak `REL_*`, `*_C*` (chunk), dan URL dari teks jawaban.
- Verifikasi existence REL terhadap Neo4j (read-only) dan URL/chunk terhadap CSV.
- Juga menghitung distribusi skor entity resolver (seed noise).

Dijalankan: python scripts/audit_answer_citations.py
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import dotenv  # noqa: E402
from neo4j import GraphDatabase  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
dotenv.load_dotenv(ROOT / ".env")

REL_RE = re.compile(r"\bREL_\d{6}\b")
CHUNK_RE = re.compile(r"\b[A-Z]+_[a-z0-9_]+_C\d+\b")
URL_RE = re.compile(r"https?://[^\s\)\]\},;\"']+")

rows = [json.loads(l) for l in
        (ROOT / "reports/evaluation_llm_full/results.jsonl")
        .read_text(encoding="utf-8").splitlines() if l.strip()]
answered = [r for r in rows if r.get("answer")]

driver = GraphDatabase.driver(
    os.environ["NEO4J_URI"],
    auth=(os.environ.get("NEO4J_USERNAME", "neo4j"),
          os.environ["NEO4J_PASSWORD"]))
db = os.environ.get("NEO4J_DATABASE", "neo4j")

known_urls = set()
for r in csv.DictReader(open(ROOT / "data/processed/dokumen.csv",
                             encoding="utf-8")):
    u = (r.get("url_sumber") or "").strip()
    if u:
        known_urls.add(u)

with driver.session(database=db) as s:
    db_rel_ids = {r["id"] for r in s.run(
        "MATCH ()-[r]->() WHERE r.id_relasi IS NOT NULL "
        "RETURN r.id_relasi AS id")}
    db_chunk_ids = {r["id"] for r in s.run(
        "MATCH (c:PotonganDokumen) RETURN c.id_node AS id")}

stats = {
    "answers_scanned": len(answered),
    "answers_with_rel_citation": 0,
    "total_rel_mentions": 0,
    "rel_not_in_db": {},
    "answers_with_chunk_ref": 0,
    "chunk_not_in_db": {},
    "answers_with_url": 0,
    "url_not_in_dataset": {},
    "answers_with_no_reference": 0,
}
examples_bad = []

for r in answered:
    text = r.get("answer") or ""
    rels = REL_RE.findall(text)
    chunks = CHUNK_RE.findall(text)
    urls = URL_RE.findall(text)
    if rels:
        stats["answers_with_rel_citation"] += 1
        stats["total_rel_mentions"] += len(rels)
        for rel in set(rels):
            if rel not in db_rel_ids:
                stats["rel_not_in_db"][rel] = \
                    stats["rel_not_in_db"].get(rel, 0) + 1
                examples_bad.append({"id": r["id"], "kind": "rel", "val": rel})
    if chunks:
        stats["answers_with_chunk_ref"] += 1
        for c in set(chunks):
            if c not in db_chunk_ids:
                stats["chunk_not_in_db"][c] = \
                    stats["chunk_not_in_db"].get(c, 0) + 1
                examples_bad.append({"id": r["id"], "kind": "chunk", "val": c})
    if urls:
        stats["answers_with_url"] += 1
        for u in set(urls):
            # URL boleh dari domain manapun asal berasal dari evidence;
            # di sini dicek dulu ke dataset.
            if u not in known_urls and not any(
                    u.startswith(k) or k.startswith(u) for k in known_urls):
                stats["url_not_in_dataset"][u] = \
                    stats["url_not_in_dataset"].get(u, 0) + 1
    if not rels and not chunks and not urls:
        stats["answers_with_no_reference"] += 1

# --- distribusi skor entity resolver --------------------------------------
from app.config import get_settings  # noqa: E402
from app.database.neo4j_connection import Neo4jConnection  # noqa: E402
from app.retrieval.entity_resolver import EntityResolver  # noqa: E402

resolver = EntityResolver.__new__(EntityResolver)
resolver._conn = Neo4jConnection(get_settings())
resolver._settings = get_settings()

pq = list(csv.DictReader(open(ROOT / "data/processed/pertanyaan.csv",
                              encoding="utf-8")))
score_hist: dict[str, int] = {}
per_q_seed_counts = []
for r in pq[:60]:  # sampel60 cukup untuk distribusi
    ms = resolver.resolve(r["teks_pertanyaan"])
    per_q_seed_counts.append(len(ms))
    for m in ms:
        key = f"{m.score:.1f}"
        score_hist[key] = score_hist.get(key, 0) + 1
resolver._conn.close()
driver.close()

stats["seed_score_distribution_sample60"] = dict(sorted(score_hist.items()))
stats["mean_seeds_sample60"] = sum(per_q_seed_counts) / len(per_q_seed_counts)
stats["bad_reference_examples"] = examples_bad[:10]

print(json.dumps(stats, ensure_ascii=False, indent=2))
