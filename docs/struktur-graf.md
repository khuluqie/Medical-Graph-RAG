# Dokumentasi Struktur Graph

## 1. Label Node

| Label | Arti | Sumber utama |
|---|---|---|
| `Penyakit` | Penyakit atau gangguan kesehatan | Wikidata, 13 kategori PRD |
| `Gejala` | Manifestasi klinis/subjektif | Wikidata P780, MedlinePlus |
| `Organ` | Struktur anatomi | Wikidata, daftar 80+ organ |
| `SistemTubuh` | 14 sistem tubuh | Taksonomi proyek berdasarkan anatomi/MedlinePlus |
| `FaktorRisiko` | Faktor yang meningkatkan kemungkinan penyakit | Wikidata P5642, MedlinePlus |
| `Penyebab` | Penyebab non-mikroba | Wikidata P828/P1478, MedlinePlus |
| `Mikroorganisme` | Bakteri, virus, jamur, parasit patogen | Wikidata |
| `Obat` | Nama dagang obat | RxNorm BN, Wikidata P2176 |
| `ZatAktif` | Bahan aktif obat | RxNorm IN/PIN, Wikidata P3781 |
| `Pengobatan` | Prosedur/terapi non-obat | Wikidata P924/P2176, MedlinePlus |
| `Pencegahan` | Upaya pencegahan | Wikidata P11738, MedlinePlus |
| `Komplikasi` | Kondisi lanjutan akibat penyakit | Wikidata P1542, MedlinePlus |
| `PemeriksaanMedis` | Tes atau pemeriksaan diagnostik | Wikidata P923, MedlinePlus |
| `KondisiMedis` | Kondisi/kelas induk terkait | Wikidata P279 dan faktor risiko |
| `DokumenMedis` | Artikel medis lengkap | MedlinePlus |
| `PotonganDokumen` | Potongan teks dari dokumen | Turunan dokumen |
| `Pertanyaan` | Pertanyaan evaluasi Graph RAG | Turunan graph |

Node pengetahuan utama **tidak termasuk** tiga label terakhir.

## 2. Jenis Relasi

| Jenis | Dari → Ke | Makna |
|---|---|---|
| `MEMILIKI_GEJALA` | Penyakit → Gejala | Manifestasi gejala menurut sumber |
| `GEJALA_PADA_ORGAN` | Gejala → Organ | Lokasi anatomi gejala |
| `ORGAN_DALAM_SISTEM` | Organ → SistemTubuh | Organ bagian dari sistem |
| `DISEBABKAN_OLEH` | Penyakit → Penyebab | Penyebab non-mikroba |
| `DIOLEH_MIKROORGANISME` | Penyakit → Mikroorganisme | Penyebab patogen |
| `DIPICU_OLEH` | Penyakit → FaktorRisiko | Faktor risiko |
| `FAKTORRISIKO_TERKAIT_KONDISI` | FaktorRisiko → KondisiMedis | Entitas dengan dua klasifikasi |
| `MENYEBABKAN_KOMPLIKASI` | Penyakit → Komplikasi | Komplikasi yang mungkin timbul |
| `KOMPLIKASI_PADA_ORGAN` | Komplikasi → Organ | Lokasi anatomi komplikasi |
| `DIDIAGNOSIS_DENGAN` | Penyakit → PemeriksaanMedis | Pemeriksaan diagnostik |
| `DIOBATI_DENGAN` | Penyakit → Pengobatan | Terapi/prosedur |
| `PENYAKIT_MENGGUNAKAN_OBAT` | Penyakit → Obat | Obat yang digunakan |
| `OBAT_MENGANDUNG_ZAT_AKTIF` | Obat → ZatAktif | Komposisi obat |
| `DICEGAH_DENGAN` | Penyakit → Pencegahan | Upaya pencegahan |
| `MERUPAKAN_SUBKELAS_DARI` | Penyakit → KondisiMedis | Hierarki penyakit |
| `PENYAKIT_PADA_SISTEM` | Penyakit → SistemTubuh | Kategori sistem tubuh |
| `TERKAIT_KONDISI_MEDIS` | Penyakit → KondisiMedis | Kaitan kondisi lain |
| `DIDOKUMENTASIKAN_DALAM` | Penyakit → DokumenMedis | Dokumen pendukung |
| `MEMILIKI_POTONGAN` | DokumenMedis → PotonganDokumen | Chunking dokumen |
| `POTONGAN_MENYEBUTKAN_ENTITAS` | PotonganDokumen → entitas | Entitas dalam teks |
| `DOKUMEN_MENDESKRIPSIKAN_ENTITAS` | DokumenMedis → entitas | Entitas yang dijelaskan |
| `PERTANYAAN_MENGGUNAKAN_DOKUMEN` | Pertanyaan → DokumenMedis | Dokumen pendukung evaluasi |

## 3. Jalur Multi-Hop Utama

```
Penyakit → Gejala → Organ → SistemTubuh
Penyakit → Penyebab → Mikroorganisme
Penyakit → FaktorRisiko → KondisiMedis
Penyakit → Komplikasi → Organ
Penyakit → PemeriksaanMedis
Penyakit → Pengobatan / Obat → ZatAktif
Penyakit → Pencegahan
Penyakit → DokumenMedis → PotonganDokumen → Entitas
```

Contoh Cypher pengujian ada di `cypher/05_statistics.cypher` dan `cypher/06_graphrag_examples.cypher`.

## 4. Metadata Relasi

Setiap relasi memiliki:

```
id_relasi, id_sumber, jenis_relasi, id_target,
sumber_referensi, tingkat_verifikasi, catatan
```

`id_sumber` dan `id_target` adalah `id_node` yang valid. Relasi duplikat berdasarkan triple `(jenis, sumber, target)` dibuang oleh `GraphBuilder`.

## 5. Strategi Chunking

- Ukuran potongan dapat dikonfigurasi lewat `CHUNK_SIZE` dan `CHUNK_OVERLAP` di `src/config.py`.
- Pipeline menyesuaikan ukuran otomatis jika total potongan berada di luar rentang 500–1.000.
- Setiap potongan menyimpan `entitas_tersebut` (daftar `id_node`) yang dipakai untuk relasi `POTONGAN_MENYEBUTKAN_ENTITAS`.
- Dokumen induk tetap terhubung ke potongan melalui `MEMILIKI_POTONGAN`.

## 6. Kompatibilitas Neo4j

- Target: Neo4j 5.x.
- Constraint memakai sintaks `CREATE CONSTRAINT ... IF NOT EXISTS ... REQUIRE ... IS UNIQUE`.
- Import memakai `MERGE` + `LOAD CSV WITH HEADERS`.
- Setiap file relasi memakai relationship type statis; tidak ada `apoc.create.relationship` atau sintaks dinamis.
- File `99_reset_manual.cypher` sengaja dipisah dan tidak dipanggil pipeline.
