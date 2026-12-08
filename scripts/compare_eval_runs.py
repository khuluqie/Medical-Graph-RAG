"""Bandingkan dua run evaluasi (summary.json + per pertanyaan).

Pemakaian:
    python scripts/compare_eval_runs.py <baseline_dir> <candidate_dir>

Tujuan: membuktikan parity hasil (mis. migrasi `SEARCH` vs baseline
`queryNodes`) — hit/status/skor tidak boleh berubah. Read-only terhadap
file laporan; tidak menyentuh Neo4j.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def load_summary(d: Path) -> dict:
    p = d / "summary.json"
    if not p.exists():
        raise SystemExit(f"summary.json tidak ada: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def load_results(d: Path) -> dict[str, dict]:
    p = d / "results.jsonl"
    if not p.exists():
        raise SystemExit(f"results.jsonl tidak ada: {p}")
    rows = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r.get("id")] = r
    return rows


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    base_dir, cand_dir = Path(argv[1]), Path(argv[2])
    b_sum, c_sum = load_summary(base_dir), load_summary(cand_dir)
    b_res, c_res = load_results(base_dir), load_results(cand_dir)

    print(f"baseline : {base_dir}  (n={b_sum.get('total')})")
    print(f"candidate: {cand_dir}  (n={c_sum.get('total')})")

    keys = [
        "hit_at_k_entity", "error_rate", "no_answer_correctness",
        "answerable_marked_no_evidence_rate", "mean_evidence_count",
        "mean_vector_score_max",
    ]
    diffs = 0
    for k in keys:
        bv, cv = b_sum.get(k), c_sum.get(k)
        mark = "OK " if bv == cv else "DIFF"
        if bv != cv:
            diffs += 1
        print(f"  [{mark}] {k}: {bv} -> {cv}")

    # per pertanyaan: status retrieval & skor vektor maksimum
    common = sorted(set(b_res) & set(c_res))
    status_chg, score_chg = [], []
    for qid in common:
        br, cr = b_res[qid], c_res[qid]
        if br.get("retrieval_status") != cr.get("retrieval_status"):
            status_chg.append(qid)
        bs = br.get("vector_score_max")
        cs = cr.get("vector_score_max")
        if bs is not None and cs is not None and abs(float(bs) - float(cs)) > 1e-9:
            score_chg.append((qid, bs, cs))
    print(f"  pertanyaan bersama: {len(common)}")
    print(f"  status retrieval berubah: {len(status_chg)} {status_chg[:5]}")
    print(f"  skor vektor berubah: {len(score_chg)} {score_chg[:5]}")

    if diffs or status_chg or score_chg:
        print("HASIL: ADA PERBEDAAN")
        return 1
    print("HASIL: PARITY PENUH (tidak ada metrik/status/skor yang berubah)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
