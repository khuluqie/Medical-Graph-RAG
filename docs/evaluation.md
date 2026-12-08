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

## 2. Generation dengan LLM — terblokir sementara

- Model dokumentasi `deepseek-v4.1-flash:free` mengembalikan **HTTP 403
  `model_unavailable_for_account`** ("paused for your account right now",
  otomatis, hanya model itu). Bukti: `scripts/smoke_llm.py`.
- Model `deepseek-v4.1-flash` (non-free) mengembalikan **HTTP 402** (butuh
  plan/balance aktif).
- **Keputusan:** pengguna memilih mengganti default ke
  `deepseek-v4-flash:free` (terverifikasi berfungsi via smoke nyata); kini
  menjadi default di `.env`, `.env.example`, dan `config.py`.
- Fallback aplikasi bekerja: `/api/v1/chat` menjawab dengan **ringkasan
  evidence** + `warnings: "LLM tidak dapat dijawab saat ini …"` — bukan jawaban
  karangan (respons nyata tercatat di sesi verifikasi 2026-12-08).
- Run LLM lama di `reports/evaluation_llm_answerable/` & `evaluation_llm_noanswer/`
  (2026-12-07, model sempat berfungsi) sebagai pembanding historis:
  - answerable (20 soal, `with_llm=true`): hit 1,0 · generation_ms rata-rata 10.984
  - no-answer (16 soal): `no_answer_correctness` = **1,0** (semua dijawab
    "tidak cukup bukti" sesuai GT)

> Run ulang generation (Fase 9) menunggu model yang berfungsi; angka di atas
> ditandai historis, bukan hasil run baru.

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
| Backend (unit + API + guard read-only) | `python -m pytest backend/tests tests -q` | **52 passed, 1 skipped** (skip: test butuh `HARBOR_API_KEY` terisi pada kondisi tertentu) |
| Frontend (vitest) | `cd frontend; npm test` | **8 passed** |
| Build frontend | `cd frontend; npm run build` | sukses (tsc + vite) |
| Smoke retrieval | `python scripts/smoke_retrieval.py` | entitas/graph/vector nyata dari Neo4j |
| Smoke LLM | `python scripts/smoke_llm.py` | 403 model paused (lihat bagian 2) |
