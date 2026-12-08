"""Penulis seluruh keluaran CSV dan JSON."""

from __future__ import annotations

import csv
import json
from collections import Counter
from typing import Any

from .. import config
from ..build.graph import NODE_FIELDS, RELATION_FIELDS

NODE_IMPORT_FIELDS = [
    "id_node", "nama", "deskripsi", "kategori", "alias", "nama_inggris",
    "sumber_referensi", "judul_sumber", "url_sumber", "nama_penerbit",
    "tanggal_publikasi", "tanggal_akses", "jenis_sumber", "tingkat_verifikasi", "catatan",
]
RELATION_IMPORT_FIELDS = [
    "id_relasi", "id_sumber", "id_target", "sumber_referensi", "tingkat_verifikasi", "catatan",
]

DOCUMENT_FIELDS = [
    "id_dokumen", "judul", "kategori", "isi", "url_sumber", "nama_penerbit",
    "tanggal_publikasi", "tanggal_akses", "jenis_sumber", "tingkat_verifikasi", "entitas_tersebut",
]
CHUNK_FIELDS = [
    "id_potongan", "id_dokumen", "nomor_urutan", "isi", "url_sumber", "nama_penerbit",
    "tanggal_akses", "jenis_sumber", "tingkat_verifikasi", "entitas_tersebut",
]
QUESTION_FIELDS = [
    "id_pertanyaan", "teks_pertanyaan", "tingkat_kesulitan", "jenis_pertanyaan",
    "jawaban_referensi", "entitas_target", "jalur_relasi", "dokumen_pendukung",
    "status_dapat_dijawab",
]


def _write(path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: str(row.get(key, "")) for key in fields})


def write_all(
    node_rows: list[dict[str, str]],
    relation_rows: list[dict[str, str]],
    document_rows: list[dict[str, str]],
    chunk_rows: list[dict[str, str]],
    question_rows: list[dict[str, str]],
    report: dict[str, Any],
    source_stats: dict[str, Any],
) -> dict[str, Any]:
    out = config.PROCESSED
    _write(out / "nodes.csv", NODE_FIELDS, node_rows)
    _write(out / "relations.csv", RELATION_FIELDS, relation_rows)
    _write(out / "dokumen.csv", DOCUMENT_FIELDS, document_rows)
    _write(out / "potongan_dokumen.csv", CHUNK_FIELDS, chunk_rows)
    _write(out / "pertanyaan.csv", QUESTION_FIELDS, question_rows)

    per_node: dict[str, int] = {}
    for label in sorted({node["label"] for node in node_rows}):
        rows = [node for node in node_rows if node["label"] == label]
        _write(out / f"nodes_{label}.csv", NODE_IMPORT_FIELDS, rows)
        per_node[label] = len(rows)

    per_relation: dict[str, int] = {}
    for kind in sorted(config.RELATION_TYPES):
        rows = [rel for rel in relation_rows if rel["jenis_relasi"] == kind]
        _write(out / f"relations_{kind}.csv", RELATION_IMPORT_FIELDS, rows)
        per_relation[kind] = len(rows)

    metadata = {
        "nama_dataset": "Knowledge Graph Kesehatan dan Penyakit (Bahasa Indonesia)",
        "versi": "1.0.0",
        "tanggal_generasi": config.TANGGAL_AKSI,
        "tujuan": "Eksperimen Graph Database dan Graph RAG dengan jalur multi-hop.",
        "bahasa_tampilan": "id",
        "ketenangan_data": "Seluruh fakta medis berasal dari sumber nyata; tidak ada fakta sintetis.",
        "sumber_utama": [
            {
                "nama": "Wikidata",
                "url": "https://www.wikidata.org/",
                "peran": "Label/deskripsi Bahasa Indonesia, pernyataan medis, dan referensi.",
            },
            {
                "nama": "MedlinePlus (National Library of Medicine, NIH)",
                "url": "https://medlineplus.gov/",
                "peran": "Dokumen kesehatan, gejala, penyebab, faktor risiko, pengobatan, pencegahan.",
            },
            {
                "nama": "RxNorm (National Library of Medicine, NIH)",
                "url": "https://www.nlm.nih.gov/research/umls/rxnorm/",
                "peran": "Nama obat, bahan aktif, dan hubungan obat–zat aktif.",
            },
            {
                "nama": "Google Translate (endpoint publik)",
                "url": "https://translate.google.com/",
                "peran": "Terjemahan label/deskripsi bila Wikidata tidak menyediakan Bahasa Indonesia.",
            },
        ],
        "target": {
            "node_pengetahuan_minimum": config.MIN_KNOWLEDGE_NODES,
            "relasi_minimum": config.MIN_RELATIONS,
            "dokumen": [config.MIN_DOCUMENTS, config.MAX_DOCUMENTS],
            "potongan": [config.MIN_CHUNKS, config.MAX_CHUNKS],
            "pertanyaan": [config.MIN_QUESTIONS, config.MAX_QUESTIONS],
        },
        "aktual": {
            "node_pengetahuan": report["jumlah_node_pengetahuan"],
            "node_semua": len(node_rows),
            "relasi": report["jumlah_relasi"],
            "dokumen": report["jumlah_dokumen"],
            "potongan": report["jumlah_potongan"],
            "pertanyaan": report["jumlah_pertanyaan"],
        },
        "distribusi_node": per_node,
        "distribusi_relasi": per_relation,
        "statistik_koleksi": source_stats,
        "status_validasi": report["status"],
        "batasan": [
            "Wikidata tidak selalu memiliki label Bahasa Indonesia; fallback diterjemahkan, sedangkan status verifikasi tetap mengikuti keberadaan referensi pernyataan.",
            "Beberapa relasi anatomi berasal dari kecocokan istilah dan diberi status perlu_verifikasi.",
            "Pertanyaan evaluasi dibangun dari graph; pertanyaan tanpa jawaban sengaja disertakan untuk menguji penolakan jawaban.",
        ],
    }
    (config.REPORTS / "metadata_dataset.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    statistics = {
        "status": report["status"],
        "ringkasan": {
            "node_pengetahuan": report["jumlah_node_pengetahuan"],
            "node_total": len(node_rows),
            "relasi": report["jumlah_relasi"],
            "dokumen": report["jumlah_dokumen"],
            "potongan": report["jumlah_potongan"],
            "pertanyaan": report["jumlah_pertanyaan"],
        },
        "distribusi_node": dict(Counter(node["label"] for node in node_rows)),
        "distribusi_relasi": dict(Counter(rel["jenis_relasi"] for rel in relation_rows)),
        "derajat_tertinggi": report["pemeriksaan"]["node_derajat_tertinggi"]["value"],
        "komponen": report["pemeriksaan"]["komponen_graph_terpisah"]["value"],
        "verifikasi": report["pemeriksaan"]["persentase_fakta_terverifikasi"]["value"],
        "koleksi": source_stats,
    }
    (config.REPORTS / "statistik_dataset.json").write_text(
        json.dumps(statistics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (config.REPORTS / "validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return metadata
