"""Factory provider LLM (PRD 10.1): konfigurasi terpisah dari retrieval."""

from __future__ import annotations

from ..config import Settings
from .base import LLMProvider
from .providers.harbor import HarborProvider

SUPPORTED_PROVIDERS = ("harbor",)


def get_provider(settings: Settings) -> LLMProvider:
    provider = (settings.llm_provider or "").lower().strip()
    if provider == "harbor":
        return HarborProvider(settings)
    raise ValueError(
        f"LLM provider '{provider}' tidak didukung (tersedia: {SUPPORTED_PROVIDERS})")
