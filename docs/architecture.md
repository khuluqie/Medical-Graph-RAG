# Arsitektur — Medical GraphRAG

Dokumen ini menjelaskan bagaimana komponen saling terhubung, batas kepercayaan
data, dan keputusan desain. Semua fakta database mengacu ke
[`database-discovery.md`](database-discovery.md).

## 1. Gambaran besar

```
┌────────────────────────── Frontend (React + TS + Vite) ──────────────────────────┐
│  Header · ChatPanel (MessageList/AnswerCard/SourceList) · GraphPanel            │
│  KnowledgeGraph (Cytoscape.js) · NodeDetailPanel · fallback daftar              │
└────────────────────────────────────┬────────────────────────────────────────────┘
                                     │ REST /api/v1  (JSON, CORS terbatas)
┌────────────────────────────────────▼────────────────────────────────────────────┐
│                              FastAPI (backend/app)                              │
│                                                                                  │
│  routes/health.py ── GET /health, /status                                       │
│  routes/chat.py   ── POST /chat          (pipeline lengkap)                     │
│  routes/graph_detail.py ── GET /graph/node/{id}                                 │
│  errors.py ────────── request-id + payload error aman                           │
│                                                                                  │
│  services.py (composition root)                                                  │
│   ├── QueryProcessor ── EntityResolver ──┐                                      │
│   ├── GraphRetriever ── EvidenceFetcher ─┼─▶ HybridRetriever ─▶ RetrievalOutcome │
│   ├── VectorRetriever ─ OllamaEmbedder ──┘            │                          │
│   └── AnswerGenerator ── HarborProvider (LLM)         ▼                          │
│                              ContextBuilder ──▶ GeneratedAnswer                 │
│                              visualization/graph_serializer ──▶ GraphPayload    │
└──────┬───────────────────────────────┬───────────────────────────┬─────────────┘
       │ bolt (parameterized, timeout) │ HTTP localhost:11434       │ HTTPS tokenharbor.ai/v1
┌──────▼──────────────┐   ┌───────────▼────────────┐   ┌──────────▼─────────────┐
│ Neo4j 2026.09.0     │   │ Ollama + bge-m3        │   │ Harbor (OpenAI-compat) │
│ db: neo4j           │   │ embedding 1024-dim     │   │ deepseek-v4-flash:free  │
│ 2.754 node / 3.911  │   │ vector index di Neo4j  │   │ key: HARBOR_API_KEY    │
└─────────────────────┘   └────────────────────────┘   └────────────────────────┘
```

## 2. Pipeline chat (POST /api/v1/chat)

1. **Question processing** (`rag/query_processor.py`)
   - pertanyaan asli dipertahankan untuk audit (`original_question`);
   - normalisasi ringan (spasi/tanda baca) tanpa mengubah maksud;
   - deteksi intent leksikal (`symptoms`, `treatment`, …) dan bahasa (id/en);
   - **entitas dari Neo4j**, bukan LLM: `EntityResolver` memecah pertanyaan
     menjadi term unigram+bigram (stopword-dihapus) lalu mencocokkan ke
     `nama` node lewat Cypher terparameterisasi. Fallback ini selalu tersedia
     walau LLM mati.
2. **Graph retrieval** (`retrieval/graph_retriever.py`)
   - BFS berbatas: `GRAPH_MAX_HOPS`, `GRAPH_MAX_NODES`, `GRAPH_MAX_EDGES`,
     timeout `GRAPH_QUERY_TIMEOUT_SECONDS`;
   - **prioritas seed**: baris hop diurutkan posisi seed dalam daftar
     (skor resolver tertinggi dulu) sebelum `LIMIT`, dan detail node menaruh
     seed lebih dulu — seed prioritas tidak pernah terpotong oleh batas
     (perbaikan bug PERTANYAAN_009/010);
   - ambang seed `ENTITY_MIN_SCORE` (default 0.8) memangkas kandidat
     "contains"-murni (terukur terhadap GT: hit tidak turun, seed −40%);
   - edge hanya dibawa bila punya `id_relasi` aktual — tidak ada ID karangan;
   - penanda `truncated` bila batas tercapai.
3. **Evidence chunks** (`retrieval/evidence_fetcher.py`)
   - jalur `entity_mention` (`POTONGAN_MENYEBUTKAN_ENTITAS`) didahulukan,
     lalu `document_of_entity` (`DIDOKUMENTASIKAN_DALAM`);
   - semua `chunk_id`, `document_id`, `url` berasal dari baris query.
4. **Vector retrieval** (`retrieval/vector_retriever.py`)
   - embed pertanyaan via Ollama `bge-m3` → klausa Cypher 25 `SEARCH` (`database/vector_search.py`, pengganti `db.index.vector.queryNodes` yang deprecated);
   - skor = cosine aktual dari index;
   - status jujur: `ok | embedding_unavailable | index_missing | no_results | error`.
5. **Fusion** (`retrieval/hybrid_retriever.py`)
   - dedup per `chunk_id`; skor vektor dipertahankan; chunk graph tanpa skor
     (`score: null` — tidak pernah diberi angka karangan);
   - `origin`: `graph | vector | both`;
   - **status akhir**: `hybrid | graph_only | vector_only | no_evidence`.
     Kegagalan satu jalur tidak pernah dilabeli `hybrid`.
6. **Context builder** (`rag/context_builder.py`)
   - ID bukti stabil `E1, E2, …` sesuai urutan fusion (deterministik);
   - kutipan apa adanya, dipotong hanya oleh budget token;
   - fakta graph disusun dari node/edge retrieval nyata.
7. **Generation** (`rag/answer_generator.py`)
   - tanpa bukti → **tidak memanggil LLM**, mengembalikan jawaban no-answer;
   - dengan bukti → system prompt anti-halusinasi + JSON tervalidasi;
   - `evidence_ids` difilter terhadap bukti yang benar-benar diberikan
     (ID asing dibuang);
   - JSON terpotong (max_tokens) diselamatkan `salvage_truncated_json`;
   - kata kunci darurat → peringatan cari bantuan medis, bukan diagnosis.
8. **Serialization**
   - `visualization/graph_serializer.py` → payload Cytoscape.js; edge dengan
     ujung di luar daftar node dibuang (konsistensi payload).

## 3. Batas kepercayaan (trust boundaries)

| Sumber | Dipercaya untuk | Tidak dipercaya untuk |
|---|---|---|
| Neo4j (query) | node, edge, `id_relasi`, chunk, URL, judul | — |
| Vector index | skor similaritas aktual | — |
| LLM | merangkum evidence yang diberikan | membuat ID/node/edge/URL/sumber baru |
| Frontend | menampilkan + state UI | apa pun yang harus diverifikasi backend |

Konsekuensi kode:
- semua Cypher memakai parameter (`$ids`, `$limit`, `$id`); tidak ada
  interpolasi teks pengguna;
- `Neo4jConnection.run_write` **menolak** Cypher destruktif (DELETE/DROP/
  CREATE node/MERGE/…) — hanya `SET p.embedding` + pembuatan index yang lolos;
- payload chat menyertakan hanya field yang diminta kontrak PRD 14;
- secret hanya dibaca `Settings` (pydantic-settings, `.env`) dan tidak pernah
  muncul di log, error, maupun respons.

## 4. Perubahan database yang dibuat (semua additive)

| Perubahan | Sifat | Alasan |
|---|---|---|
| Properti `embedding` pada 545 node `PotonganDokumen` | tambahan properti | PRD 8: vektor di chunk yang sudah ada, tanpa re-chunk |
| Vector index `medical_chunk_index` (cosine, 1024-dim) | objek index baru | PRD 9.4 |

Tidak ada node/relasi/teks/ID yang diubah, dihapus, atau dibuat ulang.
Detail eksekusi ada di [`implementation-status.md`](implementation-status.md).

## 5. Lifecycle & konfigurasi

- `services.build_services()` = composition root; satu driver Neo4j dipakai
  bersama oleh health dan pipeline (lifespan FastAPI).
- Semua batas dari `.env` (lihat `.env.example`); nilai default tercantum di
  PRD 18.
- Embedding/LLM punya cache status pendek (15 dtk) supaya health check murah.
- Frontend dev memakai proxy Vite `/api → 127.0.0.1:8000` (CORS dikonfigurasi
  lewat `CORS_ORIGINS`).

## 6. Keputusan desain penting

1. **Fallback nama-entitas, bukan LLM, untuk menemukan entitas** — PRD 9.2
   melarang LLM sebagai satu-satunya cara menemukan entitas.
2. **Status retrieval empat nilai** — agar kegagalan jalur tidak pernah
   ditutupi (`hybrid` hanya bila dua-duanya berhasil).
3. **`score: null` untuk jalur graph** — angka kosmetik akan menyesatkan.
4. **Non-streaming** — PRD 13.3 memprioritaskan jawaban stabil.
5. **Evaluasi terpisah dari runtime** — `python -m app.evaluation.run` tidak
   pernah dieksekusi otomatis saat aplikasi start (PRD 15.2).
