"""Pembangkit seluruh file Cypher untuk Neo4j 5.x.

File dihasilkan dari satu sumber kebenaran (konfigurasi + CSV) agar tidak ada
perbedaan antara struktur data dan pernyataan import. Relationship type dan
label ditulis statis, tanpa sintaks dinamis.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import config

NODE_PROPERTIES = [
    ("nama", "nama"), ("deskripsi", "deskripsi"), ("kategori", "kategori"),
    ("alias", "alias"), ("nama_inggris", "nama_inggris"),
    ("sumber_referensi", "sumber_referensi"), ("judul_sumber", "judul_sumber"),
    ("url_sumber", "url_sumber"), ("nama_penerbit", "nama_penerbit"),
    ("tanggal_publikasi", "tanggal_publikasi"), ("tanggal_akses", "tanggal_akses"),
    ("jenis_sumber", "jenis_sumber"), ("tingkat_verifikasi", "tingkat_verifikasi"),
    ("catatan", "catatan"),
]


def _write(path: Path, content: str) -> None:
    path.write_text(content.strip() + "\n", encoding="utf-8")


def _constraints() -> str:
    lines = [
        "// Jalankan terlebih dahulu. Aman diulang (idempotent).",
        "// Neo4j 5.x: sintaks CONSTRAINT memakai REQUIRE ... IS UNIQUE.",
        "",
    ]
    for label in [*config.TARGETS, "DokumenMedis", "PotonganDokumen", "Pertanyaan"]:
        safe = label.replace("`", "``")
        lines.append(
            f"CREATE CONSTRAINT `{safe}_id_node` IF NOT EXISTS "
            f"FOR (n:`{safe}`) REQUIRE n.id_node IS UNIQUE;"
        )
    lines.append("")
    for label in ["Penyakit", "Gejala", "Organ", "Obat"]:
        lines.append(
            f"CREATE INDEX `{label}_nama` IF NOT EXISTS FOR (n:`{label}`) ON (n.nama);"
        )
    for label, prop in [("DokumenMedis", "url_sumber"), ("Pertanyaan", "jenis_pertanyaan")]:
        lines.append(
            f"CREATE INDEX `{label}_{prop}` IF NOT EXISTS FOR (n:`{label}`) ON (n.{prop});"
        )
    return "\n".join(lines)


def _import_nodes(node_rows: list[dict[str, str]]) -> str:
    labels = sorted({node["label"] for node in node_rows})
    blocks = [
        "// Import node dari file per-label. MERGE membuat proses idempotent.",
        "// Salin seluruh CSV dari data/processed ke folder import Neo4j terlebih dahulu.",
        "",
    ]
    for label in labels:
        sets = ",\n    ".join(f"n.{prop} = row.{column}" for prop, column in NODE_PROPERTIES)
        blocks.append(
            f"LOAD CSV WITH HEADERS FROM 'file:///nodes_{label}.csv' AS row\n"
            f"MERGE (n:`{label}` {{id_node: row.id_node}})\n"
            f"SET\n    {sets};"
        )
        blocks.append("")
    blocks.extend([
        "// Properti tambahan dokumen, potongan, dan pertanyaan",
        "LOAD CSV WITH HEADERS FROM 'file:///dokumen.csv' AS row",
        "MATCH (d:DokumenMedis {id_node: row.id_dokumen})",
        "SET d.judul = row.judul, d.isi = row.isi, d.kategori_dokumen = row.kategori,",
        "    d.entitas_tersebut = row.entitas_tersebut;",
        "",
        "LOAD CSV WITH HEADERS FROM 'file:///potongan_dokumen.csv' AS row",
        "MATCH (p:PotonganDokumen {id_node: row.id_potongan})",
        "SET p.isi = row.isi, p.nomor_urutan = toInteger(row.nomor_urutan),",
        "    p.id_dokumen = row.id_dokumen, p.entitas_tersebut = row.entitas_tersebut;",
        "",
        "LOAD CSV WITH HEADERS FROM 'file:///pertanyaan.csv' AS row",
        "MATCH (q:Pertanyaan {id_node: row.id_pertanyaan})",
        "SET q.teks_pertanyaan = row.teks_pertanyaan,",
        "    q.tingkat_kesulitan = row.tingkat_kesulitan,",
        "    q.jenis_pertanyaan = row.jenis_pertanyaan,",
        "    q.jawaban_referensi = row.jawaban_referensi,",
        "    q.entitas_target = row.entitas_target,",
        "    q.jalur_relasi = row.jalur_relasi,",
        "    q.dokumen_pendukung = row.dokumen_pendukung,",
        "    q.status_dapat_dijawab = row.status_dapat_dijawab;",
        "",
    ])
    return "\n".join(blocks)


def _import_relations(node_rows: list[dict[str, str]], relation_rows: list[dict[str, str]]) -> str:
    label_of = {node["id_node"]: node["label"] for node in node_rows}
    labels_by_kind: dict[str, set[str]] = {}
    for rel in relation_rows:
        target_label = label_of.get(rel["id_target"])
        if target_label:
            labels_by_kind.setdefault(rel["jenis_relasi"], set()).add(target_label)
    blocks = [
        "// Import relasi per jenis. Relationship type ditulis statis.",
        "// Jalankan setelah 01_constraints.cypher dan 02_import_nodes.cypher.",
        "",
    ]
    for kind, spec in config.RELATION_TYPES.items():
        source_label = spec["dari"]
        target_label = spec["ke"]
        actual_targets = labels_by_kind.get(kind, set())
        if len(actual_targets) == 1 and next(iter(actual_targets)) == target_label:
            target_pattern = f"(b:`{target_label}` {{id_node: row.id_target}})"
        else:
            target_pattern = "(b {id_node: row.id_target})"
        blocks.extend([
            f"// {kind}: {spec['deskripsi']}",
            f"LOAD CSV WITH HEADERS FROM 'file:///relations_{kind}.csv' AS row",
            f"MATCH (a:`{source_label}` {{id_node: row.id_sumber}}), {target_pattern}",
            f"MERGE (a)-[r:`{kind}` {{id_relasi: row.id_relasi}}]->(b)",
            "SET r.sumber_referensi = row.sumber_referensi,",
            "    r.tingkat_verifikasi = row.tingkat_verifikasi,",
            "    r.catatan = row.catatan;",
            "",
        ])
    return "\n".join(blocks)


def _verify() -> str:
    checks = [
        ("Total node", "MATCH (n) RETURN count(n) AS total_node;"),
        ("Total relasi", "MATCH ()-[r]->() RETURN count(r) AS total_relasi;"),
        ("Jumlah node per label", "MATCH (n) RETURN labels(n)[0] AS label, count(n) AS jumlah ORDER BY jumlah DESC;"),
        ("Node tanpa sumber", "MATCH (n) WHERE n.url_sumber IS NULL OR n.url_sumber = '' RETURN labels(n)[0] AS label, count(n) AS jumlah;"),
        ("Relasi tanpa sumber", "MATCH ()-[r]->() WHERE r.sumber_referensi IS NULL OR r.sumber_referensi = '' RETURN count(r) AS jumlah;"),
        ("Dokumen tanpa potongan", "MATCH (d:DokumenMedis) WHERE NOT (d)-[:MEMILIKI_POTONGAN]->() RETURN count(d) AS jumlah;"),
        ("Potongan tanpa induk", "MATCH (p:PotonganDokumen) WHERE NOT ()-[:MEMILIKI_POTONGAN]->(p) RETURN count(p) AS jumlah;"),
        ("ID relasi duplikat", "MATCH ()-[r]->() WITH r.id_relasi AS id, count(*) AS n RETURN id, n ORDER BY n DESC LIMIT 10;"),
        ("Contoh jalur multi-hop", "MATCH p=(d:Penyakit)-[:MEMILIKI_GEJALA]->(:Gejala)-[:GEJALA_PADA_ORGAN]->(:Organ)-[:ORGAN_DALAM_SISTEM]->(:SistemTubuh) RETURN p LIMIT 5;"),
    ]
    blocks = ["// Query verifikasi setelah proses import.", ""]
    for title, query in checks:
        blocks.extend([f"// {title}", query, ""])
    return "\n".join(blocks)


def _statistics() -> str:
    return """
// Analisis struktur dan statistik graph (PRD bagian 10).
// Catatan: connected components penuh memerlukan plugin GDS. Alternatif
// tanpa GDS disediakan pada bagian terakhir.

// 1. Total node dan relasi
MATCH (n)
WITH count(n) AS nodes
MATCH ()-[r]->()
RETURN nodes, count(r) AS relationships;

// 2. Jumlah setiap label node
MATCH (n) RETURN labels(n)[0] AS label, count(n) AS jumlah ORDER BY jumlah DESC;

// 3. Jumlah setiap jenis relasi
MATCH ()-[r]->() RETURN type(r) AS jenis_relasi, count(r) AS jumlah ORDER BY jumlah DESC;

// 4. Degree distribution
MATCH (n)
OPTIONAL MATCH (n)-[r]-()
WITH n, count(r) AS degree
RETURN degree, count(n) AS jumlah_node ORDER BY degree;

// 5. Node dengan relasi terbanyak
MATCH (n)
OPTIONAL MATCH (n)-[r]-()
WITH n, count(r) AS degree
RETURN n.id_node, n.nama, labels(n)[0] AS label, degree
ORDER BY degree DESC LIMIT 25;

// 6. Komponen graph (membutuhkan Neo4j Graph Data Science)
//    Pasang plugin GDS lalu jalankan:
//    CALL gds.graph.project('healthGraph', '*', '*');
//    CALL gds.wcc.stream('healthGraph') YIELD nodeId, componentId
//    RETURN gds.util.asNode(nodeId).nama AS nama, componentId
//    ORDER BY componentId LIMIT 50;
// Alternatif tanpa GDS: komponen yang tersambung ke node derajat tertinggi
MATCH (n)
OPTIONAL MATCH (n)-[r]-()
WITH n, count(r) AS degree
WHERE degree = 0
RETURN count(n) AS node_terisolasi;

// 7. Node terisolasi (detail)
MATCH (n)
WHERE NOT (n)--()
RETURN n.id_node, n.nama, labels(n)[0] AS label LIMIT 100;

// 8-12. Contoh jalur multi-hop
MATCH p=(d:Penyakit)-[:MEMILIKI_GEJALA]->(:Gejala)-[:GEJALA_PADA_ORGAN]->(:Organ)-[:ORGAN_DALAM_SISTEM]->(s:SistemTubuh)
RETURN d.nama AS penyakit, s.nama AS sistem, length(p) AS panjang LIMIT 25;

// 13. Penyakit dengan variasi gejala terbanyak
MATCH (d:Penyakit)-[:MEMILIKI_GEJALA]->(g:Gejala)
RETURN d.nama AS penyakit, count(DISTINCT g) AS jumlah_gejala
ORDER BY jumlah_gejala DESC LIMIT 20;

// 14. Penyakit dengan faktor risiko terbanyak
MATCH (d:Penyakit)-[:DIPICU_OLEH]->(f:FaktorRisiko)
RETURN d.nama AS penyakit, count(DISTINCT f) AS jumlah_faktor
ORDER BY jumlah_faktor DESC LIMIT 20;

// 15. Penyakit yang memiliki hubungan dengan komplikasi
MATCH (d:Penyakit)-[:MENYEBABKAN_KOMPLIKASI]->(k:Komplikasi)
RETURN d.nama AS penyakit, collect(DISTINCT k.nama) AS komplikasi
ORDER BY size(komplikasi) DESC LIMIT 20;

// 16. Hubungan penyakit, pengobatan, dan obat
MATCH (d:Penyakit)-[:DIOBATI_DENGAN|PENYAKIT_MENGGUNAKAN_OBAT]->(t)
RETURN d.nama AS penyakit, labels(t)[0] AS jenis, t.nama AS penanganan
ORDER BY penyakit LIMIT 100;

// 17. Rantai obat hingga zat aktif
MATCH p=(d:Penyakit)-[:PENYAKIT_MENGGUNAKAN_OBAT]->(:Obat)-[:OBAT_MENGANDUNG_ZAT_AKTIF]->(:ZatAktif)
RETURN d.nama AS penyakit, [node IN nodes(p) | node.nama] AS jalur LIMIT 25;
""".strip()


def _graphrag_examples() -> str:
    return """
// Contoh query Graph RAG: gabungkan konteks dokumen dan penelusuran graph.
// 1. Ambil potongan dokumen relevan beserta entitas yang disebut
MATCH (d:DokumenMedis)-[:MEMILIKI_POTONGAN]->(p:PotonganDokumen)
WHERE d.nama CONTAINS 'diabetes'
WITH p
MATCH (p)-[:POTONGAN_MENYEBUTKAN_ENTITAS]->(e)
RETURN p.isi AS konteks, collect(DISTINCT e.nama) AS entitas LIMIT 10;

// 2. Jawab pertanyaan multi-hop: gejala → organ → sistem tubuh
MATCH (d:Penyakit {nama: 'diabetes mellitus'})
OPTIONAL MATCH path=(d)-[:MEMILIKI_GEJALA]->(g:Gejala)-[:GEJALA_PADA_ORGAN]->(o:Organ)-[:ORGAN_DALAM_SISTEM]->(s:SistemTubuh)
RETURN d.nama AS penyakit, collect(DISTINCT [g.nama, o.nama, s.nama]) AS jalur;

// 3. Konteks dokumen untuk pertanyaan evaluasi tertentu
MATCH (q:Pertanyaan {id_node: 'PERTANYAAN_001'})-[:PERTANYAAN_MENGGUNAKAN_DOKUMEN]->(d:DokumenMedis)-[:MEMILIKI_POTONGAN]->(p:PotonganDokumen)
RETURN q.teks_pertanyaan, d.judul, collect(p.isi)[0..3] AS potongan;

// 4. Telusuri penyebab hingga mikroorganisme
MATCH (d:Penyakit)-[:DIOLEH_MIKROORGANISME]->(m:Mikroorganisme)
RETURN d.nama AS penyakit, m.nama AS mikroorganisme
ORDER BY penyakit LIMIT 25;

// 5. Agregasi faktor risiko dan komplikasi per kategori penyakit
MATCH (d:Penyakit)
OPTIONAL MATCH (d)-[:DIPICU_OLEH]->(f:FaktorRisiko)
OPTIONAL MATCH (d)-[:MENYEBABKAN_KOMPLIKASI]->(k:Komplikasi)
RETURN d.kategori AS kategori, count(DISTINCT d) AS penyakit,
       count(DISTINCT f) AS faktor_risiko, count(DISTINCT k) AS komplikasi
ORDER BY penyakit DESC;
""".strip()


def _reset() -> str:
    return """// PERINGATAN: file ini TIDAK dijalankan otomatis oleh pipeline.
// Jalankan manual hanya jika ingin menghapus seluruh isi database.
MATCH (n)
DETACH DELETE n;
"""


def write_all(node_rows: list[dict[str, str]], relation_rows: list[dict[str, str]]) -> None:
    _write(config.CYPHER / "01_constraints.cypher", _constraints())
    _write(config.CYPHER / "02_import_nodes.cypher", _import_nodes(node_rows))
    _write(config.CYPHER / "03_import_relations.cypher", _import_relations(node_rows, relation_rows))
    _write(config.CYPHER / "04_verify.cypher", _verify())
    _write(config.CYPHER / "05_statistics.cypher", _statistics())
    _write(config.CYPHER / "06_graphrag_examples.cypher", _graphrag_examples())
    _write(config.CYPHER / "99_reset_manual.cypher", _reset())
