"""Chat API — POST /api/v1/chat (PRD bagian 14).

Pipeline: question processing → hybrid retrieval → context builder →
answer generator → serializer graph → response.

Jaminan:
- Jawaban & sources hanya berasal dari evidence yang benar-benar diretrieve.
- Status retrieval jujur (hybrid|graph_only|vector_only|no_evidence).
- Jika LLM tidak dikonfigurasi/gagal: respons jujur, bukan jawaban karangan.
- Tidak ada secret dalam respons apa pun.
"""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import APIRouter, Request

from ..schemas.chat import (
    ChatRequest,
    ChatResponse,
    Source,
    Timings,
)
from ..services import AppServices
from ..visualization.graph_serializer import serialize_graph

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["chat"])


def _services(request: Request) -> AppServices:
    return request.app.state.services


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    services = _services(request)
    request_id = getattr(request.state, "request_id", "") or str(uuid.uuid4())
    conversation_id = payload.conversation_id or str(uuid.uuid4())

    options = payload.options
    outcome = services.hybrid.retrieve(
        payload.message,
        graph_enabled=options.graph_enabled,
        vector_enabled=options.vector_enabled,
    )

    context = services.context_builder.build(outcome)
    graph_payload = serialize_graph(outcome.graph)

    # --- generation -------------------------------------------------------
    answer = None
    generation_error: str | None = None
    gen_ms = 0
    t_gen = time.monotonic()
    try:
        answer = services.answer_generator.generate(
            question=payload.message,
            language=outcome.query.language,
            context=context,
            graph_facts=context.graph_facts,
        )
    except Exception as exc:  # noqa: BLE001 — LLM gagal ≠ bukti karangan
        logger.warning("Generation gagal: %s", type(exc).__name__)
        generation_error = type(exc).__name__
    gen_ms = int((time.monotonic() - t_gen) * 1000)

    warnings = list(outcome.warnings)
    if generation_error:
        warnings.append(
            "LLM tidak dapat dijawab saat ini — menampilkan ringkasan evidence "
            "tanpa jawaban model."
        )
    if answer is not None and answer.unverified_refs:
        # PRD 10.3: rujukan di luar prompt dilaporkan (teks tidak diedit).
        warnings.append(
            "Rujukan berikut dalam jawaban tidak dapat diverifikasi terhadap "
            "evidence prompt: " + ", ".join(answer.unverified_refs[:5])
        )

    if answer is not None:
        answer_text = answer.answer
        insufficient = answer.insufficient_evidence
        disclaimer = answer.disclaimer
        cited_ids = list(answer.evidence_ids)
        model_used = answer.model
    else:
        # Fallback jujur: rangkum evidence tanpa LLM (bukan jawaban karangan).
        if context.items:
            lines = ["Dataset menyediakan evidence berikut untuk pertanyaan ini:"]
            lines += [f"- [{i.evidence_id}] {i.title or i.chunk_id}"
                      for i in context.items[:8]]
            answer_text = "\n".join(lines)
        else:
            answer_text = ("Maaf, dataset tidak menyediakan informasi yang "
                           "memadai untuk menjawab pertanyaan ini.")
        insufficient = not context.items
        disclaimer = None
        cited_ids = []
        model_used = None

    # --- sources: seluruh evidence yang masuk ke prompt (E1..En) ----------
    # (bukan hanya yang dikutip jawaban — kutipan terlihat di
    #  `cited_evidence_ids`).
    sources: list[Source] = []
    for i in context.items:
        sources.append(Source(
            chunk_id=i.chunk_id,
            document_id=i.document_id,
            title=i.title,
            url=i.url,
            excerpt=i.excerpt[:600],
            score=i.score,
            origin=i.origin,
            evidence_id=i.evidence_id,
        ))

    total_ms = sum(outcome.timings.values()) - \
        sum(v for k, v in outcome.timings.items() if k == "total_ms") + gen_ms

    return ChatResponse(
        request_id=request_id,
        conversation_id=conversation_id,
        answer=answer_text,
        retrieval_status=outcome.status,
        insufficient_evidence=insufficient,
        disclaimer=disclaimer,
        model=model_used,
        cited_evidence_ids=cited_ids,
        sources=sources,
        graph=graph_payload,
        timings=Timings(
            query_understanding_ms=outcome.timings.get(
                "query_understanding_ms", 0),
            graph_retrieval_ms=outcome.timings.get("graph_retrieval_ms", 0),
            vector_retrieval_ms=outcome.timings.get("vector_retrieval_ms", 0),
            generation_ms=gen_ms,
            total_ms=total_ms,
        ),
        warnings=warnings,
    )
