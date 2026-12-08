# Setup — Medical GraphRAG

Panduan menjalankan proyek dari mesin bersih. Semua path di bawah mengasumsikan
repo di `D:\GRAPH RAG` (Windows); sesuaikan bila di OS lain.

## 0. Prasyarat

| Komponen | Versi terverifikasi | Catatan |
|---|---|---|
| Python | 3.11 | driver `neo4j` 6.4.1, FastAPI 0.165.2, Pydantic 2.14.4 |
| Node.js | 22.16 (npm 10.9) | Vite 8, React 19, Tailwind 4, Cytoscape 3.35 |
| Neo4j | 2026.09.0 (enterprise) | database `neo4j` di `bolt://localhost:7687` |
| Ollama | terpasang di `D:\Ollama` | model `bge-m3` (1,2 GB) di `D:\ollama_models` |

> **Catatan disk:** instalasi awal gagal karena C: hampir penuh. Ollama dan
> cache npm dipindah ke D: (`OLLAMA_MODELS=D:\ollama_models`,
> `npm config cache D:\npm_cache`).

## 1. Environment variables

Salin `.env.example` → `.env` lalu isi nilai lokal Anda:

```
NEO4J_PASSWORD=...        # password Neo4j pengguna
HARBOR_API_KEY=thk_...    # token TokenHarbor (jangan pernah commit)
```

`.env` masuk `.gitignore`. **Jangan pernah** menaruh secret di source, log,
atau respons API. Frontend hanya memakai `VITE_API_BASE_URL`.

## 2. Backend

```powershell
cd D:\GRAPH RAG\backend
python -m pip install -r requirements.txt      # atau install paket di bawah
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Cek:

```powershell
curl http://127.0.0.1:8000/api/v1/health
# {"status":"ok","services":{"neo4j":"connected","ollama":"available","llm":"configured"}}
```

Dependensi utama: `fastapi`, `uvicorn`, `neo4j`, `pydantic`, `pydantic-settings`,
`python-dotenv`, `httpx` (+ `pytest` untuk test).

## 3. Embedding & vector index (sekali jalan, idempoten)

```powershell
cd D:\GRAPH RAG\backend
python -m app.ingestion.generate_embeddings status        # cek progres
python -m app.ingestion.generate_embeddings run           # embed chunk yang belum ada
python -m app.ingestion.generate_embeddings create-index  # buat index (bila belum ada)
python -m app.ingestion.generate_embeddings verify        # uji vector search
```

Sifat perubahan database: **hanya tambahan** — properti `embedding` pada node
`PotonganDokumen` + vector index `medical_chunk_index`. Tidak ada node/teks/ID
yang diubah atau dihapus, dan `run_write` menolak Cypher destruktif.

## 4. Ollama

```powershell
& 'D:\Ollama\ollama.exe' serve          # bila server belum jalan
& 'D:\Ollama\ollama.exe' pull bge-m3    # bila model belum ada (1,2 GB)
& 'D:\Ollama\ollama.exe' list
```

## 5. Frontend

```powershell
cd D:\GRAPH RAG\frontend
npm install
npm run dev        # http://localhost:5173 (proxy /api → 127.0.0.1:8000)
```

Build produksi: `npm run build` (hasil di `frontend/dist`).

## 6. Test

```powershell
# backend + dataset + guard (wajib hijau sebelum klaim fase selesai)
cd D:\GRAPH RAG
python -m pytest backend/tests tests -q

# frontend
cd D:\GRAPH RAG\frontend
npm test
```

## 7. Evaluasi (eksplisit — tidak pernah jalan otomatis)

```powershell
cd D:\GRAPH RAG\backend
# seluruh dataset, retrieval saja (~1 menit)
python -m app.evaluation.run --dataset "../data/processed/pertanyaan.csv" --out "../reports/evaluation"

# subset dengan LLM (lambat)
python -m app.evaluation.run --dataset "../data/processed/pertanyaan.csv" `
  --status tidak_dapat_dijawab --with-llm --out "../reports/evaluation_llm_noanswer"
```

## 8. Smoke test manual

```powershell
# graph retrieval nyata (read-only)
python D:\GRAPH RAG\scripts\smoke_retrieval.py "Apa gejala demam berdarah?"

# embedding
python D:\GRAPH RAG\scripts\smoke_embedding.py

# chat end-to-end
$body = '{ "message": "Apa gejala demam berdarah?" }'
curl.exe -X POST http://127.0.0.1:8000/api/v1/chat `
  -H "Content-Type: application/json" -d $body
```

## 9. Troubleshooting

| Gejala | Penyebab / solusi |
|---|---|
| `llm: not_configured` | `HARBOR_API_KEY` belum diisi di `.env` |
| HTTP 403 `free_models_disabled` | Aktifkan **free models** di dashboard TokenHarbor |
| `index_missing` | Jalankan `create-index` (langkah 3) |
| `embedding_unavailable` | Ollama mati atau `bge-m3` belum di-`pull` |
| port 8000 terpakai | Matikan proses uvicorn lama atau ganti port |
| C: hampir penuh | Arahkan `OLLAMA_MODELS` & cache npm ke D: |
| HTTP 403 `model_unavailable_for_account` | Model `deepseek-v4.1-flash:free` (pilihan awal) **paused** di akun (otomatis, sementara). Default kini `deepseek-v4-flash:free` — terverifikasi berfungsi. Bila ingin kembali: ganti `LLM_MODEL` di `.env`. Chat selalu punya fallback ringkasan evidence bila LLM gagal (lihat `docs/evaluation.md`) |
| HTTP 402 dari provider | Model non-free butuh plan/balance aktif di akun TokenHarbor |
| `UnsupportedClassVersionError` saat `neo4j.bat console` | Set `JAVA_HOME` ke Zulu 21 milik Neo4j Desktop: `$env:JAVA_HOME="C:\Users\ACER\.Neo4jDesktop2\Cache\runtime\zulu21.50.19-ca-jre21.0.11-win_x64"` |
| `cypher-shell`: "Unsupported Java 17 … use Java 21/25" | Sama — tambahkan `$env:JAVA_HOME\bin` ke `PATH` sebelum memanggil `cypher-shell.bat` |
| Neo4j mati setelah restart Windows | Instance tidak auto-start. Jalankan Neo4j Desktop 2, atau `neo4j.bat console` (dengan `JAVA_HOME` di atas); tunggu port 7687/7474 terbuka |
| PowerShell 5.1: `Unexpected token '?'` | PowerShell lama tidak mendukung ternary `? :` — pakai `if/else` biasa di skrip |
| Model di `.env` tidak berlaku | Variabel environment proses (mis. `LLM_MODEL`) **menimpa** `.env`. Periksa `$env:LLM_MODEL` / `$env:HARBOR_API_KEY` — nilai lama dari sesi sebelumnya bisa bertahan dan menggantikan isi `.env` |
| Seed graph terlalu banyak/sedikit | `ENTITY_MIN_SCORE` (default `0.8`): 1.0=exact, 0.8=starts-with, 0.6=contains. Terukur terhadap GT (164 soal): 0.8 → hit tidak turun, seed −40%; 0.9 → recall jatuh ke 0,60 (lihat `scripts/audit_resolver_threshold.py`) |
| Warning `db.index.vector.queryNodes is deprecated` | Sudah diperbaiki (2026-12-08): vector query dimigrasi ke klausa Cypher 25 `SEARCH` (`backend/app/database/vector_search.py`). Bila warning muncul lagi, server kemungkinan versi lama atau ada jalur kode lama yang belum ter-deploy |
