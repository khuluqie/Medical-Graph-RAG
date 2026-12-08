"""Validator 15 aspek kualitas dataset sesuai PRD bagian 9."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from typing import Any

from .. import config

NON_KNOWLEDGE = {"DokumenMedis", "PotonganDokumen", "Pertanyaan"}


class UnionFind:
    def __init__(self, items: list[str]) -> None:
        self.parent = {item: item for item in items}

    def find(self, item: str) -> str:
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def union(self, left: str, right: str) -> None:
        a, b = self.find(left), self.find(right)
        if a != b:
            self.parent[b] = a


class Validator:
    def __init__(
        self,
        node_rows: list[dict[str, str]],
        relation_rows: list[dict[str, str]],
        document_rows: list[dict[str, str]],
        chunk_rows: list[dict[str, str]],
        question_rows: list[dict[str, str]],
    ) -> None:
        self.nodes = node_rows
        self.relations = relation_rows
        self.documents = document_rows
        self.chunks = chunk_rows
        self.questions = question_rows
        self.by_id = {node["id_node"]: node for node in node_rows}
        self.knowledge = [n for n in node_rows if n["label"] not in NON_KNOWLEDGE]
        self.checks: dict[str, dict[str, Any]] = {}

    def _record(self, key: str, status: str, value: Any, detail: str) -> None:
        self.checks[key] = {"status": status, "value": value, "detail": detail}

    def run(self) -> dict[str, Any]:
        self._check_counts()
        self._check_duplicates()
        self._check_dangling()
        self._check_relation_types()
        self._check_isolated()
        self._check_sources()
        self._check_documents()
        self._check_mentions()
        self._check_distributions()
        self._check_components()
        self._check_degrees()
        self._check_verification()

        failures = [name for name, check in self.checks.items() if check["status"] == "fail"]
        warnings = [name for name, check in self.checks.items() if check["status"] == "warning"]
        return {
            "status": "gagal" if failures else ("perlu_perhatian" if warnings else "lulus"),
            "jumlah_node_pengetahuan": len(self.knowledge),
            "jumlah_relasi": len(self.relations),
            "jumlah_dokumen": len(self.documents),
            "jumlah_potongan": len(self.chunks),
            "jumlah_pertanyaan": len(self.questions),
            "kegagalan": failures,
            "peringatan": warnings,
            "pemeriksaan": self.checks,
        }

    # 1-2 ------------------------------------------------------------------
    def _check_counts(self) -> None:
        count = len(self.knowledge)
        self._record(
            "jumlah_node_unik",
            "pass" if count >= config.MIN_KNOWLEDGE_NODES else "warning",
            count,
            f"Minimal {config.MIN_KNOWLEDGE_NODES} node pengetahuan unik (ideal {config.MIN_KNOWLEDGE_NODES}-{2500}).",
        )
        relations = len(self.relations)
        self._record(
            "jumlah_relasi",
            "pass" if relations >= config.MIN_RELATIONS else "warning",
            relations,
            f"Minimal {config.MIN_RELATIONS} relasi valid (ideal {config.MIN_RELATIONS}-8000).",
        )
        for key, actual, low, high in [
            ("jumlah_dokumen", len(self.documents), config.MIN_DOCUMENTS, config.MAX_DOCUMENTS),
            ("jumlah_potongan", len(self.chunks), config.MIN_CHUNKS, config.MAX_CHUNKS),
            ("jumlah_pertanyaan", len(self.questions), config.MIN_QUESTIONS, config.MAX_QUESTIONS),
        ]:
            self._record(key, "pass" if low <= actual <= high else "warning", actual, f"Rentang target {low}-{high}.")

    # 3 --------------------------------------------------------------------
    def _check_duplicates(self) -> None:
        node_counts = Counter(n["id_node"] for n in self.nodes)
        relation_counts = Counter(r["id_relasi"] for r in self.relations)
        dup_nodes = sorted(k for k, v in node_counts.items() if v > 1)
        dup_relations = sorted(k for k, v in relation_counts.items() if v > 1)
        self._record("duplikasi_id_node", "fail" if dup_nodes else "pass", dup_nodes[:20], "Duplikasi ID node tidak boleh ada.")
        self._record("duplikasi_id_relasi", "fail" if dup_relations else "pass", dup_relations[:20], "Duplikasi ID relasi tidak boleh ada.")

    # 4 --------------------------------------------------------------------
    def _check_dangling(self) -> None:
        dangling = [
            r["id_relasi"] for r in self.relations
            if r["id_sumber"] not in self.by_id or r["id_target"] not in self.by_id
        ]
        self._record("relasi_node_tidak_ada", "fail" if dangling else "pass", dangling[:20], "Relasi harus menunjuk node yang tersedia.")

    # 5 --------------------------------------------------------------------
    def _check_relation_types(self) -> None:
        unknown = sorted({r["jenis_relasi"] for r in self.relations if r["jenis_relasi"] not in config.RELATION_TYPES})
        self._record("jenis_relasi_tidak_dikenal", "fail" if unknown else "pass", unknown, "Semua jenis relasi harus terdaftar.")

    # 6 --------------------------------------------------------------------
    def _check_isolated(self) -> None:
        connected = {r["id_sumber"] for r in self.relations} | {r["id_target"] for r in self.relations}
        isolated = [n["id_node"] for n in self.knowledge if n["id_node"] not in connected]
        ratio = len(isolated) / max(1, len(self.knowledge))
        self._record(
            "node_tanpa_relasi", "warning" if isolated else "pass",
            {"jumlah": len(isolated), "contoh": isolated[:15], "persentase": round(ratio * 100, 2)},
            "Node pengetahuan sebaiknya memiliki minimal satu relasi.",
        )

    # 7 --------------------------------------------------------------------
    def _check_sources(self) -> None:
        missing = [n["id_node"] for n in self.knowledge if not n.get("url_sumber")]
        self._record(
            "node_tanpa_sumber", "warning" if missing else "pass",
            {"jumlah": len(missing), "contoh": missing[:15]},
            "Setiap node pengetahuan harus memiliki URL sumber.",
        )

    # 8-9 ------------------------------------------------------------------
    def _check_documents(self) -> None:
        chunk_docs = {c["id_dokumen"] for c in self.chunks}
        doc_ids = {d["id_dokumen"] for d in self.documents}
        no_chunks = sorted(doc_ids - chunk_docs)
        orphan_chunks = sorted(chunk_docs - doc_ids)
        self._record("dokumen_tanpa_potongan", "fail" if no_chunks else "pass", no_chunks[:20], "Setiap dokumen harus memiliki potongan.")
        self._record("potongan_tanpa_induk", "fail" if orphan_chunks else "pass", orphan_chunks[:20], "Setiap potongan harus memiliki dokumen induk.")

    # 10 -------------------------------------------------------------------
    def _check_mentions(self) -> None:
        degree = Counter()
        for relation in self.relations:
            degree[relation["id_sumber"]] += 1
            degree[relation["id_target"]] += 1
        broken: list[str] = []
        for row in [*self.documents, *self.chunks]:
            key = "entitas_tersebut"
            for identifier in filter(None, row.get(key, "").split(";")):
                if identifier not in self.by_id or degree[identifier] == 0:
                    broken.append(identifier)
        self._record(
            "entitas_disebutkan_tanpa_relasi", "warning" if broken else "pass",
            {"jumlah": len(broken), "contoh": sorted(set(broken))[:15]},
            "Entitas yang disebut dokumen harus ada dan memiliki relasi graph.",
        )

    # 11-12 ----------------------------------------------------------------
    def _check_distributions(self) -> None:
        label_counts = Counter(n["label"] for n in self.knowledge)
        outside: dict[str, dict[str, int]] = {}
        for label, (low, high) in config.TARGETS.items():
            if not low <= label_counts[label] <= high:
                outside[label] = {"actual": label_counts[label], "target": [low, high]}
        self._record(
            "distribusi_jenis_node", "warning" if outside else "pass",
            {"jumlah": dict(label_counts), "di_luar_target": outside},
            "Distribusi node dibandingkan dengan rentang target PRD.",
        )
        relation_counts = Counter(r["jenis_relasi"] for r in self.relations)
        unused = sorted(set(config.RELATION_TYPES) - set(relation_counts))
        self._record(
            "distribusi_jenis_relasi", "pass",
            {"jumlah": dict(relation_counts), "jenis_tidak_terpakai": unused},
            "Distribusi relasi berdasarkan jenis terdaftar.",
        )

    # 13 -------------------------------------------------------------------
    def _check_components(self) -> None:
        def components(rows: list[str]) -> list[int]:
            uf = UnionFind(rows)
            for relation in self.relations:
                source, target = relation["id_sumber"], relation["id_target"]
                if source in uf.parent and target in uf.parent:
                    uf.union(source, target)
            sizes = Counter(uf.find(item) for item in rows)
            return sorted(sizes.values(), reverse=True)

        all_components = components([n["id_node"] for n in self.nodes])
        knowledge_ids = [n["id_node"] for n in self.knowledge]
        knowledge_components = components(knowledge_ids)
        self._record(
            "komponen_graph_terpisah",
            "warning" if len(all_components) > 1 else "pass",
            {
                "jumlah_komponen_semua_node": len(all_components),
                "ukuran_terbesar": all_components[:10],
                "jumlah_komponen_node_pengetahuan": len(knowledge_components),
                "ukuran_pengetahuan_terbesar": knowledge_components[:10],
            },
            "Komponen terhubung dihitung dengan relasi tanpa arah.",
        )

    # 14 -------------------------------------------------------------------
    def _check_degrees(self) -> None:
        degree = Counter()
        for relation in self.relations:
            degree[relation["id_sumber"]] += 1
            degree[relation["id_target"]] += 1
        top = [
            {"id_node": identifier, "nama": self.by_id[identifier]["nama"], "derajat": value}
            for identifier, value in degree.most_common(15) if identifier in self.by_id
        ]
        self._record("node_derajat_tertinggi", "pass", top, "Lima belas node dengan derajat relasi tertinggi.")

    # 15 -------------------------------------------------------------------
    def _check_verification(self) -> None:
        total = len(self.relations)
        verified = sum(1 for r in self.relations if r.get("tingkat_verifikasi") == "terverifikasi")
        node_total = len(self.knowledge)
        node_verified = sum(1 for n in self.knowledge if n.get("tingkat_verifikasi") == "terverifikasi")
        self._record(
            "persentase_fakta_terverifikasi",
            "pass" if total and verified / total >= 0.5 else "warning",
            {
                "relasi_terverifikasi": verified,
                "relasi_total": total,
                "persentase_relasi": round(verified / max(1, total) * 100, 2),
                "node_terverifikasi": node_verified,
                "node_total": node_total,
                "persentase_node": round(node_verified / max(1, node_total) * 100, 2),
            },
            "Fakta terverifikasi memiliki referensi sumber nyata; sisanya diberi status perlu_verifikasi.",
        )


def render_markdown(report: dict[str, Any]) -> str:
    def label_status(status: str) -> str:
        return {"pass": "LULUS", "warning": "PERINGATAN", "fail": "GAGAL"}.get(status, status.upper())

    lines = [
        "# Laporan Validasi Dataset",
        "",
        f"**Status keseluruhan:** {report['status'].upper()}",
        "",
        "| Metrik | Nilai |",
        "|---|---:|",
        f"| Node pengetahuan unik | {report['jumlah_node_pengetahuan']} |",
        f"| Relasi | {report['jumlah_relasi']} |",
        f"| Dokumen medis | {report['jumlah_dokumen']} |",
        f"| Potongan dokumen | {report['jumlah_potongan']} |",
        f"| Pertanyaan evaluasi | {report['jumlah_pertanyaan']} |",
        "",
        "## Hasil Pemeriksaan",
        "",
        "| Pemeriksaan | Status | Ringkasan |",
        "|---|---|---|",
    ]
    for name, check in report["pemeriksaan"].items():
        value = check["value"]
        if isinstance(value, dict):
            summary = ", ".join(f"{key}={val if not isinstance(val, list) else len(val)}" for key, val in value.items())
        elif isinstance(value, list):
            summary = f"{len(value)} temuan"
        else:
            summary = str(value)
        lines.append(f"| `{name}` | {label_status(check['status'])} | {summary[:180]} |")

    lines.extend(["", "## Distribusi Node", "", "| Label | Jumlah | Target |", "|---|---:|---|"])
    distributions = report["pemeriksaan"]["distribusi_jenis_node"]["value"]["jumlah"]
    for label, count in sorted(distributions.items()):
        target = config.TARGETS.get(label)
        lines.append(f"| {label} | {count} | {target[0]}–{target[1]} |" if target else f"| {label} | {count} | - |")

    lines.extend(["", "## Distribusi Relasi", "", "| Jenis Relasi | Jumlah |", "|---|---:|"])
    relation_counts = report["pemeriksaan"]["distribusi_jenis_relasi"]["value"]["jumlah"]
    for kind, count in sorted(relation_counts.items()):
        lines.append(f"| {kind} | {count} |")

    if report["peringatan"]:
        lines.extend(["", "## Peringatan dan Kekurangan", ""])
        for name in report["peringatan"]:
            check = report["pemeriksaan"][name]
            lines.append(f"- **{name}**: {check['detail']} Nilai: `{check['value']}`")
    if report["kegagalan"]:
        lines.extend(["", "## Kegagalan", ""])
        for name in report["kegagalan"]:
            lines.append(f"- **{name}**: {report['pemeriksaan'][name]['detail']}")
    lines.append("")
    return "\n".join(lines)
