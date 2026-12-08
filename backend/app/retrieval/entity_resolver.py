"""Resolusi entitas dari teks pertanyaan → node graph aktual.

Semua query memakai parameter ($terms, $max_results) — tanpa interpolasi teks
pengguna ke Cypher. Hasil SELALU berasal dari Neo4j; tidak ada entitas karangan.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from ..config import Settings
from ..database.neo4j_connection import Neo4jConnection

logger = logging.getLogger(__name__)

# Kata umum pertanyaan Bahasa Indonesia yang bukan entitas medis.
STOPWORDS = frozenset({
    "apa", "siapa", "mana", "kapan", "bagaimana", "kenapa", "mengapa", "apakah",
    "adakah", "akah", "yang", "dan", "atau", "untuk", "pada", "dengan", "dari",
    "ke", "di", "adalah", "dapat", "bisa", "akan", "tidak", "belum", "ada",
    "itu", "ini", "saya", "kamu", "anda", "kami", "kita", "mereka", "silakan",
    "tolong", "jelaskan", "sebutkan", "daftar", "bukan", "lalu", "serta",
    "maupun", "oleh", "karena", "jika", "bila", "sampai", "sejak", "tentang",
    "terkait", "mengenai", "setelah", "sebelum", "oleh karena", "yaitu",
    "adanya", "tersebut", "berikut", "mengapa", "seberapa", "berapa",
    "kenakan", "pakai", "gunakan", "menurut", "hingga", "antara", "lain",
    "suatu", "berupa", "melalui", "secara", "saja", "kah", "pun", "juga",
})

TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z\-']{1,}")
MAX_TERMS = 12
PER_TERM_LIMIT = 6
MAX_RESULTS = 30
MIN_TERM_LEN = 3


@dataclass(frozen=True)
class EntityMatch:
    id: str
    label: str
    name: str
    description: str | None
    score: float
    matched_term: str


# Query statis terparameterisasi; label non-pengetahuan dikecualikan agar
# seed graph berupa entitas (bukan dokumen/ chunk/ pertanyaan).
#
# Ranking: skor kecocokan (exact > starts-with > contains) LALU spesifisitas
# istilah (istilah lebih panjang = lebih spesifik, mis. "arteri koroner"
# mengalahkan "penyakit") sehingga nama entitas panjang tidak terlempar keluar
# dari batas hasil.
_RESOLVE_CYPHER = """
UNWIND $terms AS term
MATCH (n)
WHERE (toLower(coalesce(n.nama, '')) CONTAINS term
       OR toLower(coalesce(n.nama_inggris, '')) CONTAINS term)
  AND NOT n:DokumenMedis AND NOT n:PotonganDokumen AND NOT n:Pertanyaan
WITH n, term,
     CASE
       WHEN toLower(coalesce(n.nama, '')) = term THEN 1.0
       WHEN toLower(coalesce(n.nama, '')) STARTS WITH term THEN 0.8
       ELSE 0.6
     END AS term_score
WITH n, term, term_score, size(term) AS term_len
ORDER BY n, term_len DESC, term_score DESC
WITH n, max(term_score) AS score, max(term_len) AS term_len,
     head(collect(term)) AS matched_term
ORDER BY score DESC, term_len DESC, size(coalesce(n.nama, ''))
RETURN n.id_node AS id, labels(n)[0] AS label, n.nama AS name,
       n.deskripsi AS description, score, matched_term
LIMIT $max_results
"""


def extract_terms(text: str) -> list[str]:
    """Kandidat istilah: unigram + bigram, tanpa stopwords, unik, terbatas."""
    tokens = [
        t.lower().replace("'", "")
        for t in TOKEN_RE.findall(text or "")
        if t.lower() not in STOPWORDS and len(t) >= MIN_TERM_LEN
    ]
    terms: list[str] = []
    # Bigram dulu (nama medis sering multi-kata: "demam berdarah").
    for i in range(len(tokens) - 1):
        terms.append(f"{tokens[i]} {tokens[i + 1]}")
    terms.extend(tokens)
    seen: set[str] = set()
    ordered: list[str] = []
    for t in terms:
        if t not in seen:
            seen.add(t)
            ordered.append(t)
    return ordered[:MAX_TERMS]


class EntityResolver:
    def __init__(self, conn: Neo4jConnection, settings: Settings) -> None:
        self._conn = conn
        self._settings = settings

    def resolve(self, text: str, max_results: int = MAX_RESULTS) -> list[EntityMatch]:
        terms = extract_terms(text)
        if not terms:
            return []
        try:
            rows = self._conn.run_read(
                _RESOLVE_CYPHER,
                {"terms": terms, "max_results": max_results},
            )
        except Exception:  # noqa: BLE001
            logger.exception("Entity resolution gagal")
            raise
        matches: list[EntityMatch] = []
        seen_ids: set[str] = set()
        for r in rows:
            nid = r.get("id")
            if not nid or nid in seen_ids:
                continue
            seen_ids.add(nid)
            matches.append(
                EntityMatch(
                    id=nid,
                    label=r.get("label") or "",
                    name=r.get("name") or "",
                    description=r.get("description"),
                    score=float(r.get("score") or 0.0),
                    matched_term=r.get("matched_term") or "",
                )
            )
        # Ambang skor (audit M7): buang kandidat "contains"-murni yang terlalu
        # generik. Default 0.8 = dipilih dari pengukuran terhadap GT
        # (scripts/audit_resolver_threshold.py): hit tidak turun, seed −40%.
        min_score = float(getattr(self._settings, "entity_min_score", 0.0)
                          or 0.0)
        if min_score > 0:
            matches = [m for m in matches if m.score >= min_score]
        return matches
