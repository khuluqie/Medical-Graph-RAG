"""Pengumpul data obat dan zat aktif dari RxNorm (NLM, NIH)."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from ..config import RAW
from ..utils.http import CachedHTTP
from ..utils.text import Translator, normalize

BASE = "https://rxnav.nlm.nih.gov/REST"
_http = CachedHTTP("rxnorm", delay=0.05, retries=2)
CHECKPOINT = RAW / "rxnorm_collected.json"


def resolve_ingredient(name: str) -> dict[str, Any] | None:
    data = _http.get_json(f"{BASE}/rxcui.json", params={"name": name})
    ids = data.get("idGroup", {}).get("rxnormId", [])
    if not ids:
        return None
    rxcui = ids[0]
    props = _http.get_json(f"{BASE}/rxcui/{rxcui}/properties.json")
    prop = props.get("rxcuiElement", {}).get("properties", {})
    return {
        "rxcui": rxcui,
        "nama_inggris": prop.get("name") or name,
        "tty": prop.get("tty", ""),
    }


def brand_names(rxcui: str, limit: int = 3) -> list[dict[str, str]]:
    data = _http.get_json(f"{BASE}/rxcui/{rxcui}/related.json", params={"tty": "BN"})
    groups = data.get("relatedGroup", {}).get("conceptGroup", [])
    brands: list[dict[str, str]] = []
    for group in groups:
        for concept in group.get("conceptProperties", []):
            if concept.get("suppress") == "Y":
                continue
            name = normalize(concept.get("name", ""))
            if name and name not in {b["nama_inggris"] for b in brands}:
                brands.append({"nama_inggris": name, "rxcui": concept.get("rxcui", "")})
            if len(brands) >= limit:
                return brands
    return brands


def _process_term(
    term: str, translator: Translator, brands_per_ingredient: int
) -> tuple[dict[str, Any], list[dict[str, str]]] | None:
    try:
        info = resolve_ingredient(term)
    except Exception:
        return None
    if not info:
        return None
    info = dict(info)
    info["nama"] = translator.translate(info["nama_inggris"])
    try:
        brands = brand_names(info["rxcui"], limit=brands_per_ingredient)
    except Exception:
        brands = []
    for brand in brands:
        brand["nama"] = translator.translate(brand["nama_inggris"])
        brand["zat_aktif"] = info["nama_inggris"]
    return info, brands


def _save(ingredients: list[dict[str, Any]], medicines: list[dict[str, Any]]) -> None:
    CHECKPOINT.write_text(
        json.dumps({"bahan_aktif": ingredients, "obat": medicines}, ensure_ascii=False),
        encoding="utf-8",
    )


def collect(
    ingredient_terms: list[str],
    translator: Translator,
    brands_per_ingredient: int = 2,
    workers: int = 6,
) -> dict[str, Any]:
    ingredients: list[dict[str, Any]] = []
    medicines: list[dict[str, Any]] = []
    seen_medicines: set[str] = set()
    if CHECKPOINT.exists():
        saved = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        ingredients = saved.get("bahan_aktif", [])
        medicines = saved.get("obat", [])
        seen_medicines = {item["nama_inggris"].lower() for item in medicines}
        done = {item.get("nama_inggris", "").lower() for item in ingredients}
    else:
        done = set()

    remaining = [term for term in dict.fromkeys(ingredient_terms) if term.lower() not in done]
    if remaining:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(_process_term, term, translator, brands_per_ingredient): term
                for term in remaining
            }
            completed = 0
            for future in as_completed(futures):
                completed += 1
                try:
                    result = future.result()
                except Exception:
                    result = None
                if result:
                    info, brands = result
                    ingredients.append(info)
                    for brand in brands:
                        key = brand["nama_inggris"].lower()
                        if key in seen_medicines:
                            continue
                        seen_medicines.add(key)
                        medicines.append(brand)
                if completed % 10 == 0:
                    _save(ingredients, medicines)
                    print(
                        f"[rxnorm] {completed}/{len(remaining)} zat aktif baru selesai "
                        f"(total {len(ingredients)}).",
                        flush=True,
                    )
    _save(ingredients, medicines)
    return {"bahan_aktif": ingredients, "obat": medicines}
