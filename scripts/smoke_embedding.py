"""Smoke test embedding Fase 3 — verifikasi Ollama + bge-m3 + dimensi."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import get_settings  # noqa: E402
from app.embeddings.base import EmbeddingError  # noqa: E402
from app.embeddings.ollama_embedder import OllamaEmbedder  # noqa: E402


def main() -> int:
    s = get_settings()
    e = OllamaEmbedder(s)
    print(f"ollama available : {e.is_available()}")
    print(f"model configured : {e.model}")
    print(f"model present    : {e.has_model()}")
    if not e.is_available() or not e.has_model():
        print("STATUS: NOT READY")
        return 1
    try:
        v1 = e.embed_one("demam berdarah adalah")
        v2 = e.embed(["gejala demam", "obat parasetamol"])
        print(f"dimensions      : {len(v1)}")
        print(f"batch ok        : {len(v2)} vectors, dims={[len(x) for x in v2]}")
        print(f"sample head     : {[round(x, 6) for x in v1[:4]]}")
        print("STATUS: EMBEDDING OK")
        return 0
    except EmbeddingError as exc:
        print(f"EMBEDDING FAIL: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
