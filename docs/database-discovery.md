# Database Discovery — Neo4j (Fase 0)

- **Timestamp discovery:** 2026-12-07 (UTC+07), skrip: `scripts/db_discovery.py`, laporan mentah: `reports/discovery.json`
- **Sifat operasi:** **read-only** (hanya `MATCH` / `CALL db.*` / `SHOW` / `RETURN`; dijaga `guard_read_only` yang menolak kata kunci tulis)
- **Neo4j:** versi **2026.09.0**, edition **enterprise** (dari endpoint HTTP `localhost:7474`)
- **Database aktif:** `neo4j` (default, `online`) di `bolt://localhost:7687`
- **Database lain terdeteksi (tidak disentuh):** `pertemuan-2`, `pertemuan-3`, `pertemuan-5`, `pertemuan-6`, `tugas-akhir`, `system`
- **Driver Python:** `neo4j 6.4.1` — koneksi, autentikasi, `RETURN 1`, dan penutupan driver terverifikasi

## 1. Query yang digunakan (ringkas)

| # | Tujuan | Cypher |
|---|---|---|
| 1 | Koneksi | `RETURN 1 AS ok` |
| 2 | Database tersedia | `SHOW DATABASES YIELD name, currentStatus, default, address ...` |
| 3 | Label | `CALL db.labels() YIELD label ...` |
| 4 | Tipe relasi | `CALL db.relationshipTypes() YIELD relationshipType ...` |
| 5 | Property key | `CALL db.propertyKeys() YIELD propertyKey ...` |
| 6 | Jumlah node/label | `MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) ...` |
| 7 | Jumlah relasi/tipe | `MATCH ()-[r]->() RETURN type(r) AS type, count(*) ...` |
| 8 | Pemakaian property/label | `MATCH (n) UNWIND labels(n) AS label UNWIND keys(n) AS key ...` |
| 9 | Constraint & index | `SHOW CONSTRAINTS` dan `SHOW INDEXES ...` |
| 10 | Sampel node/relasi | `MATCH (n) ... LIMIT 5`, `MATCH ()-[r]->() ... LIMIT 5` |
| 11 | Integritas | lihat §4 |

> Catatan: `CALL db.components()` gagal (`ClientError`) pada versi ini; versi diperoleh lewat HTTP 7474.

## 2. Node (17 label, 2.754 node)

| Label | Jumlah | ID unik | Property inti |
|---|---:|---|---|
| PotonganDokumen | 545 | `id_node` | `isi`, `id_dokumen`, `nomor_urutan`, `url_sumber` |
| Gejala | 350 | `id_node` | `nama`, `deskripsi`, `kategori`, `nama_inggris` |
| Obat | 200 | `id_node` | `nama`, `deskripsi`, `nama_inggris` |
| FaktorRisiko | 183 | `id_node` | `nama`, `deskripsi` |
| Pertanyaan | 180 | `id_node` | `teks_pertanyaan`, `jenis_pertanyaan`, `jawaban_referensi`, `entitas_target`, `jalur_relasi`, `dokumen_pendukung`, `status_dapat_dijawab` |
| DokumenMedis | 160 | `id_node` | `judul`, `isi`, `url_sumber`, `kategori_dokumen`, `nama_penerbit` |
| Pengobatan | 150 | `id_node` | `nama`, `deskripsi` |
| Penyebab | 150 | `id_node` | `nama`, `deskripsi` |
| ZatAktif | 150 | `id_node` | `nama`, `deskripsi`, `nama_inggris` |
| Penyakit | 128 | `id_node` | `nama`, `deskripsi`, `kategori`, `nama_inggris` |
| PemeriksaanMedis | 120 | `id_node` | `nama`, `deskripsi` |
| Mikroorganisme | 114 | `id_node` | `nama`, `deskripsi` |
| KondisiMedis | 100 | `id_node` | `nama`, `deskripsi` |
| Organ | 96 | `id_node` | `nama`, `deskripsi` |
| Pencegahan | 90 | `id_node` | `nama`, `deskripsi` |
| Komplikasi | 24 | `id_node` | `nama`, `deskripsi` |
| SistemTubuh | 14 | `id_node` | `nama`, `deskripsi` |

**Total = 2.754** — persis sama dengan `nodes.csv` (2.754 baris) per label.

### Temuan property kritis (membantah asumsi PRD)

- **Semua 17 label memakai `id_node`** sebagai ID unik — termasuk DokumenMedis, PotonganDokumen, Pertanyaan.
- **`id_potongan` TIDAK ADA** di database (peringatan server: *"property key does not exist"*).
- **`id_pertanyaan` TIDAK ADA** di database.
- **`id_dokumen` hanya ada di PotonganDokumen** sebagai referensi silang ke `DokumenMedis.id_node` (bukan id unik dokumen).
- Induk chunk terhubung lewat **relasi `MEMILIKI_POTONGAN` (545 = semua chunk)** dan `PotonganDokumen.id_dokumen`.
- **`embedding` TIDAK ADA** pada property mana pun → belum ada embedding tersimpan (Fase 3).

## 3. Relationship (20 tipe aktif dari 22 tedefinisi, 3.911 relasi)

| Tipe | DB | | Tipe | DB |
|---|---:|---|---|---:|
| MEMILIKI_POTONGAN | 545 | | DISEBABKAN_OLEH | 159 |
| POTONGAN_MENYEBUTKAN_ENTITAS | 495 | | TERKAIT_KONDISI_MEDIS | 152 |
| MEMILIKI_GEJALA | 462 | | PENYAKIT_PADA_SISTEM | 128 |
| DOKUMEN_MENDESKRIPSIKAN_ENTITAS | 391 | | DIOLEH_MIKROORGANISME | 108 |
| DIOBATI_DENGAN | 262 | | DICEGAH_DENGAN | 96 |
| DIPICU_OLEH | 214 | | ORGAN_DALAM_SISTEM | 85 |
| OBAT_MENGANDUNG_ZAT_AKTIF | 200 | | MENYEBABKAN_KOMPLIKASI | 26 |
| DIDOKUMENTASIKAN_DALAM | 195 | | GEJALA_PADA_ORGAN | 18 |
| MERUPAKAN_SUBKELAS_DARI | 190 | | KOMPLIKASI_PADA_ORGAN | 4 |
| DIDIAGNOSIS_DENGAN | 180 | | PENYAKIT_MENGGUNAKAN_OBAT | 1 |

- **`FAKTORRISIKO_TERKAIT_KONDISI` = 0** dan **`PERTANYAAN_MENGGUNAKAN_DOKUMEN` = 0** — keduanya juga kosong di CSV (`relations_*.csv` 0 baris). Konsisten; tipe tetap terdaftar.
- Property relasi: `id_relasi`, `sumber_referensi`, `tingkat_verifikasi`, `catatan`.
- Arah relasi sesuai `docs/struktur-graf.md` dan `src/config.py` (22 tipe).

## 4. Integritas

| Pemeriksaan | Hasil |
|---|---|
| Node tanpa `id_node` | **0** |
| `id_node` duplikat | **0** |
| Relasi dengan endpoint tanpa id sumber | **0** |
| `id_relasi` duplikat | **0** |
| Chunk tanpa dokumen induk (via `MEMILIKI_POTONGAN`/`id_dokumen`) | **0** (545/545 terhubung) |
| Dokumen tanpa `url_sumber` | **0** |
| Chunk kosong | **0** |
| Panjang chunk | min **197**, rata-rata **918,5**, maks **1.100** (≤ CHUNK_SIZE 1100) |
| Chunk < 100 karakter / > 5.000 karakter | **0 / 0** |
| Chunk dengan `embedding` | **0** (belum ada) |
| Vector index | **tidak ada** |

## 5. Constraint & Index

- **17 constraint** `NODE_PROPERTY_UNIQUENESS` — satu per label pada `id_node` (semuanya sesuai `cypher/01_constraints.cypher`, `idempotent`).
- **25 index** (termasuk index milik constraint), semuanya `ONLINE`:
  - `nama` pada Gejala, Obat, Organ, Penyakit
  - `url_sumber` pada DokumenMedis
  - `jenis_pertanyaan` pada Pertanyaan
  - 2 index `LOOKUP` bawaan
- **Tidak ada index VECTOR** → pembuatan index embedding adalah pekerjaan Fase 3 (additive, setelah dimensi diketahui).

## 6. Selisih CSV ↔ DB: 109 relasi (temuan penting)

`relations.csv` = **4.020** baris; DB = **3.911** relasi; selisih **109** (0 ekstra di DB).

Analisis (`scripts/compare_relations.py`, `scripts/verify_relation_gaps.py`, `reports/discovery_relations_diff.json`, `reports/discovery_relations_label_mismatch.json`):

- **109/109 (100%)** adalah baris yang **label sumbernya bertentangan dengan definisi tipe relasinya**, contoh:
  - `PENYAKIT_PADA_SISTEM` bersumber dari node `Mikroorganisme` (10)
  - `MEMILIKI_GEJALA` bersumber dari label non-Penyakit (60)
  - `DIDIAGNOSIS_DENGAN` bersumber dari label non-Penyakit (15), dst.
- Semua **endpoint node-nya ada** di DB; penyebab hilangnya adalah **import bernala** (`MATCH (a:Penyakit {id_node: ...})` di `cypher/03_import_relations.cypher`) yang melewati baris tanpa label yang cocok — bukan kehilangan data di sisi node.
- **Keputusan:** tidak ada perubahan pada database (aturan perlindungan DB). Selisih ini **didokumentasikan sebagai temuan kualitas data di CSV**, bukan kerusakan DB. Opsi perbaikan (revisi CSV lalu import tambahan) memerlukan persetujuan pengguna — lihat `docs/implementation-status.md`.

## 7. Keputusan mapping schema (diterapkan di `backend/app/database/schema_mapping.py`)

1. ID unik semua node = **`id_node`** (bukan `id_potongan`/`id_dokumen`/`id_pertanyaan`).
2. Teks chunk = **`isi`** pada `PotonganDokumen`; teks dokumen = **`isi`** pada `DokumenMedis`.
3. ID chunk yang diekspos API = `PotonganDokumen.id_node`; ID dokumen = `DokumenMedis.id_node`.
4. Nama label & tipe relasi **Bahasa Indonesia dipertahankan apa adanya** (tidak diterjemahkan).
5. Nama property disamakan dengan data aktual: `nama` (bukan `name`), `deskripsi` (bukan `description`).
6. `embedding` dan vector index **belum ada** — dibuat di Fase 3 sebagai penambahan additive.

## 8. Status environment terkait

| Komponen | Status |
|---|---|
| Python | 3.11.9; `neo4j 6.4.1`, `fastapi 0.165.2`, `pydantic 2.14.4`, `pytest` terpasang |
| Neo4j | aktif, terhubung, autentikasi via `.env` (tidak pernah dicetak) |
| Ollama | **belum terpasang saat discovery**; instalasi ke `D:\Ollama` (karena C: hampir penuh) sedang berlangsung — lihat `docs/setup.md` |
| bge-m3 | belum ada — Fase 3 |
| Harbor LLM | token belum diisi (`HARBOR_API_KEY` di `.env`) — Fase 7 |

## 9. Perlindungan database

- Tidak ada satu pun operasi tulis/hapus yang dijalankan selama discovery.
- Tidak ada constraint/index baru dibuat (semua sudah ada dan ONLINE).
- Tidak ada node/relasi/properti yang diubah.

## 10. Update pascadiscovery (2026-12-08 — perubahan additive Fase 3)

Bagian 4 & 8 di atas adalah **snapshot saat Fase 0** dan tetap akurat untuk
waktu itu. Kondisi terkini (diverifikasi lewat SHOW VECTOR INDEXES & hitung
node, bukan perkiraan):

- **Embedding:** 545/545 PotonganDokumen kini memiliki embedding (1024-dim, Ollama ge-m3).
- **Vector index:** medical_chunk_index (VECTOR, provider ector-2026.08) **ONLINE**, population 100%.
- **Ollama:** terpasang di D:\Ollama (model ge-m3 di D:\ollama_models).
- **Harbor LLM:** HARBOR_API_KEY terisi di .env lokal (tidak pernah dicetak); model default deepseek-v4-flash:free.
- **Jumlah node & relasi tidak berubah** — Fase 3 murni additive (properti embedding + index); tidak ada node/relasi/dokumen yang diubah atau dihapus.
