"""Abstraksi LLM provider (PRD 10.1)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class LLMCompletion:
    text: str                 # teks mentah dari provider
    model: str
    usage: dict | None = None  # token aktual bila provider melaporkan


class LLMError(RuntimeError):
    """Gagal memanggil LLM provider (bukan soal evidence)."""


@runtime_checkable
class LLMProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def model(self) -> str: ...

    def is_configured(self) -> bool:
        """True bila credential/endpoint tersedia (tanpa mengekspos secret)."""
        ...

    def generate_answer(self, messages: list[dict], *,
                        response_schema: dict | None = None) -> LLMCompletion:
        """Panggil provider. Melempar LLMError bila gagal — tidak pernah
        mengembalikan jawaban karangan."""
        ...
