# Laporan Validasi Dataset

**Status keseluruhan:** PERLU_PERHATIAN

| Metrik | Nilai |
|---|---:|
| Node pengetahuan unik | 1869 |
| Relasi | 4020 |
| Dokumen medis | 160 |
| Potongan dokumen | 545 |
| Pertanyaan evaluasi | 180 |

## Hasil Pemeriksaan

| Pemeriksaan | Status | Ringkasan |
|---|---|---|
| `jumlah_node_unik` | LULUS | 1869 |
| `jumlah_relasi` | LULUS | 4020 |
| `jumlah_dokumen` | LULUS | 160 |
| `jumlah_potongan` | LULUS | 545 |
| `jumlah_pertanyaan` | LULUS | 180 |
| `duplikasi_id_node` | LULUS | 0 temuan |
| `duplikasi_id_relasi` | LULUS | 0 temuan |
| `relasi_node_tidak_ada` | LULUS | 0 temuan |
| `jenis_relasi_tidak_dikenal` | LULUS | 0 temuan |
| `node_tanpa_relasi` | LULUS | jumlah=0, contoh=0, persentase=0.0 |
| `node_tanpa_sumber` | LULUS | jumlah=0, contoh=0 |
| `dokumen_tanpa_potongan` | LULUS | 0 temuan |
| `potongan_tanpa_induk` | LULUS | 0 temuan |
| `entitas_disebutkan_tanpa_relasi` | LULUS | jumlah=0, contoh=0 |
| `distribusi_jenis_node` | PERINGATAN | jumlah={'SistemTubuh': 14, 'Organ': 96, 'Mikroorganisme': 114, 'Penyakit': 128, 'ZatAktif': 150, 'Obat': 200, 'Penyebab': 150, 'FaktorRisiko': 183, 'Komplikasi': 24, 'Pengobatan':  |
| `distribusi_jenis_relasi` | LULUS | jumlah={'ORGAN_DALAM_SISTEM': 85, 'PENYAKIT_PADA_SISTEM': 138, 'OBAT_MENGANDUNG_ZAT_AKTIF': 200, 'DISEBABKAN_OLEH': 163, 'DIPICU_OLEH': 215, 'MENYEBABKAN_KOMPLIKASI': 28, 'MERUPAKA |
| `komponen_graph_terpisah` | PERINGATAN | jumlah_komponen_semua_node=181, ukuran_terbesar=10, jumlah_komponen_node_pengetahuan=1, ukuran_pengetahuan_terbesar=1 |
| `node_derajat_tertinggi` | LULUS | 15 temuan |
| `persentase_fakta_terverifikasi` | LULUS | relasi_terverifikasi=3342, relasi_total=4020, persentase_relasi=83.13, node_terverifikasi=1806, node_total=1869, persentase_node=96.63 |

## Distribusi Node

| Label | Jumlah | Target |
|---|---:|---|
| FaktorRisiko | 183 | 150–200 |
| Gejala | 350 | 250–350 |
| Komplikasi | 24 | 100–150 |
| KondisiMedis | 100 | 50–100 |
| Mikroorganisme | 114 | 80–120 |
| Obat | 200 | 150–200 |
| Organ | 96 | 70–100 |
| PemeriksaanMedis | 120 | 80–120 |
| Pencegahan | 90 | 100–150 |
| Pengobatan | 150 | 100–150 |
| Penyakit | 128 | 100–150 |
| Penyebab | 150 | 100–150 |
| SistemTubuh | 14 | 12–15 |
| ZatAktif | 150 | 100–150 |

## Distribusi Relasi

| Jenis Relasi | Jumlah |
|---|---:|
| DICEGAH_DENGAN | 97 |
| DIDIAGNOSIS_DENGAN | 195 |
| DIDOKUMENTASIKAN_DALAM | 195 |
| DIOBATI_DENGAN | 262 |
| DIOLEH_MIKROORGANISME | 110 |
| DIPICU_OLEH | 215 |
| DISEBABKAN_OLEH | 163 |
| DOKUMEN_MENDESKRIPSIKAN_ENTITAS | 391 |
| GEJALA_PADA_ORGAN | 20 |
| KOMPLIKASI_PADA_ORGAN | 6 |
| MEMILIKI_GEJALA | 522 |
| MEMILIKI_POTONGAN | 545 |
| MENYEBABKAN_KOMPLIKASI | 28 |
| MERUPAKAN_SUBKELAS_DARI | 198 |
| OBAT_MENGANDUNG_ZAT_AKTIF | 200 |
| ORGAN_DALAM_SISTEM | 85 |
| PENYAKIT_MENGGUNAKAN_OBAT | 3 |
| PENYAKIT_PADA_SISTEM | 138 |
| POTONGAN_MENYEBUTKAN_ENTITAS | 495 |
| TERKAIT_KONDISI_MEDIS | 152 |

## Peringatan dan Kekurangan

- **distribusi_jenis_node**: Distribusi node dibandingkan dengan rentang target PRD. Nilai: `{'jumlah': {'SistemTubuh': 14, 'Organ': 96, 'Mikroorganisme': 114, 'Penyakit': 128, 'ZatAktif': 150, 'Obat': 200, 'Penyebab': 150, 'FaktorRisiko': 183, 'Komplikasi': 24, 'Pengobatan': 150, 'KondisiMedis': 100, 'Gejala': 350, 'PemeriksaanMedis': 120, 'Pencegahan': 90}, 'di_luar_target': {'Pencegahan': {'actual': 90, 'target': [100, 150]}, 'Komplikasi': {'actual': 24, 'target': [100, 150]}}}`
- **komponen_graph_terpisah**: Komponen terhubung dihitung dengan relasi tanpa arah. Nilai: `{'jumlah_komponen_semua_node': 181, 'ukuran_terbesar': [2574, 1, 1, 1, 1, 1, 1, 1, 1, 1], 'jumlah_komponen_node_pengetahuan': 1, 'ukuran_pengetahuan_terbesar': [1869]}`
