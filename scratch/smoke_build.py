import shutil

from src import config
from src.build.documents import build_documents
from src.build.graph import GraphBuilder
from src.build.questions import build_questions
from src.collectors import seed
from src.utils.text import Translator
from src.validate.validator import Validator

seed.DISEASE_SEEDS = seed.DISEASE_SEEDS[:4]
seed.ORGAN_SEEDS = seed.ORGAN_SEEDS[:4]
seed.MICROORGANISM_SEEDS = seed.MICROORGANISM_SEEDS[:3]
seed.INGREDIENT_SEEDS = seed.INGREDIENT_SEEDS[:3]

rxdata = {
    "bahan_aktif": [{"nama": "metformin", "nama_inggris": "metformin", "rxcui": "6809"}],
    "obat": [{"nama": "Glucophage", "nama_inggris": "Glucophage", "rxcui": "151827", "zat_aktif": "metformin"}],
}
docs = [{
    "judul_inggris": "coronary artery disease",
    "judul": "Penyakit arteri koroner",
    "url": "https://medlineplus.gov/coronaryheartdisease.html",
    "kategori": "Artikel kesehatan MedlinePlus",
    "tanggal_publikasi": "",
    "sections": {"gejala": ["chest pain", "shortness of breath"], "pencegahan": ["regular exercise"]},
    "content": "Penyakit arteri koroner adalah penyakit jantung. " * 40,
}]

graph = GraphBuilder(Translator())
graph.build_base(rxdata)
print("nodes", len(graph.nodes), "relations", len(graph.relations))
doc_rows, chunk_rows = build_documents(docs, graph)
print("docs", len(doc_rows), "chunks", len(chunk_rows))
questions = build_questions(graph, doc_rows)
print("questions", len(questions))
report = Validator(graph.node_rows(), graph.relation_rows(), doc_rows, chunk_rows, questions).run()
print("status", report["status"], "fail", report["kegagalan"])
print("counts", report["jumlah_node_pengetahuan"], report["jumlah_relasi"])
shutil.rmtree(config.PROCESSED, ignore_errors=True)
