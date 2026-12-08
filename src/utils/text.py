"""Normalisasi teks, terjemahan, dan pemotongan dokumen."""

from __future__ import annotations

import hashlib
import html
import json
import re
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from ..config import RAW, TRANSLATE_MAX_CHARS

_TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
_client_lock = threading.Lock()
_translate_cache: dict[str, str] = {}


def normalize(text: str) -> str:
    text = html.unescape(text or "").replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def slugify(text: str) -> str:
    base = normalize(text).lower()
    base = base.replace("ø", "o").replace("æ", "ae")
    base = re.sub(r"[^a-z0-9]+", "_", base).strip("_")
    return base[:80] or "entitas"


def node_id(label: str, name: str) -> str:
    return f"{label.upper()}_{slugify(name)}"


def clean_label(text: str, limit: int = 90) -> str:
    """Ambil frasa pendek dari sebuah butir teks sumber."""
    value = normalize(text)
    value = re.sub(r"^(the|a|an|ini|yang)\s+", "", value, flags=re.IGNORECASE)
    value = re.sub(r"[\[\]()]", " ", value)
    value = re.sub(r"\s+", " ", value).strip(" .;:,-")
    if len(value) > limit:
        cut = value[:limit]
        last_space = cut.rfind(" ")
        value = cut[:last_space] if last_space > limit // 2 else cut
    return value.rstrip(" .;:,-")


class Translator:
    """Penerjemah Inggris→Indonesia dengan cache disk.

    Endpoint publik digunakan tanpa kunci API. Jika gagal, teks asli
    dikembalikan dan caller mencatat status terjemahan pada metadata.
    """

    def __init__(self) -> None:
        self.dir = RAW / "translations"
        self.dir.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, text: str) -> Path:
        return self.dir / (hashlib.sha256(text.encode("utf-8")).hexdigest()[:32] + ".json")

    def _remote(self, text: str) -> str:
        url = _TRANSLATE_URL + "?" + urllib.parse.urlencode({
            "client": "gtx", "sl": "en", "tl": "id", "dt": "t", "q": text,
        })
        req = urllib.request.Request(url, headers={"User-Agent": "HealthGraphBuilder/1.0"})
        with urllib.request.urlopen(req, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8", "ignore"))
        pieces = data[0]
        return "".join(piece[0] for piece in pieces if piece and piece[0])

    def translate_raw(self, text: str) -> str:
        """Terjemahkan tanpa menghapus newline (dipakai untuk terjemahan grup)."""
        if not text.strip():
            return ""
        if not re.search(r"[A-Za-z]", text):
            return text
        path = self._cache_path(text)
        if text in _translate_cache:
            return _translate_cache[text]
        if path.exists():
            result = json.loads(path.read_text(encoding="utf-8"))["result"]
            _translate_cache[text] = result
            return result
        result = text
        for attempt in range(4):
            try:
                result = self._remote(text).strip()
                break
            except Exception:
                time.sleep(1.0 + attempt * 1.5)
        with _client_lock:
            path.write_text(json.dumps({"result": result}, ensure_ascii=False), encoding="utf-8")
            _translate_cache[text] = result
        return result

    def translate(self, text: str) -> str:
        text = normalize(text)
        if not text:
            return ""
        return normalize(self.translate_raw(text))

    def translate_many(self, texts: list[str], batch_size: int = 12) -> list[str]:
        """Terjemahkan banyak frasa pendek, satu permintaan per grup."""
        unique = list(dict.fromkeys(normalize(t) for t in texts if t))
        long_texts = {t for t in unique if len(t) > 2000}
        groups: list[list[str]] = []
        current: list[str] = []
        for item in unique:
            if len(item) > 2000:
                if current:
                    groups.append(current)
                    current = []
                groups.append([item])
                continue
            current.append(item)
            if len(current) == batch_size:
                groups.append(current)
                current = []
        if current:
            groups.append(current)
        results: dict[str, str] = {}
        for group in groups:
            if len(group) == 1 and group[0] in long_texts:
                results[group[0]] = self.translate_long(group[0])
                continue
            joined = "\n".join(group)
            translated = self.translate_raw(joined)
            parts = translated.split("\n")
            if len(parts) == len(group):
                for original, part in zip(group, parts):
                    results[original] = normalize(part)
            else:
                for original in group:
                    results[original] = self.translate(original)
        return [results.get(normalize(t), t) for t in texts]

    def translate_long(self, text: str) -> str:
        text = normalize(text)
        if len(text) <= TRANSLATE_MAX_CHARS:
            return self.translate(text)
        chunks = split_text(text, TRANSLATE_MAX_CHARS)
        return " ".join(self.translate(chunk) for chunk in chunks)


def split_text(text: str, size: int, overlap: int = 0) -> list[str]:
    if size <= 0:
        raise ValueError("size harus positif")
    text = normalize(text)
    if len(text) <= size:
        return [text]
    parts: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = max(text.rfind(". ", start + size // 2, end),
                           text.rfind("; ", start + size // 2, end))
            if boundary > start:
                end = boundary + 1
        part = text[start:end].strip()
        if part:
            parts.append(part)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return parts
