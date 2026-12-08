# Evaluasi — Medical GraphRAG

CLI: `python -m app.evaluation.run` (dari `backend/`), membaca
`data/processed/pertanyaan.csv` (180 pertanyaan dengan GT entitas & status
`dapat_dijawab`/`tidak_dapat_dijawab`). Semua metrik di bawah berasal dari
file `summary.json` yang dihasilkan — bukan angka perkiraan.

## 1. Retrieval (tanpa LLM) — `reports/evaluation_20261208/`

Dijalankan 2026-12-08, 180/180 pertanyaan, **0 error**:

| Metrik | Nilai |
|---|---|
| Distribusi status retrieval | `hybrid` 180 (100%) |
| `error_rate` | 0.0 |
| `hit@1` entitas GT | **0,9939** (164/180 pertanyaan) |
| `mean_entity_recall` | 0,9939 |
| `answerable_marked_no_evidence_rate` | 0,0 (tidak ada pertanyaan ber-GT jawab ditolak) |
| `mean_evidence_count` | 11,13 sumber/pertanyaan |
| `mean_graph_nodes` / `mean_graph_edges` | 47,57 / 44,30 |
| `mean_vector_score_max` | 0,7917 |
| Latensi rata-rata (ms) | understanding 46,8 · graph 42,9 · vector 130,2 · **total 220,4** |

Catatan jujur:

- `no_answer_correctness = 0.0` pada run ini **tidak bermakna** — run tanpa
  `--with-llm` tidak menghasilkan jawaban, sehingga pertanyaan
  `tidak_dapat_dijawab` tidak bisa dinilai. Metrik ini hanya sah dari run LLM.
- Run sebelumnya (`reports/evaluation/`, 2026-12-07) memuat angka identik untuk
  hit/recall — konsisten, menunjukkan retrieval deterministik.

## 2. Generation dengan LLM — `reports/evaluation_llm_full/` (utama)

Model dokumentasi awal `deepseek-v4.1-flash:free` mengembalikan **HTTP 403
`model_unavailable_for_account`** ("paused for your account right now",
otomatis, hanya model itu; bukti: `scripts/smoke_llm.py`), dan
`deepseek-v4.1-flash` (non-free) **HTTP 402**. Atas persetujuan pengguna,
default diganti ke **`deepseek-v4-flash:free`** (terverifikasi berfungsi via
smoke nyata) di `.env`, `.env.example`, dan `config.py`.

### 2a. Run penuh 180/180 pertanyaan, `--with-llm` (2026-12-08)

`reports/evaluation_llm_full/summary.json` — model `deepseek-v4-flash:free`,
`llm_used_count` 180, **error 0**:

| Metrik | Nilai |
|---|---|
| Distribusi status retrieval | `hybrid` 180 (100%) |
| `hit@1` entitas GT | **0,9939** (164/180) |
| **`no_answer_correctness`** | **1,0** — 16/16 pertanyaan GT tanpa jawaban dijawab jujur "tidak cukup bukti" |
| `answerable_marked_no_evidence_rate` | 0,0 |
| `mean_evidence_count` | 11,13 |
| Latensi rata-rata (ms) | understanding 67,9 · graph 80,7 · vector 2.216,7 · total retrieval 2.366,2 · **generation 10.060,0** |

### 2b. Subset verifikasi (2026-12-08, konsisten dengan run penuh)

| Subset | `answerable` (20 soal) | `tidak_dapat_dijawab` (16 soal) |
|---|---|---|
| Output | `reports/evaluation_llm_answerable_20261208/` | `reports/evaluation_llm_noanswer_20261208/` |
| `error_rate` | **0,0** | **0,0** |
| Distribusi retrieval | `hybrid` 20 | `hybrid` 14, `graph_only` 2 |
| `hit@1` entitas GT | **1,0** (20/20) | n/a (GT tanpa entitas) |
| `answerable_marked_no_evidence_rate` | 0,0 | n/a |
| **`no_answer_correctness`** | n/a | **1,0** (16/16 jawaban jujur "tidak cukup bukti") |
| `llm_used_count` | 20/20 | 16/16 |
| `generation_ms` rata-rata | 11.432 | 8.495 |
| `total_ms` (retrieval) rata-rata | 2.516 | 2.467 |

Contoh jawaban nyata (baris pertama answerable, kutipan evidence
`REL_000708` dari graph): *"Berdasarkan knowledge graph yang tersedia,
Perikarditis memiliki gejala 'radang' (REL_000708). Dataset tidak memberikan
informasi memadai mengenai gejala-gejala Perikarditis lainnya."*

Catatan jujur:

- Fallback tetap dipertahankan: bila LLM gagal, `/api/v1/chat` menjawab
  **ringkasan evidence** + `warnings` jujur — bukan jawaban karangan.
- Run LLM lama di `reports/evaluation_llm_answerable/` & `evaluation_llm_noanswer/`
  (2026-12-07, model lama sempat berfungsi) sebagai pembanding historis.
- `reports/evaluation_smoke_llm/` = smoke 2 soal saat verifikasi model baru.

## 3. Cara reproduksi

```powershell
# Backend harus berjalan? Tidak — evaluasi memakai pipeline langsung,
# tapi Neo4j & Ollama harus aktif.
cd backend
python -m app.evaluation.run --dataset "..\data\processed\pertanyaan.csv" `
    --out "..\reports\evaluation_YYYYMMDD"            # retrieval saja
python -m app.evaluation.run --dataset "..\data\processed\pertanyaan.csv" `
    --out "..\reports\evaluation_llm_YYYYMMDD" --with-llm --sleep 0.3  # + generation
```

## 4. Pengujian otomatis lain

| Suite | Perintah | Hasil (2026-12-08) |
|---|---|---|
| Backend (unit + API + guard read-only) | `python -m pytest backend/tests tests -q` | **81 passed, 1 skipped** (skip: test adapter yang sengaja di-skip bila `HARBOR_API_KEY` terisi) |
| Frontend (vitest) | `cd frontend; npm test` | **8 passed** |
| Build frontend | `cd frontend; npm run build` | sukses (tsc + vite) |
| Migrasi `SEARCH` (regresi skor) | `python -m app.evaluation.run ... --out ../reports/evaluation_search_migration` (10 soal) lalu **penuh**: `--out ../reports/evaluation_search_full_20261208` (180 soal) + `python scripts/compare_eval_runs.py reports/evaluation_20261208 reports/evaluation_search_full_20261208` | Subset: 10/10 hit, 0 error. **Penuh: PARITY PENUH** — hit 0,9939 identik, `mean_vector_score_max` identik (0,791659164428711), **0 status berubah, 0 skor berubah** pada 180 pertanyaan, 0 error, tanpa warning deprecation |
| Smoke retrieval | `python scripts/smoke_retrieval.py` | entitas/graph/vector nyata dari Neo4j |
| Smoke LLM | `python scripts/smoke_llm.py` | 403 model paused (lihat bagian 2) |
