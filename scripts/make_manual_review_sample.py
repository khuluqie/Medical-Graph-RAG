"""Membuat daftar sampel review MANUAL (reports/manual_review_sample.md).

Kriteria pemilihan deterministik (dijelaskan di dalam file hasil):
- A: GT dapat dijawab tapi model menandai insufficient (potensi over-refusal)
- B: GT dapat dijawab, jawaban normal + ada rujukan (groundedness)
- C: GT tidak dapat dijawab (kejujuran penolakan)
- D: overlap leksikal terendah (potensi masalah relevansi)

Kolom penilaian diisi MANUSIA; script ini tidak mengklaim kebenaran fakta.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "reports/evaluation_llm_full"
OUT = ROOT / "reports/manual_review_sample.md"

rows = [json.loads(l) for l in
        (RUN / "results.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()]
rows = [r for r in rows if r.get("answer")]
metrics = {m["id"]: m for m in
           json.loads((RUN / "answer_metrics.json")
                      .read_text(encoding="utf-8"))["per_row"]}

gt_ref: dict[str, str] = {}
with open(ROOT / "data/processed/pertanyaan.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        gt_ref[r["id_pertanyaan"]] = (r.get("jawaban_referensi") or "").strip()

ab = [r for r in rows if r.get("answerable_gt")]
na = [r for r in rows if not r.get("answerable_gt")]

used: set[str] = set()


def take(pool, n):
    sel = [r for r in pool if r["id"] not in used][:n]
    used.update(r["id"] for r in sel)
    return sel


group_a = take([r for r in ab if r.get("insufficient_evidence")], 4)
group_b = take([r for r in ab if not r.get("insufficient_evidence")
                and r.get("evidence_ids_used")], 4)
group_c = take([r for r in na if r.get("insufficient_evidence")], 4)
rest = sorted(
    (r for r in ab if r["id"] not in used),
    key=lambda r: (metrics.get(r["id"], {}).get("reference_overlap")
                   if metrics.get(r["id"], {}).get("reference_overlap")
                   is not None else 9.0))
group_d = rest[:4]

groups = [
    ("A", "GT dapat dijawab, model menandai INSUFFICIENT (cek over-refusal)",
     group_a),
    ("B", "GT dapat dijawab, jawaban normal dengan rujukan (cek groundedness)",
     group_b),
    ("C", "GT tidak dapat dijawab — cek penolakan jujur", group_c),
    ("D", "Overlap leksikal terendah (cek relevansi/jawaban meleset)",
     group_d),
]


def esc(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ")


lines = [
    "# Sampel Review Manual — Kualitas Jawaban LLM",
    "",
    "Sumber: `reports/evaluation_llm_full/` (180 jawaban, model "
    "`deepseek-v4-flash:free`) + `answer_metrics.json` (metrik retro).",
    "",
    "**Isi kolom manual di bawah.** Metrik otomatis hanya proxy "
    "(`reference_overlap` = kesamaan kata, bukan kebenaran fakta).",
    "",
    "| Kolom | Arti |",
    "|---|---|",
    "| Grounded (Y/N) | Klaim utama jawaban ditopang evidence yang ditampilkan |",
    "| Factual (Y/N) | Tidak bertentangan dengan GT reference |",
    "| Relevance 1–5 | 5 = tepat menjawab pertanyaan |",
    "| Notes | Kutipan bermasalah / dugaan karangan / dll. |",
    "",
]

for code, desc, grp in groups:
    lines += [f"## Grup {code} — {desc}", ""]
    if not grp:
        lines += ["_(tidak ada baris yang memenuhi kriteria)_", ""]
    for r in grp:
        m = metrics.get(r["id"], {})
        refs = ", ".join(r.get("evidence_ids_used") or []) or "-"
        fab = ", ".join(m.get("fabricated") or []) or "-"
        ref = gt_ref.get(r["id"], "")
        lines += [
            f"### {r['id']} — {esc(r['question'])}",
            "",
            f"- GT: `{'dapat_dijawab' if r.get('answerable_gt') else 'tidak_dapat_dijawab'}`"
            f" · retrieval `{r['retrieval_status']}`"
            f" · insufficient={r.get('insufficient_evidence')}"
            f" · origin={r.get('answer_origin')}"
            f" · model={r.get('model') or '(tidak tercatat — run lama)'}",
            f"- Rujukan tervalidasi: `{refs}` · fabricated: `{fab}` · "
            f"overlap={m.get('reference_overlap')}",
            "",
            "**Jawaban model:**",
            "",
            "> " + esc((r.get("answer") or "")[:900]),
            "",
            "**GT reference (dataset):**",
            "",
            "> " + esc(ref[:600] if ref else "(tidak tersedia)"),
            "",
            "| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |",
            "|---|---|---|---|",
            "|  |  |  |  |",
            "",
        ]

OUT.write_text("\n".join(lines), encoding="utf-8")
n = sum(len(g) for _, _, g in groups)
print(f"ditulis: {OUT} — {n} sampel")
