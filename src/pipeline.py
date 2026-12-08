"""Orkestrator pipeline: collect → build → validate → export.

Contoh:
    python -m src.pipeline all
    python -m src.pipeline collect
    python -m src.pipeline build
    python -m src.pipeline validate
"""

from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from . import config
from .build.documents import build_documents
from .build.graph import GraphBuilder
from .build.questions import build_questions
from .collectors import medlineplus, rxnorm
from .collectors.seed import DISEASE_SEEDS, INGREDIENT_SEEDS
from .export import csv_writer, cypher_writer
from .utils.text import Translator
from .validate.validator import Validator, render_markdown

COLLECTED = config.RAW / "collected.json"


def collect(jobs: int = 4) -> dict[str, Any]:
    translator = Translator()
    print("[collect] Mengambil indeks topik MedlinePlus ...")
    topics = medlineplus.topic_index()
    print(f"[collect] {len(topics)} topik ditemukan.")
    selected = medlineplus.select_topics(
        topics, [term for term, _ in DISEASE_SEEDS], config.DOCUMENT_LIMIT
    )

    print(f"[collect] Memproses {len(selected)} dokumen dengan {jobs} pekerja ...")
    documents: list[dict[str, Any] | None] = [None] * len(selected)
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        futures = {
            executor.submit(medlineplus.parse_topic, topic["url"], translator): index
            for index, topic in enumerate(selected)
        }
        completed = 0
        for future in as_completed(futures):
            index = futures[future]
            completed += 1
            try:
                documents[index] = future.result()
            except Exception as exc:
                print(f"[collect] Gagal {selected[index]['url']}: {exc}")
            if completed % 10 == 0:
                print(f"[collect] {completed}/{len(selected)} dokumen selesai.", flush=True)
    docs = [doc for doc in documents if doc]
    print(f"[collect] {len(docs)} dokumen berhasil diambil.")

    print(f"[collect] Mengambil data RxNorm untuk {len(INGREDIENT_SEEDS)} zat aktif ...")
    rxdata = rxnorm.collect(INGREDIENT_SEEDS, translator, brands_per_ingredient=2, workers=12)
    print(
        f"[collect] {len(rxdata['bahan_aktif'])} zat aktif dan "
        f"{len(rxdata['obat'])} obat ditemukan."
    )

    payload = {
        "dokumen": docs,
        "rxnorm": rxdata,
        "statistik": {
            "topik_tersedia": len(topics),
            "dokumen_diambil": len(docs),
            "bahan_aktif_rxnorm": len(rxdata["bahan_aktif"]),
            "obat_rxnorm": len(rxdata["obat"]),
            "entri_terjemahan": len(list((config.RAW / "translations").glob("*.json"))),
        },
    }
    COLLECTED.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"[collect] Data mentah tersimpan di {COLLECTED}")
    return payload


def build() -> dict[str, Any]:
    if not COLLECTED.exists():
        raise SystemExit("Jalankan tahap collect terlebih dahulu.")
    payload = json.loads(COLLECTED.read_text(encoding="utf-8"))
    docs: list[dict[str, Any]] = payload["dokumen"]
    rxdata: dict[str, Any] = payload["rxnorm"]

    translator = Translator()
    print("[build] Menyusun node dan relasi dasar ...")
    graph = GraphBuilder(translator)
    graph.build_base(rxdata)
    print(f"[build] {len(graph.nodes)} node dasar, {len(graph.relations)} relasi dasar.")

    print("[build] Membangun dokumen, potongan, dan pertanyaan ...")
    document_rows, chunk_rows = build_documents(docs, graph)
    question_rows = build_questions(graph, document_rows)

    node_rows = graph.node_rows()
    relation_rows = graph.relation_rows()
    report = Validator(node_rows, relation_rows, document_rows, chunk_rows, question_rows).run()

    print("[export] Menulis CSV, metadata, statistik, dan Cypher ...")
    csv_writer.write_all(node_rows, relation_rows, document_rows, chunk_rows, question_rows,
                         report, payload["statistik"])
    cypher_writer.write_all(node_rows, relation_rows)
    (config.REPORTS / "validation.md").write_text(render_markdown(report), encoding="utf-8")

    print(f"[build] Status validasi: {report['status'].upper()}")
    print(f"[build] Node pengetahuan: {report['jumlah_node_pengetahuan']}")
    print(f"[build] Relasi: {report['jumlah_relasi']}")
    print(f"[build] Dokumen: {report['jumlah_dokumen']} | Potongan: {report['jumlah_potongan']} | Pertanyaan: {report['jumlah_pertanyaan']}")
    return report


def validate() -> dict[str, Any]:
    def read(name: str) -> list[dict[str, str]]:
        with (config.PROCESSED / name).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    report = Validator(
        read("nodes.csv"), read("relations.csv"), read("dokumen.csv"),
        read("potongan_dokumen.csv"), read("pertanyaan.csv"),
    ).run()
    (config.REPORTS / "validation_export.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[validate] Status hasil ekspor: {report['status'].upper()}")
    for name in report["kegagalan"]:
        print(f"[validate] GAGAL {name}: {report['pemeriksaan'][name]['detail']}")
    for name in report["peringatan"]:
        print(f"[validate] PERINGATAN {name}: {report['pemeriksaan'][name]['detail']}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline Knowledge Graph Kesehatan")
    parser.add_argument("stage", choices=["all", "collect", "build", "validate"], nargs="?", default="all")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()

    if args.stage in {"all", "collect"}:
        collect(args.jobs)
    if args.stage in {"all", "build"}:
        build()
    if args.stage in {"all", "build", "validate"}:
        validate()


if __name__ == "__main__":
    main()
