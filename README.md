# Medical GraphRAG

Asisten tanya-jawab medis edukatif berbasis **GraphRAG**: retrieval hibrida
(graph + vector) dari Neo4j, generation via LLM (Token Harbor), antarmuka
React + Cytoscape. Dataset: 2.754 node / 22 tipe relasi / 160 dokumen /
545 potongan teks (lihat `docs/database-discovery.md`).

> **Disclaimer:** informasi bersifat edukatif dan bukan pengganti konsultasi
> tenaga medis. Disclaimer ini juga dikirim di setiap respons chat.

## Komponen

| Bagian | Isi | Dokumen |
|---|---|---|
| Backend | FastAPI + Neo4j hybrid retrieval + Harbor LLM (`backend/app`) | `docs/api.md`, `docs/architecture.md` |
| Frontend | React 19 + TS + Vite + Tailwind + Cytoscape (`frontend/src`) | `docs/architecture.md` |
| Dataset | CSV & pipeline pembuatan (`data/`, `src/`, `cypher/`) | `docs/struktur-graf.md`, `docs/sumber-data.md` |
| Evaluasi | CLI retrieval/generation + laporan | `docs/evaluation.md` |

## Menjalankan

Detail lengkap (prasyarat, variabel environment, perintah, troubleshooting):
**`docs/setup.md`**. Ringkasan:

```powershell
# 1. Environment (sekali) — isi password Neo4j & token LLM di .env (tidak pernah commit)
Copy-Item .env.example .env

# 2. Backend (butuh Neo4j aktif & Ollama running)
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 3. Frontend (terminal terpisah)
cd frontend
npm run dev          # http://localhost:5173

# 4. Test
cd backend; python -m pytest tests ../tests -q
cd frontend; npm test
```

API dasar: `GET /api/v1/health`, `GET /api/v1/status`,
`POST /api/v1/chat`, `GET /api/v1/graph/node/{id}` — lihat `docs/api.md`.

## Status implementasi

Lihat **`docs/implementation-status.md`** (per fase, apa yang terverifikasi
dan apa yang masih terblokir — termasuk keterbatasan model LLM yang sedang
*paused* di akun). Salinan PRD dengan checklist: **`PRD.md`**.

## Struktur repo

```
backend/    aplikasi FastAPI (app/), tests backend (tests/)
frontend/   aplikasi React/Vite (src/), tests vitest
data/       processed/*.csv + raw cache sumber
docs/       discovery, arsitektur, setup, api, evaluasi, struktur-graf
cypher/     skrip constraints & verifikasi
scripts/    skrip discovery/smoke (read-only terhadap Neo4j)
reports/    laporan validasi dataset, discovery, evaluasi
src/,tests/ pipeline dataset asli (bukan bagian aplikasi serve)
```

## Integritas evidence

- Query graph selalu Cypher ternyata dengan **allowlist** label/tipe relasi
  (tidak ada interpolasi string pengguna).
- Node/edge/sumber pada respons berasal dari hasil query nyata; model tidak
  boleh menambah ID/URL di luar evidence yang diberikan.
- Status retrieval jujur: `hybrid` | `graph_only` | `vector_only` | `no_evidence`.
- Discovery & retrieval bersifat read-only (dijaga guard uji
  `tests/test_discovery_guard.py`).

## Audit

Laporan audit teknis final (temuan, bukti, metrik, keterbatasan, rekomendasi):
**docs/final-audit-report.md**. Pengujian browser sungguhan:
`node scripts/browser_smoke.cjs` (Chrome headless, tanpa dependensi).
