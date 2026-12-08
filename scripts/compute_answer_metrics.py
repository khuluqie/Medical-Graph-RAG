"""Metrik kualitas jawaban (retro) untuk run evaluasi yang sudah ada.

Menghitung ulang retrieval per pertanyaan (deterministik; parity terbukti)
untuk mengetahui evidence yang BENAR-BENAR diberikan ke prompt, lalu memvalidasi
jawaban LLM terhadapnya:

- citation_compliance_rate : jawaban menyertakan >=1 rujukan (E-id / REL / URL)
- citation_correctness     : semua rujukan E-id/REL ada di prompt evidence
- fabricated_references    : rujukan yang TIDAK ada di prompt (karangan)
- answerable_marked_insufficient_rate : GT bisa dijawab tapi LLM bilang kurang
- reference_overlap        : token-F1 antara jawaban vs jawaban_referensi GT
                             (PROXY leksikal — BUKAN kebenaran fakta)

Read-only terhadap Neo4j. Tidak mengubah results.jsonl asli.

Dijalankan: python scripts/compute_answer_metrics.py <run_dir>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import get_settings  # noqa: E402
from app.services import build_services  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
E_RE = re.compile(r"\bE\d+\b")
REL_RE = re.compile(r"\bREL_\d{6}\b")
URL_RE = re.compile(r"https?://[^\s\)\]\},;\"']+")
TOKEN_RE = re.compile(r"[a-z0-9]+")

ANSWERABLE = "dapat_dijawab"


def token_f1(a: str, b: str) -> float | None:
    ta, tb = TOKEN_RE.findall(a.lower()), TOKEN_RE.findall(b.lower())
    if not ta or not tb:
        return None
    from collections import Counter
    ca, cb = Counter(ta), Counter(tb)
    overlap = sum((ca & cb).values())
    if overlap == 0:
        return 0.0
    prec, rec = overlap / sum(ca.values()), overlap / sum(cb.values())
    return 2 * prec * rec / (prec + rec)


def main(argv: list[str]) -> int:
    run_dir = Path(argv[1]) if len(argv) > 1 else \
        ROOT / "reports/evaluation_llm_full"
    rows = [json.loads(l) for l in
            (run_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()]
    rows = [r for r in rows if r.get("answer")]

    # GT referensi jawaban
    import csv
    gt = {}
    with open(ROOT / "data/processed/pertanyaan.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            gt[r["id_pertanyaan"]] = r

    settings = get_settings()
    services = build_services(settings)

    per_row = []
    try:
        for r in rows:
            q = r["question"]
            outcome = services.hybrid.retrieve(q)
            ctx = services.context_builder.build(outcome)

            # evidence yang benar-benar masuk prompt
            prompt_e = set(ctx.evidence_ids)                      # E1..En
            prompt_rel = set()
            for fact in ctx.graph_facts:
                prompt_rel.update(REL_RE.findall(fact))
            prompt_url = {i.url for i in ctx.items if i.url}

            text = r.get("answer") or ""
            refs_e = set(E_RE.findall(text))
            refs_rel = set(REL_RE.findall(text))
            refs_url = set(URL_RE.findall(text))

            fabricated = sorted(
                (refs_e - prompt_e) |
                (refs_rel - prompt_rel) |
                (refs_url - prompt_url))
            all_refs = refs_e | refs_rel | refs_url
            valid_refs = (refs_e & prompt_e) | (refs_rel & prompt_rel) | \
                (refs_url & prompt_url)

            g = gt.get(r["id"], {})
            ref_ans = (g.get("jawaban_referensi") or "").strip()
            overlap = token_f1(text, ref_ans) if ref_ans else None

            per_row.append({
                "id": r["id"],
                "answerable_gt": r.get("answerable_gt"),
                "n_prompt_evidence": len(prompt_e),
                "n_prompt_graph_facts": len(ctx.graph_facts),
                "refs_total": len(all_refs),
                "refs_valid": len(valid_refs),
                "fabricated": fabricated,
                "has_ref": bool(all_refs),
                "all_refs_valid": (not fabricated) and bool(all_refs),
                "insufficient": bool(r.get("insufficient_evidence")),
                "reference_overlap": overlap,
            })
    finally:
        services.close()

    n = len(per_row)
    ab = [p for p in per_row if p["answerable_gt"]]
    na = [p for p in per_row if not p["answerable_gt"]]
    with_ref = [p for p in per_row if p["reference_overlap"] is not None]

    summary = {
        "run_dir": str(run_dir),
        "answers": n,
        "citation_compliance_rate": (
            sum(1 for p in per_row if p["has_ref"]) / n if n else None),
        "citation_correctness_rate_among_cited": (
            sum(1 for p in per_row if p["all_refs_valid"]) /
            sum(1 for p in per_row if p["has_ref"])
            if any(p["has_ref"] for p in per_row) else None),
        "answers_with_fabricated_refs": sum(
            1 for p in per_row if p["fabricated"]),
        "fabricated_ref_examples": [
            {"id": p["id"], "fabricated": p["fabricated"]}
            for p in per_row if p["fabricated"]][:10],
        "answerable_marked_insufficient_rate": (
            sum(1 for p in ab if p["insufficient"]) / len(ab) if ab else None),
        "answerable_marked_insufficient_n": (
            f"{sum(1 for p in ab if p['insufficient'])}/{len(ab)}"),
        "not_answerable_marked_insufficient_rate": (
            sum(1 for p in na if p["insufficient"]) / len(na) if na else None),
        "reference_overlap": {
            "scope": "proxy leksikal token-F1 vs jawaban_referensi; BUKAN "
                     "penilaian kebenaran fakta",
            "n_with_gt_reference": len(with_ref),
            "mean": (sum(p["reference_overlap"] for p in with_ref) /
                     len(with_ref) if with_ref else None),
            "min": min((p["reference_overlap"] for p in with_ref),
                       default=None),
            "zero_overlap_n": sum(
                1 for p in with_ref if p["reference_overlap"] == 0),
        },
        "mean_prompt_evidence": (
            sum(p["n_prompt_evidence"] for p in per_row) / n if n else None),
    }

    out = run_dir / "answer_metrics.json"
    out.write_text(json.dumps(
        {"summary": summary, "per_row": per_row},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nDetail: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
