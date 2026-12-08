"""Abstraksi provider embedding (PRD bagian 8)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class EmbeddingProvider(Protocol):
    """Provider embedding lokal (Ollama)."""

    @property
    def model(self) -> str: ...

    @property
    def dimensions(self) -> int | None: ...

    def is_available(self) -> bool:
        """True bila service dapat dihubungi (tanpa mengunduh apa pun)."""
        ...

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed teks. Melempar EmbeddingError bila gagal — tidak pernah
        mengembalikan vektor karangan."""
        ...


class EmbeddingError(RuntimeError):
    """Gagal mendapatkan embedding dari provider."""
