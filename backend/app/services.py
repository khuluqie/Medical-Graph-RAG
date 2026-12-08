"""Service container (lazy wiring) — PRD bagian 13: komposisi modular.

Semua komponen dibangun per instance dan dapat dimock pada unit test.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import Settings, get_settings
from .database.neo4j_connection import Neo4jConnection
from .embeddings.ollama_embedder import OllamaEmbedder
from .llm.provider_factory import get_provider
from .rag.answer_generator import AnswerGenerator
from .rag.context_builder import ContextBuilder
from .rag.query_processor import QueryProcessor
from .retrieval.entity_resolver import EntityResolver
from .retrieval.evidence_fetcher import EvidenceFetcher
from .retrieval.graph_retriever import GraphRetriever
from .retrieval.hybrid_retriever import HybridRetriever
from .retrieval.vector_retriever import VectorRetriever


@dataclass
class AppServices:
    settings: Settings
    connection: Neo4jConnection
    embedder: OllamaEmbedder
    hybrid: HybridRetriever
    context_builder: ContextBuilder
    answer_generator: AnswerGenerator

    def close(self) -> None:
        try:
            self.embedder.close()
        finally:
            self.connection.close()


def build_services(settings: Settings | None = None) -> AppServices:
    settings = settings or get_settings()
    connection = Neo4jConnection(settings)
    embedder = OllamaEmbedder(settings)

    resolver = EntityResolver(connection, settings)
    query_processor = QueryProcessor(resolver, settings)
    graph_retriever = GraphRetriever(connection, settings)
    evidence_fetcher = EvidenceFetcher(connection, settings)
    vector_retriever = VectorRetriever(connection, embedder, settings)

    hybrid = HybridRetriever(
        conn=connection,
        query_processor=query_processor,
        graph_retriever=graph_retriever,
        evidence_fetcher=evidence_fetcher,
        vector_retriever=vector_retriever,
        embedder=embedder,
        settings=settings,
    )

    provider = get_provider(settings)
    answer_generator = AnswerGenerator(provider, settings)

    return AppServices(
        settings=settings,
        connection=connection,
        embedder=embedder,
        hybrid=hybrid,
        context_builder=ContextBuilder(settings),
        answer_generator=answer_generator,
    )
