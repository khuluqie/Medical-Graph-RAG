# Final Technical Audit — Medical GraphRAG

- **Tanggal:** 2026-12-08 (UTC+07)
- **Metode:** fase **read-only** dahulu (baca kode, query Neo4j hanya
  MATCH/CALL/SHOW, analisis artefak) → identifikasi masalah → perbaikan
  terukur → verifikasi ulang. **Tidak ada perubahan arsitektur.**
- **Verdict:** **LOLAS DENGAN TEMUAN** — tidak ada temuan kritis; 8 temuan
  mayor (7 sudah diperbaiki & diverifikasi, 1 terbuka sebagai rekomendasi);
  8 temuan minor. Seluruh klaim di bawah memiliki bukti yang bisa direproduksi.

---

## 1. Konfigurasi LLM (audit poin 1)

| Hal | Status | Bukti |
|---|---|---|
| Mengapa model diganti | `deepseek-v4.1-flash:free` (model dokumentasi PRD) mengembalikan **HTTP 403 `model_unavailable_for_account`** ("paused for your account right now", otomatis, hanya model itu); `deepseek-v4.1-flash` non-free → **HTTP 402** (butuh plan). Pengguna **menyetujui** penggantian via pertanyaan eksplisit (pilihan "Ganti default ke deepseek-v4-flash:free"). | `scripts/smoke_llm.py` (403/402), `GET /v1/models` → 95 model tersedia |
| Model yang dipakai evaluasi 180 | **Run lama (`evaluation_llm_full`,14:11 sebelumnya): artefak TIDAK merekam model** — hanya bisa dibuktikan dari konfigurasi (`.env` `LLM_MODEL=deepseek-v4-flash:free`, default `config.py` sama) + env proses saat pelaksanaan. **Ini temuan M1.** Setelah perbaikan: run baru menyimpan `model` per baris + `llm_model_configured` di summary; panggilan API live mengembalikan `model: deepseek-v4-flash` (nama kanonik dari provider untuk varian `:free`). | `reports/evaluation_metrics_smoke*/results.jsonl` baris pertama: `"model": "deepseek-v4-flash"`; `POST /api/v1/chat` → field `model` |
| Konsistensi dokumentasi | `.env`, `.env.example`, `config.py`, `docs/*`, checklist `PRD.md` semuanya menyatakan `deepseek-v4-flash:free` + alasan penggantian. Badan PRD sengaja TIDAK diubah (kontrak asli), checklist menambahkan catatan perubahan atas persetujuan pengguna. | grep `deepseek-v4` di seluruh dokumen (konsisten) |
| Model TIDAK diganti tanpa persetujuan | ✅ Tidak ada penggantian lain; kembali ke model awal cukup ubah `LLM_MODEL` di `.env`. | `docs/setup.md` baris troubleshooting |

---

## 2. Temuan

### 2.1 KRITIS — tidak ada

Tidak ditemukan: kehancuran/penulisan data Neo4j, kutipan karangan pada
180 jawaban (0 fabrikasi, lihat §4), kebocoran secret, endpoint tulis, atau
klaim hybrid palsu. Semua diverifikasi dengan bukti di §3–§4, bukan sekadar
unit test lulus.

### 2.2 MAYOR

| ID | Temuan | Bukti | Status |
|---|---|---|---|
| **M1** | Artefak evaluasi & API tidak merekam model LLM → run `evaluation_llm_full` tidak bisa membuktikan model dari file | field `results.jsonl` lama tanpa `model`; `summary.json` tanpa `llm_model` | ✅ **Diperbaiki**: `model` per baris, `llm_model_configured` di summary, field `model` di respons chat (diverifikasi live) |
| **M2** | Metrik sisi **jawaban** absen: groundedness, citation correctness, factual/relevance; **`no_answer_correctness` dihitung tanpa LLM → 0.0 menyesatkan** pada run retrieval-only; angka tersembunyi: **53/164 (32,3%) pertanyaan GT-bisa-dijawab ditandai `insufficient` oleh model** padahal tidak masuk metrik mana pun | hitung ulang dari `evaluation_llm_full`: `answerable_marked_no_evidence_rate`=0.0 (hanya cek status retrieval) | ✅ **Diperbaiki**: `citation_compliance_rate`, `citation_correctness_rate_among_cited`, `answers_with_fabricated_refs`, `answerable_marked_insufficient_rate`, `reference_overlap_mean` (proxy berlabel), `no_answer_correctness` = `null` tanpa LLM + `no_answer_detection_rate`; metrik retro untuk run lama di `reports/evaluation_llm_full/answer_metrics.json` |
| **M3** | PRD 10.3 "jangan izinkan model menambah URL/node baru" hanya dijaga pada field `evidence_ids`; **teks jawaban tidak dipindai** untuk `REL_*`/URL karangan | kode lama `answer_generator.py` tanpa scan teks | ✅ **Diperbaiki**: `find_unverified_refs()` memindai teks jawaban → `unverified_refs` + warning API (teks tidak diedit). Audit retro run180: **0 fabrikasi** (lihat §4) |
| **M4** | Komentar kode mengklaim `sources` = "evidence yang benar-benar dipakai", padahal = seluruh konteks prompt; ID yang dikutip model **tidak diekspos** ke klien | `chat.py` lama: `evidence_ids` dihitung lalu dibuang | ✅ **Diperbaiki**: field `cited_evidence_ids` (subset `sources`) + komentar dikoreksi; diverifikasi live: `cited_evidence_ids: ["E1"]` |
| **M5** | **Bug UI nyata**: header menampilkan "status: tidak terjangkau" walau backend sehat — disebabkan StrictMode (dev) membatalkan fetch pertama, `healthError` tidak pernah di-reset, `AbortError` tidak difilter | Teramati langsung pada run pertama browser test (kondisi pra-perbaikan; screenshot run itu tertimpa oleh run verifikasi). **Bukti pascaperbaikan:** `reports/screenshots/01-initial-desktop.png` kini menampilkan `Neo4j connected · Ollama available · LLM configured` | ✅ **Diperbaiki** (`App.tsx`) & diverifikasi browser ulang (15/15) |
| **M6** | Belum ada pengujian browser sungguhan (framework automation tidak terpasang: playwright/puppeteer absen) | `Test-Path node_modules/playwright` = False | ✅ **Diperbaiki**: `scripts/browser_smoke.cjs` (Chrome headless + CDP, tanpa dependensi) → **15/15 lulus**, 5 screenshot di `reports/screenshots/` |
| **M7** | **Entity resolution menghasilkan seed sangat luas** (false positive): rata-rata **24 seed/pertanyaan** (cap30 tercapai), distribusi skor (sampel60 soal): `0.6` (contains-only) **636**, `0.8` 647, `1.0` 112 → ±49% seed murni "contains"; precision rata-rata terhadap GT hanya 0,047 (GT hanya mencantumkan target, jadi bukan 100% salah — tetapi noise tinggi → subgraph kurang fokus) | `scripts/audit_data_integrity.py` → `seed_resolution`, `seed_score_distribution_sample60` | ⚠️ **Terbuka (rekomendasi)**: threshold/tuning resolver. Sengaja TIDAK diubah agar parity evaluasi tidak batal dan tanpa data tuning |
| **M8** | **32,3% pertanyaan GT-bisa-dijawab ditandai `insufficient` oleh LLM** (53/164; retrieval hybrid dgn rata-rata 11,8 evidence) — bisa over-refusal ATAU evidence memang kurang; tak terlihat di metrik lama | retro `answer_metrics.json`; sampel review Grup A | ⚠️ **Terbuka**: kini terukur; butuh review manual (16 sampel disiapkan) untuk memutuskan |

### 2.3 MINOR

| ID | Temuan | Status |
|---|---|---|
| m1 | Double-count pada loop budget `context_builder` (dikoreksi setelahnya) → konteks bisa terpotong lebih awal; bukti: rata-rata **4,59 chunk masuk prompt** vs **11,13 diretrieve** | Terdokumentasi; penghematan konservatif, tidak merusak |
| m2 | Jika output LLM bukan JSON sama sekali, teks mentah dipakai sebagai jawaban (`insufficient=False`) — masih berbasis prompt, tanpa struktur | Terdokumentasi |
| m3 | Artefak lama `no_answer_correctness=0.0` pada run tanpa LLM (salah interpretasi) | ✅ Kode baru → `null`; catatan di `docs/evaluation.md` |
| m4 | Vite dev terikat hanya `::1` → `http://127.0.0.1:5173` tidak merespons (localhost tetap jalan) | Terdokumentasi |
| m5 | Ada probe eksternal `GET /health` + `GET /v1/models` (404) tiap ~32 detik ke port8000 — bukan dari kode kita | Terdokumentasi (log) |
| m6 | Model berulang kali memasukkan `REL_*` ke field `evidence_ids` → **60/180 baris `evidence_ids_used` kosong** (validasi membuangnya; log "evidence_id asing diabaikan"). Kini rujukan teks dilacak via `refs_in_answer` | ✅ Terukur & terdokumentasi |
| m7 | Klik **edge** di canvas tidak diekspos pada browser test (handler `cy.on('tap','edge')` ada; tanpa koordinat andal) — fallback daftar relasi non-klik | Terdokumentasi sebagai keterbatasan |
| m8 | Fakta graph dibatasi 40 edge pertama dalam prompt | Terdokumentasi |

---

## 3. Bukti pengujian

| Pengujian | Hasil | Bukti |
|---|---|---|
| Unit test backend | **88 passed, 1 skipped** (81 + 7 test grounding baru) | `python -m pytest backend/tests tests -q` |
| Unit test frontend | **8 passed** | `cd frontend; npm test` |
| Build produksi | sukses (tsc + Vite) | `cd frontend; npm run build` |
| **Browser sungguhan (Chrome headless/CDP)** | **15/15 lulus**: load+render, health badge, empty state awal, kirim pertanyaan, jawaban ter-render, badge `Hybrid` jujur, SUMBER(4), canvas Cytoscape, "50 node · 42 edge", klik node → panel detail memuat data nyata, pertanyaan tanpa graph → empty state + status `Hanya vektor`, tab responsif @800px, tab Graph tampil, **0 exception & 0 error konsol** | `node scripts/browser_smoke.cjs` → `reports/screenshots/01..05*.png` |
| API live (kode baru) | `model: deepseek-v4-flash`, `cited_evidence_ids: ["E1"]`, `retrieval=hybrid`, sources=4 | `POST /api/v1/chat` |
| Status health semantik | `ok` bila neo4j+ollama+llm sehat; **`degraded`** bila Ollama mati (Test D) | instansi port8001 (sekarang dimatikan) + 3 unit test |
| Parity migrasi `SEARCH` | **180/180, 0 metrik/status/skor berubah**, 0 warning deprecation | `scripts/compare_eval_runs.py` |

## 4. Metrik evaluasi (semua dari file laporan, bukan perkiraan)

**Retrieval (180 soal, `reports/evaluation_20261208` & `evaluation_search_full_20261208`):**
`hybrid` 180 · error 0 · hit@1 entitas **0,9939** · latensi total rata-rata
220–302 ms.

**Generation penuh dengan LLM (180 soal, `reports/evaluation_llm_full`):**
error 0 · `llm_used_count` 180 (origin `llm` semua) ·
**`no_answer_correctness` 1,0** (16/16 GT-tidak-terjawab ditolak jujur) ·
generation rata-rata 10,06 dtk.

**Metrik kualitas jawaban (retro atas run180 — `answer_metrics.json`):**

| Metrik | Nilai | Definisi jujur |
|---|---|---|
| `citation_compliance_rate` | **0,65** (117/180) | jawaban menyertakan ≥1 rujukan (E-id/REL/URL) |
| `citation_correctness_rate_among_cited` | **1,00** | semua rujukan ada di prompt evidence (E-id) / di DB (REL) — **0 fabrikasi** |
| `answers_with_fabricated_refs` | **0** | rujukan di luar prompt |
| `answerable_marked_insufficient_rate` | **0,323 (53/164)** | GT bisa dijawab tapi model bilang kurang bukti |
| `not_answerable_marked_insufficient_rate` | **1,00 (16/16)** | penolakan benar |
| `reference_overlap_mean` | **0,161** (n=164; 24 nol) | **proxy leksikal token-F1 vs `jawaban_referensi` — BUKAN kebenaran fakta** |

**Metrik native pada run baru (`evaluation_metrics_smoke*`, dengan kode audit):**
`citation_compliance`0,75/0,50 · `citation_correctness` 1,00 ·
`fabricated` 0 · `answerable_marked_insufficient` (sampel8) 0,75 ·
`no_answer_correctness` 1,0 & `no_answer_detection_rate` 0,0 (run no-answer) ·
`model` per baris tercatat.

**Integritas data (read-only, `scripts/audit_data_integrity.py`):**
DB 2.754 node / 3.911 relasi = **identik dengan angka discovery** (tidak ada
perubahan; selisih4.020 CSV→3.911 adalah temuan lama yang terdokumentasi) ·
embedding **545/545, dimensi1024 seragam,0 di luar CSV,0 hilang** · chunk
tak- yatim **0**, `url_sumber` mismatch chunk↔dokumen **0** · relasi tanpa
`id_relasi` **0**, tanpa `sumber_referensi` **0** · 17 constraint, index
vector `medical_chunk_index` **ONLINE**, total26 index · 17 label ·
`run_write` hanya untuk penulisan embedding (guard kata kunci destruktif
aktif; tidak ada re-import).

**Entity resolution (false positive/negative):** lihat M7; false negative
konkret: `PERTANYAAN_164` (pertanyaan komparatif "variasi gejala terbanyak")
→ 0 overlap dengan GT (1/164).

## 5. Keterbatasan yang belum terselesaikan

1. **Groundedness & kebenaran fakta sejati belum dinilai otomatis** — yang
   ada: validasi rujukan (objektif) + proxy leksikal. Penilaian sejati butuh
   **manusia/LLM-judge**; sampel siap diisi di
   `reports/manual_review_sample.md` (16 sampel,4 grup). **Tidak ada angka
   groundedness/factual yang dikarang.**
2. **M7 (seed noise)** belum dituning — sengaja, agar parity tidak batal
   tanpa data tuning.
3. **M8 (32% over-refusal?)** belum diputuskan — menunggu review manual.
4. Klik **edge** di canvas belum diekspos browser test (handler ada).
5. Neo4j/Ollama tidak auto-start setelah restart Windows.
6. Model `deepseek-v4.1-flash:free` bisa kembali aktif kapan saja (risiko
   perubahan perilaku bila dikembalikan tanpa uji ulang).
7. Probe misterius `GET /v1/models` (404) tiap32s dari luar aplikasi.

## 6. Rekomendasi akhir

1. **Isi `reports/manual_review_sample.md`** (16 sampel) sebelum klaim
   kualitas jawaban final — khususnya Grup A (kemungkinan over-refusal).
2. Jika review menunjukkan over-refusal nyata: pertimbangkan instruksi prompt
   "bedakan evidence terbatas vs tidak ada" + evaluasi ulang subset.
3. Threshold entity resolver (M7) setelah ada tuning set; jalankan ulang
   evaluasi retrieval (55 dtk) + `compare_eval_runs.py`.
4. Pertimbangkan LLM-as-judge opsional (`--judge`) untuk groundedness —
   dengan pencatatan model/judge di summary.
5. Kembalikan `LLM_MODEL=deepseek-v4.1-flash:free` hanya jika sudah aktif
   dan setelah uji ulang generation.

## 7. Lampiran — perubahan yang dilakukan selama audit

| File | Perubahan |
|---|---|
| `backend/app/rag/answer_generator.py` | deteksi `unverified_refs` (scan teks jawaban) |
| `backend/app/routes/chat.py` | field `model`, `cited_evidence_ids`, warning rujukan tak terverifikasi, komentar `sources` dikoreksi |
| `backend/app/schemas/chat.py` | 2 field baru (tambahan, bukan perubahan kontrak lama) |
| `backend/app/evaluation/run.py` | metrik citation/insufficient/overlap, `no_answer_correctness` scope, `llm_model_configured`, helper `extract_refs`/`token_f1` |
| `frontend/src/App.tsx` | fix bug health (AbortError + reset error) |
| `backend/tests/test_grounding.py` | 7 unit test baru |
| `scripts/` | `audit_data_integrity.py`, `audit_answer_citations.py`, `compute_answer_metrics.py`, `make_manual_review_sample.py`, `browser_smoke.cjs`, `compare_eval_runs.py` |
| Dokumen | `docs/api.md`, `docs/evaluation.md`, `docs/implementation-status.md`, `README.md`, `PRD.md` (lihat commit) |

**Tidak diubah:** arsitektur, skema Neo4j, data, batas traversal, model
default (tetap `deepseek-v4-flash:free` sesuai persetujuan pengguna).
