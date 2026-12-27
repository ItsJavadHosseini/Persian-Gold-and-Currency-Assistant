from uuid import uuid4

from fastapi.testclient import TestClient

from persian_gold_and_currency_assistant.api.main import create_app
from persian_gold_and_currency_assistant.embeddings.fastembed_provider import (
    FastEmbedProvider,
)
from persian_gold_and_currency_assistant.ingestion.documents.contracts import (
    DocumentChunk,
)
from persian_gold_and_currency_assistant.ingestion.storage.qdrant_vector_store import (
    QdrantVectorStore,
)
from persian_gold_and_currency_assistant.routing.contracts import (
    Route,
    RoutingDecision,
)


class FakeRAGRouter:
    """Return a fixed RAG routing decision for API tests."""

    async def classify(self, routing_input):
        return RoutingDecision(
            route=Route.RAG,
            provider="test-router",
            confidence=1.0,
            reason="RAG API integration test",
        )


def test_chat_rag_returns_retrieved_knowledge(tmp_path):
    embedding_provider = FastEmbedProvider()

    vector_store = QdrantVectorStore(
        embedding_provider=embedding_provider,
        storage_path=tmp_path / "vector_store",
    )

    try:
        document_id = str(uuid4())

        test_chunk = DocumentChunk.create(
            document_id=document_id,
            source_id="estjt",
            source_url="https://example.com/notice-3",
            original_file="notice_3_invoice.jpg",
            title="اطلاعیه شماره ۳ - اطلاعات ضروری در فاکتور",
            chunk_index=0,
            text=(
                "اطلاعات ضروری در فاکتور طلا شامل نام و نشانی "
                "واحد صنفی، نام خریدار، تاریخ و شماره فاکتور، "
                "شرح کالا، سایز، وزن دقیق، تعداد، قیمت، "
                "مجموع فاکتور و مهر و امضای متصدی است."
            ),
            metadata={"review_status": "approved"},
        )

        saved_count = vector_store.upsert([test_chunk])

        assert saved_count == 1
        assert vector_store.count() == 1

        app = create_app(
            router=FakeRAGRouter(),
            vector_store=vector_store,
        )

        with TestClient(app) as client:
            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "در فاکتور طلا چه اطلاعاتی باید ثبت شود؟"
                },
            )

        assert response.status_code == 200

        data = response.json()

        assert data["routing_decision"]["route"] == "rag"
        assert data["routing_decision"]["provider"] == "test-router"

        assert data["data"]["status"] == "success"
        assert data["data"]["retrieved_count"] == 1

        chunk = data["data"]["retrieved_chunks"][0]

        assert chunk["title"] == "اطلاعیه شماره ۳ - اطلاعات ضروری در فاکتور"
        assert chunk["source_id"] == "estjt"
        assert chunk["document_id"] == document_id
        assert chunk["score"] > 0

        assert "نام خریدار" in data["message"]
        assert "منبع:" in data["message"]

    finally:
        vector_store.close()

def test_chat_rag_rejects_irrelevant_documents(tmp_path):
    embedding_provider = FastEmbedProvider()

    vector_store = QdrantVectorStore(
        embedding_provider=embedding_provider,
        storage_path=tmp_path / "vector_store",
    )

    try:
        test_chunk = DocumentChunk.create(
            document_id=str(uuid4()),
            source_id="estjt",
            source_url="https://example.com/notice-3",
            original_file="notice_3_invoice.jpg",
            title="اطلاعیه شماره ۳ - اطلاعات ضروری در فاکتور",
            chunk_index=0,
            text=(
                "اطلاعات ضروری در فاکتور طلا شامل نام و نشانی "
                "واحد صنفی، نام خریدار، تاریخ و شماره فاکتور، "
                "شرح کالا، سایز، وزن دقیق، تعداد، قیمت، "
                "مجموع فاکتور و مهر و امضای متصدی است."
            ),
            metadata={"review_status": "approved"},
        )

        vector_store.upsert([test_chunk])

        app = create_app(
            router=FakeRAGRouter(),
            vector_store=vector_store,
        )

        with TestClient(app) as client:
            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "شرایط دریافت مجوز واردات خودرو چیست؟"
                },
            )

        assert response.status_code == 200

        data = response.json()

        assert data["data"]["status"] == "no_relevant_documents"
        assert data["data"]["retrieved_count"] == 0
        assert data["data"]["retrieved_chunks"] == []

        assert "منابع:" not in data["message"]
        assert "اطلاعیه شماره ۳" not in data["message"]

    finally:
        vector_store.close()