"""Pengumpul entitas dan pernyataan dari Wikidata.

Wikidata dipakai karena menyediakan label Bahasa Indonesia, deskripsi, serta
pernyataan dengan referensi yang dapat ditelusuri. Referensi asli tetap dicatat
pada metadata relasi.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Iterable

from ..config import TANGGAL_AKSI
from ..utils.http import CachedHTTP
from ..utils.text import Translator, clean_label, normalize

API = "https://www.wikidata.org/w/api.php"
ENTITY_URL = "https://www.wikidata.org/wiki/"

_http = CachedHTTP("wikidata_api", delay=0.35, retries=8)
# `wbgetentities` dengan banyak QID sering kena 429. Endpoint EntityData
# dilayani CDN Wikimedia dan jauh lebih stabil untuk pengambilan entitas.
_entity_http = CachedHTTP("wikidata_entitydata", delay=0.05, retries=4)

MICROBE_WORDS = re.compile(
    r"\b(bacteri[au]|virus|fungi|fungus|parasite|pathogen|microb|protozo|helminth|mycetes)\b",
    re.IGNORECASE,
)
MEDICATION_WORDS = re.compile(
    r"\b(medication|medicine|pharmaceutical|drug|therapeutic agent|vaccine)\b", re.IGNORECASE
)
DISEASE_WORDS = re.compile(
    r"\b(disease|disorder|condition|infection|syndrome|cancer|malignan|illness|symptom)\b",
    re.IGNORECASE,
)


def search(term: str, *, limit: int = 6, kind: str = "item") -> list[dict[str, Any]]:
    data = _http.get_json(API, params={
        "action": "wbsearchentities",
        "search": term,
        "language": "en",
        "uselang": "id",
        "type": kind,
        "format": "json",
        "limit": limit,
    })
    return data.get("search", [])


def entities(qids: Iterable[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    batch: list[str] = []
    for qid in dict.fromkeys(qids):
        if not re.fullmatch(r"Q\d+", qid):
            continue
        batch.append(qid)
        if len(batch) == 45:
            result.update(_fetch_batch(batch))
            batch = []
    if batch:
        result.update(_fetch_batch(batch))
    return result


def _fetch_one(qid: str) -> tuple[str, dict[str, Any]]:
    url = f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
    try:
        data = _entity_http.get_json(url)
        return qid, data.get("entities", {}).get(qid, {})
    except Exception:
        return qid, {}


def _fetch_batch(batch: list[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(_fetch_one, qid) for qid in batch]
        for future in as_completed(futures):
            qid, entity = future.result()
            if entity:
                result[qid] = entity
    return result


def label(entity: dict[str, Any], translator: Translator | None = None) -> str:
    for lang in ("id", "en", "mul"):
        value = entity.get("labels", {}).get(lang, {}).get("value")
        if value:
            if lang == "id":
                return clean_label(value)
            return clean_label(translator.translate(value)) if translator else clean_label(value)
    return entity.get("id", "entitas")


def description(entity: dict[str, Any], translator: Translator | None = None) -> str:
    for lang in ("id", "en", "mul"):
        value = entity.get("descriptions", {}).get(lang, {}).get("value")
        if value:
            text = clean_label(value, 240)
            return text if lang == "id" else (translator.translate(text) if translator else text)
    return ""


def english_name(entity: dict[str, Any]) -> str:
    return normalize(entity.get("labels", {}).get("en", {}).get("value", ""))


def claims(entity: dict[str, Any], prop: str) -> list[dict[str, Any]]:
    return [c for c in entity.get("claims", {}).get(prop, [])
            if c.get("mainsnak", {}).get("snaktype") == "value" and c.get("rank") != "deprecated"]


def claim_qids(claim: dict[str, Any]) -> list[str]:
    value = claim.get("mainsnak", {}).get("datavalue", {}).get("value", {})
    if isinstance(value, dict) and value.get("entity-type") == "item":
        return [value.get("id")]
    if isinstance(value, dict) and "numeric-id" in value:
        return [f"Q{value['numeric-id']}"]
    return []


def values(entity: dict[str, Any], prop: str) -> list[str]:
    out: list[str] = []
    for claim in claims(entity, prop):
        out.extend(claim_qids(claim))
    return list(dict.fromkeys(out))


def reference(claim: dict[str, Any], item_qid: str) -> dict[str, str]:
    """Ambil referensi pendukung sebuah pernyataan."""
    for ref in claim.get("references", []):
        snaks = ref.get("snaks", {})
        url = None
        name = "Referensi Wikidata"
        for snak in snaks.get("P854", []):
            candidate = snak.get("datavalue", {}).get("value")
            if isinstance(candidate, str) and candidate.startswith("http"):
                url = candidate
                name = "Sumber yang dikutip di Wikidata"
                break
        if url is None:
            for snak in snaks.get("P698", []):
                pmid = snak.get("datavalue", {}).get("value")
                if pmid:
                    url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                    name = "PubMed"
                    break
        if url is None:
            for snak in snaks.get("P248", []):
                stated = snak.get("datavalue", {}).get("value", {})
                qid = stated.get("id") if isinstance(stated, dict) else None
                if qid:
                    url = ENTITY_URL + qid
                    name = f"Sumber tercantum di Wikidata ({qid})"
                    break
        if url:
            return {
                "sumber_referensi": url,
                "nama_sumber": name,
                "tingkat_verifikasi": "terverifikasi",
                "tanggal_publikasi": "",
            }
    return {
        "sumber_referensi": ENTITY_URL + item_qid,
        "nama_sumber": "Wikidata (pernyataan tanpa referensi tambahan)",
        "tingkat_verifikasi": "perlu_verifikasi",
        "tanggal_publikasi": "",
    }


def has_reference(claim: dict[str, Any]) -> bool:
    return bool(claim.get("references"))


def is_microorganism(entity: dict[str, Any]) -> bool:
    text = " ".join([description(entity), english_name(entity)])
    if MICROBE_WORDS.search(text):
        return True
    return bool(set(values(entity, "P31")) & {"Q7239", "Q10893", "Q11424", "Q11220", "Q76428"})


def is_medication(entity: dict[str, Any]) -> bool:
    text = " ".join([description(entity), english_name(entity)])
    if MEDICATION_WORDS.search(text):
        return True
    return "Q12140" in values(entity, "P31")


def is_condition(entity: dict[str, Any]) -> bool:
    text = " ".join([description(entity), english_name(entity)])
    return bool(DISEASE_WORDS.search(text)) or bool(set(values(entity, "P31")) & {"Q12136", "Q169872"})


NEGATIVE_WORDS = re.compile(
    r"\b(journal|scientific article|article|clinical trial|thesis|doctoral|"
    r"rapper|record label|film|novel|book|study|survey|questionnaire|"
    r"chromosome|strain|gene|protein|enzyme| podcast|magazine)\b",
    re.IGNORECASE,
)
RELATION_PROPS = {"P780", "P828", "P1478", "P5642", "P923", "P924", "P2176", "P1542", "P11738"}


def resolve(term: str, *, translator: Translator, prefer: str = "disease") -> dict[str, Any] | None:
    """Pilih QID terbaik untuk sebuah seed dan kembalikan entitas lengkap."""
    hits = search(term, limit=8)
    if not hits:
        return None
    needle = normalize(term).lower()
    candidates = [hit["id"] for hit in hits[:5] if hit.get("id")]
    full = entities(candidates)
    scored: list[tuple[int, dict[str, Any]]] = []
    for hit in hits:
        qid = hit.get("id")
        if not qid:
            continue
        entity = full.get(qid, {})
        score = 0
        label = normalize(hit.get("label", "")).lower()
        desc = normalize(hit.get("description", "")).lower()
        english = english_name(entity).lower()
        if label == needle or english == needle:
            score += 8
        elif needle in label or label in needle or needle in english or english in needle:
            score += 5
        if NEGATIVE_WORDS.search(desc):
            score -= 18
        klass = set(values(entity, "P31") + values(entity, "P279"))
        if desc and DISEASE_WORDS.search(desc):
            score += 12
        if "Q12136" in klass:
            score += 12
        if any(prop in entity.get("claims", {}) for prop in RELATION_PROPS):
            score += 8
        if any(alias.lower() == needle for alias in hit.get("aliases", [])):
            score += 3
        if prefer == "microorganism":
            if MICROBE_WORDS.search(desc):
                score += 14
            if re.search(r"strain|chromosome|gene|protein", desc):
                score -= 10
        if prefer == "medication" and MEDICATION_WORDS.search(desc):
            score += 12
        scored.append((score, hit))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    best = scored[0][1]["id"]
    entity = full.get(best) or entities([best]).get(best)
    if entity:
        entity["_seed_term"] = term
    return entity


def resolve_many(terms: list[str], *, translator: Translator, prefer: str = "disease") -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    unique = list(dict.fromkeys(terms))
    for index, term in enumerate(unique, start=1):
        entity = resolve(term, translator=translator, prefer=prefer)
        if entity:
            result[term] = entity
        if index % 25 == 0 or index == len(unique):
            print(
                f"[wikidata] {index}/{len(unique)} {prefer} ter-resolve ({len(result)} valid).",
                flush=True,
            )
    return result


def source_metadata(entity: dict[str, Any], translator: Translator | None = None) -> dict[str, str]:
    qid = entity.get("id", "")
    return {
        "judul_sumber": f"Wikidata — {label(entity, translator)}",
        "url_sumber": ENTITY_URL + qid,
        "nama_penerbit": "Wikidata",
        "tanggal_publikasi": "",
        "tanggal_akses": TANGGAL_AKSI,
        "jenis_sumber": "wikidata",
        "tingkat_verifikasi": "terverifikasi" if any(
            has_reference(c) for cs in entity.get("claims", {}).values() for c in cs
        ) else "perlu_verifikasi",
    }
