# Rencana Implementasi — Addendum PRD Knowledge Graph Kesehatan

## 1. Hasil Audit

| Aspek | Temuan |
|---|---|
| Direktori proyek | Hanya berisi `prd.md`. Tidak ada kode, modul, CSV, atau file Cypher sebelumnya. |
| Python | 3.15.2 tersedia; `pip` 26.2.2. `requests`/`pandas` belum terpasang, tetapi `urllib` standar mencukupi. `beautifulsoup4` + `lxml` dipasang untuk parsing HTML. |
| Akses jaringan | Aktif. Wikidata API & SPARQL, MedlinePlus (NIH), dan RxNorm (NLM) dapat diakses. |
| Sumber label Bahasa Indonesia | Wikidata memiliki label/deskripsi `id` untuk sebagian besar entitas medis. Fallback: Google Translate (endpoint publik tanpa kunci) untuk label/deskripsi yang belum tersedia. |
| Sumber fakta | Wikidata (pernyataan + referensi), MedlinePlus health topics (NIH), RxNorm (NLM). Semua URL dan tanggal akses dicatat. |

## 2. Keputusan Desain Utama

1. **Tidak ada fakta medis sintetis.** Seluruh node dan relasi medis berasal dari sumber nyata. Jika target kuantitatif tidak tercapai, laporan validasi akan menyatakan kekurangan secara transparan.
2. **Label tampilan Bahasa Indonesia.** Internal ID, nama file, kolom, dan jenis relasi tetap menggunakan identifier Inggris/uppercase yang stabil.
3. **Dua lapis ekspor CSV:**
   - `nodes.csv` / `relations.csv` = file terpadu untuk validasi dan analisis.
   - `nodes_<Label>.csv` / `relations_<Jenis>.csv` = file per label/jenis untuk `LOAD CSV` Neo4j tanpa APOC dan tanpa *dynamic label/relationship type*.
4. **Status verifikasi eksplisit.** `terverifikasi` hanya jika pernyataan memiliki referensi nyata (URL/PubMed/stated-in) atau berasal dari MedlinePlus/RxNorm. Selebihnya `perlu_verifikasi`.
5. **Dokumen Graph RAG.** 160–200 topik MedlinePlus diambil, diterjemahkan, dipotong menjadi 500–1.000 chunk, lalu dihubungkan ke entitas graph.
6. **Pertanyaan evaluasi.** 180 pertanyaan dibangun dari jalur graph nyata, termasuk pertanyaan tidak dapat dijawab.

## 3. Tahapan Implementasi

| Tahap | Modul | Output |
|---|---|---|
| A. Fondasi | `src/utils/http.py`, `src/utils/text.py`, `src/config.py` | HTTP client dengan cache + retry, translator dengan cache, konfigurasi target |
| B. Koleksi | `src/collectors/wikidata.py`, `medlineplus.py`, `rxnorm.py`, `seed.py` | Cache mentah di `data/raw/` |
| C. Konstruksi graph | `src/build/graph.py` | 14 label node utama + relasi antarkategori |
| D. Dokumen & chunk | `src/build/documents.py` | `dokumen.csv`, `potongan_dokumen.csv` + relasi |
| E. Pertanyaan | `src/build/questions.py` | `pertanyaan.csv` + metadata jalur |
| F. Validasi | `src/validate/validator.py` | `reports/validation.json`, `reports/validation.md` |
| G. Ekspor | `src/export/csv_writer.py`, `cypher_writer.py` | CSV, metadata JSON, statistik JSON, file Cypher |
| H. Dokumentasi | `README.md`, `docs/*.md` | Instruksi impor, struktur graph, sumber data |
| I. Uji | `python -m src.pipeline run`, `python -m unittest discover tests` | Acceptance criteria diuji |

## 4. Pemetaan Sumber → Label

| Label | Sumber utama | Cara |
|---|---|---|
| Penyakit | Wikidata + MedlinePlus | 130 seed penyakit 13 kategori, pencarian QID, klaim P31/P279 |
| Gejala | Wikidata P780 + MedlinePlus bagian gejala | 250–350 gejala unik |
| Organ | Wikidata + daftar seed 90 organ | P927 pada gejala, P361 ke sistem |
| SistemTubuh | Taksonomi proyek (14 sistem) | Dari klasifikasi MedlinePlus & anatomi standar |
| FaktorRisiko | Wikidata P5642 + MedlinePlus bagian risiko | 150–200 faktor |
| Penyebab | Wikidata P828/P1478 + MedlinePlus bagian penyebab | 100–150 penyebab |
| Mikroorganisme | Wikidata (virus/bakteri/jamur/parasit) | 80–120 mikroba |
| Obat | RxNorm BN + Wikidata P2176 | 150–200 obat |
| ZatAktif | RxNorm IN/PIN + Wikidata P3781 | 100–150 zat |
| Pengobatan | Wikidata P924/P2176 + MedlinePlus bagian pengobatan | 100–150 |
| Pencegahan | Wikidata P11738 + MedlinePlus bagian pencegahan | 100–150 |
| Komplikasi | Wikidata P1542 + MedlinePlus bagian komplikasi | 100–150 |
| PemeriksaanMedis | Wikidata P923 + MedlinePlus bagian diagnosis | 80–120 |
| KondisiMedis | Wikidata P279/P31 + relasi faktor risiko | 50–100 |

## 5. Jenis Relasi Terdaftar

`MEMILIKI_GEJALA`, `GEJALA_PADA_ORGAN`, `ORGAN_DALAM_SISTEM`, `DISEBABKAN_OLEH`, `DIOLEH_MIKROORGANISME`, `DIPICU_OLEH`, `FAKTORRISIKO_TERKAIT_KONDISI`, `MENYEBABKAN_KOMPLIKASI`, `KOMPLIKASI_PADA_ORGAN`, `DIDIAGNOSIS_DENGAN`, `DIOBATI_DENGAN`, `PENYAKIT_MENGGUNAKAN_OBAT`, `OBAT_MENGANDUNG_ZAT_AKTIF`, `DICEGAH_DENGAN`, `MERUPAKAN_SUBKELAS_DARI`, `PENYAKIT_PADA_SISTEM`, `TERKAIT_KONDISI_MEDIS`, `DIDOKUMENTASIKAN_DALAM`, `MEMILIKI_POTONGAN`, `POTONGAN_MENYEBUTKAN_ENTITAS`, `DOKUMEN_MENDESKRIPSIKAN_ENTITAS`, `PERTANYAAN_MENGGUNAKAN_DOKUMEN`.

## 6. Kriteria Selesai

Pipeline dinyatakan selesai hanya setelah:
- seluruh 10 acceptance criteria diuji oleh `validator.py`;
- laporan kekurangan (jika ada) dibuat transparan;
- CSV dan Cypher lolos uji konsistensi(header, path, referensi node).
