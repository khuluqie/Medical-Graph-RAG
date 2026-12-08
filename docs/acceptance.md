# Pemetaan Acceptance Criteria ke Bukti

| No | Kriteria | Cara pengujian | Bukti |
|---:|---|---|---|
| 1 | Minimal 1.500 node pengetahuan unik atau laporan kekurangan | `Validator._check_counts`, `tests/test_dataset.py::test_knowledge_node_minimum` | `reports/validation.json`, `reports/validation.md` |
| 2 | Minimal 4.000 relasi valid atau laporan kekurangan | `Validator._check_counts`, `test_relation_minimum` | `reports/validation.json` |
| 3 | Tidak ada ID node duplikat | `Validator._check_duplicates`, `test_node_ids_unique` | `reports/validation.json` |
| 4 | Tidak ada relasi ke node tidak tersedia | `Validator._check_dangling`, `test_relations_point_to_existing_nodes` | `reports/validation.json` |
| 5 | Fakta terverifikasi memiliki referensi | `Validator._check_sources`, `_check_verification`, kolom `sumber_referensi` | `reports/validation.md`, `data/processed/relations.csv` |
| 6 | Jalur multi-hop dapat diuji | `test_multihop_paths_exist`, `cypher/05_statistics.cypher` | `tests/test_dataset.py` |
| 7 | Dokumen & potongan terhubung ke entitas | `Validator._check_documents`, `_check_mentions`, `test_documents_linked_to_chunks_and_entities` | `reports/validation.json` |
| 8 | Pertanyaan punya jawaban atau status tidak dapat dijawab | `test_question_ranges_and_status` | `data/processed/pertanyaan.csv` |
| 9 | CSV & Cypher siap impor Neo4j | `test_cypher_files_present`, `test_cypher_references_existing_csv`, `test_csv_headers_match_import_expectations` | `cypher/*.cypher`, `data/processed/*.csv` |
| 10 | Laporan statistik & validasi otomatis | `python -m src.pipeline validate` | `reports/*.json`, `reports/validation.md` |

Catatan: lingkungan pengembangan tidak memiliki instalasi Neo4j/Docker, sehingga uji impor dilakukan sebagai **dry-run konsistensi** (keberadaan file CSV yang dirujuk `LOAD CSV`, kecocokan header, dan validitas ID). Prosedur impor aktual ada di `README.md`.
