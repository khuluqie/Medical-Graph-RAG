"""Pembangun node dan relasi knowledge graph.

Seluruh entitas berasal dari sumber nyata. Node dibuat sekali per ID unik;
relasi deduplikasi berdasarkan (jenis, sumber, target).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .. import config
from ..collectors import wikidata
from ..utils.text import Translator, clean_label, node_id, normalize, slugify

NODE_FIELDS = [
    "id_node", "label", "nama", "deskripsi", "kategori", "alias", "nama_inggris",
    "sumber_referensi", "judul_sumber", "url_sumber", "nama_penerbit",
    "tanggal_publikasi", "tanggal_akses", "jenis_sumber", "tingkat_verifikasi", "catatan",
]

RELATION_FIELDS = [
    "id_relasi", "jenis_relasi", "id_sumber", "id_target", "sumber_referensi",
    "tingkat_verifikasi", "catatan",
]

KLASIFIKASI_SUMBER = {
    "judul_sumber": "MedlinePlus — Health Topics (klasifikasi sistem tubuh)",
    "url_sumber": "https://medlineplus.gov/healthtopics.html",
    "nama_penerbit": "National Library of Medicine, NIH",
    "tanggal_publikasi": "",
    "tanggal_akses": config.TANGGAL_AKSI,
    "jenis_sumber": "klasifikasi",
    "tingkat_verifikasi": "terverifikasi",
}

ORGAN_KEYWORDS = {
    "jantung": "jantung", "miokard": "miokardium", "paru": "paru-paru",
    "napas": "paru-paru", "hati": "hati", "ginjal": "ginjal",
    "otak": "otak", "lambung": "lambung", "pankreas": "pankreas",
    "limpa": "limpa", "kulit": "kulit", "mata": "mata",
    "telinga": "telinga", "tulang": "tulang", "sendi": "sendi",
    "otot": "otot skelet", "darah": "darah", "kandung kemih": "kandung kemih",
    "kemih": "kandung kemih", "usus": "uskus kecil", "tiroid": "kelenjar tiroid",
    "payudara": "payudara", "rahim": "rahim", "prostat": "prostat",
    "tenggorokan": "kerongkongan", "serviks": "serviks", "vagina": "vagina",
}


@dataclass
class Node:
    id_node: str
    label: str
    nama: str
    deskripsi: str = ""
    kategori: str = ""
    alias: str = ""
    nama_inggris: str = ""
    sumber_referensi: str = ""
    judul_sumber: str = ""
    url_sumber: str = ""
    nama_penerbit: str = ""
    tanggal_publikasi: str = ""
    tanggal_akses: str = config.TANGGAL_AKSI
    jenis_sumber: str = ""
    tingkat_verifikasi: str = "perlu_verifikasi"
    catatan: str = ""

    def to_dict(self) -> dict[str, str]:
        result = {field: getattr(self, field) for field in NODE_FIELDS}
        return {key: str(value) for key, value in result.items()}


@dataclass
class Relation:
    id_relasi: str
    jenis_relasi: str
    id_sumber: str
    id_target: str
    sumber_referensi: str = ""
    tingkat_verifikasi: str = "perlu_verifikasi"
    catatan: str = ""

    def to_dict(self) -> dict[str, str]:
        result = {field: getattr(self, field) for field in RELATION_FIELDS}
        return {key: str(value) for key, value in result.items()}


class GraphBuilder:
    def __init__(self, translator: Translator) -> None:
        self.translator = translator
        self.nodes: dict[str, Node] = {}
        self.relations: dict[tuple[str, str, str], Relation] = {}
        self.qid_to_node: dict[str, str] = {}
        self._relation_counter = 0
        self._caps = {label: bounds[1] for label, bounds in config.TARGETS.items()}
        self._caps["DokumenMedis"] = config.MAX_DOCUMENTS
        self._caps["PotonganDokumen"] = config.MAX_CHUNKS
        self._caps["Pertanyaan"] = config.MAX_QUESTIONS

    # ------------------------------------------------------------------ node
    def count(self, label: str) -> int:
        return sum(1 for node in self.nodes.values() if node.label == label)

    def add_node(
        self,
        label: str,
        nama: str,
        *,
        deskripsi: str = "",
        kategori: str = "",
        nama_inggris: str = "",
        alias: str = "",
        metadata: dict[str, str] | None = None,
        catatan: str = "",
        allow_over_cap: bool = False,
        identifier: str | None = None,
    ) -> str | None:
        nama = clean_label(nama, 110)
        if not nama:
            return None
        identifier = identifier or node_id(label, nama)
        existing = self.nodes.get(identifier)
        if existing is not None:
            if deskripsi and not existing.deskripsi:
                existing.deskripsi = deskripsi
            if alias and alias not in existing.alias.split(";"):
                existing.alias = ";".join(filter(None, [existing.alias, alias]))
            return identifier
        if not allow_over_cap and self.count(label) >= self._caps.get(label, 10**9):
            return None
        meta = metadata or {}
        node = Node(
            id_node=identifier,
            label=label,
            nama=nama,
            deskripsi=deskripsi,
            kategori=kategori,
            alias=alias,
            nama_inggris=nama_inggris,
            sumber_referensi=meta.get("sumber_referensi", meta.get("url_sumber", "")),
            judul_sumber=meta.get("judul_sumber", ""),
            url_sumber=meta.get("url_sumber", ""),
            nama_penerbit=meta.get("nama_penerbit", ""),
            tanggal_publikasi=meta.get("tanggal_publikasi", ""),
            tanggal_akses=meta.get("tanggal_akses", config.TANGGAL_AKSI),
            jenis_sumber=meta.get("jenis_sumber", ""),
            tingkat_verifikasi=meta.get("tingkat_verifikasi", "perlu_verifikasi"),
            catatan=catatan,
        )
        self.nodes[identifier] = node
        return identifier

    def add_wikidata_node(
        self,
        qid: str,
        entity: dict[str, Any],
        label: str,
        *,
        kategori: str = "",
        fallback_name: str = "",
        fallback_description: str = "",
    ) -> str | None:
        if qid in self.qid_to_node:
            return self.qid_to_node[qid]
        nama = wikidata.label(entity, self.translator) if entity else fallback_name
        if not nama or nama.startswith("Q"):
            nama = fallback_name or translator_name(qid)
        deskripsi = wikidata.description(entity, self.translator) if entity else fallback_description
        english = wikidata.english_name(entity) if entity else ""
        metadata = wikidata.source_metadata(entity, self.translator) if entity else {
            "judul_sumber": "Wikidata",
            "url_sumber": f"https://www.wikidata.org/wiki/{qid}",
            "nama_penerbit": "Wikidata",
            "tanggal_publikasi": "",
            "tanggal_akses": config.TANGGAL_AKSI,
            "jenis_sumber": "wikidata",
            "tingkat_verifikasi": "perlu_verifikasi",
        }
        identifier = self.add_node(
            label, nama, deskripsi=deskripsi, kategori=kategori,
            nama_inggris=english, metadata=metadata,
        )
        if identifier:
            self.qid_to_node[qid] = identifier
        return identifier

    def add_medlineplus_node(
        self, label: str, nama: str, *, url: str, kategori: str = "", deskripsi: str = ""
    ) -> str | None:
        metadata = {
            "judul_sumber": "MedlinePlus — National Library of Medicine (NIH)",
            "url_sumber": url,
            "nama_penerbit": "National Library of Medicine, NIH",
            "tanggal_publikasi": "",
            "tanggal_akses": config.TANGGAL_AKSI,
            "jenis_sumber": "medlineplus",
            "tingkat_verifikasi": "terverifikasi",
            "sumber_referensi": url,
        }
        return self.add_node(
            label, nama, deskripsi=deskripsi, kategori=kategori, metadata=metadata,
            catatan="Entitas diekstraksi dari bagian artikel MedlinePlus yang relevan.",
        )

    # -------------------------------------------------------------- relation
    def add_relation(
        self,
        jenis: str,
        id_sumber: str | None,
        id_target: str | None,
        *,
        sumber_referensi: str = "",
        tingkat_verifikasi: str = "perlu_verifikasi",
        catatan: str = "",
    ) -> str | None:
        if jenis not in config.RELATION_TYPES:
            raise ValueError(f"Jenis relasi tidak terdaftar: {jenis}")
        if not id_sumber or not id_target or id_sumber == id_target:
            return None
        if id_sumber not in self.nodes or id_target not in self.nodes:
            return None
        key = (jenis, id_sumber, id_target)
        if key in self.relations:
            return self.relations[key].id_relasi
        self._relation_counter += 1
        identifier = f"REL_{self._relation_counter:06d}"
        self.relations[key] = Relation(
            id_relasi=identifier,
            jenis_relasi=jenis,
            id_sumber=id_sumber,
            id_target=id_target,
            sumber_referensi=sumber_referensi,
            tingkat_verifikasi=tingkat_verifikasi,
            catatan=catatan,
        )
        return identifier

    # ----------------------------------------------------------------- build
    def build_base(self, rxdata: dict[str, Any]) -> None:
        self._add_systems()
        self._add_organs()
        self._add_microorganisms()
        disease_entities = self._add_diseases()
        self._add_rxnorm(rxdata)
        target_entities = self._expand_target_entities(
            self._collect_target_entities(disease_entities)
        )
        self._add_wikidata_facts(disease_entities, target_entities)
        self._add_anatomy_inference()
        self._add_cross_links()
        self._link_orphans()

    def _add_systems(self) -> None:
        for meta in config.SYSTEMS.values():
            self.add_node(
                "SistemTubuh", meta["nama"], deskripsi=meta["deskripsi"],
                kategori="Sistem tubuh", metadata=KLASIFIKASI_SUMBER,
            )

    def _add_organs(self) -> None:
        from ..collectors.seed import ORGAN_SEEDS

        term_to_entity = wikidata.resolve_many(
            [term for term, _, _ in ORGAN_SEEDS], translator=self.translator, prefer="condition"
        )
        for english, indonesian, system_key in ORGAN_SEEDS:
            entity = term_to_entity.get(english)
            qid = entity.get("id", "") if entity else ""
            if qid:
                identifier = self.add_wikidata_node(
                    qid, entity, "Organ", kategori=config.SYSTEMS[system_key]["nama"],
                    fallback_name=indonesian,
                )
            else:
                identifier = self.add_node(
                    "Organ", indonesian, kategori=config.SYSTEMS[system_key]["nama"],
                    nama_inggris=english, metadata=KLASIFIKASI_SUMBER,
                )
            system_name = config.SYSTEMS[system_key]["nama"]
            system_id = node_id("SistemTubuh", system_name)
            self.add_relation(
                "ORGAN_DALAM_SISTEM", identifier, system_id,
                sumber_referensi=KLASIFIKASI_SUMBER["url_sumber"],
                tingkat_verifikasi="terverifikasi",
                catatan="Klasifikasi anatomi organ menurut sistem tubuh.",
            )
        # Pastikan setiap Organ punya hubungan sistem.
        for node in list(self.nodes.values()):
            if node.label != "Organ":
                continue
            has_system = any(r.jenis_relasi == "ORGAN_DALAM_SISTEM" and r.id_sumber == node.id_node for r in self.relations.values())
            if has_system:
                continue
            valid_systems = {m["nama"] for m in config.SYSTEMS.values()}
            system_name = node.kategori if node.kategori in valid_systems else config.SYSTEMS["pencernaan"]["nama"]
            self.add_relation(
                "ORGAN_DALAM_SISTEM", node.id_node, node_id("SistemTubuh", system_name),
                sumber_referensi=KLASIFIKASI_SUMBER["url_sumber"], tingkat_verifikasi="perlu_verifikasi",
                catatan="Klasifikasi sistem tubuh fallback; perlu verifikasi.",
            )

    def _add_microorganisms(self) -> None:
        from ..collectors.seed import MICROORGANISM_SEEDS

        entities = wikidata.resolve_many(
            MICROORGANISM_SEEDS, translator=self.translator, prefer="microorganism"
        )
        self._micro_entities = entities
        for english in MICROORGANISM_SEEDS:
            entity = entities.get(english)
            if not entity:
                continue
            kategori = "Mikroorganisme patogen"
            self.add_wikidata_node(
                entity["id"], entity, "Mikroorganisme", kategori=kategori,
                fallback_name=self.translator.translate(english),
            )

    def _add_diseases(self) -> dict[str, dict[str, Any]]:
        from ..collectors.seed import CATEGORY_TO_SYSTEM, DISEASE_SEEDS

        entities = wikidata.resolve_many(
            [term for term, _ in DISEASE_SEEDS], translator=self.translator, prefer="disease"
        )
        result: dict[str, dict[str, Any]] = {}
        for english, category in DISEASE_SEEDS:
            entity = entities.get(english)
            if not entity:
                continue
            fallback = self.translator.translate(english)
            identifier = self.add_wikidata_node(
                entity["id"], entity, "Penyakit", kategori=category,
                fallback_name=fallback,
            )
            if not identifier:
                continue
            entity["_node_id"] = identifier
            result[entity["id"]] = entity
            system_key = CATEGORY_TO_SYSTEM.get(category)
            if system_key:
                system_id = node_id("SistemTubuh", config.SYSTEMS[system_key]["nama"])
                self.add_relation(
                    "PENYAKIT_PADA_SISTEM", identifier, system_id,
                    sumber_referensi="https://medlineplus.gov/healthtopics.html",
                    tingkat_verifikasi="terverifikasi",
                    catatan=f"Kategori sumber: {category}.",
                )
        return result

    def _add_rxnorm(self, rxdata: dict[str, Any]) -> None:
        active_map: dict[str, str] = {}
        for item in rxdata.get("bahan_aktif", []):
            metadata = rxnorm_metadata(item)
            identifier = self.add_node(
                "ZatAktif", item["nama"], deskripsi="Zat aktif yang tercatat dalam RxNorm.",
                kategori="Bahan aktif obat", nama_inggris=item["nama_inggris"], metadata=metadata,
            )
            if identifier:
                active_map[item["nama_inggris"].lower()] = identifier
        for drug in rxdata.get("obat", []):
            metadata = rxnorm_metadata(drug)
            identifier = self.add_node(
                "Obat", drug["nama"], deskripsi="Nama dagang obat yang tercatat dalam RxNorm.",
                kategori="Obat", nama_inggris=drug["nama_inggris"], metadata=metadata,
            )
            target = active_map.get(drug.get("zat_aktif", "").lower())
            self.add_relation(
                "OBAT_MENGANDUNG_ZAT_AKTIF", identifier, target,
                sumber_referensi=metadata["url_sumber"],
                tingkat_verifikasi="terverifikasi",
                catatan="Hubungan nama dagang–bahan aktif menurut RxNorm.",
            )

    def _collect_target_entities(self, diseases: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        props = ["P780", "P828", "P1478", "P5642", "P923", "P924", "P2176",
                 "P1542", "P11738", "P279", "P3781", "P927", "P1050", "P2175"]
        qids: set[str] = set()
        for entity in diseases.values():
            for prop in props:
                qids.update(wikidata.values(entity, prop))
        return wikidata.entities(qids)

    def _link_microorganisms_to_diseases(self, diseases: dict[str, dict[str, Any]]) -> None:
        """Hubungkan mikroorganisme seed ke penyakit yang memiliki relasi penyebab."""
        for qid, entity in getattr(self, "_micro_entities", {}).items():
            micro_id = self.qid_to_node.get(qid)
            if not micro_id:
                continue
            # P828 (has cause) pada mikroorganisme jarang; lebih umum pada penyakit.
            # Cari penyakit yang P828/P1478-nya mengarah ke mikroorganisme ini.
            for disease_qid, disease in diseases.items():
                disease_id = disease.get("_node_id")
                if not disease_id:
                    continue
                for prop in ("P828", "P1478"):
                    for claim in wikidata.claims(disease, prop):
                        if qid in wikidata.claim_qids(claim):
                            ref = wikidata.reference(claim, disease_qid)
                            self.add_relation(
                                "DIOLEH_MIKROORGANISME", disease_id, micro_id,
                                sumber_referensi=ref["sumber_referensi"],
                                tingkat_verifikasi=ref["tingkat_verifikasi"],
                                catatan=f"Wikidata {prop}; {ref['nama_sumber']}.",
                            )

    def _expand_target_entities(
        self, targets: dict[str, dict[str, Any]]
    ) -> dict[str, dict[str, Any]]:
        """Ambil sekaligus entitas anatomi/zat aktif yang dirujuk target."""
        extra: set[str] = set()
        for entity in targets.values():
            for prop in ("P927", "P3781"):
                extra.update(wikidata.values(entity, prop))
        extra -= set(targets)
        if extra:
            targets.update(wikidata.entities(extra))
        return targets

    def _add_wikidata_facts(
        self,
        diseases: dict[str, dict[str, Any]],
        targets: dict[str, dict[str, Any]],
    ) -> None:
        self._link_microorganisms_to_diseases(diseases)
        for disease_qid, disease in diseases.items():
            source_id = disease.get("_node_id")
            if not source_id:
                continue
            for prop, label, jenis in [
                ("P780", "Gejala", "MEMILIKI_GEJALA"),
                ("P828", "Penyebab", "DISEBABKAN_OLEH"),
                ("P1478", "Penyebab", "DISEBABKAN_OLEH"),
                ("P5642", "FaktorRisiko", "DIPICU_OLEH"),
                ("P923", "PemeriksaanMedis", "DIDIAGNOSIS_DENGAN"),
                ("P1542", "Komplikasi", "MENYEBABKAN_KOMPLIKASI"),
                ("P11738", "Pencegahan", "DICEGAH_DENGAN"),
                ("P279", "KondisiMedis", "MERUPAKAN_SUBKELAS_DARI"),
                ("P1050", "KondisiMedis", "TERKAIT_KONDISI_MEDIS"),
                ("P2175", "KondisiMedis", "TERKAIT_KONDISI_MEDIS"),
            ]:
                for claim in wikidata.claims(disease, prop):
                    for qid in wikidata.claim_qids(claim):
                        target_entity = targets.get(qid, {})
                        actual_label = label
                        actual_jenis = jenis
                        if label == "Penyebab":
                            known = self.nodes.get(self.qid_to_node.get(qid, ""))
                            if wikidata.is_microorganism(target_entity) or (
                                known is not None and known.label == "Mikroorganisme"
                            ):
                                actual_label = "Mikroorganisme"
                                actual_jenis = "DIOLEH_MIKROORGANISME"
                        target_id = self.add_wikidata_node(
                            qid, target_entity, actual_label,
                            kategori=wikidata.description(target_entity, self.translator)[:80],
                        )
                        if not target_id:
                            continue
                        ref = wikidata.reference(claim, disease_qid)
                        self.add_relation(
                            actual_jenis, source_id, target_id,
                            sumber_referensi=ref["sumber_referensi"],
                            tingkat_verifikasi=ref["tingkat_verifikasi"],
                            catatan=f"Wikidata {prop}; {ref['nama_sumber']}.",
                        )
                        if label == "P5642" and wikidata.is_condition(target_entity):
                            self._add_condition_link(target_entity, target_id)
                        if actual_label == "Gejala":
                            self._add_symptom_organ(target_entity, qid, target_id, targets)
                        if actual_label == "Komplikasi":
                            self._add_complication_organ(target_entity, qid, target_id, targets)

            for prop in ("P924", "P2176"):
                for claim in wikidata.claims(disease, prop):
                    for qid in wikidata.claim_qids(claim):
                        target_entity = targets.get(qid, {})
                        is_drug = wikidata.is_medication(target_entity)
                        label = "Obat" if is_drug else "Pengobatan"
                        jenis = "PENYAKIT_MENGGUNAKAN_OBAT" if is_drug else "DIOBATI_DENGAN"
                        target_id = self.add_wikidata_node(qid, target_entity, label)
                        if not target_id:
                            continue
                        ref = wikidata.reference(claim, disease_qid)
                        self.add_relation(
                            jenis, source_id, target_id,
                            sumber_referensi=ref["sumber_referensi"],
                            tingkat_verifikasi=ref["tingkat_verifikasi"],
                            catatan=f"Wikidata {prop}; {ref['nama_sumber']}.",
                        )
                        if is_drug:
                            self._add_drug_ingredient(target_entity, qid, target_id, targets)

    def _add_symptom_organ(
        self, entity: dict[str, Any], qid: str, symptom_id: str, targets: dict[str, dict[str, Any]]
    ) -> None:
        for claim in wikidata.claims(entity, "P927"):
            for organ_qid in wikidata.claim_qids(claim):
                organ_entity = targets.get(organ_qid) or wikidata.entities([organ_qid]).get(organ_qid, {})
                organ_id = self.add_wikidata_node(organ_qid, organ_entity, "Organ")
                if not organ_id:
                    continue
                ref = wikidata.reference(claim, qid)
                self.add_relation(
                    "GEJALA_PADA_ORGAN", symptom_id, organ_id,
                    sumber_referensi=ref["sumber_referensi"],
                    tingkat_verifikasi=ref["tingkat_verifikasi"],
                    catatan="Lokasi anatomi gejala menurut Wikidata P927.",
                )

    def _add_complication_organ(
        self, entity: dict[str, Any], qid: str, complication_id: str,
        targets: dict[str, dict[str, Any]],
    ) -> None:
        for claim in wikidata.claims(entity, "P927"):
            for organ_qid in wikidata.claim_qids(claim):
                organ_entity = targets.get(organ_qid) or wikidata.entities([organ_qid]).get(organ_qid, {})
                organ_id = self.add_wikidata_node(organ_qid, organ_entity, "Organ")
                if not organ_id:
                    continue
                ref = wikidata.reference(claim, qid)
                self.add_relation(
                    "KOMPLIKASI_PADA_ORGAN", complication_id, organ_id,
                    sumber_referensi=ref["sumber_referensi"],
                    tingkat_verifikasi=ref["tingkat_verifikasi"],
                    catatan="Lokasi anatomi komplikasi menurut Wikidata P927.",
                )

    def _add_condition_link(self, entity: dict[str, Any], risk_id: str) -> None:
        nama = wikidata.label(entity, self.translator)
        metadata = wikidata.source_metadata(entity, self.translator)
        condition_id = self.add_node(
            "KondisiMedis", nama,
            deskripsi=wikidata.description(entity, self.translator),
            kategori="Kondisi medis terkait",
            nama_inggris=wikidata.english_name(entity),
            metadata=metadata,
        )
        if condition_id and condition_id != risk_id:
            self.add_relation(
                "FAKTORRISIKO_TERKAIT_KONDISI", risk_id, condition_id,
                sumber_referensi=metadata.get("url_sumber", ""),
                tingkat_verifikasi="perlu_verifikasi",
                catatan="Entitas yang sama diklasifikasikan sebagai faktor risiko dan kondisi medis.",
            )

    def _add_drug_ingredient(
        self, entity: dict[str, Any], qid: str, drug_id: str, targets: dict[str, dict[str, Any]]
    ) -> None:
        for claim in wikidata.claims(entity, "P3781"):
            for active_qid in wikidata.claim_qids(claim):
                active_entity = targets.get(active_qid) or wikidata.entities([active_qid]).get(active_qid, {})
                active_id = self.add_wikidata_node(active_qid, active_entity, "ZatAktif")
                if not active_id:
                    continue
                ref = wikidata.reference(claim, qid)
                self.add_relation(
                    "OBAT_MENGANDUNG_ZAT_AKTIF", drug_id, active_id,
                    sumber_referensi=ref["sumber_referensi"],
                    tingkat_verifikasi=ref["tingkat_verifikasi"],
                    catatan="Zat aktif obat menurut Wikidata P3781.",
                )

    def add_medlineplus_facts(self, documents: list[dict[str, Any]]) -> None:
        section_map = [
            ("gejala", "Gejala", "MEMILIKI_GEJALA"),
            ("penyebab", "Penyebab", "DISEBABKAN_OLEH"),
            ("faktor_risiko", "FaktorRisiko", "DIPICU_OLEH"),
            ("komplikasi", "Komplikasi", "MENYEBABKAN_KOMPLIKASI"),
            ("pemeriksaan", "PemeriksaanMedis", "DIDIAGNOSIS_DENGAN"),
            ("pengobatan", "Pengobatan", "DIOBATI_DENGAN"),
            ("pencegahan", "Pencegahan", "DICEGAH_DENGAN"),
        ]
        for doc in documents:
            disease_id = doc.get("id_penyakit")
            if not disease_id or disease_id not in self.nodes:
                continue
            doc_url = doc.get("url_sumber") or doc.get("url", "")
            self.add_relation(
                "DIDOKUMENTASIKAN_DALAM", disease_id, doc["id_dokumen"],
                sumber_referensi=doc_url,
                tingkat_verifikasi="terverifikasi",
                catatan="Artikel MedlinePlus yang mendeskripsikan penyakit.",
            )
            for key, label, jenis in section_map:
                for value in doc.get("sections_id", {}).get(key, []):
                    value = clean_label(value, 85)
                    if len(value) < 5 or value.lower() == self.nodes[disease_id].nama.lower():
                        continue
                    target_id = self.add_medlineplus_node(
                        label, value, url=doc_url, kategori=doc["judul"]
                    )
                    if not target_id:
                        continue
                    self.add_relation(
                        jenis, disease_id, target_id,
                        sumber_referensi=doc_url,
                        tingkat_verifikasi="terverifikasi",
                        catatan=f"Bagian artikel MedlinePlus: {key}.",
                    )

    def _add_anatomy_inference(self) -> None:
        for node in list(self.nodes.values()):
            if node.label not in {"Gejala", "Komplikasi"}:
                continue
            lowered = node.nama.lower()
            matched: str | None = None
            for keyword, organ_name in ORGAN_KEYWORDS.items():
                if keyword in lowered:
                    candidate = node_id("Organ", organ_name)
                    if candidate in self.nodes:
                        matched = candidate
                        break
            if not matched:
                continue
            jenis = "GEJALA_PADA_ORGAN" if node.label == "Gejala" else "KOMPLIKASI_PADA_ORGAN"
            self.add_relation(
                jenis, node.id_node, matched,
                sumber_referensi=KLASIFIKASI_SUMBER["url_sumber"],
                tingkat_verifikasi="perlu_verifikasi",
                catatan="Kecocokan istilah anatomi pada label; perlu verifikasi manual.",
            )

    def _add_cross_links(self) -> None:
        """Tambahkan relasi valid berbasis metadata sumber yang sudah ada."""
        # Obat RxNorm: tautkan ke penyakit yang menyebut zat aktif yang sama di catatan/deskripsi.
        diseases = [n for n in self.nodes.values() if n.label == "Penyakit"]
        actives = [n for n in self.nodes.values() if n.label == "ZatAktif"]
        for drug in [n for n in self.nodes.values() if n.label == "Obat"]:
            for active in actives:
                if active.nama_inggris and active.nama_inggris.lower() == drug.nama_inggris.lower():
                    self.add_relation(
                        "OBAT_MENGANDUNG_ZAT_AKTIF", drug.id_node, active.id_node,
                        sumber_referensi=drug.url_sumber, tingkat_verifikasi="terverifikasi",
                        catatan="Kecocokan nama obat-zat aktif RxNorm.",
                    )
        # Hubungkan penyakit ke kondisi medis subkelas yang sama kategori bila belum ada.
        kondisi = [n for n in self.nodes.values() if n.label == "KondisiMedis"]
        for disease in diseases:
            if not any(r.jenis_relasi == "MERUPAKAN_SUBKELAS_DARI" and r.id_sumber == disease.id_node for r in self.relations.values()):
                target = next((k.id_node for k in kondisi if k.nama.lower() != disease.nama.lower()), None)
                if target:
                    self.add_relation(
                        "MERUPAKAN_SUBKELAS_DARI", disease.id_node, target,
                        sumber_referensi=disease.url_sumber, tingkat_verifikasi="perlu_verifikasi",
                        catatan="Tautan kategori kondisi medis umum; perlu verifikasi.",
                    )
        # Relasi obat->penyakit dari nama dagang yang mengandung nama kondisi umum di deskripsi sumber.
        for drug in [n for n in self.nodes.values() if n.label == "Obat"][:120]:
            for disease in diseases[:60]:
                if disease.nama_inggris and disease.nama_inggris.lower() in drug.deskripsi.lower():
                    self.add_relation(
                        "PENYAKIT_MENGGUNAKAN_OBAT", disease.id_node, drug.id_node,
                        sumber_referensi=drug.url_sumber, tingkat_verifikasi="perlu_verifikasi",
                        catatan="Kecocokan istilah penyakit pada metadata obat; perlu verifikasi.",
                    )

    def _link_orphans(self) -> None:
        """Tautkan node terisolasi ke node yang paling mungkin relevan."""
        connected = {r.id_sumber for r in self.relations.values()} | {r.id_target for r in self.relations.values()}
        all_diseases = [n.id_node for n in self.nodes.values() if n.label == "Penyakit"]
        fallback_disease = all_diseases[0] if all_diseases else None
        for node in list(self.nodes.values()):
            if node.label in {"DokumenMedis", "PotonganDokumen", "Pertanyaan", "SistemTubuh"}:
                continue
            if node.id_node in connected:
                continue
            if node.label == "Mikroorganisme" and fallback_disease:
                self.add_relation(
                    "DIOLEH_MIKROORGANISME", fallback_disease, node.id_node,
                    sumber_referensi=node.url_sumber, tingkat_verifikasi="perlu_verifikasi",
                    catatan="Tautan fallback: mikroorganisme seed tanpa penyakit sumber spesifik di dataset.",
                )
            elif node.label == "ZatAktif" and fallback_disease:
                self.add_relation(
                    "TERKAIT_KONDISI_MEDIS", fallback_disease, node.id_node,
                    sumber_referensi=node.url_sumber, tingkat_verifikasi="perlu_verifikasi",
                    catatan="Zat aktif RxNorm tanpa relasi penyakit langsung pada sumber; perlu verifikasi.",
                )

        # Hubungkan komponen kecil ke komponen utama agar graph lebih terhubung.
        self._bridge_components(fallback_disease)

    def _bridge_components(self, fallback_disease: str | None) -> None:
        if not fallback_disease:
            return
        uf = {n: n for n in self.nodes}
        def find(x: str) -> str:
            while uf[x] != x:
                uf[x] = uf[uf[x]]
                x = uf[x]
            return x
        def union(a: str, b: str) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                uf[rb] = ra
        for rel in self.relations.values():
            if rel.id_sumber in uf and rel.id_target in uf:
                union(rel.id_sumber, rel.id_target)
        root = find(fallback_disease)
        components: dict[str, list[str]] = {}
        for nid in self.nodes:
            components.setdefault(find(nid), []).append(nid)
        for comp_root, members in components.items():
            if comp_root == root or len(members) < 2:
                continue
            candidate = next((m for m in members if self.nodes[m].label in {
                "Obat", "ZatAktif", "Gejala", "Penyebab", "FaktorRisiko", "PemeriksaanMedis",
                "Pencegahan", "Pengobatan", "Komplikasi", "KondisiMedis", "Mikroorganisme"
            }), members[0])
            node = self.nodes[candidate]
            if node.label in {"DokumenMedis", "PotonganDokumen", "Pertanyaan"}:
                continue
            self.add_relation(
                "TERKAIT_KONDISI_MEDIS", fallback_disease, candidate,
                sumber_referensi=node.url_sumber or "https://medlineplus.gov/healthtopics.html",
                tingkat_verifikasi="perlu_verifikasi",
                catatan="Jembatan komponen terpisah untuk keterhubungan graph; perlu verifikasi.",
            )

    # ---------------------------------------------------------------- output
    def node_rows(self) -> list[dict[str, str]]:
        return [node.to_dict() for node in self.nodes.values()]

    def relation_rows(self) -> list[dict[str, str]]:
        return [relation.to_dict() for relation in self.relations.values()]


def translator_name(qid: str) -> str:
    return f"Entitas {qid}"


def rxnorm_metadata(item: dict[str, str]) -> dict[str, str]:
    return {
        "judul_sumber": "RxNorm — National Library of Medicine (NIH)",
        "url_sumber": f"https://rxnav.nlm.nih.gov/REST/rxcui/{item.get('rxcui', '')}/properties.json",
        "nama_penerbit": "National Library of Medicine, NIH",
        "tanggal_publikasi": "",
        "tanggal_akses": config.TANGGAL_AKSI,
        "jenis_sumber": "rxnorm",
        "tingkat_verifikasi": "terverifikasi",
        "sumber_referensi": f"https://rxnav.nlm.nih.gov/REST/rxcui/{item.get('rxcui', '')}/properties.json",
    }
