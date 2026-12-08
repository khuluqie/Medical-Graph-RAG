"""Penilaian sampel review memakai LLM-judge (JANGAN diklaim sebagai manusia).

Membaca id sampel dari reports/manual_review_sample.md, mengambil evidence
aktual (retrieval deterministik), lalu meminta model menilai:

  grounded  : klaim utama jawaban ditopang evidence yang diberikan
  factual   : tidak bertentangan dengan GT reference (null bila GT kosong)
  relevance : 1–5 terhadap pertanyaan

HASIL = PENILAIAN LLM (model yang sama dengan generator → bias diri).
Review manusia tetap berlaku (reports/manual_review_sample.md).

Dijalankan: python scripts/judge_answers.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import get_settings  # noqa: E402
from app.llm.providers.harbor import HarborProvider  # noqa: E402
from app.rag.answer_generator import parse_llm_json  # noqa: E402
from app.services import build_services  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_MD = ROOT / "reports/manual_review_sample.md"
RUN = ROOT / "reports/evaluation_llm_full"
OUT_MD = ROOT / "reports/manual_review_judge.md"
OUT_JSON = ROOT / "reports/manual_review_judge.json"

JUDGE_SYSTEM = """Anda adalah penilai independen kualitas jawaban asisten medis edukatif.
Nilai HANYA dari bukti pada pesan ini (evidence retrieval + GT reference).
Jangan menilai kebenaran medis dari pengetahuan Anda sendiri — nilai kesesuaian
jawaban dengan bukti yang diberikan. Keluarkan HANYA JSON:
{"grounded": true|false, "factual": true|false|null, "relevance": 1-5,
 "reason": "alasan singkat (maks 2 kalimat)"}
factual = null bila GT reference kosong. grounded = false bila ada klaim utama
yang tidak didukung evidence. relevance: 5 = tepat menjawab, 1 = meleset."""


def load_sample_ids() -> dict[str, str]:
    """id → grup (A/B/C/D) dari file sampel."""
    groups: dict[str, str] = {}
    current = "?"
    for line in SAMPLE_MD.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## Grup ([A-D])", line)
        if m:
            current = m.group(1)
        m2 = re.match(r"^### (PERTANYAAN_\d+)", line)
        if m2:
            groups[m2.group(1)] = current
    return groups


def main() -> int:
    # console Windows (cp1252) tidak punya karakter '→' — paksa utf-8.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    groups = load_sample_ids()
    if not groups:
        raise SystemExit("sampel tidak ditemukan — jalankan "
                         "scripts/make_manual_review_sample.py dulu")

    rows = {r["id"]: r for r in
            (json.loads(l) for l in
             (RUN / "results.jsonl").read_text(encoding="utf-8").splitlines()
             if l.strip())}

    # GT reference
    import csv
    gt_ref: dict[str, str] = {}
    with open(ROOT / "data/processed/pertanyaan.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            gt_ref[r["id_pertanyaan"]] = (r.get("jawaban_referensi") or "")

    settings = get_settings()
    provider = HarborProvider(settings)
    services = build_services(settings)

    results = []
    try:
        for qid, grp in groups.items():
            row = rows.get(qid)
            if not row or not row.get("answer"):
                continue
            outcome = services.hybrid.retrieve(row["question"])
            ctx = services.context_builder.build(outcome)
            evidence_lines = [f"[{i.evidence_id}] {i.title or i.document_id}\n"
                              f"    {i.excerpt[:700]}" for i in ctx.items[:5]]
            evidence_lines += [f"    - {f}" for f in ctx.graph_facts[:10]]
            user = (
                f"Pertanyaan: {row['question']}\n\n"
                f"GT reference: {gt_ref.get(qid, '') or '(kosong)'}\n\n"
                f"Jawaban yang dinilai:\n{row['answer'][:2500]}\n\n"
                "Evidence retrieval:\n" + ("\n".join(evidence_lines)
                                          or "(kosong)")
            )
            try:
                comp = provider.generate_answer([
                    {"role": "system", "content": JUDGE_SYSTEM},
                    {"role": "user", "content": user},
                ])
                data = parse_llm_json(comp.text) or {}
                results.append({
                    "id": qid, "group": grp,
                    "grounded": bool(data.get("grounded")),
                    "factual": data.get("factual"),
                    "relevance": data.get("relevance"),
                    "reason": str(data.get("reason") or "")[:300],
                    "judge_model": comp.model,
                    "judge_error": None,
                })
            except Exception as exc:  # noqa: BLE001 — dicatat jujur
                results.append({"id": qid, "group": grp, "judge_error":
                                type(exc).__name__})
    finally:
        services.close()
        provider.close()

    ok = [r for r in results if not r.get("judge_error")]
    err = [r for r in results if r.get("judge_error")]
    factual_vals = [r["factual"] for r in ok if r["factual"] is not None]
    rel_vals = [r["relevance"] for r in ok
                if isinstance(r.get("relevance"), (int, float))]

    summary = {
        "penilaian_oleh": "LLM-judge (bukan manusia)",
        "judge_model": ok[0]["judge_model"] if ok else None,
        "generator_model": settings.llm_model,
        "catatan_bias": "model yang sama dengan generator → bias diri; "
                        "review manusia (manual_review_sample.md) tetap berlaku",
        "total_sampel": len(results),
        "dinilai": len(ok),
        "gagal": len(err),
        "grounded_rate": (sum(1 for r in ok if r["grounded"]) / len(ok)
                          if ok else None),
        "factual_rate_dari_yang_punya_gt": (
            sum(1 for v in factual_vals if v) / len(factual_vals)
            if factual_vals else None),
        "relevance_mean": (sum(rel_vals) / len(rel_vals)
                           if rel_vals else None),
        "per_group": {
            g: {
                "n": sum(1 for r in ok if r["group"] == g),
                "grounded_rate": (
                    sum(1 for r in ok if r["group"] == g and r["grounded"])
                    / sum(1 for r in ok if r["group"] == g)
                    if any(r["group"] == g for r in ok) else None),
            }
            for g in sorted({r["group"] for r in ok})
        },
        "errors": [r["judge_error"] for r in err],
    }

    OUT_JSON.write_text(json.dumps({"summary": summary, "results": results},
                                   ensure_ascii=False, indent=2),
                        encoding="utf-8")

    lines = [
        "# Penilaian Sampel — LLM-Judge (bukan manusia)",
        "",
        f"- Model judge: `{summary['judge_model']}` · generator: "
        f"`{summary['generator_model']}`",
        f"- **Bias:** model yang sama dengan generator → penilaian ini "
        f"indikatif, BUKAN pengganti review manusia "
        f"(`reports/manual_review_sample.md`).",
        f"- Sampel: {summary['total_sampel']} · dinilai: {summary['dinilai']} "
        f"· gagal: {summary['gagal']}",
        f"- **grounded_rate: {summary['grounded_rate']}** · "
        f"factual_rate (yang punya GT): "
        f"{summary['factual_rate_dari_yang_punya_gt']} · "
        f"relevance_mean: {summary['relevance_mean']}",
        "",
        "| Grup | n | grounded_rate |",
        "|---|---|---|",
    ]
    for g, v in summary["per_group"].items():
        lines.append(f"| {g} | {v['n']} | {v['grounded_rate']} |")
    lines += ["", "## Detail per sampel", ""]
    for r in results:
        if r.get("judge_error"):
            lines.append(f"- `{r['id']}` (grup {r['group']}): GAGAL "
                         f"({r['judge_error']})")
            continue
        lines.append(
            f"- `{r['id']}` (grup {r['group']}): grounded={r['grounded']} · "
            f"factual={r['factual']} · relevance={r['relevance']} — "
            f"{r['reason']}")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nDetail: {OUT_JSON}\nLaporan: {OUT_MD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
