"""Pembangkit pertanyaan evaluasi Graph RAG dalam Bahasa Indonesia.

Jawaban referensi selalu diturunkan dari node dan relasi yang ada di graph,
bukan dari pengetahuan di luar dataset.
"""

from __future__ import annotations

import random
from typing import Any

from .. import config
from ..utils.text import normalize
from .graph import GraphBuilder

UNANSWERABLE = [
    "Berapa dosis metformin untuk anak usia di bawah 5 tahun menurut dataset ini?",
    "Apa perbandingan angka kematian diabetes antara dua kota di Indonesia menurut dataset ini?",
    "Obat apa yang disetujui BPOM pada tahun 2030 untuk penyakit ini?",
    "Siapa peneliti yang pertama kali menemukan virus dengue menurut dataset ini?",
    "Apa biaya pengobatan tahunan pasien diabetes di Indonesia menurut dataset ini?",
    "Berapa lama masa inkubasi penyakit ini pada pasien usia 80 tahun menurut dataset ini?",
    "Apakah vaksin malaria tersedia di Indonesia menurut dataset ini?",
    "Apa efek samping jangka panjang obat ini pada ibu hamil menurut dataset ini?",
    "Penyakit apa yang paling banyak ditemukan di provinsi Papua menurut dataset ini?",
    "Apa perbandingan gejala COVID-19 dan influenza pada anak usia 2 tahun menurut dataset ini?",
    "Siapa dokter yang menulis artikel MedlinePlus tentang hipertensi?",
    "Apa resep tradisional yang terbukti menyembuhkan kanker menurut dataset ini?",
    "Berapa jumlah tempat tidur rumah sakit di Indonesia untuk penyakit ini menurut dataset ini?",
    "Apakah genetik pasien memengaruhi dosis insulin menurut dataset ini?",
    "Apa nama obat generik baru yang belum tercatat dalam RxNorm menurut dataset ini?",
    "Bagaimana cuaca di Jakarta memengaruhi gejala asma menurut dataset ini?",
    "Apa perbandingan harga obat antara apotek di Bandung dan Surabaya menurut dataset ini?",
    "Siapa pasien pertama yang mendapatkan terapi ini menurut dataset ini?",
    "Apa nomor registrasi obat ini di Kemenkes menurut dataset ini?",
    "Apakah dataset ini mencatat jumlah kematian akibat komplikasi diabetes?",
]

TEMPLATES = [
    ("faktual", "mudah", "Apa saja gejala {penyakit}?"),
    ("hubungan_dua_entitas", "sedang", "Organ apa yang terkait dengan gejala {penyakit}?"),
    ("multi_hop", "sulit", "Sistem tubuh apa yang terlibat melalui gejala {penyakit}?"),
    ("multi_hop", "sedang", "Mikroorganisme apa yang menyebabkan {penyakit}?"),
    ("faktor_risiko", "sedang", "Apa saja faktor risiko {penyakit}?"),
    ("komplikasi", "sedang", "Komplikasi apa yang dapat timbul akibat {penyakit}?"),
    ("faktual", "mudah", "Pemeriksaan apa yang digunakan untuk mendiagnosis {penyakit}?"),
    ("faktual", "mudah", "Bagaimana cara mencegah {penyakit}?"),
    ("multi_hop", "sulit", "Pengobatan apa yang tersedia untuk {penyakit} dan obat apa yang digunakan?"),
    ("multi_hop", "sulit", "Obat apa yang digunakan untuk {penyakit} dan zat aktif apa yang dikandungnya?"),
]


def _neighbours(graph: GraphBuilder, source: str, jenis: str) -> list[str]:
    return [
        rel.id_target for rel in graph.relations.values()
        if rel.jenis_relasi == jenis and rel.id_sumber == source
    ]


def _names(graph: GraphBuilder, ids: list[str], limit: int = 8) -> list[str]:
    return [graph.nodes[i].nama for i in ids if i in graph.nodes][:limit]


def build_questions(graph: GraphBuilder, document_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rng = random.Random(42)
    diseases = [n for n in graph.nodes.values() if n.label == "Penyakit"]
    rng.shuffle(diseases)
    docs_by_disease: dict[str, list[dict[str, str]]] = {}
    for doc in document_rows:
        for node in graph.relations.values():
            if node.jenis_relasi == "DIDOKUMENTASIKAN_DALAM" and node.id_target == doc["id_dokumen"]:
                docs_by_disease.setdefault(node.id_sumber, []).append(doc)
                break

    rows: list[dict[str, str]] = []
    target_count = config.MIN_QUESTIONS + 30

    def add(
        text: str, difficulty: str, kind: str, answer: str,
        targets: list[str], path: str, docs: list[str], answerable: bool = True,
    ) -> None:
        if len(rows) >= target_count:
            return
        index = len(rows) + 1
        identifier = f"PERTANYAAN_{index:03d}"
        question = normalize(text)
        if not question:
            return
        answer_text = normalize(answer) if answerable else ""
        metadata = {
            "judul_sumber": "Dataset Graph RAG — pertanyaan evaluasi turunan graph",
            "url_sumber": docs[0] if docs else "https://medlineplus.gov/healthtopics.html",
            "nama_penerbit": "Pipeline dataset",
            "tanggal_publikasi": "",
            "tanggal_akses": config.TANGGAL_AKSI,
            "jenis_sumber": "turunan",
            "tingkat_verifikasi": "terverifikasi" if answerable else "perlu_verifikasi",
            "sumber_referensi": docs[0] if docs else "https://medlineplus.gov/healthtopics.html",
        }
        question_id = graph.add_node(
            "Pertanyaan", question, deskripsi=answer_text[:200], kategori=kind,
            metadata=metadata, identifier=identifier,
        )
        if not question_id:
            return
        for doc_id in docs[:2]:
            doc_node_id = f"DOK_{doc_id}" if not doc_id.startswith("DOK_") else doc_id
            if doc_node_id in graph.nodes:
                graph.add_relation(
                    "PERTANYAAN_MENGGUNAKAN_DOKUMEN", question_id, doc_node_id,
                    sumber_referensi=doc_id, tingkat_verifikasi="terverifikasi",
                    catatan="Dokumen pendukung pertanyaan evaluasi.",
                )
        rows.append({
            "id_pertanyaan": identifier,
            "teks_pertanyaan": question,
            "tingkat_kesulitan": difficulty,
            "jenis_pertanyaan": kind,
            "jawaban_referensi": answer_text,
            "entitas_target": ";".join(targets),
            "jalur_relasi": path,
            "dokumen_pendukung": ";".join(docs),
            "status_dapat_dijawab": "dapat_dijawab" if answerable else "tidak_dapat_dijawab",
        })

    for disease in diseases:
        if len(rows) >= target_count - len(UNANSWERABLE):
            break
        nid = disease.id_node
        name = disease.nama
        docs = [d["url_sumber"] for d in docs_by_disease.get(nid, [])]
        doc_ids = [d["id_dokumen"] for d in docs_by_disease.get(nid, [])]
        symptom_ids = _neighbours(graph, nid, "MEMILIKI_GEJALA")
        organ_ids: list[str] = []
        for symptom in symptom_ids:
            organ_ids.extend(_neighbours(graph, symptom, "GEJALA_PADA_ORGAN"))
        system_ids: list[str] = []
        for organ in organ_ids:
            system_ids.extend(_neighbours(graph, organ, "ORGAN_DALAM_SISTEM"))

        answer_sets = {
            0: (_names(graph, symptom_ids), "Penyakit->Gejala"),
            1: (_names(graph, organ_ids), "Penyakit->Gejala->Organ"),
            2: (_names(graph, system_ids), "Penyakit->Gejala->Organ->SistemTubuh"),
            3: (_names(graph, _neighbours(graph, nid, "DIOLEH_MIKROORGANISME")), "Penyakit->Mikroorganisme"),
            4: (_names(graph, _neighbours(graph, nid, "DIPICU_OLEH")), "Penyakit->FaktorRisiko"),
            5: (_names(graph, _neighbours(graph, nid, "MENYEBABKAN_KOMPLIKASI")), "Penyakit->Komplikasi"),
            6: (_names(graph, _neighbours(graph, nid, "DIDIAGNOSIS_DENGAN")), "Penyakit->PemeriksaanMedis"),
            7: (_names(graph, _neighbours(graph, nid, "DICEGAH_DENGAN")), "Penyakit->Pencegahan"),
            8: (_names(graph, _neighbours(graph, nid, "DIOBATI_DENGAN")), "Penyakit->Pengobatan->Obat"),
            9: (
                [f"{graph.nodes[t].nama} ({graph.nodes[a].nama})"
                 for t in _neighbours(graph, nid, "PENYAKIT_MENGGUNAKAN_OBAT")
                 for a in _neighbours(graph, t, "OBAT_MENGANDUNG_ZAT_AKTIF")
                 if t in graph.nodes and a in graph.nodes],
                "Penyakit->Obat->ZatAktif",
            ),
        }

        for template_index, (kind, difficulty, pattern) in enumerate(TEMPLATES):
            answers, path = answer_sets[template_index]
            if not answers:
                continue
            if template_index == 8:
                treatments = _names(graph, _neighbours(graph, nid, "DIOBATI_DENGAN"), 5)
                medicines = _names(graph, _neighbours(graph, nid, "PENYAKIT_MENGGUNAKAN_OBAT"), 5)
                answers = treatments + medicines
                if not answers:
                    continue
            if template_index == 1 and not organ_ids:
                continue
            if template_index == 2 and not system_ids:
                continue
            add(
                pattern.format(penyakit=name), difficulty, kind,
                "; ".join(answers[:8]), [nid], path,
                doc_ids if template_index in {0, 6, 7} else [],
            )

    # Pertanyaan perbandingan dan agregasi
    categories: dict[str, list[Any]] = {}
    for node in graph.nodes.values():
        if node.label == "Penyakit" and node.kategori:
            categories.setdefault(node.kategori, []).append(node)
    for category, items in categories.items():
        if len(rows) >= target_count - len(UNANSWERABLE) or len(items) < 2:
            continue
        left, right = items[:2]
        left_symptoms = set(_names(graph, _neighbours(graph, left.id_node, "MEMILIKI_GEJALA")))
        right_symptoms = set(_names(graph, _neighbours(graph, right.id_node, "MEMILIKI_GEJALA")))
        if not left_symptoms and not right_symptoms:
            continue
        shared = sorted(left_symptoms & right_symptoms)
        answer = "Gejala bersama: " + (", ".join(shared) if shared else "tidak tercatat")
        add(
            f"Bandingkan gejala {left.nama} dan {right.nama} dalam kategori {category}.",
            "sulit", "perbandingan", answer,
            [left.id_node, right.id_node], "Penyakit->Gejala", [],
        )

    symptom_counts = sorted(
        ((n.id_node, len(_neighbours(graph, n.id_node, "MEMILIKI_GEJALA"))) for n in diseases),
        key=lambda pair: pair[1], reverse=True,
    )[:5]
    if symptom_counts:
        answer = ", ".join(f"{graph.nodes[i].nama} ({count} gejala)" for i, count in symptom_counts if i in graph.nodes)
        add(
            "Penyakit apa saja yang memiliki variasi gejala terbanyak dalam dataset ini?",
            "sulit", "agregasi", answer,
            [i for i, _ in symptom_counts], "Penyakit->Gejala", [],
        )

    for question in UNANSWERABLE:
        add(
            question, "sulit", "tidak_tersedia", "", [],
            "", [], answerable=False,
        )

    return rows[: config.MAX_QUESTIONS]
