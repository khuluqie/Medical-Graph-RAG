"""Konfigurasi aplikasi dari environment (.env).

Semua secret dibaca dari environment dan TIDAK PERNAH dicetak/dikembalikan
oleh endpoint mana pun.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = Field(default="", repr=False)
    neo4j_database: str = "neo4j"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_embedding_model: str = "bge-m3"
    embedding_dimensions: int | None = None
    embedding_batch_size: int = 16
    embedding_timeout_seconds: int = 120

    # Vector retrieval
    vector_index_name: str = "medical_chunk_index"
    vector_top_k: int = 5
    vector_min_score: float | None = None

    # Entity resolution (seed graph)
    # Ambang skor: 1.0 exact, 0.8 starts-with, 0.6 contains.
    # Diukur pada 164 pertanyaan ber-GT (scripts/audit_resolver_threshold.py):
    #   0.6 → hit 0,9939 / 24,0 seed · 0.8 → hit 0,9939 / 14,4 seed · 0.9 → 0,60
    # Jadi 0.8 memangkas ±40% seed TANPA menurunkan hit.
    entity_min_score: float = 0.8

    # Graph retrieval
    graph_max_hops: int = 2
    graph_max_nodes: int = 50
    graph_max_edges: int = 100
    graph_query_timeout_seconds: int = 15

    # LLM (Harbor)
    llm_provider: str = "harbor"
    llm_model: str = "deepseek-v4-flash:free"
    harbor_api_key: str = Field(default="", repr=False)
    llm_api_key: str = Field(default="", repr=False)
    llm_base_url: str | None = None
    llm_temperature: float = 0.2
    llm_max_output_tokens: int = 4096
    llm_timeout_seconds: int = 60

    # Backend
    app_env: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173"

    # --- sifat terbantu (bukan secret) ---

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def neo4j_password_configured(self) -> bool:
        return bool(self.neo4j_password) and self.neo4j_password != "CHANGE_ME"

    @property
    def llm_api_key_effective(self) -> str:
        return self.harbor_api_key or self.llm_api_key

    @property
    def llm_configured(self) -> bool:
        key = self.llm_api_key_effective
        return bool(key) and key != "CHANGE_ME"

    @field_validator(
        "embedding_dimensions", "vector_min_score", "llm_base_url", mode="before"
    )
    @classmethod
    def empty_str_to_none(cls, v):
        return None if v == "" else v


@lru_cache
def get_settings() -> Settings:
    return Settings()


def safe_config(settings: Settings | None = None) -> dict:
    """Konfigurasi aman untuk /status — tanpa secret apa pun."""
    s = settings or get_settings()
    return {
        "app_env": s.app_env,
        "neo4j": {
            "uri": s.neo4j_uri,
            "database": s.neo4j_database,
            "username": s.neo4j_username,
            "password_configured": s.neo4j_password_configured,
        },
        "ollama": {
            "base_url": s.ollama_base_url,
            "embedding_model": s.ollama_embedding_model,
            "embedding_dimensions": s.embedding_dimensions,
        },
        "vector": {
            "index_name": s.vector_index_name,
            "top_k": s.vector_top_k,
            "min_score": s.vector_min_score,
        },
        "graph": {
            "max_hops": s.graph_max_hops,
            "max_nodes": s.graph_max_nodes,
            "max_edges": s.graph_max_edges,
            "query_timeout_seconds": s.graph_query_timeout_seconds,
            "entity_min_score": s.entity_min_score,
        },
        "llm": {
            "provider": s.llm_provider,
            "model": s.llm_model,
            "configured": s.llm_configured,
            "temperature": s.llm_temperature,
            "max_output_tokens": s.llm_max_output_tokens,
            "timeout_seconds": s.llm_timeout_seconds,
        },
        "cors_origins": s.cors_origin_list,
    }
