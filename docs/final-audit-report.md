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
| **M5** | **Bug UI nyata**: header menampilkan "status: tidak terjangkau" walau backend sehat — disebabkan StrictMode (dev) membatalkan fetch pertama, `healthError` tidak pernah di-reset, `AbortError` tidak difilter | Teramati langsung pada run pertama browser test (kondisi pra-perbaikan; screenshot run itu tertimpa oleh run verifikasi). **Bukti pascaperbaikan:** `reports/screenshots/01-initial-desktop.png` kini menampilkan `Neo4j connected · Ollama available · LLM configured` | ✅ **Diperbaiki** (`App.tsx`) & diverifikasi browser ulang (17/17) |
| **M6** | Belum ada pengujian browser sungguhan (framework automation tidak terpasang: playwright/puppeteer absen) | `Test-Path node_modules/playwright` = False | ✅ **Diperbaiki**: `scripts/browser_smoke.cjs` (Chrome headless + CDP, tanpa dependensi) → **17/17 lulus** termasuk klik node & edge sungguhan di canvas, 5 screenshot di `reports/screenshots/` |
| **M7** | **Entity resolution menghasilkan seed sangat luas** (false positive): rata-rata **24 seed/pertanyaan** (cap30 tercapai), distribusi skor (sampel60 soal): `0.6` (contains-only) **636**, `0.8` 647, `1.0` 112 → ±49% seed murni "contains"; precision rata-rata terhadap GT hanya 0,047 (GT hanya mencantumkan target, jadi bukan 100% salah — tetapi noise tinggi → subgraph kurang fokus) | `scripts/audit_data_integrity.py` → `seed_resolution`, `seed_score_distribution_sample60` | ✅ **Ditutup (pasca-audit)**: diukur `scripts/audit_resolver_threshold.py` → ambang **0,8** memangkas seed 24,0→14,4 **tanpa menurunkan hit** (0,9939 identik; 0,9 mematikan recall). Default `ENTITY_MIN_SCORE=0.8` diterapkan; evaluasi penuh `evaluation_entity08_20261208`: **0 status & 0 skor berubah**, error 0, graph lebih fokus (47,6→44,6 node/soal) |
| **M8** | **32,3% pertanyaan GT-bisa-dijawab ditandai `insufficient` oleh LLM** (53/164; retrieval hybrid dgn rata-rata 11,8 evidence) — bisa over-refusal ATAU evidence memang kurang; tak terlihat di metrik lama | retro `answer_metrics.json`; sampel review Grup A | ⚠️ **Sebagian**: kini terukur + **LLM-judge terlabel** pada16 sampel (`manual_review_judge`: Grup A grounded 0,75; Grup D menunjukkan2 abstain yang seharusnya terjawab). Keputusan akhir tetap **review manusia** |
| **M9** (ditemukan pasca-audit saat menelusuri M8) | **Bug prioritas seed di graph retrieval**: seed prioritas (skor 1.0) bisa kehilangan seluruh relasinya — `LIMIT` hop diurutkan alfabetis-string, dan `detail` menaruh node hasil hop sebelum seed sehingga seed terpotong. Akibat: `PERTANYAAN_009/010` (Sindrom Young-Simpson) menghasilkan graph **tanpa satu pun relasi target** (`REL_001015` "Ptosis kelopak mata" = GT) → model jujur abstain padahal data ada. **Metrik lama buta terhadap ini** (`hit` hanya mengukur resolusi entitas) | diagnosa live: seed benar (1.0) tapi `target di graph: []`; relasi ada di DB (`REL_001015`) | ✅ **Diperbaiki**: hop diurutkan `ORDER BY idx` (posisi prioritas), detail seed-duluan, + metrik baru `target_in_graph_rate` & `target_edge_in_graph_rate`. Verifikasi: `PERTANYAAN_009/010` kini memunculkan **4/4 relasi target**; evaluasi penuh `evaluation_seedpriority_final_20261208`: **163/164 = 0,9939** target+edge tampil (1 miss = `PERTANYAAN_164`, lexical false-negative terdokumentasi), hit identik, error 0 |

### 2.3 MINOR

| ID | Temuan | Status |
|---|---|---|
| m1 | Double-count pada loop budget `context_builder` (dikoreksi setelahnya) → konteks bisa terpotong lebih awal; bukti: rata-rata **4,59 chunk masuk prompt** vs **11,13 diretrieve** | ✅ **Diperbaiki**: biaya dihitung sekali per item + unit test (`test_context_builder_budget_counts_each_item_once`) |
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
| Unit test backend | **92 passed, 1 skipped** (81 awal audit + 7 grounding + 1 budget + 1 ambang resolver + 2 prioritas seed) | `python -m pytest backend/tests tests -q` |
| Unit test frontend | **8 passed** | `cd frontend; npm test` |
| Build produksi | sukses (tsc + Vite) | `cd frontend; npm run build` |
| **Browser sungguhan (Chrome headless/CDP)** | **17/17 lulus**: load+render, health badge, empty state awal, kirim pertanyaan, jawaban ter-render, badge `Hybrid` jujur, SUMBER, canvas Cytoscape, "50 node · 43 edge", **klik node di canvas → panel detail**, **klik edge di canvas → panel relasi**, klik daftar fallback → detail, pertanyaan tanpa graph → empty state + status `Hanya vektor`, tab responsif @800px, tab Graph tampil, **0 exception & 0 error konsol** | `node scripts/browser_smoke.cjs` → `reports/screenshots/01..05*.png` |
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

**Metrik kehadiran target di graph (baru, hasil M9):**
`target_in_graph_rate` **0,9939** & `target_edge_in_graph_rate` **0,9939**
(163/164; satu-satunya miss `PERTANYAAN_164`) pada
`reports/evaluation_seedpriority_final_20261208` — sebelum perbaikan metrik
ini tidak ada sehingga bug M9 lolos dari seluruh evaluasi sebelumnya.

## 5. Keterbatasan yang belum terselesaikan

1. **Review MANUSIA belum diisi** — pengukuran otomatis kini lengkap
   (validasi rujukan objektif, proxy leksikal, **LLM-judge terlabel**
   `reports/manual_review_judge.md`: grounded 0,625 · factual 0,455 ·
   relevance 3,56 pada16 sampel), tetapi **bias diri** (model sama dengan
   generator). Sampel siap isi: `reports/manual_review_sample.md`.
   **Tidak ada angka groundedness/factual manusia yang dikarang.**
2. **M8 (32% penandaan insufficient)** belum diputuskan — indikasi awal
   LLM-judge: Grup A grounded 0,75; Grup D ada2 abstain yang seharusnya
   terjawab. Menunggu review manusia.
3. Neo4j/Ollama tidak auto-start setelah restart Windows.
4. Model `deepseek-v4.1-flash:free` bisa kembali aktif kapan saja (risiko
   perubahan perilaku bila dikembalikan tanpa uji ulang).
5. Probe misterius `GET /v1/models` (404) tiap32s dari luar aplikasi.
6. Vite dev terikat `::1` (localhost jalan; `127.0.0.1:5173` tidak).

## 6. Rekomendasi akhir

1. **Isi `reports/manual_review_sample.md`** (16 sampel) sebelum klaim
   kualitas jawaban final — khususnya Grup A (kemungkinan over-refusal).
2. Jika review menunjukkan over-refusal nyata: pertimbangkan instruksi prompt
   "bedakan evidence terbatas vs tidak ada" + evaluasi ulang subset.
3. ~~Threshold entity resolver~~ — **sudah diterapkan** (`ENTITY_MIN_SCORE=0.8`,
   terukur terhadap GT; lihat M7). Bila ingin evaluasi ulang: jalankan
   `evaluation_entity08_20261208` + `compare_eval_runs.py`.
4. ~~LLM-as-judge~~ — **sudah dijalankan** (`scripts/judge_answers.py`,
   terlabel + catatan bias); pertahankan review manusia sebagai penengah.
5. Kembalikan `LLM_MODEL=deepseek-v4.1-flash:free` hanya jika sudah aktif
   dan setelah uji ulang generation.

## 7. Lampiran — perubahan yang dilakukan selama audit

| File | Perubahan |
|---|---|
| `backend/app/rag/answer_generator.py` | deteksi `unverified_refs` (scan teks jawaban) |
| `backend/app/routes/chat.py` | field `model`, `cited_evidence_ids`, warning rujukan tak terverifikasi, komentar `sources` dikoreksi |
| `backend/app/schemas/chat.py` | 2 field baru (tambahan, bukan perubahan kontrak lama) |
| `backend/app/evaluation/run.py` | metrik citation/insufficient/overlap, `no_answer_correctness` scope, `llm_model_configured`, helper `extract_refs`/`token_f1`, metrik `target_in_graph_rate`/`target_edge_in_graph_rate` (M9) |
| `backend/app/retrieval/graph_retriever.py` | prioritas seed: hop `ORDER BY idx` (posisi prioritas, bukan alfabet) + detail seed-duluan (M9) |
| `backend/app/retrieval/entity_resolver.py` + `config.py` + `.env.example` | ambang `ENTITY_MIN_SCORE=0.8` (M7, terukur terhadap GT) |
| `backend/app/rag/context_builder.py` | fix double-count budget (m1) |
| `frontend/src/App.tsx` | fix bug health (AbortError + reset error) |
| `frontend/src/components/KnowledgeGraph.tsx` | hook `window.__cy` khusus dev (untuk uji klik canvas; hilang di build produksi) |
| `backend/tests/` | `test_grounding.py` (8 test) + update `test_retrieval.py` (ambang) |
| `scripts/` | `audit_data_integrity.py`, `audit_answer_citations.py`, `audit_resolver_threshold.py`, `compute_answer_metrics.py`, `make_manual_review_sample.py`, `judge_answers.py`, `browser_smoke.cjs`, `compare_eval_runs.py` |
| Dokumen | `docs/api.md`, `docs/evaluation.md`, `docs/implementation-status.md`, `docs/final-audit-report.md`, `README.md`, `PRD.md` (lihat commit) |

**Tidak diubah:** arsitektur, skema Neo4j, data, batas traversal, model
default (tetap `deepseek-v4-flash:free` sesuai persetujuan pengguna).
