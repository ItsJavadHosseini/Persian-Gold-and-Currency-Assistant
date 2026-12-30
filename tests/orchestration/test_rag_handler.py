import pytest

from persian_gold_and_currency_assistant.orchestration.handlers.rag import (
    RAGHandler,
)
from persian_gold_and_currency_assistant.ingestion.storage.qdrant_vector_store import (
    RetrievedChunk,
)


class FakeVectorStore:
    def __init__(self, chunks):
        self.chunks = chunks
        self.last_query = None
        self.last_limit = None

    def search(self, query, *, limit=5):
        self.last_query = query
        self.last_limit = limit
        return self.chunks


class FakeLLMProvider:
    def __init__(self, answer="پاسخ آزمایشی"):
        self.answer = answer
        self.calls = []

    async def generate(self, prompt, *, system_prompt):
        self.calls.append(
            {
                "prompt": prompt,
                "system_prompt": system_prompt,
            }
        )
        return self.answer


def make_chunk(
    *,
    chunk_id="chunk-1",
    score=0.8,
    title="اطلاعیه آزمایشی",
    text="اطلاعات ضروری در فاکتور طلا شامل نام خریدار و وزن دقیق است.",
):
    return RetrievedChunk(
        chunk_id=chunk_id,
        document_id="document-1",
        source_id="estjt",
        source_url="https://example.com/notice",
        original_file="notice.jpg",
        title=title,
        chunk_index=0,
        text=text,
        score=score,
        metadata={"review_status": "approved"},
    )


@pytest.mark.asyncio
async def test_rag_only_sends_relevant_chunks_to_llm():
    relevant_chunk = make_chunk(
        chunk_id="relevant",
        score=0.75,
        text="فاکتور طلا باید شامل نام خریدار و وزن دقیق باشد.",
    )

    irrelevant_chunk = make_chunk(
        chunk_id="irrelevant",
        score=0.25,
        title="سند نامرتبط",
        text="این متن درباره خودرو است.",
    )

    vector_store = FakeVectorStore(
        [relevant_chunk, irrelevant_chunk]
    )
    llm_provider = FakeLLMProvider(
        answer="نام خریدار و وزن دقیق باید ثبت شوند."
    )

    handler = RAGHandler(
        vector_store=vector_store,
        llm_provider=llm_provider,
        top_k=5,
        min_relevance_score=0.4,
    )

    result = await handler.handle(
        "در فاکتور طلا چه اطلاعاتی لازم است؟"
    )

    assert result["data"]["status"] == "success"
    assert result["data"]["retrieved_count"] == 1

    assert len(result["data"]["retrieved_chunks"]) == 1
    assert (
        result["data"]["retrieved_chunks"][0]["chunk_id"]
        == "relevant"
    )

    assert len(llm_provider.calls) == 1

    prompt = llm_provider.calls[0]["prompt"]

    assert "فاکتور طلا" in prompt
    assert "نام خریدار و وزن دقیق" in prompt
    assert "این متن درباره خودرو است" not in prompt

    assert "منابع:" in result["message"]
    assert "https://example.com/notice" in result["message"]


@pytest.mark.asyncio
async def test_rag_does_not_call_llm_without_relevant_chunks():
    vector_store = FakeVectorStore(
        [
            make_chunk(score=0.2),
            make_chunk(
                chunk_id="chunk-2",
                score=0.35,
            ),
        ]
    )
    llm_provider = FakeLLMProvider()

    handler = RAGHandler(
        vector_store=vector_store,
        llm_provider=llm_provider,
        min_relevance_score=0.4,
    )

    result = await handler.handle("پرسش نامرتبط")

    assert result["data"]["status"] == "no_relevant_documents"
    assert result["data"]["retrieved_count"] == 0
    assert result["data"]["retrieved_chunks"] == []

    assert llm_provider.calls == []

    assert "در اسناد دانش تأییدشده" in result["message"]


@pytest.mark.asyncio
async def test_rag_uses_configured_top_k_for_retrieval():
    vector_store = FakeVectorStore([])
    llm_provider = FakeLLMProvider()

    handler = RAGHandler(
        vector_store=vector_store,
        llm_provider=llm_provider,
        top_k=3,
    )

    await handler.handle("یک پرسش آزمایشی")

    assert vector_store.last_query == "یک پرسش آزمایشی"
    assert vector_store.last_limit == 3
