"""Graph retrieval — BFS berbasis hop dengan batas ketat (PRD 9.3).

- Semua query terparameterisasi; batas: GRAPH_MAX_HOPS, GRAPH_MAX_NODES,
  GRAPH_MAX_EDGES, GRAPH_QUERY_TIMEOUT_SECONDS (via Neo4j.Query timeout).
- Node graph = entitas pengetahuan saja (dokumen/chunk/pertanyaan dikecualikan;
  chunk diambil lewat EvidenceFetcher).
- Hasil SELALU berasal dari query Neo4j — tidak ada node/edge karangan.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from ..config import Settings
from ..database.neo4j_connection import Neo4jConnection

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GraphNode:
    id: str
    label: str
    name: str | None = None
    description: str | None = None


@dataclass(frozen=True)
class GraphEdge:
    id: str          # id_relasi aktual dari database
    source: str
    target: str
    type: str


@dataclass
class GraphResult:
    nodes: list[GraphNode] = field(default_factory=list)
    edges: list[GraphEdge] = field(default_factory=list)
    seed_ids: list[str] = field(default_factory=list)
    hops_run: int = 0
    truncated: bool = False

    @property
    def node_ids(self) -> list[str]:
        return [n.id for n in self.nodes]


# BFS satu hop: diperluas dari $ids, dibatasi $batch baris (relasi).
# UNWIND range + ORDER BY idx: baris diurutkan menurut POSISI seed dalam
# $ids (urutan prioritas resolver — skor tertinggi dulu), BUKAN alfabetis
# string id. Tanpa ini, seed prioritas terlempar keluar LIMIT saat jumlah
# seed besar (bug PERTANYAAN_009: seed benar tapi relasinya tak terambil).
_HOP_CYPHER = """
UNWIND range(0, size($ids) - 1) AS idx
MATCH (a) WHERE a.id_node = $ids[idx]
MATCH (a)-[r]-(m)
WHERE NOT m:DokumenMedis AND NOT m:PotonganDokumen AND NOT m:Pertanyaan
WITH r, m, idx
ORDER BY idx
LIMIT $batch
RETURN DISTINCT startNode(r).id_node AS src, endNode(r).id_node AS tgt,
       type(r) AS type, coalesce(r.id_relasi, '') AS rel_id,
       m.id_node AS new_id, labels(m)[0] AS new_label,
       m.nama AS new_name, m.deskripsi AS new_desc
"""

_NODE_DETAIL_CYPHER = """
MATCH (n) WHERE n.id_node IN $ids
RETURN n.id_node AS id, labels(n)[0] AS label, n.nama AS name,
       n.deskripsi AS description
"""


class GraphRetriever:
    def __init__(self, conn: Neo4jConnection, settings: Settings) -> None:
        self._conn = conn
        self._settings = settings

    def retrieve(self, seed_ids: list[str]) -> GraphResult:
        max_nodes = self._settings.graph_max_nodes
        max_edges = self._settings.graph_max_edges
        max_hops = self._settings.graph_max_hops

        result = GraphResult()
        seeds = [s for s in dict.fromkeys(seed_ids) if s][:max_nodes]
        result.seed_ids = seeds
        if not seeds:
            return result

        nodes: dict[str, GraphNode] = {}
        edges: dict[str, GraphEdge] = {}
        frontier = list(seeds)
        visited = set(seeds)

        for hop in range(1, max_hops + 1):
            if len(edges) >= max_edges or len(nodes) + len(frontier) >= max_nodes:
                result.truncated = True
                break
            remaining_edges = max_edges - len(edges)
            remaining_nodes = max_nodes - len(nodes)
            batch = min(remaining_edges, remaining_nodes)
            try:
                rows = self._conn.run_read(
                    _HOP_CYPHER,
                    {"ids": frontier, "batch": batch},
                )
            except Exception:  # noqa: BLE001
                logger.exception("Graph retrieval hop %s gagal", hop)
                raise

            if len(rows) >= batch:
                result.truncated = True

            new_frontier: list[str] = []
            for r in rows:
                rel_id = r.get("rel_id") or ""
                src, tgt = r.get("src"), r.get("tgt")
                if not rel_id or not src or not tgt:
                    # Relasi tanpa id_relasi / endpoint tidak valid: lewati
                    # (jangan membuat id karangan).
                    result.truncated = True
                    continue
                if rel_id not in edges:
                    if len(edges) >= max_edges:
                        result.truncated = True
                        break
                    edges[rel_id] = GraphEdge(id=rel_id, source=src, target=tgt,
                                              type=r.get("type") or "")
                for nid, lbl, nm, desc in (
                    (src, None, None, None),
                    (tgt, r.get("new_label"), r.get("new_name"), r.get("new_desc")),
                ):
                    if nid in nodes:
                        continue
                    if len(nodes) >= max_nodes:
                        result.truncated = True
                        break
                    nodes[nid] = GraphNode(
                        id=nid, label=lbl or "", name=nm, description=desc)
                nid_new = r.get("new_id")
                if nid_new and nid_new not in visited and len(nodes) < max_nodes:
                    visited.add(nid_new)
                    new_frontier.append(nid_new)

            result.hops_run = hop
            if not new_frontier:
                break
            frontier = new_frontier

        # Detail lengkap: seed DIDAHULUKAN agar tidak terpotong saat batas
        # node tercapai (seed = prioritas resolver; bug PERTANYAAN_009/010).
        all_ids = list(dict.fromkeys([*seeds, *nodes.keys()]))[:max_nodes]
        try:
            detail = self._conn.run_read(_NODE_DETAIL_CYPHER, {"ids": all_ids})
        except Exception:  # noqa: BLE001
            logger.exception("Pengambilan detail node graph gagal")
            raise
        for d in detail:
            nid = d.get("id")
            if not nid:
                continue
            nodes[nid] = GraphNode(
                id=nid,
                label=d.get("label") or (nodes[nid].label if nid in nodes else ""),
                name=d.get("name"),
                description=d.get("description"),
            )

        # Urutan hasil: seed dulu, lalu node hasil hop; hormati max_nodes.
        ordered = {nid: nodes[nid]
                   for nid in (*seeds, *nodes.keys()) if nid in nodes}
        result.nodes = list(ordered.values())[:max_nodes]
        result.edges = list(edges.values())
        if len(result.nodes) >= max_nodes or len(result.edges) >= max_edges:
            result.truncated = True
        return result
