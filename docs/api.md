# API Reference — Medical GraphRAG

Prefix: `/api/v1`. Semua endpoint bersifat **read-only** terhadap database
(hanya retrieval); tidak ada endpoint yang mengubah data pengguna.

Format error konsisten (PRD 14.5):

```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "Terjadi kesalahan internal. Silakan coba lagi.",
    "request_id": "fce82473-e892-4292-8774-5d2afd1c85c7"
  }
}
```

Tidak pernah menyertakan stack trace, password, API key, atau prompt internal.
Setiap request membawa `request_id` (header `X-Request-ID` bila dikirim klien).

---

## GET /api/v1/health

Alias: `GET /health`.

```json
{
  "status": "ok",
  "services": { "neo4j": "connected", "ollama": "available", "llm": "configured" }
}
```

Nilai service: `connected|available|configured` (sehat), `not_configured`
(konfigurasi kosong), `error|unavailable` (gagal dihubungi). `status` memakai
`ok` hanya bila tidak ada layanan wajib yang rusak; selain itu `degraded`.

## GET /api/v1/status

Konfigurasi aman untuk debugging — **tanpa secret** (boolean `password_configured`
/ `llm_configured` saja, bukan nilainya): Neo4j URI/database/username, Ollama
base URL/model, batas vector & graph, parameter LLM, CORS origins.

## POST /api/v1/chat

Request:

```json
{
  "message": "Apa gejala demam berdarah?",
  "conversation_id": null,
  "options": { "graph_enabled": true, "vector_enabled": true }
}
```

`message`: 1–4000 karakter (422 bila kosong).

Response 200 (contoh nyata, dipendekkan):

```json
{
  "request_id": "cf7ed11a-25b1-41be-8d11-789a11f9941f",
  "conversation_id": "729c77dc-e0f3-49c8-b83e-4dd3ec4bca6e",
  "answer": "Berdasarkan E1, gejala demam berdarah yang disebutkan mencakup …",
  "retrieval_status": "hybrid",
  "insufficient_evidence": false,
  "disclaimer": "Informasi ini bersifat edukatif dan bukan pengganti konsultasi tenaga medis.",
  "model": "deepseek-v4-flash",
  "cited_evidence_ids": ["E1"],
  "sources": [
    {
      "chunk_id": "DOKUMENMEDIS_dengue_C002",
      "document_id": "DOKUMENMEDIS_dengue",
      "title": "Dengue",
      "url": "https://medlineplus.gov/dengue.html",
      "excerpt": "…",
      "score": 0.77,
      "origin": "both",
      "evidence_id": "E1"
    }
  ],
  "graph": {
    "nodes": [{ "id": "PENYAKIT_demam_berdarah", "label": "Penyakit",
                "name": "demam berdarah", "properties": {} }],
    "edges": [{ "id": "REL_003432", "source": "…", "target": "…",
                "type": "MEMILIKI_GEJALA" }]
  },
  "timings": {
    "query_understanding_ms": 53, "graph_retrieval_ms": 44,
    "vector_retrieval_ms": 177, "generation_ms": 16469, "total_ms": 16743
  },
  "warnings": []
}
```

Catatan integritas:

- `retrieval_status`: `hybrid` hanya bila **kedua** jalur menghasilkan bukti;
  `graph_only` / `vector_only` bila satu jalur gagal; `no_evidence` bila
  keduanya kosong. Kegagalan jalur juga muncul di `warnings`.
- `sources[].score` = cosine aktual dari vector index; `null` untuk chunk yang
  hanya berasal dari graph (tidak ada angka karangan).
- `graph` berasal dari query Neo4j — edge selalu memiliki ujung di dalam
  `nodes`; `properties` hanya berisi properti yang benar-benar ada.
- `evidence_id` = `E1…En`, ID stabil yang dipakai sitasi LLM di `answer`.
- `model` = nama model **yang benar-benar menghasilkan jawaban** (dari
  respons provider; `null` bila fallback tanpa LLM) — memungkinkan verifikasi
  konfigurasi tanpa membuka `.env`. Bukan secret.
- `cited_evidence_ids` = subset `sources` yang dikutip di dalam `answer`
  (divalidasi backend; ID asing dibuang). `sources` sendiri = seluruh
  evidence yang masuk ke prompt.
- Bila teks jawaban memuat rujukan (`E*`/`REL_*`/URL) yang tidak ada di
  prompt, `warnings` memperingatkan — teks tidak diedit (PRD 10.3).
- Bila LLM tidak dikonfigurasi/gagal: `answer` berisi daftar evidence nyata
  (bukan jawaban karangan) dan `warnings` menjelaskan alasannya.

## GET /api/v1/graph/node/{node_id}

Detail satu node + relasi terbatas (maksimal 30), parameterized.

```json
{
  "id": "PENYAKIT_demam_berdarah",
  "labels": ["Penyakit"],
  "properties": { "nama": "demam berdarah", "deskripsi": "…" },
  "relations": [
    { "id": "REL_003432", "type": "MEMILIKI_GEJALA",
      "source": "PENYAKIT_demam_berdarah", "target": "GEJALA_demam",
      "other": { "id": "GEJALA_demam", "label": "Gejala", "name": "demam" } }
  ],
  "truncated": false
}
```

404 `NODE_NOT_FOUND` bila `node_id` tidak ada. `id` relasi bisa `null` bila
database tidak menyimpan `id_relasi` — frontend menampilkannya apa adanya.

## Batas yang memengaruhi respons

| Konfigurasi | Default | Efek |
|---|---|---|
| `VECTOR_TOP_K` | 5 | jumlah hit vektor |
| `GRAPH_MAX_HOPS` | 2 | kedalaman BFS |
| `GRAPH_MAX_NODES` / `GRAPH_MAX_EDGES` | 50 / 100 | ukuran subgraph |
| `GRAPH_QUERY_TIMEOUT_SECONDS` | 15 | timeout tiap query |
| `LLM_MAX_OUTPUT_TOKENS` | 4096 | panjang jawaban |

## Status retrieval & arti

| Status | Arti |
|---|---|
| `hybrid` | graph + vektor sama-sama memberi bukti |
| `graph_only` | graph berhasil; vektor gagal/kosong (lihat `warnings`) |
| `vector_only` | vektor berhasil; graph gagal/kosong |
| `no_evidence` | tidak ada bukti → jawaban no-answer |
