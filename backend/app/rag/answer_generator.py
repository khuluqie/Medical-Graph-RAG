"""Answer generator (PRD 10.2–10.5): system prompt, output JSON tervalidasi,
no-answer behavior, dan panduan darurat — tanpa pernah mengarang evidence.

evidence_ids divalidasi terhadap evidence yang BENAR-BENAR diberikan ke model;
ID asing diabaikan. Model tidak diizinkan menambah URL/node baru.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field

from ..config import Settings
from ..llm.base import LLMProvider

logger = logging.getLogger(__name__)

DEFAULT_DISCLAIMER = (
    "Informasi ini bersifat edukatif dan bukan pengganti konsultasi tenaga medis."
)

# Pola rujukan dalam teks jawaban — dipakai untuk menegakkan PRD 10.3:
# model TIDAK boleh menambah URL/ID relasi yang tidak berasal dari prompt.
_REF_E_RE = re.compile(r"\bE\d+\b")
_REF_REL_RE = re.compile(r"\bREL_\d{6}\b")
_REF_URL_RE = re.compile(r"https?://[^\s\)\]\},;\"']+")

NO_EVIDENCE_TEXT = {
    "id": "Maaf, dataset tidak menyediakan informasi yang memadai untuk "
          "menjawab pertanyaan ini.",
    "en": "Sorry, the dataset does not provide sufficient information to "
          "answer this question.",
}

# Kata kunci darurat (PRD 10.5): beri peringatan tanpa mendiagnosis.
EMERGENCY_KEYWORDS = (
    "darurat", "gawat", "tidak sadar", "pingsan", "kejang", "sesak napas berat",
    "nyeri dada", "serangan jantung", "stroke", "pendarahan hebat", "overdosis",
    "bunuh diri", "emergency", "unconscious", "severe chest pain",
    "trouble breathing", "stroke symptoms",
)
EMERGENCY_NOTE = {
    "id": "Jika ini kondisi darurat atau gejala berat, segera cari bantuan "
          "medis (IGD/112/119) — jangan menunggu jawaban dari aplikasi ini.",
    "en": "If this is an emergency or severe symptoms, seek immediate medical "
          "help — do not wait for an answer from this application.",
}

SYSTEM_PROMPT = """Anda adalah asisten informasi berbasis dataset medis (knowledge graph + dokumen).
Aturan wajib:
1. Jawaban HANYA berdasarkan evidence yang diberikan pada pesan ini.
2. Jangan mengarang fakta, angka, hubungan, obat, diagnosis, atau sumber.
3. Bedakan fakta eksplisit dari evidence dengan interpretasi Anda.
4. Jika evidence tidak cukup, nyatakan bahwa dataset tidak menyediakan informasi yang memadai
   (set insufficient_evidence = true).
5. Jangan memberi diagnosis atau instruksi pengobatan personal; jangan menyebut dosis.
6. Rujuk evidence dengan ID-nya (mis. E1) saat mengutip informasi.
7. Gunakan bahasa yang sama dengan pertanyaan pengguna.
8. Jika sumber berbahasa Inggris, rangkum dalam bahasa pengguna tanpa mengubah makna.
9. Keluarkan HANYA JSON valid tanpa teks lain, dengan skema:
   {"answer": string, "insufficient_evidence": boolean, "evidence_ids": string[],
    "disclaimer": string}
"""

_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


@dataclass
class GeneratedAnswer:
    answer: str
    insufficient_evidence: bool
    evidence_ids: list[str] = field(default_factory=list)
    disclaimer: str = DEFAULT_DISCLAIMER
    origin: str = "llm"          # llm | fallback_no_evidence
    model: str | None = None
    # Rujukan dalam TEKS jawaban yang tidak dapat diverifikasi terhadap
    # prompt (PRD 10.3). Teks jawaban tidak diedit — hanya dilaporkan
    # agar caller dapat memperingatkan pengguna.
    unverified_refs: list[str] = field(default_factory=list)


def find_unverified_refs(answer: str, allowed_e: set[str],
                         allowed_rel: set[str],
                         allowed_urls: set[str]) -> list[str]:
    """Kumpulkan rujukan (E-id/REL/URL) di teks jawaban di luar prompt.

    Read-only terhadap jawaban; tidak mengubah teks.
    """
    bad: list[str] = []
    for e in _REF_E_RE.findall(answer or ""):
        if e not in allowed_e and e not in bad:
            bad.append(e)
    for rel in _REF_REL_RE.findall(answer or ""):
        if rel not in allowed_rel and rel not in bad:
            bad.append(rel)
    for u in _REF_URL_RE.findall(answer or ""):
        if u not in allowed_urls and u not in bad:
            bad.append(u)
    return bad


def _build_user_prompt(question: str, context_items, graph_facts) -> str:
    lines = [f"Pertanyaan pengguna: {question}", "", "Evidence yang tersedia:"]
    for it in context_items:
        head = f"[{it.evidence_id}] {it.title or it.document_id}"
        if it.url:
            head += f" | {it.url}"
        lines.append(head)
        lines.append(f"    {it.excerpt}")
    if graph_facts:
        lines.append("")
        lines.append("Fakta graph (relasi nyata dari database):")
        lines.extend(f"    - {f}" for f in graph_facts)
    lines.append("")
    lines.append("Susun jawaban dalam JSON sesuai sistem prompt.")
    return "\n".join(lines)


def parse_llm_json(text: str) -> dict | None:
    """Parse JSON tervalidasi dari output LLM (toleran terhadap kode blok)."""
    candidate = text.strip()
    m = _JSON_FENCE.search(candidate)
    if m:
        candidate = m.group(1).strip()
    try:
        data = json.loads(candidate)
    except ValueError:
        # Coba ekstrak objek JSON pertama yang utuh.
        start, end = candidate.find("{"), candidate.rfind("}")
        if start == -1 or end <= start:
            return None
        try:
            data = json.loads(candidate[start:end + 1])
        except ValueError:
            return None
    return data if isinstance(data, dict) else None


_ANSWER_KEY_RE = re.compile(r'"answer"\s*:\s*"((?:[^"\\]|\\.)*)')
_IDS_KEY_RE = re.compile(r'"evidence_ids"\s*:\s*\[(.*?)\]', re.DOTALL)


def salvage_truncated_json(text: str) -> dict | None:
    """Selamatkan field inti dari JSON yang terpotong (mis. kena max_tokens).

    Hanya mengambil yang benar-benar ada dalam teks model — tidak pernah
    menambah isi karangan.
    """
    m = _ANSWER_KEY_RE.search(text or "")
    if not m:
        return None
    fragment = m.group(1)
    try:
        answer = json.loads(f'"{fragment}"')
    except ValueError:
        # Terpotong di tengah escape — bersihkan seadanya.
        answer = fragment.replace("\\n", "\n").replace('\\"', '"')
    if not answer.strip():
        return None

    data: dict = {"answer": answer, "insufficient_evidence": False,
                  "evidence_ids": []}
    ids_m = _IDS_KEY_RE.search(text)
    if ids_m:
        ids = re.findall(r'"([^"]+)"', ids_m.group(1))
        data["evidence_ids"] = ids
    if '"insufficient_evidence": true' in text.replace(" ", ""):
        data["insufficient_evidence"] = True
    return data


class AnswerGenerator:
    def __init__(self, provider: LLMProvider, settings: Settings) -> None:
        self._provider = provider
        self._settings = settings

    def generate(self, question: str, language: str, context,
                 graph_facts: list[str]) -> GeneratedAnswer:
        # --- no-answer: tanpa evidence, jangan panggil LLM (PRD 10.4) -------
        if not context.items and not graph_facts:
            return GeneratedAnswer(
                answer=NO_EVIDENCE_TEXT.get(language, NO_EVIDENCE_TEXT["id"]),
                insufficient_evidence=True,
                evidence_ids=[],
                disclaimer=DEFAULT_DISCLAIMER,
                origin="fallback_no_evidence",
            )

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",
             "content": _build_user_prompt(question, context.items, graph_facts)},
        ]
        completion = self._provider.generate_answer(messages)
        data = parse_llm_json(completion.text)
        if data is None:
            # JSON terpotong (mis. kena max_tokens) — selamatkan field inti.
            data = salvage_truncated_json(completion.text)
        if data is None:
            # Fallback aman: pakai teks mentah sebagai jawaban HANYA bila
            # memang berupa jawaban (bukan JSON gagal total).
            logger.warning("Output LLM bukan JSON — menggunakan fallback aman")
            data = {"answer": completion.text.strip(),
                    "insufficient_evidence": False, "evidence_ids": []}

        answer = data.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            answer = NO_EVIDENCE_TEXT.get(language, NO_EVIDENCE_TEXT["id"])
            data["insufficient_evidence"] = True

        # --- validasi evidence_ids terhadap yang benar-benar diberikan -----
        allowed = {i.evidence_id for i in context.items} | \
                  {i.chunk_id for i in context.items}
        raw_ids = data.get("evidence_ids")
        valid_ids: list[str] = []
        if isinstance(raw_ids, list):
            for eid in raw_ids:
                if isinstance(eid, str) and eid in allowed and eid not in valid_ids:
                    valid_ids.append(eid)
                elif isinstance(eid, str):
                    logger.info("evidence_id asing diabaikan: %s", eid[:40])

        disclaimer = data.get("disclaimer")
        if not isinstance(disclaimer, str) or not disclaimer.strip():
            disclaimer = DEFAULT_DISCLAIMER

        insufficient = bool(data.get("insufficient_evidence"))

        # --- tegakkan PRD 10.3: deteksi rujukan di luar prompt -----------
        allowed_e = {i.evidence_id for i in context.items}
        allowed_rel: set[str] = set()
        for fact in graph_facts or []:
            allowed_rel.update(_REF_REL_RE.findall(fact))
        allowed_urls = {i.url for i in context.items if i.url}
        unverified = find_unverified_refs(answer, allowed_e, allowed_rel,
                                          allowed_urls)
        if unverified:
            logger.warning(
                "Rujukan tak terverifikasi dalam jawaban (%d): %s",
                len(unverified), ", ".join(unverified[:5]))

        # --- panduan darurat (PRD 10.5) -----------------------------------
        low = question.lower()
        if any(k in low for k in EMERGENCY_KEYWORDS):
            note = EMERGENCY_NOTE.get(language, EMERGENCY_NOTE["id"])
            if note not in answer:
                answer = f"{note}\n\n{answer}"

        return GeneratedAnswer(
            answer=answer.strip(),
            insufficient_evidence=insufficient,
            evidence_ids=valid_ids,
            disclaimer=disclaimer,
            origin="llm",
            model=completion.model,
            unverified_refs=unverified,
        )
