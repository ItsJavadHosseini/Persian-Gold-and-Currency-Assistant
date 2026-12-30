
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
import logging

from fastapi import FastAPI

from persian_gold_and_currency_assistant.api.routes import (
    chat,
    gmail,
    gmail_drafts,
    health,
    prices,
)
from persian_gold_and_currency_assistant.calculations import calculator
from persian_gold_and_currency_assistant.divar.contracts import (
    DivarProviderError,
    DivarSearchProvider,
)
from persian_gold_and_currency_assistant.divar.mcp_provider import (
    DivarMCPProvider,
)
from persian_gold_and_currency_assistant.embeddings.fastembed_provider import (
    FastEmbedProvider,
)
from persian_gold_and_currency_assistant.generation.ollama_provider import (
    OllamaProvider,
)
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)
from persian_gold_and_currency_assistant.ingestion.storage.qdrant_vector_store import (
    QdrantVectorStore,
)
from persian_gold_and_currency_assistant.market_data.repository import (
    MarketDataRepository,
)
from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)
from persian_gold_and_currency_assistant.orchestration.handlers.calculation import (
    CalculationHandler,
)
from persian_gold_and_currency_assistant.orchestration.handlers.divar_search import (
    DivarSearchHandler,
)
from persian_gold_and_currency_assistant.orchestration.handlers.email_draft import (
    EmailDraftHandler,
)
from persian_gold_and_currency_assistant.orchestration.handlers.quote import (
    QuoteHandler,
)
from persian_gold_and_currency_assistant.orchestration.handlers.rag import (
    RAGHandler,
)
from persian_gold_and_currency_assistant.orchestration.orchestrator import (
    Orchestrator,
)
from persian_gold_and_currency_assistant.routing.qwen_local import (
    QwenLocalRouter,
)


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def build_market_data_service() -> MarketDataService:
    """Build the market data service using local price stores."""

    tgju_store = PriceJSONLStore(
        PROJECT_ROOT / "data/prices/tgju_prices.jsonl"
    )

    estjt_store = PriceJSONLStore(
        PROJECT_ROOT / "data/prices/estjt_prices.jsonl"
    )

    repository = MarketDataRepository(
        store=[tgju_store, estjt_store]
    )

    return MarketDataService(repository)


def build_vector_store() -> QdrantVectorStore:
    """Build the persistent knowledge vector store."""

    embedding_provider = FastEmbedProvider()

    return QdrantVectorStore(
        embedding_provider=embedding_provider,
        storage_path=PROJECT_ROOT / "data/vector_store",
        collection_name="knowledge_base",
    )


def create_app(
    market_data_service: MarketDataService | None = None,
    router: QwenLocalRouter | None = None,
    vector_store: QdrantVectorStore | None = None,
    divar_provider: DivarSearchProvider | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Manage application-level resources."""

        owns_vector_store = vector_store is None
        active_vector_store = vector_store or build_vector_store()

        app.state.vector_store = active_vector_store

        divar_connected = False

        try:
            # Initialize market handlers.
            quote_handler = QuoteHandler(
                market_data_service=app.state.market_data_service
            )

            calculation_handler = CalculationHandler(
                market_data_service=app.state.market_data_service
            )

            # Share one local LLM provider between RAG and email drafting.
            llm_provider = OllamaProvider()

            rag_handler = RAGHandler(
                vector_store=active_vector_store,
                llm_provider=llm_provider,
                top_k=5,
                min_relevance_score=0.4,
            )

            email_draft_handler = EmailDraftHandler(
                llm_provider=llm_provider
            )

            app.state.rag_handler = rag_handler
            app.state.email_draft_handler = email_draft_handler

            # Initialize Divar search handler when a provider is available.
            divar_search_handler = None

            if divar_provider is not None:
                divar_search_handler = DivarSearchHandler(
                    provider=divar_provider
                )

                try:
                    await divar_provider.connect()
                    divar_connected = True
                    logger.info("Divar MCP provider connected.")

                except DivarProviderError:
                    logger.exception(
                        "Could not connect to Divar MCP provider."
                    )

            app.state.divar_provider = divar_provider

            # Initialize the central request orchestrator.
            app.state.orchestrator = Orchestrator(
                router=app.state.router,
                quote_handler=quote_handler,
                calculation_handler=calculation_handler,
                rag_handler=rag_handler,
                divar_search_handler=divar_search_handler,
                email_draft_handler=email_draft_handler,
            )

            yield

        finally:
            if divar_connected and divar_provider is not None:
                await divar_provider.close()
                logger.info("Divar MCP provider disconnected.")

            if owns_vector_store:
                active_vector_store.close()

    app = FastAPI(
        title="Persian Gold and Currency Assistant",
        description="Persian gold and currency assistant API.",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.state.market_data_service = (
        market_data_service or build_market_data_service()
    )

    app.state.router = router or QwenLocalRouter()

    # Register API routes.
    app.include_router(health.router)
    app.include_router(prices.router)
    app.include_router(chat.router)
    app.include_router(gmail.router)
    app.include_router(gmail_drafts.router)

    return app


app = create_app(
    divar_provider=DivarMCPProvider(),
)
