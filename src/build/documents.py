"""Pembangun dokumen medis, potongan dokumen, dan relasinya."""

from __future__ import annotations

import re
from typing import Any

from .. import config
from ..utils.text import Translator, normalize, split_text
from .graph import GraphBuilder, RELATION_FIELDS

DOCUMENT_METADATA_BASE = {
    "judul_sumber": "MedlinePlus — National Library of Medicine (NIH)",
    "nama_penerbit": "National Library of Medicine, NIH",
    "jenis_sumber": "medlineplus",
    "tanggal_akses": config.TANGGAL_AKSI,
    "tingkat_verifikasi": "terverifikasi",
}


def attach_ids(documents: list[dict[str, Any]], graph: GraphBuilder, translator: Translator) -> None:
    """Terjemahkan bagian artikel dan cocokkan dokumen dengan penyakit."""
    disease_nodes = [node for node in graph.nodes.values() if node.label == "Penyakit"]
    english_index: dict[frozenset[str], str] = {}
    for node in disease_nodes:
        tokens = frozenset(re.findall(r"[a-z]+", node.nama_inggris.lower())) if node.nama_inggris else frozenset()
        if tokens:
            english_index[tokens] = node.id_node

    all_sections: list[str] = []
    for doc in documents:
        for values in doc.get("sections", {}).values():
            all_sections.extend(values)
    translated = translator.translate_many(all_sections, batch_size=10)
    cursor = 0
    for doc in documents:
        sections_id: dict[str, list[str]] = {}
        for key, values in doc.get("sections", {}).items():
            sections_id[key] = translated[cursor : cursor + len(values)]
            cursor += len(values)
        doc["sections_id"] = sections_id

    for doc in documents:
        tokens = frozenset(re.findall(r"[a-z]+", doc["judul_inggris"].lower()))
        disease_id = english_index.get(tokens)
        if disease_id is None:
            best_score, disease_id = 0, None
            for node in disease_nodes:
                candidate = frozenset(re.findall(r"[a-z]+", node.nama_inggris.lower())) if node.nama_inggris else frozenset()
                score = len(tokens & candidate)
                if score > best_score:
                    best_score, disease_id = score, node.id_node
        doc["id_penyakit"] = disease_id


def build_documents(
    documents: list[dict[str, Any]], graph: GraphBuilder
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    attach_ids(documents, graph, graph.translator)

    chunk_size = config.CHUNK_SIZE
    chunks_by_doc = [split_text(doc["content"], chunk_size, config.CHUNK_OVERLAP) for doc in documents]
    total = sum(len(parts) for parts in chunks_by_doc)
    if total and (total < config.MIN_CHUNKS or total > config.MAX_CHUNKS):
        factor = (config.MIN_CHUNKS if total < config.MIN_CHUNKS else config.MAX_CHUNKS) / total
        new_size = max(500, int(chunk_size * factor))
        chunks_by_doc = [split_text(doc["content"], new_size, config.CHUNK_OVERLAP) for doc in documents]
        total = sum(len(parts) for parts in chunks_by_doc)

    mentionables = [
        (node.nama.lower(), node.id_node)
        for node in graph.nodes.values()
        if node.label not in {"DokumenMedis", "PotonganDokumen", "Pertanyaan"}
        and 4 <= len(node.nama) <= 70
    ]

    # Sisipkan link Pendokumentasian/Potongan juga untuk penyakit non-utama.
    all_diseases = [node.id_node for node in graph.nodes.values() if node.label == "Penyakit"]

    document_rows: list[dict[str, str]] = []
    chunk_rows: list[dict[str, str]] = []

    for doc_index, (doc, parts) in enumerate(zip(documents, chunks_by_doc), start=1):
        if doc_index % 20 == 0 or doc_index == len(documents):
            print(f"[documents] {doc_index}/{len(documents)} dokumen diproses.", flush=True)
        doc_id = "DOK_" + re.sub(r"[^A-Z0-9]+", "_", doc["url"].rsplit("/", 1)[-1].upper()).strip("_")
        metadata = dict(DOCUMENT_METADATA_BASE)
        metadata.update({
            "url_sumber": doc["url"],
            "sumber_referensi": doc["url"],
            "tanggal_publikasi": doc.get("tanggal_publikasi", ""),
        })
        doc_node_id = graph.add_node(
            "DokumenMedis", doc["judul"], deskripsi=doc["content"][:300],
            kategori=doc["kategori"], metadata=metadata,
        )
        if not doc_node_id:
            continue
        doc["id_dokumen"] = doc_node_id
        graph.add_medlineplus_facts([doc])
        document_rows.append({
            "id_dokumen": doc_node_id,
            "judul": doc["judul"],
            "kategori": doc["kategori"],
            "isi": doc["content"],
            "url_sumber": doc["url"],
            "nama_penerbit": DOCUMENT_METADATA_BASE["nama_penerbit"],
            "tanggal_publikasi": doc.get("tanggal_publikasi", ""),
            "tanggal_akses": config.TANGGAL_AKSI,
            "jenis_sumber": "medlineplus",
            "tingkat_verifikasi": "terverifikasi",
            "entitas_tersebut": "",
        })

        mentioned: list[str] = []
        if doc.get("id_penyakit"):
            mentioned.append(doc["id_penyakit"])
        doc_mentions: list[str] = list(mentioned)
        lower_doc = doc["content"].lower()

        for index, text in enumerate(parts, start=1):
            chunk_id = f"{doc_node_id}_C{index:03d}"
            lower = text.lower()
            hits = [identifier for name, identifier in mentionables if name in lower]
            if len(hits) > 30:
                hits = hits[:30]
            hits = list(dict.fromkeys(hits))[:10]
            for identifier in hits:
                if identifier not in doc_mentions and len(doc_mentions) < 8:
                    doc_mentions.append(identifier)
            chunk_meta = dict(metadata)
            chunk_node_id = graph.add_node(
                "PotonganDokumen", f"Potongan {index} dari {doc['judul']}",
                deskripsi=text[:200], kategori=doc["kategori"],
                metadata=chunk_meta, identifier=chunk_id,
            )
            if not chunk_node_id:
                continue
            graph.add_relation(
                "MEMILIKI_POTONGAN", doc_node_id, chunk_node_id,
                sumber_referensi=doc["url"], tingkat_verifikasi="terverifikasi",
                catatan=f"Potongan ke-{index} dari artikel MedlinePlus.",
            )
            for identifier in dict.fromkeys(hits + (mentioned if index == 1 else [])):
                graph.add_relation(
                    "POTONGAN_MENYEBUTKAN_ENTITAS", chunk_node_id, identifier,
                    sumber_referensi=doc["url"], tingkat_verifikasi="terverifikasi",
                    catatan="Entitas graph yang disebutkan pada potongan dokumen.",
                )
            chunk_rows.append({
                "id_potongan": chunk_node_id,
                "id_dokumen": doc_node_id,
                "nomor_urutan": str(index),
                "isi": text,
                "url_sumber": doc["url"],
                "nama_penerbit": DOCUMENT_METADATA_BASE["nama_penerbit"],
                "tanggal_akses": config.TANGGAL_AKSI,
                "jenis_sumber": "medlineplus",
                "tingkat_verifikasi": "terverifikasi",
                "entitas_tersebut": ";".join(dict.fromkeys(hits)),
            })

        if not doc_mentions:
            # fallback: tautkan ke penyakit pertama agar tetap ada entitas terkait
            fallback = next((n.id_node for n in graph.nodes.values() if n.label == "Penyakit"), None)
            if fallback:
                doc_mentions.append(fallback)
        document_rows[-1]["entitas_tersebut"] = ";".join(doc_mentions)
        for identifier in doc_mentions:
            graph.add_relation(
                "DOKUMEN_MENDESKRIPSIKAN_ENTITAS", doc_node_id, identifier,
                sumber_referensi=doc["url"], tingkat_verifikasi="terverifikasi",
                catatan="Entitas yang dijelaskan dalam artikel.",
            )

        # Tautan tambahan: jika nama penyakit lain muncul di dokumen, catat relasi.
        for disease_id in all_diseases:
            if disease_id == doc.get("id_penyakit"):
                continue
            dnode = graph.nodes.get(disease_id)
            if dnode and dnode.nama.lower() in lower_doc:
                graph.add_relation(
                    "DIDOKUMENTASIKAN_DALAM", disease_id, doc_node_id,
                    sumber_referensi=doc["url"], tingkat_verifikasi="terverifikasi",
                    catatan="Penyakit disebut dalam artikel MedlinePlus.",
                )

    return document_rows, chunk_rows


_ = RELATION_FIELDS
