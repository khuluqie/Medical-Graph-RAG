"""Rakit collected.json dari cache tanpa permintaan jaringan tambahan."""

from __future__ import annotations

import json

from src import config
from src.collectors import medlineplus
from src.collectors.seed import DISEASE_SEEDS, INGREDIENT_SEEDS
from src.utils.text import Translator

OUT = config.RAW / "collected.json"
CHECKPOINT = config.RAW / "rxnorm_collected.json"


def main() -> None:
    if CHECKPOINT.exists():
        rxdata = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
    else:
        rxdata = {"bahan_aktif": [], "obat": []}
    print(f"[assemble] rxnorm: {len(rxdata['bahan_aktif'])} zat aktif, {len(rxdata['obat'])} obat")

    translator = Translator()
    topics = medlineplus.topic_index()
    selected = medlineplus.select_topics(
        topics, [term for term, _ in DISEASE_SEEDS], config.DOCUMENT_LIMIT
    )
    documents: list[dict] = []
    for index, topic in enumerate(selected, start=1):
        try:
            documents.append(medlineplus.parse_topic(topic["url"], translator))
        except Exception as exc:
            print(f"[assemble] lewati {topic['url']}: {exc}")
        if index % 40 == 0:
            print(f"[assemble] {index}/{len(selected)} dokumen", flush=True)

    payload = {
        "dokumen": documents,
        "rxnorm": rxdata,
        "statistik": {
            "topik_tersedia": len(topics),
            "dokumen_diambil": len(documents),
            "bahan_aktif_rxnorm": len(rxdata["bahan_aktif"]),
            "obat_rxnorm": len(rxdata["obat"]),
            "entri_terjemahan": len(list((config.RAW / "translations").glob("*.json"))),
            "catatan": "Dirakit ulang dari cache disk; tidak ada fakta baru.",
        },
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"[assemble] selesai: {len(documents)} dokumen → {OUT}")


if __name__ == "__main__":
    main()
