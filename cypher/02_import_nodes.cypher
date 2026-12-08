// Import node dari file per-label. MERGE membuat proses idempotent.
// Salin seluruh CSV dari data/processed ke folder import Neo4j terlebih dahulu.

LOAD CSV WITH HEADERS FROM 'file:///nodes_DokumenMedis.csv' AS row
MERGE (n:`DokumenMedis` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_FaktorRisiko.csv' AS row
MERGE (n:`FaktorRisiko` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Gejala.csv' AS row
MERGE (n:`Gejala` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Komplikasi.csv' AS row
MERGE (n:`Komplikasi` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_KondisiMedis.csv' AS row
MERGE (n:`KondisiMedis` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Mikroorganisme.csv' AS row
MERGE (n:`Mikroorganisme` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Obat.csv' AS row
MERGE (n:`Obat` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Organ.csv' AS row
MERGE (n:`Organ` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_PemeriksaanMedis.csv' AS row
MERGE (n:`PemeriksaanMedis` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Pencegahan.csv' AS row
MERGE (n:`Pencegahan` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Pengobatan.csv' AS row
MERGE (n:`Pengobatan` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Penyakit.csv' AS row
MERGE (n:`Penyakit` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Penyebab.csv' AS row
MERGE (n:`Penyebab` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_Pertanyaan.csv' AS row
MERGE (n:`Pertanyaan` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_PotonganDokumen.csv' AS row
MERGE (n:`PotonganDokumen` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_SistemTubuh.csv' AS row
MERGE (n:`SistemTubuh` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

LOAD CSV WITH HEADERS FROM 'file:///nodes_ZatAktif.csv' AS row
MERGE (n:`ZatAktif` {id_node: row.id_node})
SET
    n.nama = row.nama,
    n.deskripsi = row.deskripsi,
    n.kategori = row.kategori,
    n.alias = row.alias,
    n.nama_inggris = row.nama_inggris,
    n.sumber_referensi = row.sumber_referensi,
    n.judul_sumber = row.judul_sumber,
    n.url_sumber = row.url_sumber,
    n.nama_penerbit = row.nama_penerbit,
    n.tanggal_publikasi = row.tanggal_publikasi,
    n.tanggal_akses = row.tanggal_akses,
    n.jenis_sumber = row.jenis_sumber,
    n.tingkat_verifikasi = row.tingkat_verifikasi,
    n.catatan = row.catatan;

// Properti tambahan dokumen, potongan, dan pertanyaan
LOAD CSV WITH HEADERS FROM 'file:///dokumen.csv' AS row
MATCH (d:DokumenMedis {id_node: row.id_dokumen})
SET d.judul = row.judul, d.isi = row.isi, d.kategori_dokumen = row.kategori,
    d.entitas_tersebut = row.entitas_tersebut;

LOAD CSV WITH HEADERS FROM 'file:///potongan_dokumen.csv' AS row
MATCH (p:PotonganDokumen {id_node: row.id_potongan})
SET p.isi = row.isi, p.nomor_urutan = toInteger(row.nomor_urutan),
    p.id_dokumen = row.id_dokumen, p.entitas_tersebut = row.entitas_tersebut;

LOAD CSV WITH HEADERS FROM 'file:///pertanyaan.csv' AS row
MATCH (q:Pertanyaan {id_node: row.id_pertanyaan})
SET q.teks_pertanyaan = row.teks_pertanyaan,
    q.tingkat_kesulitan = row.tingkat_kesulitan,
    q.jenis_pertanyaan = row.jenis_pertanyaan,
    q.jawaban_referensi = row.jawaban_referensi,
    q.entitas_target = row.entitas_target,
    q.jalur_relasi = row.jalur_relasi,
    q.dokumen_pendukung = row.dokumen_pendukung,
    q.status_dapat_dijawab = row.status_dapat_dijawab;
