"""Graph detail API — GET /api/v1/graph/node/{node_id} (PRD 14.3).

Mengembalikan detail node yang aman + relasi terbatas di sekitarnya.
Semua data berasal dari query Neo4j nyata (parameterized, berbatas,
tanpa properti internal seperti embedding).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request

from ..schemas.chat import GraphEdgeOut, GraphNodeOut

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["graph"])

MAX_NEIGHBORS = 30

# Properti aman untuk ditampilkan (tanpa embedding/properti internal).
_SAFE_KEYS = (
    "nama", "deskripsi", "judul", "url", "url_sumber", "jenis",
    "nomor_urutan", "id_dokumen", "istilah", "singkatan",
)

_NODE_CYPHER = """
MATCH (n) WHERE n.id_node = $id
RETURN labels(n) AS labels, properties(n) AS props
"""

_NEIGHBOR_CYPHER = """
MATCH (n)-[r]-(m) WHERE n.id_node = $id
WITH r, m ORDER BY type(r), m.id_node LIMIT $limit
RETURN type(r) AS type, r.id_relasi AS rel_id,
       startNode(r).id_node AS source, endNode(r).id_node AS target,
       m.id_node AS other_id, labels(m)[0] AS other_label,
       m.nama AS other_name
"""


@router.get("/graph/node/{node_id}")
def node_detail(node_id: str, request: Request) -> dict:
    conn = request.app.state.neo4j

    rows = conn.run_read(_NODE_CYPHER, {"id": node_id})
    if not rows:
        raise HTTPException(
            status_code=404,
            detail={"code": "NODE_NOT_FOUND",
                    "message": f"Node '{node_id}' tidak ditemukan."})

    labels = rows[0]["labels"] or []
    props = {
        k: v for k, v in (rows[0]["props"] or {}).items()
        if k in _SAFE_KEYS and v is not None
    }

    neighbors = conn.run_read(_NEIGHBOR_CYPHER,
                              {"id": node_id, "limit": MAX_NEIGHBORS})

    relations: list[dict] = []
    seen: set[str] = set()
    for r in neighbors:
        rel_id = r.get("rel_id")
        key = rel_id or f"{r['source']}|{r['type']}|{r['target']}"
        if key in seen:
            continue
        seen.add(key)
        relations.append({
            "id": rel_id,                      # None bila DB tak punya id_relasi
            "type": r["type"],
            "source": r["source"],
            "target": r["target"],
            "other": {
                "id": r["other_id"],
                "label": r["other_label"],
                "name": r["other_name"],
            },
        })

    return {
        "id": node_id,
        "labels": labels,
        "properties": props,
        "relations": relations,
        "truncated": len(relations) >= MAX_NEIGHBORS,
    }
