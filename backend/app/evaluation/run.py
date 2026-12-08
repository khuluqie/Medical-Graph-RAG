"""Evaluasi (PRD 15.2) — CLI: python -m app.evaluation.run --dataset ...

Fitur:
- memuat + memvalidasi schema CSV (gagal jelas bila kolom hilang);
- menjalankan retrieval (dan generation bila --with-llm);
- menyimpan output per pertanyaan (JSONL) + latency per tahap + evidence IDs
  + status retrieval + jawaban + error;
- mendukung subset (--limit / --start) dan resume (--resume);
- TIDAK dijalankan otomatis saat aplikasi start (hanya eksplisit).

Metrik:
- Hit@K entity (ground truth `entitas_target` tersedia);
- no-evidence detection (ground truth `status_dapat_dijawab`);
- jumlah evidence/node/edge, skor vektor, latency, error rate.
Jangan mengklaim Recall@K dokumen bila `dokumen_pendukung` tidak lengkap.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):  # dijalankan langsung dari repo root
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.config import get_settings  # noqa: E402
from app.services import build_services  # noqa: E402

REQUIRED_COLUMNS = (
    "id_pertanyaan", "teks_pertanyaan", "status_dapat_dijawab",
    "jenis_pertanyaan", "entitas_target", "jawaban_referensi",
)

ANSWERABLE = "dapat_dijawab"
NOT_ANSWERABLE = "tidak_dapat_dijawab"


class DatasetError(RuntimeError):
    """CSV tidak sesuai kontrak evaluasi."""


def load_dataset(path: Path) -> list[dict]:
    if not path.exists():
        raise DatasetError(f"Dataset tidak ditemukan: {path}")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cols = set(reader.fieldnames or [])
        missing = [c for c in REQUIRED_COLUMNS if c not in cols]
        if missing:
            raise DatasetError(
                f"Kolom wajib hilang: {missing}. Kolom ada: {sorted(cols)}")
        rows = [r for r in reader if (r.get("teks_pertanyaan") or "").strip()]
    if not rows:
        raise DatasetError("Dataset kosong (tidak ada teks pertanyaan).")
    for r in rows:
        status = (r.get("status_dapat_dijawab") or "").strip()
        if status not in (ANSWERABLE, NOT_ANSWERABLE):
            raise DatasetError(
                f"status_dapat_dijawab tak dikenal {status!r} "
                f"pada {r.get('id_pertanyaan')}")
    return rows


def evaluate_row(row: dict, outcome, used_entity_ids: set[str],
                 entity_limit: int) -> dict:
    """Metrik per pertanyaan — semua dihitung dari hasil retrieval aktual."""
    target_raw = (row.get("entitas_target") or "").strip()
    answerable = row.get("status_dapat_dijawab") == ANSWERABLE

    # Ground truth boleh berisi beberapa target (dipisah ";").
    targets = [t.strip() for t in target_raw.split(";") if t.strip()]
    hit: bool | None = None
    recall: float | None = None
    if targets:  # ground truth entitas tersedia
        found = sum(1 for t in targets if t in used_entity_ids)
        hit = found > 0                 # minimal satu target ter-resolve
        recall = found / len(targets)   # fraksi target yang ter-resolve

    vector_scores = [c.score for c in outcome.chunks
                     if c.origin in ("vector", "both") and c.score is not None]

    return {
        "id": row["id_pertanyaan"],
        "question": row["teks_pertanyaan"],
        "type": row.get("jenis_pertanyaan", ""),
        "difficulty": row.get("tingkat_kesulitan", ""),
        "answerable_gt": answerable,
        "target_entity": target_raw or None,
        "entity_hit": hit,
        "entity_recall": recall,
        "resolved_entity_count": len(used_entity_ids),
        "retrieval_status": outcome.status,
        "graph_status": outcome.graph_status,
        "vector_status": outcome.vector_status,
        "graph_nodes": len(outcome.graph.nodes),
        "graph_edges": len(outcome.graph.edges),
        "evidence_count": len(outcome.chunks),
        "evidence_ids": [c.chunk_id for c in outcome.chunks],
        "vector_score_max": max(vector_scores) if vector_scores else None,
        "vector_score_mean": (
            sum(vector_scores) / len(vector_scores) if vector_scores else None),
        "timings": outcome.timings,
        "warnings": outcome.warnings,
        "insufficient_evidence_expected": not answerable,
    }


def summarize(results: list[dict], with_llm: bool) -> dict:
    n = len(results)
    if n == 0:
        return {"total": 0}

    status_dist = Counter(r["retrieval_status"] for r in results)
    errors = [r for r in results if r.get("error")]

    hits = [r for r in results if r["entity_hit"] is not None]
    hit_at_k = (sum(1 for r in hits if r["entity_hit"]) / len(hits)) if hits else None
    recalls = [r["entity_recall"] for r in results if r.get("entity_recall") is not None]
    mean_entity_recall = (sum(recalls) / len(recalls)) if recalls else None

    gt_answerable = [r for r in results if r["answerable_gt"]]
    gt_not = [r for r in results if not r["answerable_gt"]]
    # no-answer correctness: pertanyaan tak terjawab GT → sistem harus
    # menandai no_evidence / insufficient.
    no_answer_correct = (
        sum(1 for r in gt_not
            if r["retrieval_status"] == "no_evidence"
            or r.get("insufficient_evidence") is True) / len(gt_not)
    ) if gt_not else None
    # answered-GT jangan salah klaim no_evidence
    answerable_no_evidence_rate = (
        sum(1 for r in gt_answerable
            if r["retrieval_status"] == "no_evidence") / len(gt_answerable)
    ) if gt_answerable else None

    def mean(vals):
        vals = [v for v in vals if v is not None]
        return sum(vals) / len(vals) if vals else None

    lat = {
        "understanding_ms": mean([r["timings"].get("query_understanding_ms")
                                  for r in results]),
        "graph_ms": mean([r["timings"].get("graph_retrieval_ms")
                          for r in results]),
        "vector_ms": mean([r["timings"].get("vector_retrieval_ms")
                           for r in results]),
        "total_ms": mean([r["timings"].get("total_ms") for r in results]),
        "generation_ms": mean([r["timings"].get("generation_ms")
                               for r in results]),
    }

    summary = {
        "total": n,
        "retrieval_status_distribution": dict(status_dist),
        "error_count": len(errors),
        "error_rate": len(errors) / n,
        "hit_at_k_entity": hit_at_k,
        "entity_hit_n": len(hits),
        "mean_entity_recall": mean_entity_recall,
        "no_answer_correctness": no_answer_correct,
        "answerable_marked_no_evidence_rate": answerable_no_evidence_rate,
        "mean_evidence_count": mean([r["evidence_count"] for r in results]),
        "mean_graph_nodes": mean([r["graph_nodes"] for r in results]),
        "mean_graph_edges": mean([r["graph_edges"] for r in results]),
        "mean_vector_score_max": mean([r["vector_score_max"] for r in results]),
        "latency_mean_ms": lat,
        "with_llm": with_llm,
    }
    if with_llm:
        summary["llm_used_count"] = sum(
            1 for r in results if r.get("answer"))
    return summary


def select_rows(rows: list[dict], *, start: int = 0, limit: int = 0,
                status: str | None = None) -> list[dict]:
    """Pilih subset baris evaluasi.

    Urutan penting: filter `status` dulu, baru `start`/`limit` — supaya
    `--status ... --limit N` mengambil N baris dari subset tersebut, bukan
    membatasi dataset penuh lalu menyaring (yang bisa menghasilkan 0 baris).
    """
    if status:
        rows = [r for r in rows
                if (r.get("status_dapat_dijawab") or "").strip() == status]
    rows = rows[start:]
    if limit > 0:
        rows = rows[:limit]
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evaluasi retrieval/generation pada dataset pertanyaan")
    parser.add_argument("--dataset", required=True, help="Path ke pertanyaan.csv")
    parser.add_argument("--out", default="reports/evaluation",
                        help="Direktori output")
    parser.add_argument("--limit", type=int, default=0,
                        help="Batasi jumlah pertanyaan (0 = semua)")
    parser.add_argument("--start", type=int, default=0,
                        help="Mulai dari baris ke- (untuk subset/resume)")
    parser.add_argument("--with-llm", action="store_true",
                        help="Jalankan generation juga (lambat; default hanya "
                             "retrieval)")
    parser.add_argument("--resume", action="store_true",
                        help="Lanjutkan dari output yang sudah ada")
    parser.add_argument("--status", choices=[ANSWERABLE, NOT_ANSWERABLE],
                        default=None,
                        help="Filter status_dapat_dijawab dari GT")
    parser.add_argument("--sleep", type=float, default=0.0,
                        help="Jeda antar pertanyaan (detik)")
    args = parser.parse_args(argv)

    try:
        rows = load_dataset(Path(args.dataset))
    except DatasetError as exc:
        print(f"DATASET ERROR: {exc}", file=sys.stderr)
        return 2

    rows = select_rows(rows, start=args.start, limit=args.limit,
                       status=args.status)
    if not rows:
        print("Tidak ada baris setelah filter.", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "results.jsonl"
    summary_path = out_dir / "summary.json"

    done_ids: set[str] = set()
    if args.resume and out_path.exists():
        with out_path.open(encoding="utf-8") as f:
            for line in f:
                try:
                    done_ids.add(json.loads(line)["id"])
                except (ValueError, KeyError):
                    continue
        print(f"Resume: {len(done_ids)} hasil sudah ada.")

    settings = get_settings()
    services = build_services(settings)
    results: list[dict] = []
    t_start = time.monotonic()

    try:
        for i, row in enumerate(rows, start=1):
            qid = row["id_pertanyaan"]
            if qid in done_ids:
                continue
            t0 = time.monotonic()
            try:
                outcome = services.hybrid.retrieve(row["teks_pertanyaan"])
                record = evaluate_row(
                    row, outcome,
                    set(outcome.query.entity_ids), len(outcome.query.entities))
                record["latency_wall_ms"] = int(
                    (time.monotonic() - t0) * 1000)

                if args.with_llm:
                    try:
                        ctx = services.context_builder.build(outcome)
                        t_gen = time.monotonic()
                        ans = services.answer_generator.generate(
                            question=row["teks_pertanyaan"],
                            language=outcome.query.language,
                            context=ctx,
                            graph_facts=ctx.graph_facts,
                        )
                        record["timings"]["generation_ms"] = int(
                            (time.monotonic() - t_gen) * 1000)
                        record["answer"] = ans.answer
                        record["insufficient_evidence"] = \
                            ans.insufficient_evidence
                        record["evidence_ids_used"] = ans.evidence_ids
                        record["answer_origin"] = ans.origin
                    except Exception as exc:  # noqa: BLE001 — dicatat, bukan gagal total
                        record["llm_error"] = type(exc).__name__
                results.append(record)
                with out_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
            except Exception as exc:  # noqa: BLE001
                err = {"id": qid, "question": row["teks_pertanyaan"],
                       "error": f"{type(exc).__name__}: {exc}"}
                results.append(err)
                with out_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(err, ensure_ascii=False) + "\n")

            if i % 10 == 0 or i == len(rows):
                elapsed = time.monotonic() - t_start
                print(f"  {i}/{len(rows)} — {elapsed:.0f}s")
            if args.sleep:
                time.sleep(args.sleep)
    finally:
        services.close()

    # Ringkasan dihitung dari SEMUA hasil di file (termasuk resume).
    all_results: list[dict] = []
    if out_path.exists():
        with out_path.open(encoding="utf-8") as f:
            for line in f:
                try:
                    all_results.append(json.loads(line))
                except ValueError:
                    continue
    summary = summarize([r for r in all_results if "retrieval_status" in r],
                        with_llm=args.with_llm)
    summary["dataset"] = str(args.dataset)
    summary["generated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== RINGKASAN ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nDetail : {out_path}")
    print(f"Ringkasan: {summary_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
