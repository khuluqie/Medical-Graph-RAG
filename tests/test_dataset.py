"""Uji invariants hasil ekspor dataset."""

from __future__ import annotations

import csv
import json
import unittest
from collections import Counter
from pathlib import Path

from src import config


def rows(name: str) -> list[dict[str, str]]:
    with (config.PROCESSED / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class DatasetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.nodes = rows("nodes.csv")
        cls.relations = rows("relations.csv")
        cls.documents = rows("dokumen.csv")
        cls.chunks = rows("potongan_dokumen.csv")
        cls.questions = rows("pertanyaan.csv")
        cls.ids = {node["id_node"] for node in cls.nodes}

    def test_node_ids_unique(self) -> None:
        counts = Counter(node["id_node"] for node in self.nodes)
        duplicates = [key for key, value in counts.items() if value > 1]
        self.assertEqual(duplicates, [], "ID node duplikat ditemukan")

    def test_relation_ids_unique(self) -> None:
        counts = Counter(rel["id_relasi"] for rel in self.relations)
        duplicates = [key for key, value in counts.items() if value > 1]
        self.assertEqual(duplicates, [], "ID relasi duplikat ditemukan")

    def test_relations_point_to_existing_nodes(self) -> None:
        broken = [
            rel["id_relasi"] for rel in self.relations
            if rel["id_sumber"] not in self.ids or rel["id_target"] not in self.ids
        ]
        self.assertEqual(broken, [], "Relasi menunjuk node yang tidak tersedia")

    def test_relation_types_registered(self) -> None:
        unknown = {rel["jenis_relasi"] for rel in self.relations} - set(config.RELATION_TYPES)
        self.assertEqual(unknown, set(), "Jenis relasi tidak terdaftar")

    def test_knowledge_node_minimum(self) -> None:
        knowledge = [n for n in self.nodes if n["label"] not in {"DokumenMedis", "PotonganDokumen", "Pertanyaan"}]
        self.assertGreaterEqual(len(knowledge), config.MIN_KNOWLEDGE_NODES)

    def test_relation_minimum(self) -> None:
        self.assertGreaterEqual(len(self.relations), config.MIN_RELATIONS)

    def test_document_and_chunk_ranges(self) -> None:
        self.assertGreaterEqual(len(self.documents), config.MIN_DOCUMENTS)
        self.assertLessEqual(len(self.documents), config.MAX_DOCUMENTS)
        self.assertGreaterEqual(len(self.chunks), config.MIN_CHUNKS)
        self.assertLessEqual(len(self.chunks), config.MAX_CHUNKS)

    def test_question_ranges_and_status(self) -> None:
        self.assertGreaterEqual(len(self.questions), config.MIN_QUESTIONS)
        self.assertLessEqual(len(self.questions), config.MAX_QUESTIONS)
        for question in self.questions:
            self.assertIn(question["status_dapat_dijawab"], {"dapat_dijawab", "tidak_dapat_dijawab"})
            if question["status_dapat_dijawab"] == "dapat_dijawab":
                self.assertTrue(question["jawaban_referensi"], question["id_pertanyaan"])

    def test_documents_linked_to_chunks_and_entities(self) -> None:
        chunk_docs = {chunk["id_dokumen"] for chunk in self.chunks}
        for doc in self.documents:
            self.assertIn(doc["id_dokumen"], chunk_docs)
            self.assertTrue(doc["entitas_tersebut"], doc["id_dokumen"])
        relation_keys = {
            (rel["jenis_relasi"], rel["id_sumber"], rel["id_target"]) for rel in self.relations
        }
        self.assertTrue(
            any(key[0] == "POTONGAN_MENYEBUTKAN_ENTITAS" for key in relation_keys)
        )
        self.assertTrue(
            any(key[0] == "DIDOKUMENTASIKAN_DALAM" for key in relation_keys)
        )

    def test_multihop_paths_exist(self) -> None:
        outgoing: dict[str, list[tuple[str, str]]] = {}
        for rel in self.relations:
            outgoing.setdefault(rel["id_sumber"], []).append((rel["jenis_relasi"], rel["id_target"]))
        found = False
        for disease in [n for n in self.nodes if n["label"] == "Penyakit"]:
            symptoms = [t for j, t in outgoing.get(disease["id_node"], []) if j == "MEMILIKI_GEJALA"]
            organs = [t for s in symptoms for j, t in outgoing.get(s, []) if j == "GEJALA_PADA_ORGAN"]
            systems = [t for o in organs for j, t in outgoing.get(o, []) if j == "ORGAN_DALAM_SISTEM"]
            if symptoms and organs and systems:
                found = True
                break
        self.assertTrue(found, "Tidak ada jalur Penyakit->Gejala->Organ->SistemTubuh")

    def test_cypher_files_present(self) -> None:
        expected = [
            "01_constraints.cypher", "02_import_nodes.cypher", "03_import_relations.cypher",
            "04_verify.cypher", "05_statistics.cypher", "06_graphrag_examples.cypher",
            "99_reset_manual.cypher",
        ]
        for name in expected:
            path = config.CYPHER / name
            self.assertTrue(path.exists(), f"File Cypher hilang: {name}")
            self.assertTrue(path.stat().st_size > 50, f"File Cypher kosong: {name}")
        constraints = (config.CYPHER / "01_constraints.cypher").read_text(encoding="utf-8")
        self.assertIn("CREATE CONSTRAINT", constraints)
        self.assertIn("IF NOT EXISTS", constraints)
        relations = (config.CYPHER / "03_import_relations.cypher").read_text(encoding="utf-8")
        self.assertIn("LOAD CSV WITH HEADERS", relations)
        self.assertIn("MERGE", relations)

    def test_cypher_references_existing_csv(self) -> None:
        import re

        for path in config.CYPHER.glob("*.cypher"):
            text = path.read_text(encoding="utf-8")
            for filename in re.findall(r"file:///([A-Za-z0-9_]+\.csv)", text):
                self.assertTrue((config.PROCESSED / filename).exists(), f"{path.name} → {filename}")

    def test_csv_headers_match_import_expectations(self) -> None:
        expected = {
            "relations.csv": {"id_relasi", "jenis_relasi", "id_sumber", "id_target", "sumber_referensi", "tingkat_verifikasi", "catatan"},
            "dokumen.csv": {"id_dokumen", "judul", "isi", "url_sumber", "entitas_tersebut"},
            "potongan_dokumen.csv": {"id_potongan", "id_dokumen", "nomor_urutan", "isi", "entitas_tersebut"},
            "pertanyaan.csv": {"id_pertanyaan", "teks_pertanyaan", "status_dapat_dijawab"},
        }
        for name, fields in expected.items():
            with (config.PROCESSED / name).open(encoding="utf-8", newline="") as handle:
                header = set(handle.readline().strip().split(","))
            self.assertTrue(fields <= header, f"{name} header tidak lengkap: {fields - header}")

    def test_reports_present(self) -> None:
        for name in ["metadata_dataset.json", "statistik_dataset.json", "validation.json"]:
            self.assertTrue((config.REPORTS / name).exists(), name)
        self.assertTrue((config.REPORTS / "validation.md").exists())
        report = json.loads((config.REPORTS / "validation.json").read_text(encoding="utf-8"))
        self.assertEqual(report["kegagalan"], [], report["kegagalan"])


if __name__ == "__main__":
    unittest.main()
