"""Isi cache Wikidata untuk seluruh seed sebelum tahap build."""

from __future__ import annotations

from src.collectors import wikidata
from src.collectors.seed import DISEASE_SEEDS, MICROORGANISM_SEEDS, ORGAN_SEEDS
from src.utils.text import Translator

PROPS = [
    "P780", "P828", "P1478", "P5642", "P923", "P924", "P2176",
    "P1542", "P11738", "P279", "P3781", "P927", "P1050", "P2175",
]


def main() -> None:
    translator = Translator()
    print("[prewarm] organ ...", flush=True)
    wikidata.resolve_many([term for term, _, _ in ORGAN_SEEDS], translator=translator, prefer="condition")
    print("[prewarm] mikroorganisme ...", flush=True)
    wikidata.resolve_many(MICROORGANISM_SEEDS, translator=translator, prefer="microorganism")
    print("[prewarm] penyakit ...", flush=True)
    diseases = wikidata.resolve_many(
        [term for term, _ in DISEASE_SEEDS], translator=translator, prefer="disease"
    )
    print(f"[prewarm] {len(diseases)} penyakit ter-resolve.", flush=True)
    qids: set[str] = set()
    for entity in diseases.values():
        for prop in PROPS:
            qids.update(wikidata.values(entity, prop))
    print(f"[prewarm] mengambil {len(qids)} entitas target ...", flush=True)
    for start in range(0, len(qids), 200):
        part = list(qids)[start : start + 200]
        wikidata.entities(part)
        print(f"[prewarm] {min(start + 200, len(qids))}/{len(qids)} target.", flush=True)
    print("[prewarm] selesai.", flush=True)


if __name__ == "__main__":
    main()
