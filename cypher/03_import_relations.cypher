// Import relasi per jenis. Relationship type ditulis statis.
// Jalankan setelah 01_constraints.cypher dan 02_import_nodes.cypher.

// MEMILIKI_GEJALA: Penyakit memiliki manifestasi gejala menurut sumber.
LOAD CSV WITH HEADERS FROM 'file:///relations_MEMILIKI_GEJALA.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`MEMILIKI_GEJALA` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// GEJALA_PADA_ORGAN: Gejala memiliki lokasi anatomi pada organ tertentu.
LOAD CSV WITH HEADERS FROM 'file:///relations_GEJALA_PADA_ORGAN.csv' AS row
MATCH (a:`Gejala` {id_node: row.id_sumber}), (b:`Organ` {id_node: row.id_target})
MERGE (a)-[r:`GEJALA_PADA_ORGAN` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// ORGAN_DALAM_SISTEM: Organ merupakan bagian dari sistem tubuh.
LOAD CSV WITH HEADERS FROM 'file:///relations_ORGAN_DALAM_SISTEM.csv' AS row
MATCH (a:`Organ` {id_node: row.id_sumber}), (b:`SistemTubuh` {id_node: row.id_target})
MERGE (a)-[r:`ORGAN_DALAM_SISTEM` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// DISEBABKAN_OLEH: Penyakit memiliki penyebab yang tercatat pada sumber.
LOAD CSV WITH HEADERS FROM 'file:///relations_DISEBABKAN_OLEH.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`DISEBABKAN_OLEH` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// DIOLEH_MIKROORGANISME: Penyakit disebabkan oleh mikroorganisme patogen.
LOAD CSV WITH HEADERS FROM 'file:///relations_DIOLEH_MIKROORGANISME.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b:`Mikroorganisme` {id_node: row.id_target})
MERGE (a)-[r:`DIOLEH_MIKROORGANISME` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// DIPICU_OLEH: Penyakit memiliki faktor risiko yang tercatat pada sumber.
LOAD CSV WITH HEADERS FROM 'file:///relations_DIPICU_OLEH.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`DIPICU_OLEH` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// FAKTORRISIKO_TERKAIT_KONDISI: Faktor risiko berkaitan dengan kondisi medis tertentu.
LOAD CSV WITH HEADERS FROM 'file:///relations_FAKTORRISIKO_TERKAIT_KONDISI.csv' AS row
MATCH (a:`FaktorRisiko` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`FAKTORRISIKO_TERKAIT_KONDISI` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// MENYEBABKAN_KOMPLIKASI: Penyakit dapat menimbulkan komplikasi.
LOAD CSV WITH HEADERS FROM 'file:///relations_MENYEBABKAN_KOMPLIKASI.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`MENYEBABKAN_KOMPLIKASI` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// KOMPLIKASI_PADA_ORGAN: Komplikasi terjadi pada organ tertentu.
LOAD CSV WITH HEADERS FROM 'file:///relations_KOMPLIKASI_PADA_ORGAN.csv' AS row
MATCH (a:`Komplikasi` {id_node: row.id_sumber}), (b:`Organ` {id_node: row.id_target})
MERGE (a)-[r:`KOMPLIKASI_PADA_ORGAN` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// DIDIAGNOSIS_DENGAN: Penyakit dapat didiagnosis dengan pemeriksaan medis.
LOAD CSV WITH HEADERS FROM 'file:///relations_DIDIAGNOSIS_DENGAN.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`DIDIAGNOSIS_DENGAN` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// DIOBATI_DENGAN: Penyakit memiliki pilihan pengobatan.
LOAD CSV WITH HEADERS FROM 'file:///relations_DIOBATI_DENGAN.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`DIOBATI_DENGAN` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// PENYAKIT_MENGGUNAKAN_OBAT: Penyakit ditangani dengan obat tertentu menurut sumber.
LOAD CSV WITH HEADERS FROM 'file:///relations_PENYAKIT_MENGGUNAKAN_OBAT.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`PENYAKIT_MENGGUNAKAN_OBAT` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// OBAT_MENGANDUNG_ZAT_AKTIF: Obat mengandung zat aktif tertentu menurut RxNorm/Wikidata.
LOAD CSV WITH HEADERS FROM 'file:///relations_OBAT_MENGANDUNG_ZAT_AKTIF.csv' AS row
MATCH (a:`Obat` {id_node: row.id_sumber}), (b:`ZatAktif` {id_node: row.id_target})
MERGE (a)-[r:`OBAT_MENGANDUNG_ZAT_AKTIF` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// DICEGAH_DENGAN: Penyakit memiliki upaya pencegahan.
LOAD CSV WITH HEADERS FROM 'file:///relations_DICEGAH_DENGAN.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b:`Pencegahan` {id_node: row.id_target})
MERGE (a)-[r:`DICEGAH_DENGAN` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// MERUPAKAN_SUBKELAS_DARI: Penyakit merupakan subkelas dari kondisi medis induk.
LOAD CSV WITH HEADERS FROM 'file:///relations_MERUPAKAN_SUBKELAS_DARI.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`MERUPAKAN_SUBKELAS_DARI` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// PENYAKIT_PADA_SISTEM: Penyakit terutama memengaruhi sistem tubuh tertentu.
LOAD CSV WITH HEADERS FROM 'file:///relations_PENYAKIT_PADA_SISTEM.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b:`SistemTubuh` {id_node: row.id_target})
MERGE (a)-[r:`PENYAKIT_PADA_SISTEM` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// TERKAIT_KONDISI_MEDIS: Penyakit memiliki kaitan dengan kondisi medis lain.
LOAD CSV WITH HEADERS FROM 'file:///relations_TERKAIT_KONDISI_MEDIS.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`TERKAIT_KONDISI_MEDIS` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// DIDOKUMENTASIKAN_DALAM: Penyakit dijelaskan dalam dokumen medis.
LOAD CSV WITH HEADERS FROM 'file:///relations_DIDOKUMENTASIKAN_DALAM.csv' AS row
MATCH (a:`Penyakit` {id_node: row.id_sumber}), (b:`DokumenMedis` {id_node: row.id_target})
MERGE (a)-[r:`DIDOKUMENTASIKAN_DALAM` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// MEMILIKI_POTONGAN: Dokumen medis dipecah menjadi potongan teks.
LOAD CSV WITH HEADERS FROM 'file:///relations_MEMILIKI_POTONGAN.csv' AS row
MATCH (a:`DokumenMedis` {id_node: row.id_sumber}), (b:`PotonganDokumen` {id_node: row.id_target})
MERGE (a)-[r:`MEMILIKI_POTONGAN` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// POTONGAN_MENYEBUTKAN_ENTITAS: Potongan dokumen menyebut entitas graph tertentu.
LOAD CSV WITH HEADERS FROM 'file:///relations_POTONGAN_MENYEBUTKAN_ENTITAS.csv' AS row
MATCH (a:`PotonganDokumen` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`POTONGAN_MENYEBUTKAN_ENTITAS` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// DOKUMEN_MENDESKRIPSIKAN_ENTITAS: Dokumen medis mendeskripsikan entitas graph tertentu.
LOAD CSV WITH HEADERS FROM 'file:///relations_DOKUMEN_MENDESKRIPSIKAN_ENTITAS.csv' AS row
MATCH (a:`DokumenMedis` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`DOKUMEN_MENDESKRIPSIKAN_ENTITAS` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;

// PERTANYAAN_MENGGUNAKAN_DOKUMEN: Pertanyaan evaluasi didukung oleh dokumen medis.
LOAD CSV WITH HEADERS FROM 'file:///relations_PERTANYAAN_MENGGUNAKAN_DOKUMEN.csv' AS row
MATCH (a:`Pertanyaan` {id_node: row.id_sumber}), (b {id_node: row.id_target})
MERGE (a)-[r:`PERTANYAAN_MENGGUNAKAN_DOKUMEN` {id_relasi: row.id_relasi}]->(b)
SET r.sumber_referensi = row.sumber_referensi,
    r.tingkat_verifikasi = row.tingkat_verifikasi,
    r.catatan = row.catatan;
