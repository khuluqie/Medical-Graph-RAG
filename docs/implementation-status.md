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
| 9 — Evaluasi generation | ✅ selesai | `reports/evaluation_llm_full/summary.json` — **180/180 soal, `with_llm=true`, 0 error**, hit@1 0,9939, `no_answer_correctness` 1,0; subset: `evaluation_llm_{answerable,noanswer}_20261208` — `docs/evaluation.md` |

## Terverifikasi end-to-end (2026-12-08)

- `GET /api/v1/health` → `{"status":"ok","services":{"neo4j":"connected","ollama":"available","llm":"configured"}}`.
- `POST /api/v1/chat` contoh nyata ("Apa gejala demam berdarah dan kapan perlu
  ke dokter?"): `retrieval_status=hybrid`, 4–5 sumber (URL MedlinePlus nyata),
  graph 50 node/42 edge, `generation_ms≈21.800` (panggilan pertama model),
  **0 warning** — jawaban dihasilkan LLM dari evidence (bukan fallback).
  Pada sesi sebelumnya (model masih dipause) respons fallback +
  `warnings` jujur juga terverifikasi.
- Mode tunggal: graph-only → `graph_only`; vector-only → `vector_only`;
  keduanya mati → `no_evidence` + `insufficient_evidence=true`.
- `GET /api/v1/graph/node/PENYAKIT_demam_berdarah` → label, properti, relasi nyata.
- Evaluasi retrieval 180 soal: 0 error, seluruhnya `hybrid`.
- Evaluasi generation **penuh 180/180 dengan LLM**
  (`reports/evaluation_llm_full`): 0 error, hit@1 0,9939,
  `no_answer_correctness` 1,0 — plus subset answerable 20/20 & no-answer 16/16
  — `docs/evaluation.md`.

## Acceptance test end-to-end (PRD Bab 21) — 2026-12-08

| Test | Hasil | Bukti |
|---|---|---|
| **A — Pertanyaan faktual** | ✅ | Chat "Apa gejala demam berdarah?": entity resolver menemukan node penyakit, graph mengambil relasi `MEMILIKI_GEJALA`, vector mengambil chunk MedlinePlus, jawaban menyebut gejala didukung, graph + source list terisi |
| **B — Multi-hop** | ✅ | Chat "Pengobatan ... Perikarditis ...": `hops_run=2`, **26 node berada di jarak 2 hop** dari seed (BFS tak-arah sesuai desain), 39 node/26 edge; jawaban mengutip `REL_000712`/`REL_000713` dari graph. Catatan: jalur GT CSV `Penyakit->Pengobatan->Obat` tidak terealisasi di DB (Anakinra/Kolkisina berlabel `Pengobatan`, langsung dari Penyakit) — retrieval mengembalikan edge nyata, bukan memaksa jalur karangan |
| **C — Pertanyaan tidak tersedia** | ✅ | 16/16 pertanyaan GT `tidak_dapat_dijawab` dijawab jujur (`no_answer_correctness` 1,0 di `reports/evaluation_llm_full`); mode tanpa jalur → `no_evidence` + `insufficient_evidence=true` |
| **D — Dependency failure** | ✅ | Instansi backend terpisah (port 8001) dengan `OLLAMA_BASE_URL` mati: `GET /health` → **`degraded`** (bukan `ok`), chat → `graph_only` + warning "Ollama tidak tersedia — vector retrieval dilewati", jawaban tetap dari graph; **tidak pernah mengklaim hybrid** |

## Frontend live (2026-12-08)

- Vite dev server berjalan di `http://localhost:5173` (PID proses vite):
  `index.html` & `/src/main.tsx` → HTTP 200.
- Proxy `/api` → `127.0.0.1:8000` (vite.config.ts) teruji:
  `/api/v1/health` via proxy → 200 `ok`;
  `/api/v1/graph/node/PENYAKIT_demam_berdarah` via proxy → 200 (30 relasi).
- `npm test` → 8 passed; `npm run build` (tsc + Vite) sukses.

## Perubahan perilaku health (diselaraskan dengan PRD 14.1)

`GET /api/v1/health` sebelumnya mengembalikan `ok` selama Neo4j terhubung
walau Ollama/LLM rusak — bertentangan dengan PRD 14.1 ("jangan `ok` bila
dependency wajib tidak tersedia") dan `docs/api.md`. Kini: `ok` hanya bila
`neo4j=connected` + `ollama=available` + `llm=configured`; selain itu
`degraded` (Neo4j terhubung) atau `error`. Diverifikasi lewat Test D di atas
dan 3 unit test baru di `backend/tests/test_health.py`.

## Terblokir / tertunda (jujur)

1. **Model LLM** — `deepseek-v4.1-flash:free` (pilihan awal PRD) dipause
   provider (403 otomatis, bisa kembali kapan saja). Atas persetujuan pengguna,
   default diganti ke `deepseek-v4-flash:free` (terverifikasi). Kembali ke
   model awal cukup dengan mengganti `LLM_MODEL` di `.env`.
2. **`HARBOR_API_KEY`** sudah terisi di `.env` lokal (tidak pernah dicetak ke
   log/respons; smoke tidak menampilkan key).
3. **Neo4j harus dijalankan manual** (Neo4j Desktop 2 / `neo4j.bat console`
   dengan `JAVA_HOME` Zulu 21 — lihat `docs/setup.md`). Setelah restart mesin,
   service tidak otomatis menyala.
4. **Deprecation `db.index.vector.queryNodes` — selesai** (2026-12-08):
   vector query dimigrasi ke klausa Cypher 25 `SEARCH`
   (`backend/app/database/vector_search.py`; dipakai
   `retrieval/vector_retriever.py` dan smoke test
   `ingestion/generate_embeddings.py`). Nama index divalidasi sebagai
   identifier; `VECTOR_MIN_SCORE` kini difilter di sisi aplikasi. Verifikasi:
   - subset 10 soal: 10/10 hit, skor identik, 0 error
     (`reports/evaluation_search_migration`);
   - **penuh 180 soal: PARITY PENUH** vs baseline `evaluation_20261208` —
     0 metrik berubah, 0 status berubah, 0 skor berubah
     (`reports/evaluation_search_full_20261208`, skrip
     `scripts/compare_eval_runs.py`);
   - 21 unit test baru (`backend/tests/test_vector_search.py`);
   - log backend baru: **0 warning deprecation**.
5. **Bug CLI evaluasi diperbaiki** (2026-12-08): `--limit` diterapkan sebelum
   filter `--status` sehingga subset bisa 0 baris; kini logika terpusat di
   `select_rows()` (status → start → limit) dengan 6 unit test baru
   (`backend/tests/test_evaluation.py`).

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

## Final Technical Audit (2026-12-08)

Audit menyeluruh read-only → perbaikan → verifikasi ulang. Laporan lengkap
(bukti, metrik, temuan kritikal/mayor/minor, keterbatasan, rekomendasi):
**docs/final-audit-report.md**.

Ringkasan hasil:

- **Kritis: tidak ada.** Data Neo4j tak berubah (2.754/3.911 identik
  discovery), 0 kutipan karangan pada 180 jawaban, 0 kebocoran secret.
- **Mayor diperbaiki (9):** pencatatan model di artefak/API; metrik sisi
  jawaban (citation/insufficient/overlap + scope `no_answer_correctness`);
  penegakan rujukan PRD 10.3 pada teks jawaban; ekspos `cited_evidence_ids`;
  bug UI "tidak terjangkau" (StrictMode); browser test (Chrome CDP, tanpa
  dependensi); **ambang seed resolver `ENTITY_MIN_SCORE=0.8`** (terukur:
  hit identik, seed −40%); **fix double-count budget konteks**;
  **bug prioritas seed graph (M9)** — seed tak pernah lagi kehilangan
  relasinya; metrik baru `target_in_graph_rate`/`target_edge_in_graph_rate`
  = **0,9939** (163/164; miss hanya `PERTANYAAN_164`, lexical).
- **Mayor tersisa (1, terukur):** 32,3% pertanyaan ber-GT ditandai
  insufficient — kini terukur + LLM-judge terlabel
  (`reports/manual_review_judge.md`); keputusan akhir menunggu review
  manusia di `reports/manual_review_sample.md`.
- Bukti uji final: **92 passed, 1 skipped** (backend) · **8 passed**
  (frontend) · build sukses · browser CDP **17/17** · parity `SEARCH` penuh ·
  evaluasi `evaluation_seedpriority_final_20261208` (hit & skor tak berubah,
  error 0).
