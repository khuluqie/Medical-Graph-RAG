"""Pemetaan schema graph — sumber: dataset CSV (`data/processed/*.csv`) dan
`docs/struktur-graf.md`.

Status verifikasi terhadap database aktual:
- `csv`      : terverifikasi dari file dataset di repository.
- `db`       : menunggu discovery Neo4j (lihat docs/database-discovery.md).

Jangan mengubah nama label/relationship — PRD 6.4: pertahankan nama asli.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class NodeLabelSpec:
    label: str
    id_property: str
    name_property: str = "nama"
    description_property: str = "deskripsi"
    source: str = "db"  # db = terverifikasi lewat discovery reports/discovery.json
    extra_properties: tuple[str, ...] = field(default=tuple())
    notes: str = ""


@dataclass(frozen=True)
class RelationSpec:
    type: str
    from_labels: tuple[str, ...]
    to_labels: tuple[str, ...] | None  # None = target fleksibel (entitas apa pun)
    id_property: str = "id_relasi"
    source: str = "csv"


# --- Label node (17) -------------------------------------------------------
# Pengetahuan + dokumen + chunk + pertanyaan evaluasi.
KNOWLEDGE_LABELS: tuple[str, ...] = (
    "Penyakit", "Gejala", "Organ", "SistemTubuh", "FaktorRisiko", "Penyebab",
    "Mikroorganisme", "Obat", "ZatAktif", "Pengobatan", "Pencegahan",
    "Komplikasi", "PemeriksaanMedis", "KondisiMedis",
)

DOCUMENT_LABEL = "DokumenMedis"
CHUNK_LABEL = "PotonganDokumen"
QUESTION_LABEL = "Pertanyaan"

NODE_SPECS: tuple[NodeLabelSpec, ...] = (
    tuple(
        NodeLabelSpec(label=lbl, id_property="id_node")
        for lbl in KNOWLEDGE_LABELS
    )
    + (
        # Fakta DB: DokumenMedis TIDAK punya properti id_dokumen; id unik = id_node.
        NodeLabelSpec(
            label=DOCUMENT_LABEL,
            id_property="id_node",
            extra_properties=("judul", "isi", "url_sumber", "nama_penerbit",
                              "tanggal_publikasi", "tanggal_akses",
                              "jenis_sumber", "tingkat_verifikasi", "kategori_dokumen"),
            notes="id_dokumen tidak ada di node; PotonganDokumen.id_dokumen merujuk ke id_node ini.",
        ),
        NodeLabelSpec(
            label=CHUNK_LABEL,
            id_property="id_node",
            extra_properties=("id_dokumen", "nomor_urutan", "isi", "url_sumber",
                              "nama_penerbit", "tanggal_akses",
                              "jenis_sumber", "tingkat_verifikasi"),
            notes="id_potongan TIDAK ADA di DB; induk dokumen lewat relasi MEMILIKI_POTONGAN + properti id_dokumen.",
        ),
        NodeLabelSpec(
            label=QUESTION_LABEL,
            id_property="id_node",
            extra_properties=("teks_pertanyaan", "tingkat_kesulitan",
                              "jenis_pertanyaan", "jawaban_referensi",
                              "entitas_target", "jalur_relasi", "dokumen_pendukung",
                              "status_dapat_dijawab"),
            notes="id_pertanyaan TIDAK ADA di DB; id unik = id_node.",
        ),
    )
)

# --- Chunk & dokumen (properti inti yang dipakai retrieval) ----------------
# Fakta DB (discovery 2026-12-07): SEMUA label memakai `id_node` sebagai id unik.
# `id_potongan` dan `id_pertanyaan` TIDAK ADA di database.
CHUNK_ID_PROPERTY = "id_node"             # contoh: DOKUMENMEDIS_x_C001
CHUNK_TEXT_PROPERTY = "isi"
CHUNK_DOC_LINK_PROPERTY = "id_dokumen"    # merujuk ke DokumenMedis.id_node
CHUNK_URL_PROPERTY = "url_sumber"
CHUNK_ORDER_PROPERTY = "nomor_urutan"

DOC_ID_PROPERTY = "id_node"               # contoh: DOKUMENMEDIS_leukemia_myeloid_akut
DOC_TITLE_PROPERTY = "judul"
DOC_TEXT_PROPERTY = "isi"
DOC_URL_PROPERTY = "url_sumber"
# Catatan: properti `id_dokumen` TIDAK ADA pada node DokumenMedis;
# hanya PotonganDokumen yang menyimpannya sebagai referensi silang.

# --- Relationship (23 tipe, arah sesuai src/config.py) ---------------------
RELATION_SPECS: tuple[RelationSpec, ...] = (
    RelationSpec("MEMILIKI_GEJALA", ("Penyakit",), ("Gejala",)),
    RelationSpec("GEJALA_PADA_ORGAN", ("Gejala",), ("Organ",)),
    RelationSpec("ORGAN_DALAM_SISTEM", ("Organ",), ("SistemTubuh",)),
    RelationSpec("DISEBABKAN_OLEH", ("Penyakit",), ("Penyebab",)),
    RelationSpec("DIOLEH_MIKROORGANISME", ("Penyakit",), ("Mikroorganisme",)),
    RelationSpec("DIPICU_OLEH", ("Penyakit",), ("FaktorRisiko",)),
    # Catatan: relations_FAKTORRISIKO_TERKAIT_KONDISI.csv 0 baris pada ekspor
    # terakhir — jenis tetap sah (terdefinisi di src/config.py), validasi DB
    # yang memutuskan apakah ada data aktual.
    RelationSpec("FAKTORRISIKO_TERKAIT_KONDISI", ("FaktorRisiko",), ("KondisiMedis",)),
    RelationSpec("MENYEBABKAN_KOMPLIKASI", ("Penyakit",), ("Komplikasi",)),
    RelationSpec("KOMPLIKASI_PADA_ORGAN", ("Komplikasi",), ("Organ",)),
    RelationSpec("DIDIAGNOSIS_DENGAN", ("Penyakit",), ("PemeriksaanMedis",)),
    RelationSpec("DIOBATI_DENGAN", ("Penyakit",), ("Pengobatan",)),
    RelationSpec("PENYAKIT_MENGGUNAKAN_OBAT", ("Penyakit",), ("Obat",)),
    RelationSpec("OBAT_MENGANDUNG_ZAT_AKTIF", ("Obat",), ("ZatAktif",)),
    RelationSpec("DICEGAH_DENGAN", ("Penyakit",), ("Pencegahan",)),
    RelationSpec("MERUPAKAN_SUBKELAS_DARI", ("Penyakit",), ("KondisiMedis",)),
    RelationSpec("PENYAKIT_PADA_SISTEM", ("Penyakit",), ("SistemTubuh",)),
    RelationSpec("TERKAIT_KONDISI_MEDIS", ("Penyakit",), ("KondisiMedis",)),
    RelationSpec("DIDOKUMENTASIKAN_DALAM", ("Penyakit",), (DOCUMENT_LABEL,)),
    RelationSpec("MEMILIKI_POTONGAN", (DOCUMENT_LABEL,), (CHUNK_LABEL,)),
    RelationSpec("POTONGAN_MENYEBUTKAN_ENTITAS", (CHUNK_LABEL,), None),
    RelationSpec("DOKUMEN_MENDESKRIPSIKAN_ENTITAS", (DOCUMENT_LABEL,), None),
    RelationSpec("PERTANYAAN_MENGGUNAKAN_DOKUMEN", (QUESTION_LABEL,), (DOCUMENT_LABEL,)),
)

ALL_LABELS: tuple[str, ...] = tuple(s.label for s in NODE_SPECS)
RELATION_TYPES: tuple[str, ...] = tuple(s.type for s in RELATION_SPECS)

# --- Batas retrieval (dari .env / PRD) -------------------------------------
RETRIEVAL_LIMITS_KEYS = (
    "VECTOR_TOP_K", "GRAPH_MAX_HOPS", "GRAPH_MAX_NODES", "GRAPH_MAX_EDGES",
    "GRAPH_QUERY_TIMEOUT_SECONDS",
)


def to_dict() -> dict:
    """Serialisasi pemetaan untuk dokumentasi/status (tanpa secret)."""
    return {
        "node_labels": [
            {
                "label": s.label,
                "id_property": s.id_property,
                "name_property": s.name_property,
                "description_property": s.description_property,
                "extra_properties": list(s.extra_properties),
                "verified_against_db": s.source == "db",
            }
            for s in NODE_SPECS
        ],
        "chunk": {
            "label": CHUNK_LABEL,
            "id_property": CHUNK_ID_PROPERTY,
            "text_property": CHUNK_TEXT_PROPERTY,
            "document_link_property": CHUNK_DOC_LINK_PROPERTY,
        },
        "document": {
            "label": DOCUMENT_LABEL,
            "id_property": DOC_ID_PROPERTY,
            "title_property": DOC_TITLE_PROPERTY,
            "text_property": DOC_TEXT_PROPERTY,
        },
        "relations": [
            {"type": s.type, "from": list(s.from_labels), "to": list(s.to_labels) if s.to_labels else "ANY"}
            for s in RELATION_SPECS
        ],
        "source": "discovery Neo4j 2026-12-07 + data/processed/*.csv + docs/struktur-graf.md",
        "db_verified": True,
    }
