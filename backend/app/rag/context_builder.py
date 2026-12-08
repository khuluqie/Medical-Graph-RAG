"""Context builder (PRD 9.5 langkah 6–7): menyusun evidence ber-ID stabil
untuk prompt LLM dengan batas token.

- ID stabil: E1, E2, ... sesuai urutan fusion (deterministik).
- Skor: hanya skor vektor aktual; graph tanpa skor (None).
- Estimasi token kasar: jumlah karakter / 4 (cukup untuk budgeting).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from ..config import Settings
from ..retrieval.hybrid_retriever import FusedChunk, RetrievalOutcome

logger = logging.getLogger(__name__)

CHARS_PER_TOKEN = 4  # estimasi konservatif untuk budgeting
DEFAULT_CONTEXT_TOKENS = 3000


@dataclass(frozen=True)
class ContextItem:
    evidence_id: str            # "E1", "E2", ...
    chunk_id: str
    document_id: str
    title: str | None
    url: str | None
    excerpt: str                # kutipan apa adanya (tidak diubah)
    origin: str                 # graph|vector|both
    score: float | None
    matched_via: str | None = None

    @property
    def tokens(self) -> int:
        return max(1, len(self.excerpt) // CHARS_PER_TOKEN)


@dataclass
class BuiltContext:
    items: list[ContextItem] = field(default_factory=list)
    graph_facts: list[str] = field(default_factory=list)
    truncated: bool = False
    used_tokens: int = 0

    @property
    def evidence_ids(self) -> list[str]:
        return [i.evidence_id for i in self.items]


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // CHARS_PER_TOKEN)


class ContextBuilder:
    def __init__(self, settings: Settings) -> None:
        self._max_tokens = getattr(settings, "context_max_tokens",
                                   DEFAULT_CONTEXT_TOKENS) or DEFAULT_CONTEXT_TOKENS

    def build(self, outcome: RetrievalOutcome) -> BuiltContext:
        ctx = BuiltContext()

        # Fakta graph (nama aktual dari node retrieval) — untuk prompt.
        node_names = {n.id: (n.name or n.id) for n in outcome.graph.nodes}
        for e in outcome.graph.edges[:40]:
            src = node_names.get(e.source, e.source)
            tgt = node_names.get(e.target, e.target)
            ctx.graph_facts.append(f"{src} -[{e.type}]-> {tgt} ({e.id})")

        budget = self._max_tokens
        used = 0
        used += sum(_estimate_tokens(f) for f in ctx.graph_facts)
        for idx, chunk in enumerate(outcome.chunks, start=1):
            item = self._to_item(idx, chunk)
            cost = item.tokens
            if used + cost > budget:
                ctx.truncated = True
                break
            used += cost
            ctx.items.append(item)
            used += cost  # (dihitung ganda? tidak — lihat di bawah)

        # koreksi: item.tokens sudah dihitung sebagai cost
        used = sum(_estimate_tokens(f) for f in ctx.graph_facts) + \
            sum(i.tokens for i in ctx.items)
        ctx.used_tokens = used
        if not ctx.items:
            ctx.truncated = ctx.truncated or bool(outcome.chunks)
        return ctx

    @staticmethod
    def _to_item(idx: int, chunk: FusedChunk) -> ContextItem:
        return ContextItem(
            evidence_id=f"E{idx}",
            chunk_id=chunk.chunk_id,
            document_id=chunk.document_id,
            title=chunk.title,
            url=chunk.url,
            excerpt=chunk.text,          # kutipan asli, tidak diubah
            origin=chunk.origin,
            score=chunk.score,
            matched_via=chunk.matched_via,
        )
