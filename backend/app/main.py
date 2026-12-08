"""Aplikasi FastAPI — Medical GraphRAG backend."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .errors import RequestIdMiddleware, install_error_handlers
from .routes import chat, graph_detail, health
from .services import build_services

API_PREFIX = "/api/v1"


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    # Pastikan secret tidak pernah masuk log.
    logging.getLogger("neo4j").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    # Satu container layanan: satu driver Neo4j dipakai bersama oleh
    # health (state.neo4j) dan pipeline retrieval/generation.
    services = build_services(settings)
    app.state.services = services
    app.state.neo4j = services.connection
    logging.getLogger(__name__).info(
        "Backend start env=%s neo4j_uri=%s db=%s",
        settings.app_env, settings.neo4j_uri, settings.neo4j_database,
    )
    try:
        yield
    finally:
        services.close()
        logging.getLogger(__name__).info("Backend shutdown — driver Neo4j ditutup")


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(
        title="Medical GraphRAG API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    install_error_handlers(app)
    app.include_router(health.router, prefix=API_PREFIX)
    # Alias tanpa prefix (Definition of Done Fase 1: "/health" akurat).
    app.include_router(health.router)
    app.include_router(chat.router)  # router sudah membawa prefix /api/v1
    app.include_router(graph_detail.router)
    return app


app = create_app()
