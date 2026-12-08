# PRODUCT REQUIREMENTS DOCUMENT (PRD)
# Medical GraphRAG — Medical Knowledge Assistant berbasis Neo4j

**Status:** Baseline spesifikasi implementasi  
**Versi:** 1.0  
**Tanggal:** 7 Desember 2026  
**Dokumen untuk:** OpenCode / coding agent  
**Bahasa aplikasi:** Bahasa Indonesia sebagai bahasa utama; pertanyaan dan sumber berbahasa Inggris tetap didukung  
**Nama proyek:** Medical GraphRAG  
**Status implementasi saat PRD dibuat:** Neo4j Desktop sudah terpasang dan dataset telah diimpor oleh pengguna. Komponen aplikasi lainnya belum dibangun.

---

# 1. Instruksi Utama untuk OpenCode

Dokumen ini merupakan spesifikasi utama untuk membangun aplikasi Medical GraphRAG sampai dapat dijalankan, diuji, dan didokumentasikan.

OpenCode harus bekerja secara bertahap, memeriksa kondisi repository dan database yang benar-benar tersedia, lalu mengimplementasikan sistem berdasarkan bukti aktual. Jangan mengasumsikan nama properti, label, relationship, versi Neo4j, nama database, direktori dataset, atau provider LLM jika belum diverifikasi.

## 1.1 Aturan yang tidak boleh dilanggar

1. **Lindungi database Neo4j yang sudah ada.** Database telah diisi oleh pengguna. Jangan menghapus database, menjalankan `MATCH (n) DETACH DELETE n`, mengosongkan database, membuat ulang instance, atau melakukan import ulang secara otomatis.
2. **Mulai dengan discovery read-only.** Periksa koneksi, database aktif, label, relationship types, property keys, constraint, index, jumlah node/relationship, serta sampel data sebelum menulis query atau kode ingestion.
3. **Jangan mengarang schema.** Seluruh query harus disesuaikan dengan schema yang ditemukan. Nama label dan relationship dari dataset harus dipertahankan.
4. **Jangan membuat duplikasi.** Gunakan ID sumber yang sudah ada sebagai identitas. Jangan membuat node baru untuk data yang sudah ada hanya demi menambahkan embedding atau metadata.
5. **Gunakan chunk bawaan dataset sebagai baseline.** Jangan melakukan chunking ulang terhadap seluruh dokumen. Chunking alternatif hanya boleh menjadi eksperimen opsional setelah baseline berjalan dan hasilnya menunjukkan kebutuhan.
6. **Gunakan hybrid retrieval.** Sistem menggabungkan Graph Retrieval (Cypher) dan Vector Retrieval (embedding chunk). Keduanya harus dapat diuji secara terpisah dan bersama-sama.
7. **Embedding berjalan lokal melalui Ollama.** Model baseline yang direncanakan adalah `bge-m3`. Verifikasi model tersedia, dimensi aktual, dan endpoint sebelum membuat vector index.
8. **Provider LLM belum diputuskan.** Buat adapter/provider abstraction. Jangan mengunci seluruh aplikasi pada satu provider. Jangan meminta atau menuliskan API key ke source code.
9. **Evidence-first generation.** LLM hanya boleh menyampaikan klaim faktual yang didukung evidence hasil retrieval. Jika evidence tidak cukup, sistem harus menyatakan keterbatasan.
10. **Graph visualization harus berasal dari data Neo4j yang benar-benar diretrieval.** Jangan meminta LLM menciptakan node atau edge. Graph yang ditampilkan adalah subgraph evidence, bukan dekorasi.
11. **Jangan mengklaim fitur selesai tanpa menjalankan pengujian.** Catat command, hasil, keterbatasan, dan bukti verifikasi.
12. **Jangan berhenti pada scaffold.** Targetnya aplikasi end-to-end yang dapat dijalankan, bukan hanya folder, mockup, atau contoh kode.

## 1.2 Cara kerja OpenCode

Kerjakan satu fase pada satu waktu. Sebelum mengubah file:
- periksa repository dan struktur folder;
- periksa `git status`;
- baca file konfigurasi yang sudah ada;
- identifikasi teknologi dan dependensi yang sudah digunakan;
- jangan menimpa pekerjaan pengguna yang tidak terkait.

Setelah setiap fase:
- jalankan lint/type check/test yang relevan;
- perbaiki error sebelum melanjutkan;
- perbarui dokumentasi dan checklist PRD;
- laporkan file yang dibuat/diubah dan hasil verifikasi.

Jika ada keputusan yang benar-benar memblokir implementasi (misalnya koneksi Neo4j gagal, schema tidak dapat dipetakan, atau provider LLM belum memiliki credential), berhenti hanya pada bagian yang terblokir. Lanjutkan pekerjaan lain yang tidak bergantung pada keputusan tersebut.

---

# 2. Ringkasan Produk

Medical GraphRAG adalah aplikasi asisten informasi medis berbasis Large Language Model (LLM) yang menggunakan Neo4j sebagai knowledge base. Sistem menggabungkan struktur Knowledge Graph dan pencarian semantik pada potongan dokumen (chunks) untuk menjawab pertanyaan pengguna.

Aplikasi memiliki tiga keluaran utama:

1. **AI Answer:** jawaban natural language yang disusun berdasarkan evidence yang ditemukan.
2. **Dynamic Knowledge Graph:** visualisasi node dan relationship Neo4j yang relevan dengan pertanyaan dan hasil retrieval.
3. **Evidence & References:** potongan dokumen, metadata dokumen, dan referensi sumber yang mendukung jawaban.

Aplikasi mengambil inspirasi pengalaman pengguna dari referensi QuranRAG yang diberikan pengguna: area visualisasi Knowledge Graph dan area percakapan chatbot tampil berdampingan. Domain dan isi pengetahuan aplikasi ini adalah medis.

## 2.1 Tujuan produk

- Membuat pengguna dapat bertanya tentang informasi medis dalam bahasa natural.
- Memanfaatkan relasi eksplisit antar-entitas medis dalam Neo4j.
- Memanfaatkan isi dokumen medis melalui vector search terhadap chunk yang sudah disediakan dataset.
- Menggabungkan graph evidence dan textual evidence sebelum generasi jawaban.
- Menampilkan subgraph yang menjelaskan hubungan informasi dalam jawaban.
- Menampilkan sumber agar pengguna dapat memeriksa asal informasi.
- Menangani pertanyaan yang tidak dapat dijawab dari dataset secara jujur.
- Menyediakan evaluasi yang dapat diulang menggunakan pertanyaan evaluasi dataset.

## 2.2 Bukan tujuan produk

- Bukan alat diagnosis, rekomendasi pengobatan personal, atau pengganti dokter.
- Bukan sistem yang bebas menjawab seluruh pertanyaan medis dari pengetahuan internal LLM.
- Bukan sistem untuk melatih atau fine-tune LLM.
- Bukan sistem yang membuat ulang dataset atau mengubah fakta sumber tanpa persetujuan.
- Bukan visualisasi seluruh database sekaligus.
- Bukan sistem yang menggunakan LLM untuk mengarang hubungan graph.
- Bukan sistem yang mewajibkan chunking ulang.
- Bukan dashboard analitik medis atau sistem rekam medis pasien.

---

# 3. Kondisi Saat Ini dan Batas Pengetahuan

## 3.1 Kondisi yang telah dikonfirmasi pengguna

| Komponen | Kondisi |
|---|---|
| Neo4j Desktop | Sudah terpasang |
| Dataset pada Neo4j | Sudah diimpor oleh pengguna |
| Backend aplikasi | Belum dibuat |
| Frontend aplikasi | Belum dibuat |
| Graph retrieval | Belum dibuat |
| Vector retrieval | Belum dibuat |
| Ollama | Belum dikonfirmasi terpasang |
| Model embedding Ollama | Belum diunduh/dikonfirmasi |
| LLM provider | Belum diputuskan |
| API key LLM | Belum dikonfirmasi |
| Evaluasi aplikasi | Belum dibuat |

## 3.2 Informasi yang belum boleh diasumsikan

OpenCode wajib menemukan dan mencatat:
- lokasi repository;
- lokasi dataset ZIP/CSV yang tersedia;
- versi Neo4j DBMS;
- nama database Neo4j yang berisi data;
- Bolt URI, username, dan cara autentikasi;
- nama label dan relationship aktual;
- property keys aktual untuk node dan relationship;
- jumlah node dan relationship aktual;
- apakah node dokumen dan chunk sudah ada;
- apakah embedding atau vector index sudah ada;
- apakah ID sumber konsisten dan unik;
- apakah ada data duplikat atau orphan;
- OS, versi Python, dan runtime lokal;
- status instalasi Ollama;
- status model `bge-m3`;
- pilihan provider LLM dan credential yang tersedia.

## 3.3 Angka dataset sebagai target pemeriksaan, bukan asumsi schema

Percakapan perencanaan sebelumnya menyebut angka berikut sebagai ringkasan dataset. Angka ini harus diverifikasi terhadap file sumber dan database yang benar-benar terpasang:

| Data | Angka yang pernah teridentifikasi |
|---|---:|
| Node | 2.754 |
| Relationship | 4.020 |
| Jenis label node | 17 |
| Jenis relationship | 20 |
| Dokumen medis | 160 |
| Potongan dokumen | 545 |
| Pertanyaan evaluasi | 180 |

Jika angka aktual berbeda, jangan memaksa database agar sama dengan tabel ini. Catat perbedaan, cari penyebabnya, dan minta konfirmasi pengguna jika perubahan berisiko.

---

# 4. Pengguna dan Skenario Penggunaan

## 4.1 Pengguna utama

Pengguna aplikasi adalah mahasiswa, pengajar, atau pengguna yang ingin mengeksplorasi informasi medis yang tersedia dalam dataset.

## 4.2 Skenario utama

1. Pengguna membuka aplikasi.
2. Pengguna mengetik pertanyaan, misalnya: “Apa saja gejala dan komplikasi leukemia?”
3. Sistem memproses pertanyaan dan mengenali istilah medis.
4. Sistem menjalankan Graph Retrieval dan Vector Retrieval.
5. Sistem menggabungkan evidence, menghapus duplikasi, dan menyusun konteks.
6. LLM menghasilkan jawaban berdasarkan evidence.
7. Frontend menampilkan jawaban, sumber, dan visualisasi graph yang relevan.
8. Pengguna dapat mengklik node untuk melihat detail entitas dan mengklik sumber untuk melihat dokumen pendukung.

## 4.3 Skenario tambahan

- Pertanyaan faktual satu-hop: “Apa gejala penyakit X?”
- Pertanyaan multi-hop: “Apa hubungan penyakit X dengan organ Y melalui komplikasi?”
- Pertanyaan tentang obat atau pengobatan: “Obat apa yang tercatat untuk kondisi X?”
- Pertanyaan semantik yang tidak menggunakan nama entitas persis.
- Pertanyaan yang tidak memiliki evidence dalam dataset.
- Pertanyaan dalam bahasa Indonesia tentang dokumen yang sebagian besar berbahasa Inggris.
- Pertanyaan lanjutan yang mengacu pada konteks percakapan sebelumnya (opsional; lihat batasan memory percakapan pada bagian 10).

---

# 5. Keputusan Arsitektur

## 5.1 Stack teknologi

| Lapisan | Teknologi | Keputusan |
|---|---|---|
| Graph database | Neo4j Desktop | Sudah dipilih dan database sudah diisi |
| Backend | Python + FastAPI | Rekomendasi baseline |
| Neo4j connection | Neo4j Python Driver | Gunakan driver resmi |
| Embedding runtime | Ollama | Dipilih pengguna |
| Embedding model | `bge-m3` | Model baseline yang direkomendasikan |
| Vector storage/index | Neo4j Vector Index | Simpan embedding pada node chunk di Neo4j |
| LLM | Provider adapter | Provider belum diputuskan |
| Frontend | React + TypeScript + Vite | Rekomendasi baseline |
| UI styling | Tailwind CSS | Rekomendasi baseline |
| Graph visualization | Cytoscape.js | Rekomendasi baseline |
| API contract | REST JSON | Baseline |
| Testing backend | pytest | Baseline |
| Testing frontend | Vitest + React Testing Library | Baseline |
| Environment | `.env` | Secret dan konfigurasi lokal |

Jika repository yang sudah ada menggunakan stack lain, OpenCode harus mengevaluasi sebelum mengganti. Jangan melakukan migrasi framework tanpa alasan teknis dan persetujuan pengguna.

## 5.2 Diagram arsitektur logis

```text
┌──────────────────────────────────────────────────────┐
│                    FRONTEND                           │
│                 React + TypeScript                    │
│                                                      │
│  Chat UI     Answer & Sources      Cytoscape Graph   │
└────────────────────────┬─────────────────────────────┘
                         │ HTTP JSON
                         ▼
┌──────────────────────────────────────────────────────┐
│                 BACKEND — FASTAPI                     │
│                                                      │
│  API / Chat Orchestrator                             │
│          │                                           │
│          ▼                                           │
│  Question Processing / Entity Resolution             │
│          │                                           │
│          ├───────────────────┐                       │
│          ▼                   ▼                       │
│  Graph Retriever       Query Embedding               │
│  (Cypher)               (Ollama)                     │
│          │                   │                       │
│          │                   ▼                       │
│          │             Vector Retriever              │
│          │             (Neo4j Vector Index)          │
│          └──────────┬────────┘                       │
│                     ▼                                │
│             Hybrid Context Fusion                    │
│                     │                                │
│                     ▼                                │
│               LLM Provider Adapter                   │
│                     │                                │
│                     ▼                                │
│          Answer + Evidence + Graph Payload           │
└─────────────────────┬────────────────────────────────┘
                      │ Bolt
                      ▼
┌──────────────────────────────────────────────────────┐
│                    NEO4J                              │
│                                                      │
│  Existing Medical Knowledge Graph                    │
│  Nodes + Relationships + Documents + Chunks          │
│                                                      │
│  Chunk Embeddings + Vector Index (ditambahkan)       │
└──────────────────────────────────────────────────────┘

Ollama local: embedding model
LLM provider: cloud/local sesuai konfigurasi yang kelak dipilih
```

## 5.3 Prinsip desain

- **Graph-first, vector-assisted:** graph tetap menjadi fondasi utama; vector search memperluas penemuan bukti tekstual.
- **Existing database first:** gunakan data yang sudah diimpor, jangan melakukan re-ingestion kecuali pengguna memintanya.
- **Retrieval transparency:** hasil graph, chunk, skor, dan sumber harus dapat diperiksa.
- **Separation of concerns:** query processing, graph retrieval, vector retrieval, fusion, generation, dan serialization dipisahkan.
- **Provider abstraction:** LLM provider dapat diganti tanpa mengubah retrieval pipeline.
- **Fail safely:** kegagalan salah satu jalur retrieval dicatat dengan jelas. Jangan diam-diam mengklaim hybrid retrieval berhasil jika hanya satu jalur yang berjalan.
- **No fabricated graph:** graph payload berasal dari hasil query Neo4j.

---

# 6. Persyaratan Discovery Neo4j

Fase pertama implementasi adalah inspeksi database. Jalankan operasi read-only terlebih dahulu.

## 6.1 Pemeriksaan koneksi

Buat konfigurasi environment:
- `NEO4J_URI`
- `NEO4J_USERNAME`
- `NEO4J_PASSWORD`
- `NEO4J_DATABASE`

Jangan menaruh credential langsung di source code. Jangan mencetak password ke log.

Gunakan koneksi Bolt dari Python Driver. Validasi:
- koneksi dapat dibuat;
- autentikasi berhasil;
- database yang diminta tersedia;
- query `RETURN 1` berhasil;
- driver ditutup dengan benar saat shutdown.

## 6.2 Pemeriksaan schema

Gunakan prosedur/schema inspection yang kompatibel dengan versi Neo4j aktual. Periksa:
- node labels;
- relationship types;
- property keys;
- relationship direction;
- node count per label;
- relationship count per type;
- constraints;
- indexes;
- existing vector indexes;
- sampel node dan relationship.

Jika APOC atau GDS tidak tersedia, jangan menjadikannya dependency wajib. Gunakan Cypher dan Neo4j Python Driver.

## 6.3 Pemeriksaan integritas

Periksa:
- node tanpa ID sumber;
- ID node duplikat;
- relationship dengan endpoint yang tidak valid;
- relationship yang duplikat menurut ID sumber (jika ID tersedia);
- chunk tanpa dokumen induk;
- dokumen tanpa metadata sumber;
- chunk kosong;
- chunk dengan teks terlalu pendek/panjang;
- embedding yang sudah ada dan dimensinya;
- vector index yang sudah ada.

Hasil discovery harus disimpan ke `docs/database-discovery.md` dengan:
- timestamp;
- versi Neo4j;
- nama database;
- daftar label dan relationship;
- property keys;
- jumlah node/edge;
- index/constraint;
- temuan integritas;
- query yang digunakan;
- keputusan mapping schema.

## 6.4 Pemetaan schema

Buat `backend/app/database/schema_mapping.py` atau konfigurasi setara yang mendokumentasikan:
- label node;
- property ID;
- property nama;
- property deskripsi;
- property isi chunk;
- ID dokumen;
- metadata dokumen;
- nama relationship dan arahnya.

Jangan menganggap semua node menggunakan properti `nama`. Bisa jadi ada properti `name`, `title`, atau bentuk lain. Temukan dari data aktual.

Jika label dan relationship dari dataset menggunakan bahasa Indonesia, pertahankan nama aslinya. Jangan menerjemahkan nama relationship saat import.

## 6.5 Perlindungan database

- Semua discovery awal bersifat read-only.
- Pembuatan index/constraint hanya dilakukan setelah discovery dan pemeriksaan konflik.
- Penambahan properti embedding adalah perubahan additive yang harus dicatat.
- Tidak boleh menghapus node/relationship existing.
- Tidak boleh mengganti ID.
- Tidak boleh mengubah teks sumber.
- Jangan membuat constraint yang gagal akibat data existing tanpa terlebih dahulu melaporkan dan menganalisis konflik.
- Sediakan skrip pemeriksaan dan skrip perubahan terpisah.
- Operasi destructive tidak termasuk scope.

---

# 7. Data Model dan Ingestion

## 7.1 Prinsip data

Database Neo4j sudah berisi dataset. Ingestion bukan langkah pertama yang harus dijalankan. OpenCode harus memverifikasi bahwa node, relationship, dokumen, dan chunk sudah tersedia.

CSV sumber dapat menjadi referensi validasi bila file ditemukan di repository atau lokasi yang diberikan pengguna. Nama file yang pernah dibahas:
- `nodes.csv`
- `relations.csv`
- `dokumen.csv`
- `potongan_dokumen.csv`
- `pertanyaan.csv`

Ada kemungkinan dataset juga menyediakan file CSV terpisah berdasarkan label atau tipe relationship. Jangan mengimpor master CSV dan semua file pecahan secara bersamaan tanpa deduplikasi.

## 7.2 Identitas node dan relationship

Gunakan ID sumber yang aktual dan stabil. Percakapan sebelumnya menyebut kemungkinan `id_node`, `id_relasi`, `id_dokumen`, dan `id_potongan`, tetapi OpenCode wajib memverifikasi nama kolom/properti tersebut.

Jika node telah ada, embedding harus ditambahkan pada node chunk yang sama. Jangan membuat node chunk baru.

## 7.3 Chunk bawaan

- Gunakan 545 chunk bawaan sebagai baseline jika angka dan data aktual terverifikasi.
- Pertahankan teks chunk persis seperti sumber.
- Pertahankan ID chunk dan relasi chunk-dokumen.
- Pertahankan relasi chunk-entitas jika tersedia.
- Jangan melakukan splitting atau merging otomatis.
- Catat karakteristik panjang chunk.
- Tandai chunk kosong atau kualitasnya meragukan untuk evaluasi, bukan langsung mengubahnya.
- Chunking alternatif boleh dibuat sebagai eksperimen terpisah dengan ID/label/versi yang tidak mencampur baseline, hanya setelah ada hasil evaluasi yang menunjukkan kebutuhan.

## 7.4 Proses import (hanya bila ada data yang memang belum terpasang)

Jika discovery menemukan data yang belum ada, jangan langsung mengimpor. Buat laporan gap dan minta persetujuan pengguna sebelum menambah data.

Jika pengguna menyetujui:
- gunakan `MERGE` berdasarkan ID sumber;
- batch import;
- validasi jumlah sebelum/sesudah;
- pastikan operasi idempotent;
- jangan menjalankan penghapusan;
- simpan log import;
- buat backup/export sebelum perubahan besar.

---

# 8. Embedding dengan Ollama

## 8.1 Model baseline

- Runtime: Ollama local.
- Model baseline: `bge-m3`.
- Model harus dapat diganti melalui konfigurasi.
- Jangan mengunci dimensi embedding sebelum memeriksa output aktual model.

Konfigurasi:
- `OLLAMA_BASE_URL` (default lokal yang umum: `http://localhost:11434`)
- `OLLAMA_EMBEDDING_MODEL` (baseline: `bge-m3`)
- `EMBEDDING_DIMENSIONS` (ditetapkan setelah verifikasi runtime)
- `EMBEDDING_BATCH_SIZE`
- `EMBEDDING_TIMEOUT_SECONDS`

## 8.2 Persyaratan embedding

1. Pastikan Ollama dapat diakses.
2. Pastikan model tersedia; jika tidak, berikan instruksi pull yang jelas. Jangan mengunduh model secara diam-diam tanpa memberi tahu pengguna.
3. Uji satu chunk.
4. Uji satu query.
5. Validasi hasil berupa array numerik, tidak kosong, finite, dan konsisten dimensinya.
6. Catat model dan dimensi.
7. Buat embedding untuk setiap chunk yang belum memiliki embedding valid.
8. Simpan vector pada node chunk yang sama.
9. Hindari menghitung ulang embedding yang valid jika teks/model belum berubah.
10. Simpan metadata versi model atau hash teks agar embedding dapat diinvalidasi bila konten berubah.

Gunakan API embedding Ollama yang sesuai dengan versi Ollama terpasang. Jangan mengasumsikan nama endpoint lama/baru tanpa memeriksa dokumentasi atau melakukan smoke test terhadap versi aktual.

## 8.3 Idempotensi embedding

Gunakan strategi:
- `embedding_model`;
- `embedding_dimensions`;
- `embedding_text_hash`;
- `embedding_updated_at`.

Jika properti tambahan tidak cocok dengan schema/proyek, dokumentasikan keputusan sebelum menambahkan.

Embedding harus dihitung ulang jika:
- teks chunk berubah;
- model embedding berubah;
- dimensi model berubah;
- hash teks tidak sama.

Jangan menyimpan API key pada node Neo4j.

## 8.4 Vector index

Buat vector index pada label chunk dan properti embedding yang aktual. Contoh konseptual (sesuaikan versi Neo4j):

```cypher
CREATE VECTOR INDEX medical_chunk_index
FOR (c:PotonganDokumen)
ON c.embedding
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 1024,
    `vector.similarity_function`: 'cosine'
  }
};
```

Contoh di atas hanya berlaku jika:
- label aktual adalah `PotonganDokumen`;
- properti aktual adalah `embedding`;
- output embedding yang telah diuji benar-benar 1.024 dimensi;
- versi Neo4j mendukung sintaks tersebut.

Jangan menjalankan query contoh secara buta. Periksa vector index yang sudah ada sebelum membuat index baru. Gunakan nama index konfigurabel dan hindari duplikasi.

## 8.5 Validasi vector

Acceptance:
- semua chunk yang menjadi target memiliki embedding valid;
- semua embedding memiliki dimensi konsisten;
- vector index ONLINE;
- vector search mengembalikan hasil;
- similarity score berada dalam rentang yang diharapkan;
- tidak ada chunk duplikat yang muncul berulang karena masalah ID.

---

# 9. Hybrid Retrieval

## 9.1 Tujuan

Menggabungkan:
1. Graph Retrieval berbasis Cypher.
2. Vector Retrieval berbasis embedding chunk.

Keduanya harus mengembalikan evidence yang dapat ditelusuri kembali ke Neo4j.

## 9.2 Question processing

Buat komponen `query_processor.py` / `entity_resolver.py`.

Tugas:
- menerima pertanyaan asli;
- mempertahankan pertanyaan asli untuk audit;
- mendeteksi bahasa secara sederhana bila diperlukan;
- mengekstrak kandidat entitas medis;
- mengidentifikasi jenis informasi yang dicari (gejala, obat, komplikasi, faktor risiko, diagnosis, dan sebagainya);
- menormalisasi istilah tanpa mengubah maksud;
- menghasilkan query embedding melalui Ollama.

LLM boleh digunakan untuk query understanding setelah provider tersedia, tetapi jangan jadikan LLM satu-satunya cara menemukan entitas. Sediakan fallback berbasis pencocokan nama/alias dari Neo4j.

Output internal minimal:
```json
{
  "original_question": "Apa gejala penyakit X?",
  "normalized_question": "Apa gejala penyakit X?",
  "entities": [
    {"name": "X", "label": "Penyakit", "node_id": "source-id-if-found"}
  ],
  "intent": "symptoms",
  "language": "id"
}
```

Format di atas adalah kontrak internal contoh; nilai dan label aktual harus disesuaikan.

## 9.3 Graph Retriever

File: `retrieval/graph_retriever.py`

Persyaratan:
- gunakan Neo4j Python Driver;
- gunakan parameterized Cypher, jangan menyusun query dengan string interpolation dari input user;
- batasi jumlah node, relationship, dan kedalaman traversal;
- gunakan allowlist label dan relationship yang ditemukan saat discovery;
- hindari unrestricted traversal seluruh graph;
- ambil node yang relevan dengan entitas hasil entity resolution;
- dukung pertanyaan satu-hop dan multi-hop secara terkendali;
- kembalikan node, edge, properties yang aman, serta provenance;
- deduplikasi berdasarkan ID sumber.

Jangan membuat satu query universal yang melintasi semua jenis relationship tanpa batas. Buat strategi query yang aman dan sesuai intent/jenis relationship.

Contoh pola konseptual (bukan query final):
```cypher
MATCH (p:Penyakit)-[r:MEMILIKI_GEJALA]->(g:Gejala)
WHERE p.id_node = $entity_id
RETURN p, r, g
LIMIT $limit
```

Nama label, properti, dan relationship wajib diambil dari schema aktual.

Graph Retriever harus memiliki batas konfigurasi:
- `GRAPH_MAX_HOPS` (baseline 2);
- `GRAPH_MAX_NODES` (baseline 50);
- `GRAPH_MAX_EDGES` (baseline 100);
- `GRAPH_QUERY_TIMEOUT_SECONDS`.

Angka tersebut adalah batas awal, dapat diubah setelah pengujian.

## 9.4 Vector Retriever

File: `retrieval/vector_retriever.py`

Alur:
1. Ubah pertanyaan menjadi embedding menggunakan model Ollama yang sama dengan embedding chunk.
2. Cari pada vector index Neo4j.
3. Ambil Top-K chunk.
4. Ambil metadata dokumen induk dan entitas yang terhubung ke chunk jika relasi tersedia.
5. Kembalikan teks chunk, skor, ID, dokumen, dan provenance.

Konfigurasi baseline:
- `VECTOR_TOP_K=5`
- `VECTOR_MIN_SCORE` harus dikalibrasi dari hasil retrieval; jangan menetapkan threshold arbitrer yang menghilangkan semua hasil.
- `VECTOR_INDEX_NAME` sesuai index aktual.

Jika tidak ada hasil yang melewati threshold, kembalikan status no-evidence. Jangan membuat hasil palsu.

## 9.5 Hybrid Context Fusion

File: `retrieval/hybrid_retriever.py` dan/atau `rag/context_builder.py`.

Gabungkan:
- graph entities;
- graph relationships;
- vector chunks;
- document metadata;
- source URLs jika tersedia.

Langkah:
1. Normalisasi struktur hasil.
2. Deduplikasi node/edge/chunk.
3. Cocokkan chunk dengan dokumen dan entitas.
4. Pertahankan skor vector asli.
5. Tandai asal setiap evidence (`graph`, `vector`, atau keduanya).
6. Batasi total konteks berdasarkan token budget LLM.
7. Susun evidence dengan ID stabil agar jawaban dapat merujuk ke sumber.
8. Jangan menganggap skor vector dan jumlah relasi sebagai skor yang langsung sebanding.

Baseline fusion:
- vector Top-K = 5;
- graph traversal maksimal 2 hop;
- node/edge dibatasi;
- tidak wajib memakai reranker pada versi pertama.

Reranker dapat menjadi peningkatan opsional setelah baseline dievaluasi.

## 9.6 Mode kegagalan retrieval

| Kondisi | Perilaku |
|---|---|
| Graph dan vector berhasil | Mode hybrid normal |
| Graph berhasil, vector gagal | Tampilkan status partial retrieval; jangan klaim hybrid sukses |
| Vector berhasil, graph gagal | Tampilkan status partial retrieval |
| Keduanya tidak menemukan evidence | Jawaban no-evidence |
| Neo4j tidak dapat diakses | Error operasional yang jelas |
| Ollama tidak dapat diakses | Vector retrieval tidak tersedia; jangan diam-diam mengganti model |
| Query terlalu luas | Minta klarifikasi atau batasi retrieval |

---

# 10. LLM Generation

## 10.1 Provider abstraction

Provider LLM yang dipilih pengguna adalah **Harbor**, dengan model **`deepseek-v4.1-flash:free`**. Implementasikan interface/adapter agar konfigurasi provider tetap terpisah dari retrieval pipeline. Verifikasi dokumentasi/API Harbor yang aktual untuk endpoint, format autentikasi, request/response, dan kompatibilitas API sebelum implementasi. Jangan mengasumsikan endpoint atau kompatibilitas OpenAI tanpa verifikasi. Contoh interface:

```python
class LLMProvider:
    def generate_answer(self, messages, response_schema=None):
        raise NotImplementedError
```

Buat adapter provider secara modular. Provider dan model sudah ditetapkan: Harbor dengan `deepseek-v4.1-flash:free`. Credential tetap disediakan pengguna secara lokal melalui environment variable. Endpoint dan detail protokol harus diverifikasi dari dokumentasi Harbor.

Konfigurasi yang disiapkan:
- `LLM_PROVIDER=harbor`
- `LLM_MODEL=deepseek-v4.1-flash:free`
- `HARBOR_API_KEY` (token Harbor; nama environment variable final boleh disesuaikan dengan dokumentasi resmi)
- `LLM_API_KEY` (opsional alias internal jika adapter memakai konfigurasi generik)
- `LLM_BASE_URL` (isi berdasarkan endpoint resmi Harbor yang diverifikasi; jangan menebak)
- `LLM_TEMPERATURE`
- `LLM_MAX_OUTPUT_TOKENS`
- `LLM_TIMEOUT_SECONDS`

Jangan commit `.env`. Sediakan `.env.example` tanpa secret.

Jika token Harbor belum tersedia:
- selesaikan seluruh pekerjaan yang tidak membutuhkan LLM;
- buat adapter Harbor dan uji dengan mock hanya pada unit test;
- jangan menampilkan mock answer sebagai jawaban produksi;
- tandai smoke test generation sebagai pending sampai token tersedia;
- minta pengguna memasukkan token Harbor ke `.env` lokal, bukan mengirimkannya melalui chat atau commit ke repository.

## 10.2 System prompt

System prompt minimal harus menyatakan:
- aplikasi adalah asisten informasi berbasis dataset medis;
- jawaban harus berdasarkan evidence yang diberikan;
- jangan mengarang fakta, angka, hubungan, obat, diagnosis, atau sumber;
- bedakan fakta eksplisit dari interpretasi;
- jika evidence tidak cukup, katakan bahwa dataset tidak menyediakan informasi yang memadai;
- jangan memberi diagnosis atau instruksi pengobatan personal;
- sertakan rujukan evidence;
- gunakan bahasa yang sama dengan pertanyaan jika memungkinkan;
- jika sumber berbahasa Inggris, rangkum dalam bahasa pengguna tanpa mengubah makna.

## 10.3 Format keluaran LLM

Gunakan structured output/JSON schema bila provider mendukung. Jika tidak, gunakan parser yang tervalidasi dan fallback aman.

Contoh struktur internal:
```json
{
  "answer": "Jawaban berbasis evidence...",
  "insufficient_evidence": false,
  "evidence_ids": ["chunk-id-1", "graph-evidence-2"],
  "disclaimer": "Informasi ini bersifat edukatif dan bukan pengganti konsultasi tenaga medis."
}
```

Backend harus memvalidasi `evidence_ids` terhadap evidence yang benar-benar diberikan ke model. Abaikan ID yang tidak dikenal. Jangan izinkan model menambahkan URL atau node graph baru yang tidak berasal dari retrieval.

## 10.4 No-answer behavior

Jika retrieval kosong atau evidence tidak cukup:
- jangan meminta LLM menebak;
- tampilkan jawaban bahwa informasi tidak ditemukan atau tidak cukup didukung dataset;
- tetap tampilkan status retrieval dan kemungkinan sumber yang ditemukan;
- jangan menampilkan graph yang tidak relevan.

## 10.5 Medical safety

Aplikasi hanya untuk informasi edukatif berdasarkan dataset. Tampilkan disclaimer yang terlihat tetapi tidak mengganggu.

Untuk pertanyaan tentang gejala darurat, arahkan pengguna mencari bantuan medis segera tanpa mencoba melakukan diagnosis. Jangan membuat rekomendasi dosis atau perubahan pengobatan personal.

---

# 11. Evidence, Provenance, dan References

Setiap evidence harus memiliki identitas stabil.

Untuk chunk, simpan/ambil jika tersedia:
- chunk ID;
- isi teks;
- document ID;
- judul dokumen;
- penulis/penerbit;
- tahun/tanggal;
- URL/sumber;
- skor vector;
- entitas yang disebutkan;
- ID relationship yang relevan.

Untuk graph evidence:
- node ID;
- label;
- display name;
- relationship type;
- source relationship ID bila tersedia;
- properti yang aman ditampilkan.

Jangan mengarang metadata yang tidak ada. Jika URL tidak tersedia, tampilkan metadata yang memang tersedia dan jangan membuat link palsu.

Frontend harus memungkinkan pengguna membuka detail evidence. Potongan dokumen dapat ditampilkan sebagai kutipan ringkas dengan opsi memperluas teks. Jangan mengubah teks sumber ketika menyajikannya sebagai kutipan.

---

# 12. Graph Visualization

## 12.1 Teknologi

Gunakan Cytoscape.js melalui wrapper React yang sesuai.

## 12.2 Persyaratan visual

- Tampilkan subgraph hasil retrieval, bukan keseluruhan database.
- Node berbeda label memiliki warna/shape yang konsisten.
- Edge menampilkan nama relationship.
- Tampilkan legenda label.
- Mendukung zoom, pan, fit-to-screen, dan drag node.
- Klik node menampilkan panel detail.
- Klik edge menampilkan jenis relationship dan properti relevan.
- Node dan edge yang terkait dengan evidence dapat diberi highlight.
- Tampilkan empty state jika tidak ada graph evidence.
- Tampilkan loading state saat retrieval berlangsung.
- Graph harus tetap usable di ukuran layar laptop dan tablet.
- Sediakan fallback list/table untuk aksesibilitas dan debugging.

## 12.3 Data integrity visual

Graph serializer harus menerima data hasil Neo4j, bukan jawaban teks LLM.

Jangan:
- membuat edge hanya karena dua nama disebut dalam jawaban;
- mengubah arah relationship;
- membuat node baru dari teks generasi;
- menyamarkan node yang tidak ditemukan sebagai fakta;
- mengklaim bahwa graph adalah bukti jika graph tidak berasal dari query.

## 12.4 Batas visualisasi

Gunakan batas jumlah node/edge dari konfigurasi backend. Jika hasil terlalu besar, tampilkan subgraph terbatas dan beri keterangan bahwa visualisasi menampilkan bagian paling relevan, bukan seluruh graph.

---

# 13. Frontend Requirements

## 13.1 Layout utama

Gunakan layout dua panel yang terinspirasi screenshot referensi:
- panel graph di kiri;
- panel chatbot di kanan;
- header aplikasi di atas.

Desktop:
- kedua panel tampil berdampingan;
- panel chat memiliki scroll mandiri;
- panel graph tetap memiliki ruang visual memadai.

Tablet/mobile:
- ubah menjadi tab atau stacked layout;
- jangan memaksa dua panel sempit berdampingan.

## 13.2 Komponen UI

Minimal:
- `AppShell`
- `Header`
- `ChatPanel`
- `MessageList`
- `MessageBubble`
- `ChatInput`
- `AnswerCard`
- `SourceList`
- `EvidenceCard`
- `GraphPanel`
- `KnowledgeGraph`
- `NodeDetailPanel`
- `RelationshipDetail`
- `LoadingIndicator`
- `ErrorState`
- `EmptyState`
- `Disclaimer`

## 13.3 Chat behavior

- Kirim pesan melalui Enter.
- Shift+Enter untuk baris baru.
- Tombol send memiliki loading/disabled state.
- Mencegah submit kosong.
- Menampilkan pesan user dan jawaban assistant.
- Menampilkan status proses: understanding, graph retrieval, vector retrieval, generation.
- Menangani error API dan tombol retry yang aman.
- Menjaga riwayat percakapan selama sesi browser.
- Jangan mengirim API key LLM ke frontend.

Streaming jawaban boleh ditambahkan jika provider dan arsitektur mendukung, tetapi bukan syarat baseline. Jawaban non-streaming yang stabil lebih diprioritaskan.

## 13.4 Bahasa dan aksesibilitas

- Bahasa antarmuka utama: Indonesia.
- Gunakan istilah teknis secara konsisten.
- Kontras warna cukup.
- Kontrol dapat diakses melalui keyboard.
- Status loading/error tidak hanya dibedakan dengan warna.
- Graph menyediakan alternatif informasi berbentuk daftar.

---

# 14. Backend API Contract

Prefix API baseline: `/api/v1`.

## 14.1 Health

`GET /api/v1/health`

Respons:
```json
{
  "status": "ok",
  "services": {
    "neo4j": "connected",
    "ollama": "available",
    "llm": "configured"
  }
}
```

Nilai service dapat berupa `available`, `unavailable`, `not_configured`, atau `error`. Jangan mengembalikan status `ok` jika dependency wajib untuk request tertentu tidak tersedia.

## 14.2 Chat

`POST /api/v1/chat`

Request:
```json
{
  "message": "Apa saja gejala penyakit X?",
  "conversation_id": null,
  "options": {
    "graph_enabled": true,
    "vector_enabled": true
  }
}
```

Response baseline:
```json
{
  "request_id": "uuid",
  "conversation_id": "uuid",
  "answer": "Jawaban berdasarkan evidence...",
  "retrieval_status": "hybrid",
  "insufficient_evidence": false,
  "sources": [
    {
      "chunk_id": "source-chunk-id",
      "document_id": "source-document-id",
      "title": "Judul dokumen",
      "url": null,
      "excerpt": "Kutipan sumber...",
      "score": 0.82
    }
  ],
  "graph": {
    "nodes": [
      {
        "id": "source-node-id",
        "label": "Penyakit",
        "name": "Nama entitas",
        "properties": {}
      }
    ],
    "edges": [
      {
        "id": "source-relationship-id",
        "source": "source-node-id",
        "target": "target-node-id",
        "type": "RELATIONSHIP_ASLI"
      }
    ]
  },
  "timings": {
    "query_understanding_ms": 0,
    "graph_retrieval_ms": 0,
    "vector_retrieval_ms": 0,
    "generation_ms": 0,
    "total_ms": 0
  }
}
```

Semua ID di atas adalah contoh format, bukan nilai yang harus dibuat. Backend harus mengembalikan ID aktual dari database. Properti sensitif atau tidak relevan tidak boleh diekspos.

## 14.3 Graph detail

`GET /api/v1/graph/node/{node_id}`

Mengembalikan detail node yang aman dan relasi terbatas di sekitarnya.

## 14.4 Configuration/status

`GET /api/v1/status`

Mengembalikan status koneksi dan konfigurasi yang aman. Jangan mengembalikan secret, password, atau API key.

## 14.5 API errors

Gunakan HTTP status yang tepat dan format konsisten:
```json
{
  "error": {
    "code": "NEO4J_UNAVAILABLE",
    "message": "Database tidak dapat diakses.",
    "request_id": "uuid"
  }
}
```

Jangan mengirim stack trace, password, prompt internal, atau secret ke browser.

---

# 15. Evaluasi dan Testing

Evaluasi adalah bagian wajib, bukan pekerjaan opsional setelah UI selesai.

## 15.1 Dataset evaluasi

Gunakan `pertanyaan.csv` jika file tersedia dan struktur kolomnya sudah diverifikasi.

Percakapan perencanaan menyebut:
- total 180 pertanyaan;
- 164 pertanyaan dapat dijawab;
- 16 pertanyaan tidak dapat dijawab;
- kategori yang pernah teridentifikasi: faktual, multi-hop, faktor risiko, tidak tersedia, hubungan dua entitas, komplikasi, dan agregasi.

Angka/kategori harus diverifikasi terhadap file aktual. Jangan membuat ground truth baru jika tidak tersedia.

## 15.2 Mode evaluasi

Buat script CLI, misalnya:
```bash
python -m app.evaluation.run --dataset path/to/pertanyaan.csv
```

Fitur:
- memuat pertanyaan dari CSV;
- memvalidasi schema CSV;
- menjalankan retrieval dan generation;
- menyimpan output per pertanyaan;
- menyimpan latency per tahap;
- menyimpan evidence IDs;
- menyimpan status retrieval;
- menyimpan jawaban;
- menyimpan error;
- mendukung subset/smoke test;
- mendukung resume bila implementasinya aman.

Jangan menjalankan seluruh dataset evaluasi secara otomatis setiap kali aplikasi dijalankan.

## 15.3 Metrik retrieval

Minimal:
- Recall@K jika ground truth relevan tersedia;
- Hit@K jika relevansi dapat ditentukan;
- jumlah evidence retrieved;
- graph node/edge count;
- vector similarity score;
- retrieval latency;
- no-evidence detection.

Jangan menghitung metrik berbasis ground truth jika kolom referensi/label tidak tersedia. Dalam kondisi tersebut, laporkan metrik operasional dan siapkan evaluasi manual.

## 15.4 Metrik generation

Minimal:
- groundedness / faithfulness terhadap evidence;
- relevansi jawaban terhadap pertanyaan;
- citation/evidence correctness;
- no-answer correctness;
- kelengkapan jawaban secara kualitatif.

LLM-as-a-judge boleh ditambahkan sebagai evaluasi tambahan, tetapi jangan menyatakan penilaian otomatis sebagai kebenaran medis. Simpan prompt, model judge, dan konfigurasi jika digunakan.

## 15.5 Metrik sistem

- total latency;
- graph retrieval latency;
- vector retrieval latency;
- embedding latency;
- LLM generation latency;
- jumlah chunk;
- jumlah node/edge;
- error rate;
- token usage jika provider menyediakan.

## 15.6 Test suite wajib

Backend:
- unit test entity resolver;
- unit test context fusion;
- unit test graph serializer;
- unit test no-evidence behavior;
- test parameterized Cypher;
- test vector response validation;
- test provider adapter dengan mock;
- integration test Neo4j (menggunakan database test/fixture yang aman, bukan menghapus database pengguna).

Frontend:
- render layout;
- submit pertanyaan;
- loading/error state;
- render answer dan sources;
- render graph nodes/edges;
- empty graph state;
- node detail interaction;
- responsive behavior.

End-to-end:
- pertanyaan yang diketahui memiliki evidence;
- pertanyaan multi-hop;
- pertanyaan tanpa evidence;
- Neo4j tidak tersedia;
- Ollama tidak tersedia;
- LLM belum dikonfigurasi.

---

# 16. Security, Privacy, dan Reliability

- `.env` masuk `.gitignore`.
- Sediakan `.env.example` dengan placeholder.
- API key hanya berada di backend.
- Jangan menulis credential ke log.
- Validasi input dan batasi panjang pertanyaan.
- Parameterize Cypher.
- Batasi traversal dan query timeout.
- Terapkan CORS hanya untuk origin frontend yang diperlukan.
- Jangan mengekspos endpoint database langsung ke browser.
- Jangan mengekspos semua properti node secara default.
- Tangani timeout dan retry secara terbatas.
- Jangan retry request generasi tanpa memperhatikan potensi biaya/duplikasi.
- Berikan request ID untuk tracing.
- Jangan menyimpan percakapan permanen secara default kecuali pengguna menyetujui dan ada desain penyimpanan yang jelas.
- Data medis pada dataset diperlakukan sebagai informasi edukatif, bukan data pasien pengguna.

---

# 17. Struktur Repository yang Direkomendasikan

OpenCode harus memeriksa repository terlebih dahulu. Jika belum ada struktur yang mapan, gunakan struktur berikut:

```text
medical-graphrag/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   ├── database/
│   │   │   ├── neo4j_connection.py
│   │   │   ├── schema_inspector.py
│   │   │   └── schema_mapping.py
│   │   ├── ingestion/
│   │   │   ├── import_nodes.py
│   │   │   ├── import_documents.py
│   │   │   ├── import_chunks.py
│   │   │   ├── import_relationships.py
│   │   │   └── generate_embeddings.py
│   │   ├── embeddings/
│   │   │   ├── base.py
│   │   │   └── ollama_embedder.py
│   │   ├── retrieval/
│   │   │   ├── entity_resolver.py
│   │   │   ├── graph_retriever.py
│   │   │   ├── vector_retriever.py
│   │   │   └── hybrid_retriever.py
│   │   ├── llm/
│   │   │   ├── base.py
│   │   │   ├── provider_factory.py
│   │   │   └── providers/
│   │   ├── rag/
│   │   │   ├── query_processor.py
│   │   │   ├── context_builder.py
│   │   │   └── answer_generator.py
│   │   ├── visualization/
│   │   │   └── graph_serializer.py
│   │   ├── evaluation/
│   │   │   ├── run.py
│   │   │   ├── metrics.py
│   │   │   └── report.py
│   │   ├── routes/
│   │   │   ├── health.py
│   │   │   ├── chat.py
│   │   │   └── graph.py
│   │   └── schemas/
│   │       ├── chat.py
│   │       └── graph.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── features/chat/
│   │   ├── features/graph/
│   │   ├── lib/
│   │   ├── types/
│   │   └── App.tsx
│   ├── package.json
│   └── .env.example
├── docs/
│   ├── database-discovery.md
│   ├── architecture.md
│   ├── setup.md
│   ├── api.md
│   └── evaluation.md
├── scripts/
│   ├── inspect_neo4j.py
│   ├── validate_database.py
│   └── check_services.py
├── .gitignore
├── README.md
└── PRD.md
```

Jangan membuat seluruh file kosong hanya untuk mengikuti struktur. Buat modul ketika diperlukan dan pastikan setiap modul memiliki tanggung jawab yang jelas.

---

# 18. Environment Variables

Buat `.env.example` minimal:

```dotenv
# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=CHANGE_ME
NEO4J_DATABASE=neo4j

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_EMBEDDING_MODEL=bge-m3
EMBEDDING_DIMENSIONS=
EMBEDDING_BATCH_SIZE=16
EMBEDDING_TIMEOUT_SECONDS=120

# Vector retrieval
VECTOR_INDEX_NAME=medical_chunk_index
VECTOR_TOP_K=5
VECTOR_MIN_SCORE=

# Graph retrieval
GRAPH_MAX_HOPS=2
GRAPH_MAX_NODES=50
GRAPH_MAX_EDGES=100
GRAPH_QUERY_TIMEOUT_SECONDS=15

# LLM - Harbor
LLM_PROVIDER=harbor
LLM_MODEL=deepseek-v4.1-flash:free
HARBOR_API_KEY=CHANGE_ME
LLM_API_KEY=
LLM_BASE_URL=
LLM_TEMPERATURE=0.2
LLM_MAX_OUTPUT_TOKENS=2048
LLM_TIMEOUT_SECONDS=60

# Backend
APP_ENV=development
API_HOST=127.0.0.1
API_PORT=8000
CORS_ORIGINS=http://localhost:5173

# Frontend
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

Nilai default harus divalidasi terhadap runtime aktual. Jangan menganggap nama database `neo4j`, port, username, atau URI di atas pasti sama dengan konfigurasi pengguna. Contoh ini adalah template.

---

# 19. Fase Implementasi dan Definition of Done

## Fase 0 — Repository & Environment Discovery

Pekerjaan:
- inspeksi repository;
- inspeksi OS dan Python;
- inspeksi Neo4j Desktop/database;
- inspeksi Ollama;
- periksa dataset yang tersedia;
- buat `docs/database-discovery.md`;
- buat daftar keputusan yang masih tertunda.

Definition of Done:
- repository dipahami;
- koneksi Neo4j berhasil atau kendalanya terdokumentasi;
- schema aktual tercatat;
- tidak ada perubahan destructive;
- status Ollama diketahui.

## Fase 1 — Backend Foundation

Pekerjaan:
- setup Python environment;
- FastAPI app;
- config management;
- Neo4j driver lifecycle;
- health/status endpoint;
- logging dan error handling.

Definition of Done:
- backend dapat start;
- `/health` mengembalikan status akurat;
- Neo4j connection teruji;
- credential tidak terekspos.

## Fase 2 — Schema Mapping & Database Validation

Pekerjaan:
- schema mapping berdasarkan hasil discovery;
- query untuk node/relationship;
- validasi ID dan integritas;
- dokumentasi schema.

Definition of Done:
- query graph dasar berhasil;
- tidak ada asumsi schema yang belum diverifikasi;
- database pengguna tetap utuh.

## Fase 3 — Ollama Embedding

Pekerjaan:
- cek/install Ollama sesuai persetujuan pengguna;
- pastikan `bge-m3` tersedia;
- smoke test embedding;
- verifikasi dimensi;
- embedding seluruh chunk yang belum memiliki embedding valid;
- simpan embedding secara idempotent;
- buat/periksa vector index.

Definition of Done:
- vector valid;
- dimensi konsisten;
- vector index ONLINE;
- vector search smoke test berhasil;
- jumlah chunk yang diproses tercatat.

## Fase 4 — Graph Retrieval

Pekerjaan:
- entity resolution;
- query Cypher terparameterisasi;
- intent-specific retrieval;
- bounded multi-hop traversal;
- graph result serialization.

Definition of Done:
- pertanyaan contoh menemukan entitas;
- query mengembalikan relasi yang benar;
- graph payload dapat dibentuk;
- tidak ada unrestricted traversal.

## Fase 5 — Vector Retrieval

Pekerjaan:
- embed query;
- vector search;
- ambil chunk dan dokumen;
- provenance;
- no-result handling.

Definition of Done:
- semantic search mengembalikan chunk relevan;
- source metadata dapat dilacak;
- query embedding memakai model dan dimensi yang sama dengan chunk.

## Fase 6 — Hybrid Fusion

Pekerjaan:
- gabungkan graph dan vector evidence;
- deduplicate;
- ranking/selection;
- token budget;
- retrieval status.

Definition of Done:
- kedua retriever berjalan;
- evidence dari kedua jalur dapat dibedakan;
- context builder menghasilkan konteks terstruktur;
- partial failure terdeteksi.

## Fase 7 — LLM Provider Integration

Pekerjaan:
- provider abstraction;
- konfigurasi provider/model;
- system prompt;
- structured response;
- evidence ID validation;
- no-answer behavior.

Definition of Done:
- provider terkonfigurasi menghasilkan jawaban;
- jawaban merujuk evidence aktual;
- no-evidence tidak menghasilkan klaim spekulatif;
- API key tidak terekspos.

Provider dan model sudah dipilih. Jika token atau detail endpoint Harbor belum tersedia/terverifikasi, tandai hanya smoke test integrasi generation sebagai blocked/pending dan lanjutkan pekerjaan lain.

## Fase 8 — Graph Visualization API & Frontend

Pekerjaan:
- chat API;
- graph payload;
- React layout;
- Cytoscape graph;
- source/evidence cards;
- node/edge detail;
- responsive UI;
- loading/error/empty state.

Definition of Done:
- pengguna dapat mengirim pertanyaan;
- jawaban tampil;
- sumber tampil;
- subgraph relevan tampil;
- node/edge dapat dipilih;
- graph berasal dari Neo4j retrieval.

## Fase 9 — Evaluation & Hardening

Pekerjaan:
- evaluasi pertanyaan dataset;
- retrieval metrics;
- generation review;
- latency/error tracking;
- integration/E2E tests;
- dokumentasi hasil.

Definition of Done:
- evaluasi dapat dijalankan ulang;
- output tersimpan dalam CSV/JSON;
- hasil tidak mengandung mock;
- error dan limitation terdokumentasi;
- README menjelaskan cara menjalankan seluruh sistem.

---

# 20. Acceptance Criteria Produk (Keseluruhan)

Produk dianggap selesai jika seluruh kriteria berikut terpenuhi:

- [x] Aplikasi berjalan lokal dengan instruksi setup yang jelas.
- [x] Backend terhubung ke Neo4j Desktop yang sudah ada.
- [x] Database existing tidak dihapus atau diimport ulang tanpa izin.
- [x] Schema aktual terdokumentasi.
- [x] Chunk bawaan digunakan sebagai baseline.
- [x] Ollama embedding berfungsi dengan model yang terkonfigurasi.
- [x] Vector index Neo4j berstatus ONLINE.
- [x] Vector retrieval dapat menemukan chunk relevan.
- [x] Graph retrieval dapat menemukan node dan relationship relevan.
- [x] Hybrid retrieval menggabungkan kedua jenis evidence.
- [x] LLM provider dapat dikonfigurasi tanpa mengubah retrieval pipeline.
- [x] Jawaban dibatasi oleh evidence dan memiliki no-answer behavior.
- [x] Sumber dokumen ditampilkan jika metadata tersedia.
- [x] Graph visualization menampilkan subgraph hasil retrieval.
- [x] Node dan edge berasal dari Neo4j, bukan karangan LLM.
- [x] Frontend mendukung loading, error, empty, dan responsive states.
- [x] Evaluasi dataset dapat dijalankan dan hasilnya disimpan.
- [x] Test suite utama lulus.
- [x] README, setup guide, API docs, dan architecture docs tersedia.
- [x] Tidak ada secret di repository.
- [x] Tidak ada fitur utama yang hanya berupa mock/demo.

Bukti ringkas (diverifikasi 2026-12-08): `python -m pytest backend/tests tests -q`
→ 90 passed, 1 skipped; `cd frontend; npm test` → 8 passed;
`GET /api/v1/health` → `neo4j connected / ollama available / llm configured`;
evaluasi `reports/evaluation_llm_full/summary.json` (180/180 soal, 0 error,
`no_answer_correctness` 1,0); `.env` di-`.gitignore` (`.env.example` hanya
placeholder); dokumen: `README.md`, `docs/{setup,api,architecture,evaluation,implementation-status}.md`.

---

# 21. Contoh Acceptance Test End-to-End

Gunakan entitas dan pertanyaan yang benar-benar ada di dataset setelah discovery. Contoh di bawah adalah pola uji, bukan jaminan bahwa entitas tertentu tersedia.

### Test A — Pertanyaan faktual

Input: “Apa saja gejala penyakit [nama penyakit yang ditemukan]?”

Harapan:
- entity resolver menemukan node penyakit;
- graph retriever mengambil relationship gejala jika tersedia;
- vector retriever mengambil chunk pendukung;
- jawaban menyebutkan informasi yang didukung;
- graph menampilkan node penyakit dan gejala;
- source list menampilkan dokumen terkait.

### Test B — Pertanyaan multi-hop

Input: pertanyaan yang membutuhkan dua atau lebih hubungan graph.

Harapan:
- query dibatasi pada kedalaman yang dikonfigurasi;
- graph menampilkan jalur relasi yang ditemukan;
- context builder menyertakan evidence tekstual;
- jawaban tidak menyimpulkan hubungan yang tidak ada.

### Test C — Pertanyaan tidak tersedia

Input: salah satu pertanyaan yang ditandai tidak dapat dijawab pada dataset, setelah labelnya diverifikasi.

Harapan:
- sistem mendeteksi evidence tidak cukup;
- jawaban menyatakan keterbatasan;
- tidak mengarang fakta;
- graph kosong atau hanya menampilkan evidence terbatas yang benar-benar ditemukan;
- status no-evidence terlihat.

### Test D — Dependency failure

Matikan sementara salah satu service di lingkungan test (bukan mengubah database pengguna).

Harapan:
- error operasional terdeteksi;
- UI menampilkan pesan yang bisa dipahami;
- sistem tidak mengklaim retrieval hybrid berhasil jika salah satu jalur gagal.

---

# 22. Dokumentasi yang Wajib Dihasilkan

OpenCode harus membuat:
- `README.md`: gambaran, fitur, instalasi, konfigurasi, cara menjalankan.
- `docs/database-discovery.md`: schema dan hasil inspeksi database existing.
- `docs/architecture.md`: arsitektur dan aliran data.
- `docs/setup.md`: setup Neo4j Desktop, Ollama, model embedding, backend, frontend, dan LLM.
- `docs/api.md`: endpoint dan request/response.
- `docs/evaluation.md`: dataset, metrik, command, dan interpretasi hasil.
- `.env.example`: konfigurasi tanpa secret.
- `PRD.md`: salinan PRD ini dan checklist implementasi yang diperbarui.

Jangan menulis hasil evaluasi yang belum dijalankan. Jangan mengisi angka performa dengan data contoh.

---

# 23. Pending Decisions yang Harus Dikonfirmasi

Daftar berikut diketahui belum final. OpenCode harus menanyakannya pada waktu yang tepat dan tidak mengarang nilainya.

| Keputusan | Status | Tindakan |
|---|---|---|
| Provider LLM | Dipilih: Harbor | Implementasikan adapter Harbor dan verifikasi API resmi |
| Model LLM | Dipilih: `deepseek-v4.1-flash:free` | Gunakan model ID persis seperti yang diberikan pengguna; verifikasi ketersediaan dan format model di Harbor |
| Token Harbor | Belum diberikan | Pengguna memasukkan token ke `.env` lokal sebagai `HARBOR_API_KEY` |
| Endpoint/protokol Harbor | Belum diverifikasi | Periksa dokumentasi/API Harbor; jangan mengasumsikan kompatibilitas OpenAI |
| Neo4j database name | Belum diketahui | Temukan melalui discovery |
| Neo4j URI/credentials | Belum diketahui | Periksa konfigurasi Desktop dan minta pengguna mengisi `.env` |
| Versi Neo4j | Belum diketahui | Deteksi melalui server |
| Lokasi dataset sumber | Belum diketahui | Cari di repository; jika tidak ada, minta pengguna menunjukkan lokasi |
| Ollama installed | Belum dikonfirmasi | Periksa command/service |
| BGE-M3 availability | Belum dikonfirmasi | Periksa daftar model lokal |
| Frontend existing | Belum diketahui | Periksa repository sebelum scaffold |
| Target deployment | Belum ditentukan | Baseline local development |

**Penting:** Jangan meminta semua informasi ini sekaligus jika sebagian bisa ditemukan otomatis. Lakukan discovery dahulu, lalu ajukan hanya pertanyaan yang benar-benar belum dapat dijawab.

---

# 24. Instruksi Penutup untuk OpenCode

Bangun Medical GraphRAG berdasarkan PRD ini sampai menjadi aplikasi end-to-end.

Mulai dengan:
1. memeriksa repository dan `git status`;
2. menemukan dataset/file yang tersedia;
3. memeriksa koneksi dan schema Neo4j secara read-only;
4. membuat `docs/database-discovery.md`;
5. memeriksa instalasi Ollama dan ketersediaan BGE-M3;
6. melaporkan temuan serta pending decisions.

Setelah discovery, lanjutkan fase implementasi secara berurutan. Jangan menunggu keputusan LLM untuk membangun modul database, embedding, graph retrieval, vector retrieval, hybrid fusion, API dasar, dan frontend yang tidak bergantung pada generation.

Jangan melakukan perubahan destructive pada database. Jangan membuat data dummy untuk menyamarkan fitur yang belum terhubung. Jangan menyatakan suatu fase selesai sebelum acceptance criteria-nya diuji.

Jika terjadi konflik antara asumsi dalam PRD dan kondisi aktual repository/database, **kondisi aktual yang telah diverifikasi menjadi acuan teknis**, sedangkan perubahan terhadap tujuan produk atau keputusan yang berdampak besar harus dikonfirmasi kepada pengguna.

Target akhir: pengguna dapat mengajukan pertanyaan melalui chatbot, sistem mengambil evidence dari Neo4j melalui Graph Retrieval dan Vector Retrieval, LLM menyusun jawaban berdasarkan evidence tersebut, lalu aplikasi menampilkan jawaban, referensi, serta visualisasi subgraph yang benar-benar relevan.

---

## Checklist Implementasi (diisi saat implementasi — 2026-12-08)

Legenda: [x] terverifikasi buktinya, [~] sebagian/terblokir, [ ] belum.

- [x] Fase 0 — Discovery read-only (docs/database-discovery.md, reports/discovery.json, tests/test_discovery_guard.py)
- [x] Fase 1 — Backend foundation (FastAPI, config, health/status, logging, request_id)
- [x] Fase 2 — Schema mapping 17 label / 22 tipe relasi + allowlist Cypher (app/database/schema_mapping.py)
- [x] Fase 3 — Embedding Ollama bge-m3 + vector index medical_chunk_index (545/545 chunk, index ONLINE)
- [x] Fase 4 — Retrieval graph (entity resolver, hop terbatas, evidence fetcher)
- [x] Fase 5 — Retrieval vector + fusion hibrida (RRF) + 4 status retrieval jujur
- [x] Fase 6 — Generation (prompt, output JSON tervalidasi, no-answer, disclaimer, darurat)
- [x] Fase 6 — Generation LLM nyata: model awal `deepseek-v4.1-flash:free` paused di akun (403 model_unavailable_for_account); atas persetujuan pengguna default diganti ke `deepseek-v4-flash:free` (terverifikasi berfungsi); fallback ringkasan evidence tetap aktif bila LLM gagal
- [x] Fase 7 — API /api/v1: health, status, chat, graph node detail (+ error format standar)
- [x] Fase 8 — Frontend React+TS+Cytoscape (graph kiri/kanan, chat, responsive, fallback tabel)
- [x] Fase 9 — Evaluasi retrieval 180 pertanyaan (reports/evaluation_20261208: error 0, hit@1-entity 0.9939)
- [x] Fase 9 — Evaluasi generation dengan LLM (laporan utama reports/evaluation_llm_full: 180/180 soal, 0 error, hit@1 0,9939, no_answer_correctness 1,0; subset answerable 20/20 & no-answer 16/16)
- [x] Dokumentasi: README.md, docs/{database-discovery,architecture,setup,api,evaluation,implementation-status}.md, .env.example, .gitignore
- [x] Final technical audit (2026-12-08): read-only → temuan → perbaikan → verifikasi; laporan `docs/final-audit-report.md` (0 kritikal;9 mayor diperbaiki termasuk ambang `ENTITY_MIN_SCORE=0.8`, fix budget konteks & bug prioritas seed graph M9 dengan metrik `target_edge_in_graph_rate` 0,9939;1 mayor tersisa terukur menunggu review manusia;92+8 test;browser CDP 17/17 termasuk klik node+edge canvas;0 kutipan karangan;LLM-judge terlabel `reports/manual_review_judge.md`)

Bukti tiap butir: lihat docs/implementation-status.md.
