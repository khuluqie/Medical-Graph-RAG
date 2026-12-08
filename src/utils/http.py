"""HTTP client dengan cache disk, retry, dan pembatasan laju.

Semua respons mentah disimpan di ``data/raw`` sehingga pipeline dapat dijalankan
ulang tanpa membebani sumber data.
"""

from __future__ import annotations

import hashlib
import json
import random
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from ..config import RAW

UA = "HealthGraphBuilder/1.0 (research dataset; contact: local)"
_lock = threading.Lock()
_last_request: dict[str, float] = {}
_cooldown_until: dict[str, float] = {}


class CachedHTTP:
    def __init__(self, namespace: str, delay: float = 0.2, retries: int = 5) -> None:
        self.dir = RAW / namespace
        self.dir.mkdir(parents=True, exist_ok=True)
        self.delay = delay
        self.retries = retries

    def _path(self, url: str) -> Path:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:32]
        return self.dir / f"{key}.txt"

    def _throttle(self) -> None:
        with _lock:
            now = time.monotonic()
            wait = max(
                _last_request.get(self.dir.name, 0.0) + self.delay,
                _cooldown_until.get(self.dir.name, 0.0),
            ) - now
            if wait > 0:
                time.sleep(wait)
            _last_request[self.dir.name] = time.monotonic()

    def get_text(self, url: str, *, params: dict[str, Any] | None = None) -> str:
        if params:
            url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        path = self._path(url)
        if path.exists():
            return path.read_text(encoding="utf-8")

        last_error: Exception | None = None
        for attempt in range(self.retries):
            self._throttle()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
                with urllib.request.urlopen(req, timeout=90) as response:
                    text = response.read().decode("utf-8", "ignore")
                path.write_text(text, encoding="utf-8")
                return text
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code == 404:
                    raise
                if exc.code in {429, 503}:
                    # Wikidata membatasi permintaan agresif. Tunggu lebih lama
                    # dan berlakukan jeda global untuk namespace ini.
                    wait = min(90.0, 8.0 * (2**attempt) + random.random() * 2)
                    with _lock:
                        _cooldown_until[self.dir.name] = time.monotonic() + wait
                else:
                    wait = min(30.0, (2**attempt) * 1.5 + random.random())
                time.sleep(wait)
            except Exception as exc:  # pragma: no cover - jaringan
                last_error = exc
                time.sleep(min(30.0, (2**attempt) * 1.5 + random.random()))
        raise RuntimeError(f"Gagal mengambil {url}: {last_error}")

    def get_json(self, url: str, *, params: dict[str, Any] | None = None) -> Any:
        return json.loads(self.get_text(url, params=params))
