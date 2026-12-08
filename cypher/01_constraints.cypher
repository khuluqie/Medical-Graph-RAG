// Jalankan terlebih dahulu. Aman diulang (idempotent).
// Neo4j 5.x: sintaks CONSTRAINT memakai REQUIRE ... IS UNIQUE.

CREATE CONSTRAINT `Penyakit_id_node` IF NOT EXISTS FOR (n:`Penyakit`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Gejala_id_node` IF NOT EXISTS FOR (n:`Gejala`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Organ_id_node` IF NOT EXISTS FOR (n:`Organ`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `SistemTubuh_id_node` IF NOT EXISTS FOR (n:`SistemTubuh`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `FaktorRisiko_id_node` IF NOT EXISTS FOR (n:`FaktorRisiko`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Penyebab_id_node` IF NOT EXISTS FOR (n:`Penyebab`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Mikroorganisme_id_node` IF NOT EXISTS FOR (n:`Mikroorganisme`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Obat_id_node` IF NOT EXISTS FOR (n:`Obat`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `ZatAktif_id_node` IF NOT EXISTS FOR (n:`ZatAktif`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Pengobatan_id_node` IF NOT EXISTS FOR (n:`Pengobatan`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Pencegahan_id_node` IF NOT EXISTS FOR (n:`Pencegahan`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Komplikasi_id_node` IF NOT EXISTS FOR (n:`Komplikasi`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `PemeriksaanMedis_id_node` IF NOT EXISTS FOR (n:`PemeriksaanMedis`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `KondisiMedis_id_node` IF NOT EXISTS FOR (n:`KondisiMedis`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `DokumenMedis_id_node` IF NOT EXISTS FOR (n:`DokumenMedis`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `PotonganDokumen_id_node` IF NOT EXISTS FOR (n:`PotonganDokumen`) REQUIRE n.id_node IS UNIQUE;
CREATE CONSTRAINT `Pertanyaan_id_node` IF NOT EXISTS FOR (n:`Pertanyaan`) REQUIRE n.id_node IS UNIQUE;

CREATE INDEX `Penyakit_nama` IF NOT EXISTS FOR (n:`Penyakit`) ON (n.nama);
CREATE INDEX `Gejala_nama` IF NOT EXISTS FOR (n:`Gejala`) ON (n.nama);
CREATE INDEX `Organ_nama` IF NOT EXISTS FOR (n:`Organ`) ON (n.nama);
CREATE INDEX `Obat_nama` IF NOT EXISTS FOR (n:`Obat`) ON (n.nama);
CREATE INDEX `DokumenMedis_url_sumber` IF NOT EXISTS FOR (n:`DokumenMedis`) ON (n.url_sumber);
CREATE INDEX `Pertanyaan_jenis_pertanyaan` IF NOT EXISTS FOR (n:`Pertanyaan`) ON (n.jenis_pertanyaan);
