"""Question processing (PRD 9.2): pertanyaan asli dipertahankan untuk audit,
entitas diekstrak dari Neo4j (fallback berbasis pencocokan nama — bukan LLM),
intent terdeteksi secara leksikal sederhana.

Output: `ProcessedQuery` (kontrak internal; lihat docs/architecture.md).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..config import Settings
from ..database.neo4j_connection import Neo4jConnection
from ..retrieval.entity_resolver import EntityMatch, EntityResolver

# Intent → kata kunci (Bahasa Indonesia + Inggris umum pada data).
INTENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "symptoms": ("gejala", "manifestasi", "tanda dan gejala", "symptom", "signs"),
    "treatment": ("obat", "pengobatan", "terapi", "penanganan", "dios",
                  "treatment", "therapy", "medication"),
    "complications": ("komplikasi", "complication"),
    "risk_factors": ("faktor risiko", "pemicu", "risiko", "risk factor"),
    "diagnosis": ("diagnosis", "diagnosa", "pemeriksaan", "tes", "deteksi",
                  "diagnosis", "test", "examination"),
    "prevention": ("pencegahan", "mencegah", "cegah", "prevention", "prevent"),
    "causes": ("penyebab", "disebabkan", "akibat", "cause", "caused by"),
}

DEFAULT_INTENT = "general"
LANG_ID_HINTS = ("apa", "bagaimana", "mengapa", "siapa", "kenapa", "untuk",
                 "dengan", "penyakit", "gejala", "obat")
LANG_EN_HINTS = ("what", "how", "why", "which", "symptom", "treatment", "disease")

_SENTENCE_SPLIT = re.compile(r"[?!\n]+")
_NON_WORDS = re.compile(r"[^\w\s\-']")


@dataclass
class ProcessedQuery:
    original_question: str
    normalized_question: str
    entities: list[EntityMatch] = field(default_factory=list)
    intent: str = DEFAULT_INTENT
    language: str = "id"

    @property
    def entity_ids(self) -> list[str]:
        return [e.id for e in self.entities]


def normalize_question(text: str) -> str:
    """Normalisasi ringan tanpa mengubah maksud: rapikan spasi/tanda baca."""
    cleaned = _NON_WORDS.sub(" ", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or (text or "").strip()


def detect_intent(text: str) -> str:
    low = (text or "").lower()
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(k in low for k in keywords):
            return intent
    return DEFAULT_INTENT


def detect_language(text: str) -> str:
    low = f" {(text or '').lower()} "
    id_score = sum(1 for h in LANG_ID_HINTS if h in low)
    en_score = sum(1 for h in LANG_EN_HINTS if h in low)
    return "en" if en_score > id_score else "id"


def first_sentence(text: str) -> str:
    parts = _SENTENCE_SPLIT.split(text or "", maxsplit=1)
    return (parts[0] if parts else "").strip() or (text or "").strip()


class QueryProcessor:
    def __init__(self, resolver: EntityResolver, settings: Settings) -> None:
        self._resolver = resolver
        self._settings = settings

    def process(self, question: str) -> ProcessedQuery:
        original = question or ""
        normalized = normalize_question(original)
        intent = detect_intent(original)
        language = detect_language(original)
        # Kandidat entitas dari teks yang dirapikan; resolver mencocokkan
        # ke node Neo4j (bukan mengarang nama).
        entities = self._resolver.resolve(normalized or original)
        return ProcessedQuery(
            original_question=original,
            normalized_question=normalized or original,
            entities=entities,
            intent=intent,
            language=language,
        )


def query_to_dict(q: ProcessedQuery) -> dict:
    """Serialisasi untuk audit/log (tanpa data sensitif)."""
    return {
        "original_question": q.original_question,
        "normalized_question": q.normalized_question,
        "intent": q.intent,
        "language": q.language,
        "entities": [
            {"name": e.name, "label": e.label, "node_id": e.id, "score": e.score}
            for e in q.entities
        ],
    }
