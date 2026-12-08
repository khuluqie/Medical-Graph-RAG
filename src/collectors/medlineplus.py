"""Pengumpul dokumen kesehatan dari MedlinePlus (NIH, NLM)."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..utils.http import CachedHTTP
from ..utils.text import Translator, clean_label, normalize

BASE = "https://medlineplus.gov/"
_http = CachedHTTP("medlineplus", delay=0.18, retries=5)

SECTION_KINDS = {
    "gejala": ("symptom", "sign"),
    "penyebab": ("cause", "why"),
    "faktor_risiko": ("likely", "risk factor"),
    "komplikasi": ("complication",),
    "pemeriksaan": ("diagnos", "test"),
    "pengobatan": ("treatment", "therap", "how is"),
    "pencegahan": ("prevent",),
}

SKIP_TITLES = {
    "medicines", "over-the-counter medicines", "vitamins and supplements",
    "herbal medicine", "statistics", "clinical trials", "journal articles",
}


def topic_index() -> list[dict[str, str]]:
    topics: dict[str, dict[str, str]] = {}
    for letter in "abcdefghijklmnopqrstuvwxyz":
        url = BASE + f"healthtopics_{letter}.html"
        try:
            html = _http.get_text(url)
        except Exception:
            # MedlinePlus menggabungkan huruf X, Y, Z dalam satu halaman.
            if letter in {"x", "y", "z"}:
                try:
                    html = _http.get_text(BASE + "healthtopics_xyz.html")
                except Exception:
                    continue
            else:
                continue
        soup = BeautifulSoup(html, "lxml")
        for anchor in soup.select("a[href]"):
            href = anchor.get("href", "")
            if not re.fullmatch(r"https://medlineplus\.gov/[a-z0-9-]+\.html", href):
                continue
            title = normalize(anchor.get_text(" ", strip=True))
            slug = href.rsplit("/", 1)[-1][:-5]
            if not title or slug in SKIP_TITLES or len(title) < 4:
                continue
            topics.setdefault(slug, {"judul": title, "url": href, "slug": slug})
    return list(topics.values())


def select_topics(topics: list[dict[str, str]], seed_terms: list[str], limit: int) -> list[dict[str, str]]:
    seed_tokens: set[str] = set()
    for term in seed_terms:
        seed_tokens.update(t for t in re.findall(r"[a-z]+", term.lower()) if len(t) > 3)

    def score(topic: dict[str, str]) -> int:
        tokens = set(re.findall(r"[a-z]+", topic["judul"].lower()))
        return len(tokens & seed_tokens)

    ranked = sorted(topics, key=lambda t: (-score(t), t["judul"]))
    chosen = [t for t in ranked if score(t) > 0][:limit]
    if len(chosen) < limit:
        chosen.extend(t for t in ranked if t not in chosen and score(t) == 0)
    return chosen[:limit]


def parse_topic(url: str, translator: Translator) -> dict[str, Any]:
    html = _http.get_text(url)
    soup = BeautifulSoup(html, "lxml")
    summary = soup.select_one("#topic-summary")
    if summary is None:
        raise ValueError(f"Bagian ringkasan tidak ditemukan: {url}")

    title_tag = soup.find("h1")
    title_en = normalize(title_tag.get_text(" ", strip=True)) if title_tag else url.rsplit("/", 1)[-1]
    sections: dict[str, list[str]] = {kind: [] for kind in SECTION_KINDS}
    sections["umum"] = []
    raw_paragraphs: list[str] = []
    current = "umum"

    for child in summary.find_all(recursive=False):
        if child.name in {"h2", "h3", "h4"}:
            heading = normalize(child.get_text(" ", strip=True)).lower()
            current = "umum"
            for kind, keywords in SECTION_KINDS.items():
                if any(word in heading for word in keywords):
                    current = kind
                    break
            raw_paragraphs.append(f"## {normalize(child.get_text(' ', strip=True))}")
            continue
        if child.name == "p":
            text = normalize(child.get_text(" ", strip=True))
            if text:
                raw_paragraphs.append(text)
        elif child.name in {"ul", "ol"}:
            for item in child.find_all("li", recursive=False):
                strong = item.find("strong") or item.find("b")
                candidate = normalize(strong.get_text(" ", strip=True)) if strong else ""
                full = normalize(item.get_text(" ", strip=True))
                if not candidate:
                    candidate = full
                candidate = clean_label(candidate, 85)
                if len(candidate) < 4 or len(candidate) > 90:
                    continue
                if candidate.lower() in title_en.lower():
                    continue
                if candidate not in sections[current] and len(sections[current]) < 12:
                    sections[current].append(candidate)
                raw_paragraphs.append(full)

    raw_text = "\n".join(raw_paragraphs)[:12000]
    raw_lines = [line for line in raw_text.split("\n") if line]
    translated_lines = translator.translate_many(
        [line[3:] if line.startswith("## ") else line for line in raw_lines], batch_size=16
    )
    indonesian_lines = [
        ("## " if line.startswith("## ") else "") + translated
        for line, translated in zip(raw_lines, translated_lines)
    ]
    content = "\n".join(indonesian_lines).strip()

    return {
        "judul_inggris": title_en,
        "judul": translator.translate(title_en),
        "url": url,
        "kategori": "Artikel kesehatan MedlinePlus",
        "sections": sections,
        "content": content,
        "tanggal_publikasi": "",
    }
