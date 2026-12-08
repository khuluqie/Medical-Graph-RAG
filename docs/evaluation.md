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

### 2c. Metrik kualitas jawaban (hasil Final Audit, 2026-12-08)

**Pembedaan retrieval vs jawaban:** `hit@1`, `entity_recall`,
`no_answer_detection_rate` = **sisi retrieval**; `no_answer_correctness`,
`citation_*`, `answerable_marked_insufficient_rate`, `reference_overlap` =
**sisi jawaban** (hanya dihitung pada run `--with-llm`).

Metrik kini dihasilkan **native** oleh `app.evaluation.run` (run
`reports/evaluation_metrics_smoke*` membuktikannya, termasuk `model` per
baris + `llm_model_configured` di summary). Untuk run lama
(`evaluation_llm_full`), metrik dihitung ulang secara retro dengan
`scripts/compute_answer_metrics.py` → `reports/evaluation_llm_full/answer_metrics.json`:

| Metrik | Nilai (180 jawaban) | Definisi jujur |
|---|---|---|
| `citation_compliance_rate` | 0,65 | jawaban menyertakan ≥1 rujukan (E-id/REL/URL) |
| `citation_correctness_rate_among_cited` | 1,00 | semua rujukan ada di prompt/DB — **0 fabrikasi** |
| `answers_with_fabricated_refs` | 0 | rujukan di luar prompt |
| `answerable_marked_insufficient_rate` | **0,323 (53/164)** | GT bisa dijawab, model bilang kurang bukti (potensi over-refusal — perlu review manual) |
| `not_answerable_marked_insufficient_rate` | 1,00 (16/16) | penolakan benar |
| `reference_overlap_mean` | 0,161 (n=164) | **proxy token-F1 leksikal vs `jawaban_referensi` — BUKAN kebenaran fakta** |

Catatan kejujuran:

- **Groundedness & factual correctness sejati TIDAK diklaim otomatis** —
  penilaian manusia memakai sampel siap isi
  `reports/manual_review_sample.md` (16 sampel,4 grup deterministik).
- `no_answer_correctness` pada run **tanpa** LLM kini `null` (run lama
  `evaluation_20261208` menyimpan `0.0` dengan definisi lama — jangan
  ditafsirkan sebagai kegagalan jawaban).
- Bukti tambahan audit: pemindai `scripts/audit_answer_citations.py`
  (118 penyebutan `REL_*` pada180 jawaban → **0 tidak ada di DB**).
- Laporan lengkap: **`docs/final-audit-report.md`**.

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
| Backend (unit + API + guard read-only + grounding + ambang + prioritas seed) | `python -m pytest backend/tests tests -q` | **92 passed, 1 skipped** (81 awal audit + 7 grounding + 1 budget + 1 ambang + 2 prioritas seed) |
| Frontend (vitest) | `cd frontend; npm test` | **8 passed** |
| Build frontend | `cd frontend; npm run build` | sukses (tsc + vite) |
| **Browser sungguhan (Chrome headless + CDP)** | `node scripts/browser_smoke.cjs` | **17/17 lulus** — load, health, kirim pertanyaan, jawaban+sumber, canvas graph, **klik node & edge sungguhan di canvas** (koordinat render), klik daftar fallback, empty state, tab responsif, 0 error konsol; screenshot di `reports/screenshots/` |
| Migrasi `SEARCH` (regresi skor) | `python -m app.evaluation.run ... --out ../reports/evaluation_search_migration` (10 soal) lalu **penuh**: `--out ../reports/evaluation_search_full_20261208` (180 soal) + `python scripts/compare_eval_runs.py reports/evaluation_20261208 reports/evaluation_search_full_20261208` | Subset: 10/10 hit, 0 error. **Penuh: PARITY PENUH** — hit 0,9939 identik, `mean_vector_score_max` identik (0,791659164428711), **0 status berubah, 0 skor berubah** pada 180 pertanyaan, 0 error, tanpa warning deprecation |
| Smoke retrieval | `python scripts/smoke_retrieval.py` | entitas/graph/vector nyata dari Neo4j |
| Smoke LLM | `python scripts/smoke_llm.py` | 403 model paused (lihat bagian 2) |
| Ambang entity resolver (`ENTITY_MIN_SCORE`) | `python scripts/audit_resolver_threshold.py` lalu evaluasi `--out ../reports/evaluation_entity08_20261208` + `compare_eval_runs` | Ukuran GT (164 soal): skor 0,6 → hit 0,9939 / 24,0 seed · **0,8 → hit 0,9939 / 14,4 seed** · 0,9 → hit 0,60. Terapkan **0,8** (default baru): hit **identik**, **0 status & 0 skor vektor berubah**, graph 47,6→44,6 node/soal, error 0 |
| **Prioritas seed graph (bug PERTANYAAN_009/010)** | evaluasi `--out ../reports/evaluation_seedpriority_final_20261208` + metrik baru `target_in_graph_rate` / `target_edge_in_graph_rate` | **163/164 = 0,9939** target GT tampil **beserta relasinya**; satu-satunya miss = `PERTANYAAN_164` (pertanyaan komparatif — target tak pernah disebut leksikal, false-negative terdokumentasi). Sebelum perbaikan: `PERTANYAAN_009/010` kehilangan seluruh relasi target (`REL_001015` dst.) padahal datanya ada |
| Metrik jawaban retro | `python scripts/compute_answer_metrics.py reports/evaluation_llm_full` | citation/insufficient/overlap → `answer_metrics.json` |
| Audit integritas data | `python scripts/audit_data_integrity.py` | count/embedding/provenance/constraint (read-only) |
| Audit referensi jawaban | `python scripts/audit_answer_citations.py` | 118 penyebutan `REL_*` → 0 tidak ada di DB |
| Review manual | isi `reports/manual_review_sample.md` | 16 sampel ×4 grup — penilaian manusia |
| LLM-judge (bukan manusia) | `python scripts/judge_answers.py` | `reports/manual_review_judge.{md,json}`: grounded 0,625 · factual 0,455 · relevance 3,56 (n=16; **bias diri** — model sama dengan generator) |
