"""Konfigurasi pusat pipeline.

Nama file, identifier, dan kolom internal menggunakan bahasa Inggris sesuai
izin pada PRD. Seluruh nilai yang ditampilkan tetap Bahasa Indonesia.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
REPORTS = ROOT / "reports"
CYPHER = ROOT / "cypher"
DOCS = ROOT / "docs"

for _dir in (RAW, PROCESSED, REPORTS, CYPHER, DOCS):
    _dir.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Target kuantitatif (PRD bagian 2 dan 3)
# ---------------------------------------------------------------------------
TARGETS = {
    "Penyakit": (100, 150),
    "Gejala": (250, 350),
    "Organ": (70, 100),
    "SistemTubuh": (12, 15),
    "FaktorRisiko": (150, 200),
    "Penyebab": (100, 150),
    "Mikroorganisme": (80, 120),
    "Obat": (150, 200),
    "ZatAktif": (100, 150),
    "Pengobatan": (100, 150),
    "Pencegahan": (100, 150),
    "Komplikasi": (100, 150),
    "PemeriksaanMedis": (80, 120),
    "KondisiMedis": (50, 100),
}

MIN_KNOWLEDGE_NODES = 1500
MIN_RELATIONS = 4000
MIN_DOCUMENTS = 150
MAX_DOCUMENTS = 250
MIN_CHUNKS = 500
MAX_CHUNKS = 1000
MIN_QUESTIONS = 150
MAX_QUESTIONS = 200

CHUNK_SIZE = 1100
CHUNK_OVERLAP = 150
DOCUMENT_LIMIT = 160
TRANSLATE_MAX_CHARS = 1400

# ---------------------------------------------------------------------------
# Sistem tubuh (14 sistem, sesuai rentang target 12-15)
# ---------------------------------------------------------------------------
SYSTEMS: dict[str, dict[str, str]] = {
    "kardiovaskular": {
        "nama": "Sistem Kardiovaskular",
        "deskripsi": "Sistem yang terdiri dari jantung dan pembuluh darah untuk mengalirkan darah ke seluruh tubuh.",
    },
    "pernapasan": {
        "nama": "Sistem Pernapasan",
        "deskripsi": "Sistem yang bertugas memasukkan oksigen dan mengeluarkan karbon dioksida melalui paru-paru dan saluran napas.",
    },
    "pencernaan": {
        "nama": "Sistem Pencernaan",
        "deskripsi": "Sistem yang mengolah makanan menjadi nutrisi melalui mulut, lambung, usus, hati, dan pankreas.",
    },
    "saraf": {
        "nama": "Sistem Saraf",
        "deskripsi": "Sistem yang mengendalikan fungsi tubuh melalui otak, sumsum tulang belakang, dan saraf.",
    },
    "endokrin": {
        "nama": "Sistem Endokrin",
        "deskripsi": "Sistem kelenjar yang menghasilkan hormon untuk mengatur pertumbuhan, metabolisme, dan reproduksi.",
    },
    "imun": {
        "nama": "Sistem Imun",
        "deskripsi": "Sistem pertahanan tubuh yang mengenali dan melawan patogen serta sel abnormal.",
    },
    "integumen": {
        "nama": "Sistem Integumen",
        "deskripsi": "Sistem pelindung tubuh yang terdiri dari kulit, rambut, kuku, dan kelenjar terkait.",
    },
    "urinaria": {
        "nama": "Sistem Urinaria",
        "deskripsi": "Sistem yang menyaring darah, menghasilkan urine, dan membuang limbah melalui ginjal serta saluran kemih.",
    },
    "muskuloskeletal": {
        "nama": "Sistem Muskuloskeletal",
        "deskripsi": "Sistem yang memberi bentuk, dukungan, dan gerak melalui tulang, otot, sendi, serta jaringan ikat.",
    },
    "reproduksi": {
        "nama": "Sistem Reproduksi",
        "deskripsi": "Sistem organ yang berperan dalam pembentukan sel germinal dan proses reproduksi.",
    },
    "hematopoietik": {
        "nama": "Sistem Hematopoietik",
        "deskripsi": "Sistem pembentukan darah dan komponennya yang terpusat pada sumsum tulang.",
    },
    "limfatik": {
        "nama": "Sistem Limfatik",
        "deskripsi": "Sistem limfa, kelenjar limfe, dan limpa yang menjaga cairan tubuh serta respons imun.",
    },
    "penglihatan": {
        "nama": "Sistem Indra Penglihatan",
        "deskripsi": "Sistem indra yang menerima cahaya melalui mata dan menerjemahkannya menjadi penglihatan.",
    },
    "pendengaran": {
        "nama": "Sistem Indra Pendengaran",
        "deskripsi": "Sistem indra yang menangkap suara melalui telinga dan mengirimkannya ke otak.",
    },
}

# ---------------------------------------------------------------------------
# Jenis relasi terdaftar
# ---------------------------------------------------------------------------
RELATION_TYPES: dict[str, dict[str, str]] = {
    "MEMILIKI_GEJALA": {"dari": "Penyakit", "ke": "Gejala", "deskripsi": "Penyakit memiliki manifestasi gejala menurut sumber."},
    "GEJALA_PADA_ORGAN": {"dari": "Gejala", "ke": "Organ", "deskripsi": "Gejala memiliki lokasi anatomi pada organ tertentu."},
    "ORGAN_DALAM_SISTEM": {"dari": "Organ", "ke": "SistemTubuh", "deskripsi": "Organ merupakan bagian dari sistem tubuh."},
    "DISEBABKAN_OLEH": {"dari": "Penyakit", "ke": "Penyebab", "deskripsi": "Penyakit memiliki penyebab yang tercatat pada sumber."},
    "DIOLEH_MIKROORGANISME": {"dari": "Penyakit", "ke": "Mikroorganisme", "deskripsi": "Penyakit disebabkan oleh mikroorganisme patogen."},
    "DIPICU_OLEH": {"dari": "Penyakit", "ke": "FaktorRisiko", "deskripsi": "Penyakit memiliki faktor risiko yang tercatat pada sumber."},
    "FAKTORRISIKO_TERKAIT_KONDISI": {"dari": "FaktorRisiko", "ke": "KondisiMedis", "deskripsi": "Faktor risiko berkaitan dengan kondisi medis tertentu."},
    "MENYEBABKAN_KOMPLIKASI": {"dari": "Penyakit", "ke": "Komplikasi", "deskripsi": "Penyakit dapat menimbulkan komplikasi."},
    "KOMPLIKASI_PADA_ORGAN": {"dari": "Komplikasi", "ke": "Organ", "deskripsi": "Komplikasi terjadi pada organ tertentu."},
    "DIDIAGNOSIS_DENGAN": {"dari": "Penyakit", "ke": "PemeriksaanMedis", "deskripsi": "Penyakit dapat didiagnosis dengan pemeriksaan medis."},
    "DIOBATI_DENGAN": {"dari": "Penyakit", "ke": "Pengobatan", "deskripsi": "Penyakit memiliki pilihan pengobatan."},
    "PENYAKIT_MENGGUNAKAN_OBAT": {"dari": "Penyakit", "ke": "Obat", "deskripsi": "Penyakit ditangani dengan obat tertentu menurut sumber."},
    "OBAT_MENGANDUNG_ZAT_AKTIF": {"dari": "Obat", "ke": "ZatAktif", "deskripsi": "Obat mengandung zat aktif tertentu menurut RxNorm/Wikidata."},
    "DICEGAH_DENGAN": {"dari": "Penyakit", "ke": "Pencegahan", "deskripsi": "Penyakit memiliki upaya pencegahan."},
    "MERUPAKAN_SUBKELAS_DARI": {"dari": "Penyakit", "ke": "KondisiMedis", "deskripsi": "Penyakit merupakan subkelas dari kondisi medis induk."},
    "PENYAKIT_PADA_SISTEM": {"dari": "Penyakit", "ke": "SistemTubuh", "deskripsi": "Penyakit terutama memengaruhi sistem tubuh tertentu."},
    "TERKAIT_KONDISI_MEDIS": {"dari": "Penyakit", "ke": "KondisiMedis", "deskripsi": "Penyakit memiliki kaitan dengan kondisi medis lain."},
    "DIDOKUMENTASIKAN_DALAM": {"dari": "Penyakit", "ke": "DokumenMedis", "deskripsi": "Penyakit dijelaskan dalam dokumen medis."},
    "MEMILIKI_POTONGAN": {"dari": "DokumenMedis", "ke": "PotonganDokumen", "deskripsi": "Dokumen medis dipecah menjadi potongan teks."},
    "POTONGAN_MENYEBUTKAN_ENTITAS": {"dari": "PotonganDokumen", "ke": None, "deskripsi": "Potongan dokumen menyebut entitas graph tertentu."},
    "DOKUMEN_MENDESKRIPSIKAN_ENTITAS": {"dari": "DokumenMedis", "ke": None, "deskripsi": "Dokumen medis mendeskripsikan entitas graph tertentu."},
    "PERTANYAAN_MENGGUNAKAN_DOKUMEN": {"dari": "Pertanyaan", "ke": "DokumenMedis", "deskripsi": "Pertanyaan evaluasi didukung oleh dokumen medis."},
}

VERIFICATION_LEVELS = {"terverifikasi", "perlu_verifikasi"}

SOURCE_TYPES = {
    "wikidata": "Wikidata",
    "medlineplus": "MedlinePlus (National Library of Medicine, NIH)",
    "rxnorm": "RxNorm (National Library of Medicine, NIH)",
    "klasifikasi": "Klasifikasi proyek berdasarkan taksonomi anatomi dan MedlinePlus",
    "turunan": "Turutan dari fakta sumber yang tercantum pada catatan",
}

TANGGAL_AKSI = "2026-11-23"
