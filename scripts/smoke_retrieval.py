"""Smoke test Fase 4 — graph retrieval terhadap database nyata (read-only).

Jalankan: python scripts/smoke_retrieval.py "demam berdarah"
Membuktikan: entity resolution → BFS berbatas → evidence chunk, semuanya
berasal dari query Neo4j nyata.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import get_settings  # noqa: E402
from app.database.neo4j_connection import Neo4jConnection  # noqa: E402
from app.retrieval.entity_resolver import EntityResolver  # noqa: E402
from app.retrieval.evidence_fetcher import EvidenceFetcher  # noqa: E402
from app.retrieval.graph_retriever import GraphRetriever  # noqa: E402


def main() -> int:
    question = sys.argv[1] if len(sys.argv) > 1 else "Apa gejala demam berdarah?"
    settings = get_settings()
    conn = Neo4jConnection(settings)
    try:
        health = conn.health()
        print(f"neo4j health: {health}")
        if health != "connected":
            return 1

        resolver = EntityResolver(conn, settings)
        matches = resolver.resolve(question)
        print(f"\nQ: {question}")
        print(f"entities ({len(matches)}):")
        for m in matches[:8]:
            print(f"  - [{m.label}] {m.name} (id={m.id}, score={m.score}, term={m.matched_term!r})")

        seeds = [m.id for m in matches]
        graph = GraphRetriever(conn, settings).retrieve(seeds)
        print(f"\ngraph: nodes={len(graph.nodes)} edges={len(graph.edges)} "
              f"hops={graph.hops_run} truncated={graph.truncated}")
        for e in graph.edges[:10]:
            src = next((n.name for n in graph.nodes if n.id == e.source), e.source)
            tgt = next((n.name for n in graph.nodes if n.id == e.target), e.target)
            print(f"  {src} -[{e.type}]-> {tgt}  ({e.id})")

        evidence = EvidenceFetcher(conn, settings).fetch(
            [m.id for m in matches], limit=5)
        print(f"\nevidence chunks ({len(evidence.chunks)}):")
        for c in evidence.chunks:
            print(f"  - {c.chunk_id} via {c.matched_via} | doc={c.document_id} "
                  f"| title={c.title!r} | text[:80]={c.text[:80]!r}")

        # Integritas payload: semua id berasal dari database.
        node_ids_db = {r["id"] for r in conn.run_read(
            "MATCH (n) WHERE n.id_node IN $ids RETURN n.id_node AS id",
            {"ids": [n.id for n in graph.nodes]})}
        assert {n.id for n in graph.nodes} <= node_ids_db, "node graph tidak ada di DB!"
        print("\nINTEGRITY OK: semua node graph terkonfirmasi ada di database.")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
