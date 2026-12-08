"""Adapter LLM provider: Token Harbor (https://tokenharbor.ai/v1).

Endpoint & format DIVERIFIKASI dari dokumentasi resmi (tokenharbor.ai/docs/api/curl):
  POST {base_url}/chat/completions
  Headers: Authorization: Bearer <key>, Content-Type: application/json
  Body  : OpenAI-compatible {model, messages, temperature, max_tokens}
  Model : deepseek-v4-flash:free (pengganti terverifikasi; model pilihan awal
          deepseek-v4.1-flash:free dipause provider — lihat docs/evaluation.md)

Secret TIDAK pernah dicetak/dikirim ke log; pesan error tidak menyertakan
header atau token. Smoke test nyata menunggu HARBOR_API_KEY di .env (PRD 10.1).
"""

from __future__ import annotations

import logging

import httpx

from ...config import Settings
from ..base import LLMCompletion, LLMError, LLMProvider

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://tokenharbor.ai/v1"


class HarborProvider:
    name = "harbor"

    def __init__(self, settings: Settings,
                 client: httpx.Client | None = None) -> None:
        self._settings = settings
        self._base_url = (settings.llm_base_url or DEFAULT_BASE_URL).rstrip("/")
        self._own_client = client is None
        self._client = client or httpx.Client(timeout=float(settings.llm_timeout_seconds))

    @property
    def model(self) -> str:
        return self._settings.llm_model

    @property
    def base_url(self) -> str:  # aman ditampilkan (bukan secret)
        return self._base_url

    def is_configured(self) -> bool:
        return self._settings.llm_configured

    def generate_answer(self, messages: list[dict], *,
                        response_schema: dict | None = None) -> LLMCompletion:
        if not self.is_configured():
            raise LLMError("LLM belum dikonfigurasi (HARBOR_API_KEY kosong)")

        payload: dict = {
            "model": self.model,
            "messages": messages,
            "temperature": self._settings.llm_temperature,
            "max_tokens": self._settings.llm_max_output_tokens,
        }
        if response_schema is not None:
            # OpenAI-compatible structured output bila didukung gateway;
            # jika ditolak, fallback ke instruksi JSON di prompt (lihat
            # answer_generator) — tidak menyebabkan kegagalan.
            payload["response_format"] = response_schema

        headers = {
            "Authorization": f"Bearer {self._settings.llm_api_key_effective}",
            "Content-Type": "application/json",
        }
        try:
            resp = self._client.post(
                f"{self._base_url}/chat/completions",
                json=payload, headers=headers,
            )
        except httpx.TimeoutException as exc:
            raise LLMError("Timeout menghubungi LLM provider") from exc
        except httpx.HTTPError as exc:
            logger.warning("LLM HTTP error: %s", type(exc).__name__)
            raise LLMError("Gagal menghubungi LLM provider") from exc

        if resp.status_code in (401, 403):
            raise LLMError("Kredensial LLM ditolak (periksa HARBOR_API_KEY di .env)")
        if resp.status_code == 404:
            raise LLMError("Endpoint/model LLM tidak ditemukan (periksa LLM_BASE_URL/LLM_MODEL)")
        if resp.status_code == 429:
            raise LLMError("Rate limit LLM provider tercapai")
        if resp.status_code >= 400:
            # Jangan teruskan body mentah (bisa memuat info sensitif).
            logger.warning("LLM provider HTTP %s", resp.status_code)
            raise LLMError(f"LLM provider mengembalikan HTTP {resp.status_code}")

        try:
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            logger.warning("Format respons LLM tidak sesuai: %s", type(exc).__name__)
            raise LLMError("Format respons LLM tidak sesuai") from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMError("LLM mengembalikan jawaban kosong")

        usage = data.get("usage") if isinstance(data.get("usage"), dict) else None
        return LLMCompletion(text=content, model=str(data.get("model") or self.model),
                             usage=usage)

    def close(self) -> None:
        if self._own_client:
            self._client.close()


# Pastikan protocol terpenuhi (duck-typing).
_assert: type[LLMProvider] = HarborProvider  # noqa: F841
