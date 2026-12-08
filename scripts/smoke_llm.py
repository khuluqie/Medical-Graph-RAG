"""Smoke test LLM Harbor (tanpa membocorkan key). Menampilkan ringkasan respon."""
from __future__ import annotations

import os
import sys

import dotenv
import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

base = os.environ.get("LLM_BASE_URL") or "https://tokenharbor.ai/v1"
key = os.environ.get("HARBOR_API_KEY") or os.environ.get("LLM_API_KEY") or ""
model = os.environ.get("LLM_MODEL", "deepseek-v4-flash:free")

payload = {
    "model": model,
    "temperature": float(os.environ.get("LLM_TEMPERATURE", "0.2")),
    "max_tokens": int(os.environ.get("LLM_MAX_OUTPUT_TOKENS", "2048")),
    "messages": [
        {"role": "system", "content": "Jawab hanya dengan JSON: {\"answer\": string}"},
        {"role": "user", "content": "Apa gejala demam berdarah?"},
    ],
}

with httpx.Client(timeout=60) as c:
    r = c.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=payload,
    )
    print("http_status:", r.status_code)
    if r.status_code >= 400:
        body = r.text
        # jangan cetak key; body error provider tidak memuat key milik kita
        print("body[:500]:", body[:500])
        sys.exit(1)
    data = r.json()
    ch = data.get("choices", [{}])[0]
    msg = ch.get("message", {})
    text = msg.get("content") or ""
    print("model:", data.get("model"))
    print("finish_reason:", ch.get("finish_reason"))
    print("usage:", data.get("usage"))
    print("content_len:", len(text))
    print("content[:800]:")
    print(text[:800])
