"""Graph serializer (PRD 11.4): mengubah hasil retrieval GraphResult menjadi
payload Cytoscape.js.

Jaminan integritas:
- HANYA node/edge yang berasal dari query Neo4j nyata (tidak ada fabrikasi).
- Properties = yang benar-benar ada pada node tersebut (dari GraphNode.properties).
- Semua endpoint edge dijamin ada dalam daftar node (dibersihkan konsisten).
"""

from __future__ import annotations

from ..retrieval.graph_retriever import GraphResult
from ..schemas.chat import GraphEdgeOut, GraphNodeOut, GraphPayload


def serialize_graph(result: GraphResult) -> GraphPayload:
    nodes: list[GraphNodeOut] = []
    seen: set[str] = set()

    for n in result.nodes:
        if n.id in seen:
            continue
        seen.add(n.id)
        # Hanya properti yang memang dibawa hasil query nyata (tidak mengarang).
        props: dict = {}
        if n.description:
            props["deskripsi"] = n.description
        nodes.append(GraphNodeOut(
            id=n.id,
            label=n.label or "",
            name=n.name,
            properties=props,
        ))

    node_ids = {n.id for n in nodes}
    edges: list[GraphEdgeOut] = []
    edge_ids: set[str] = set()
    for e in result.edges:
        if e.id in edge_ids:
            continue
        if e.source not in node_ids or e.target not in node_ids:
            # Jangan tampilkan edge dengan endpoint tak dikenal (konsistensi).
            continue
        edge_ids.add(e.id)
        edges.append(GraphEdgeOut(id=e.id, source=e.source,
                                  target=e.target, type=e.type))

    return GraphPayload(nodes=nodes, edges=edges)
