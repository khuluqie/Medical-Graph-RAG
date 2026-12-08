"""Skema API Pydantic — kontrak PRD bagian 14."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatOptions(BaseModel):
    graph_enabled: bool = True
    vector_enabled: bool = True


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None
    options: ChatOptions = Field(default_factory=ChatOptions)


class Source(BaseModel):
    chunk_id: str
    document_id: str | None = None
    title: str | None = None
    url: str | None = None
    excerpt: str
    score: float | None = None
    origin: str | None = None          # graph|vector|both
    evidence_id: str | None = None     # id stabil E1.. untuk sitasi LLM


class GraphNodeOut(BaseModel):
    id: str
    label: str
    name: str | None = None
    properties: dict = Field(default_factory=dict)


class GraphEdgeOut(BaseModel):
    id: str
    source: str
    target: str
    type: str


class GraphPayload(BaseModel):
    nodes: list[GraphNodeOut] = Field(default_factory=list)
    edges: list[GraphEdgeOut] = Field(default_factory=list)


class Timings(BaseModel):
    query_understanding_ms: int = 0
    graph_retrieval_ms: int = 0
    vector_retrieval_ms: int = 0
    generation_ms: int = 0
    total_ms: int = 0


class ChatResponse(BaseModel):
    request_id: str
    conversation_id: str
    answer: str
    retrieval_status: str              # hybrid|graph_only|vector_only|no_evidence
    insufficient_evidence: bool = False
    disclaimer: str | None = None
    # Model yang BENAR-BENAR menghasilkan jawaban (null bila fallback);
    # memungkinkan verifikasi konfigurasi tanpa membuka .env.
    model: str | None = None
    # evidence id (E1..) yang dikutip jawaban — subset dari sources.
    cited_evidence_ids: list[str] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    graph: GraphPayload = Field(default_factory=GraphPayload)
    timings: Timings = Field(default_factory=Timings)
    warnings: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    services: dict


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorBody
