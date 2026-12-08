"""Client embedding Ollama (PRD bagian 8) — tanpa API key, endpoint lokal.

- Idempoten: hanya memanggil service; tidak menyimpan apa pun.
- Gagal = exception `EmbeddingError` (tidak pernah vektor karangan).
- Timeout & batch diatur dari .env.
"""

from __future__ import annotations

import logging
import time

import httpx

from ..config import Settings
from .base import EmbeddingError

logger = logging.getLogger(__name__)

_AVAIL_CACHE_SECONDS = 15.0


class OllamaEmbedder:
    def __init__(self, settings: Settings, client: httpx.Client | None = None) -> None:
        self._settings = settings
        self._client = client or httpx.Client(
            base_url=settings.ollama_base_url.rstrip("/"),
            timeout=float(settings.embedding_timeout_seconds),
        )
        self._own_client = client is None
        self._avail_cache: tuple[float, bool] | None = None
        self._detected_dimensions: int | None = settings.embedding_dimensions

    # -- status ------------------------------------------------------------

    @property
    def model(self) -> str:
        return self._settings.ollama_embedding_model

    @property
    def dimensions(self) -> int | None:
        return self._detected_dimensions

    def is_available(self) -> bool:
        now = time.monotonic()
        if self._avail_cache and now - self._avail_cache[0] < _AVAIL_CACHE_SECONDS:
            return self._avail_cache[1]
        try:
            resp = self._client.get("/api/tags", timeout=2.0)
            ok = resp.status_code == 200
        except Exception:  # noqa: BLE001 — service memang boleh tidak ada
            ok = False
        self._avail_cache = (now, ok)
        return ok

    def has_model(self) -> bool:
        """Model bge-m3 sudah tersedia lokal (tidak mengunduh apa pun)."""
        try:
            resp = self._client.get("/api/tags", timeout=2.0)
            if resp.status_code != 200:
                return False
            names = [m.get("name", "") for m in resp.json().get("models", [])]
            wanted = self.model
            return any(n == wanted or n.split(":")[0] == wanted.split(":")[0]
                       for n in names)
        except Exception:  # noqa: BLE001
            return False

    # -- embedding ---------------------------------------------------------

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self.is_available():
            raise EmbeddingError("Ollama tidak tersedia")
        if not self.has_model():
            raise EmbeddingError(f"Model '{self.model}' tidak tersedia di Ollama")

        batch_size = max(1, self._settings.embedding_batch_size)
        vectors: list[list[float]] = []
        try:
            for start in range(0, len(texts), batch_size):
                batch = texts[start:start + batch_size]
                resp = self._client.post(
                    "/api/embed",
                    json={"model": self.model, "input": batch},
                )
                if resp.status_code != 200:
                    raise EmbeddingError(
                        f"Ollama /api/embed HTTP {resp.status_code}")
                payload = resp.json()
                got = payload.get("embeddings")
                if not isinstance(got, list) or len(got) != len(batch):
                    raise EmbeddingError("Format respons embedding tidak sesuai")
                for vec in got:
                    if not isinstance(vec, list) or not vec:
                        raise EmbeddingError("Embedding kosong/bukan list")
                    vectors.append([float(x) for x in vec])
        except EmbeddingError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.exception("Embedding gagal")
            raise EmbeddingError(f"Gagal menghubungi Ollama: {type(exc).__name__}") from exc

        dims = {len(v) for v in vectors}
        if len(dims) != 1:
            raise EmbeddingError(f"Dimensi embedding tidak konsisten: {sorted(dims)}")
        if self._detected_dimensions is None:
            self._detected_dimensions = dims.pop()
        elif dims.pop() != self._detected_dimensions:
            raise EmbeddingError("Dimensi embedding berbeda dari konfigurasi")
        return vectors

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]

    def close(self) -> None:
        if self._own_client:
            self._client.close()
