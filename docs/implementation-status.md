# Implementation Status — Medical GraphRAG

Terakhir diperbarui: **2026-12-08**. Status per fase PRD (checklist ringkas
juga ada di `PRD.md` bagian akhir). Bukti = file nyata di repo / laporan di
`reports/` — tidak ada angka yang diperkirakan.

## Ringkasan

| Fase | Status | Bukti |
|---|---|---|
| 0 — Discovery read-only | ✅ selesai | `docs/database-discovery.md`, `reports/discovery.json`, `tests/test_discovery_guard.py` |
| 1 — Backend foundation | ✅ selesai | `backend/app/{config,services,errors,main}.py`, `backend/tests/test_health.py` |
| 2 — Schema mapping | ✅ selesai | `backend/app/database/schema_mapping.py` (allowlist 17 label/22 tipe) |
| 3 — Embedding + vector index | ✅ selesai | index `medical_chunk_index` **ONLINE**, 545/545 chunk ter-embed (diverifikasi via `SHOW VECTOR INDEXES` 2026-12-08) |
| 4 — Retrieval graph | ✅ selesai | `backend/app/retrieval/*`, `backend/tests/test_retrieval.py` |
| 5 — Vector + fusion hibrida | ✅ selesai | 4 status retrieval terverifikasi via API: `hybrid`/`graph_only`/`vector_only`/`no_evidence` |
| 6 — Generation (prompt/no-answer/disclaimer) | ✅ kode selesai | `backend/app/rag/answer_generator.py` |
| 6 — Generation LLM nyata | ✅ selesai (model pengganti) | model PRD `deepseek-v4.1-flash:free` → 403 `model_unavailable_for_account`; pengguna menyetujui penggantian ke `deepseek-v4-flash:free` (terverifikasi berfungsi), kini default di `.env`/`config.py` |
| 7 — API | ✅ selesai | `/api/v1/{health,status,chat,graph/node/{id}}`, `docs/api.md` |
| 8 — Frontend | ✅ selesai | `frontend/src/**`, `npm test` 8 passed, `npm run build` sukses |
| 9 — Evaluasi retrieval | ✅ selesai | `reports/evaluation_20261208/summary.json` (180 soal, 0 error, hit@1 0,9939) — `docs/evaluation.md` |
| 9 — Evaluasi generation | ⚠️ terblokir model | butuh LLM berfungsi (lihat di atas); hasil historis 2026-12-07 tersimpan di `reports/evaluation_llm_*` |

## Terverifikasi end-to-end (2026-12-08)

- `GET /api/v1/health` → `{"status":"ok","services":{"neo4j":"connected","ollama":"available","llm":"configured"}}`.
- `POST /api/v1/chat` contoh nyata ("Apa gejala demam berdarah?"):
  `retrieval_status=hybrid`, 4–5 sumber (URL MedlinePlus nyata), graph
  50 node/42 edge, `generation_ms≈670` (fallback karena model paused),
  `warnings` berisi catatan jujur bahwa LLM tidak dapat dijawab.
- Mode tunggal: graph-only → `graph_only`; vector-only → `vector_only`;
  keduanya mati → `no_evidence` + `insufficient_evidence=true`.
- `GET /api/v1/graph/node/PENYAKIT_demam_berdarah` → label, properti, relasi nyata.
- Evaluasi retrieval 180 soal: 0 error, seluruhnya `hybrid`.

## Terblokir / tertunda (jujur)

1. **Model LLM diganti atas persetujuan pengguna** — `deepseek-v4.1-flash:free`
   (pilihan awal PRD) dipause provider (403 otomatis). Setelah smoke membuktikan
   `deepseek-v4-flash:free` berfungsi, default diganti di `.env` dan
   `config.py`. Fallback ringkasan evidence tetap dipertahankan bila LLM gagal.
2. **`HARBOR_API_KEY`** sudah terisi di `.env` lokal (tidak pernah dicetak ke
   log/respons; smoke tidak menampilkan key).
3. **Neo4j harus dijalankan manual** (Neo4j Desktop 2 / `neo4j.bat console`
   dengan `JAVA_HOME` Zulu 21 — lihat `docs/setup.md`). Setelah restart mesin,
   service tidak otomatis menyala.
4. **Deprecation warning**: `db.index.vector.queryNodes` (dipakai vector
   retriever) deprecated di Neo4j 2026.09 — mengganti ke `SEARCH` adalah
   perubahan kode yang belum dilakukan (belum menggangu fungsi).

## Kepatuhan PRD yang diverifikasi

- Tidak ada `DETACH DELETE`/mutasi data: semua query lewat jalur read-only;
  guard uji `tests/test_discovery_guard.py` menolak kata kunci tulis.
- Tidak ada secret di source/frontend/log/respons: `.env` di `.gitignore`,
  `.env.example` hanya placeholder, endpoint status hanya boolean
  `password_configured`.
- Cypher parameterisasi + allowlist label/tipe (tidak ada interpolasi input).
- Batas traversal/timeout/top-k terkonfigurasi (`GRAPH_MAX_*`,
  `GRAPH_QUERY_TIMEOUT_SECONDS`, `VECTOR_TOP_K`).
- Tidak ada mock data di jalur produksi (mock hanya di unit test).
