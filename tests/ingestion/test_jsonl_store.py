from datetime import datetime, timezone

from persian_gold_and_currency_assistant.ingestion.contracts import (
    CrawledDocument,
)
from persian_gold_and_currency_assistant.ingestion.storage.jsonl_store import (
    JSONLStore,
)


def create_document() -> CrawledDocument:
    return CrawledDocument(
        source_id="tgju",
        source_url="https://example.com/page",
        canonical_url="https://example.com/page",
        title="Gold Prices",
        content="Gold price: 2500000",
        content_type="text/html",
        retrieved_at=datetime.now(timezone.utc),
        content_hash="abc123",
        metadata={"http_status": 200},
    )


def test_write_and_read_document(tmp_path):
    file_path = tmp_path / "documents.jsonl"
    store = JSONLStore(file_path)

    document = create_document()

    store.write(document)

    loaded_documents = store.read_all()

    assert len(loaded_documents) == 1
    assert loaded_documents[0] == document


def test_write_many_documents(tmp_path):
    file_path = tmp_path / "documents.jsonl"
    store = JSONLStore(file_path)

    documents = [
        create_document(),
        create_document(),
    ]

    store.write_many(documents)

    assert len(store.read_all()) == 2


def test_read_nonexistent_file(tmp_path):
    store = JSONLStore(tmp_path / "missing.jsonl")

    assert store.read_all() == []