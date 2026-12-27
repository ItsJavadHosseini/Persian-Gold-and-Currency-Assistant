# System Architecture

## 1. Project Overview

Persian Gold and Currency Assistant is an API-based assistant designed to process user requests related to the Iranian gold and currency market.

The system uses modular components for request routing, business logic, market data ingestion, document ingestion, retrieval, and persistence.

The architecture aims to keep implementation details replaceable and responsibilities clearly separated.

## 2. Main Architectural Modules

### 2.1 API Layer

**Responsibility:** Expose application capabilities through HTTP endpoints.

Main responsibilities:
- Receive and validate client requests.
- Return structured responses.
- Connect API routes to application dependencies.
- Keep business logic outside the API layer.

Location:
`src/persian_gold_and_currency_assistant/api/`

### 2.2 Orchestration Layer

**Responsibility:** Coordinate the processing of user requests.

Main responsibilities:
- Receive the user request.
- Invoke the router.
- Dispatch the request to the appropriate handler.
- Return the handler result.

The orchestrator should coordinate components rather than implement their domain logic.

### 2.3 Routing Layer

**Responsibility:** Determine which processing path should handle a user request.

Current routes:
- `rag`
- `quote`
- `calculation`
- `divar_search`
- `clarification`
- `out_of_scope`

The routing architecture is designed around interchangeable router implementations.

Current implementation:
- Local Qwen model through Ollama.

Future implementations may include other decision models, such as Jev, without changing the routing contracts or the overall orchestration design.

Location:
`src/persian_gold_and_currency_assistant/routing/`

### 2.4 Handler and Domain Logic

**Responsibility:** Execute the operation selected by the router.

Examples:
- Quote handling.
- Calculation handling.
- RAG handling.
- Divar search handling.

Handlers should use domain services and repositories instead of directly depending on API request objects or storage file formats.

### 2.5 Market Data

**Responsibility:** Provide normalized and validated market data to application components.

Main responsibilities:
- Retrieve the latest available prices.
- Retrieve historical prices.
- Filter records by source.
- Evaluate data freshness.
- Expose a consistent interface to consumers.

Market data consumers should not need to know how individual sources are crawled.

### 2.6 Ingestion

Ingestion is responsible for collecting and preparing external data.

It contains two distinct pipelines.

#### A. Market Data Ingestion

Purpose:
- Fetch permitted market data.
- Parse prices and timestamps.
- Normalize numbers and units.
- Validate extracted records.
- Persist price records.

Sources currently include TGJU and Estjt.

#### B. Document Ingestion

Purpose:
- Collect permitted knowledge documents.
- Extract text from documents.
- Support human review.
- Normalize approved documents.
- Prepare documents for chunking and indexing.

Current document pipeline:

`Source Fetch → OCR Extraction → Human Review → Normalization → Persistence`

Planned continuation:

`Chunking → Embedding → Vector Storage`

Current implementation location:
`src/persian_gold_and_currency_assistant/ingestion/documents/`

### 2.7 Storage Layer

**Responsibility:** Persist and retrieve application data.

Current storage formats:
- JSONL for price records.
- JSONL for OCR extractions and document reviews.
- JSONL for normalized documents.

Planned:
- Qdrant for vector storage and retrieval.

Application logic should depend on storage interfaces or adapters rather than file-format details wherever practical.

## 3. Document Ingestion Pipeline

The document pipeline uses separate stages with explicit responsibilities.

| Stage | Responsibility | Status |
|---|---|---|
| Source Fetch | Obtain permitted source documents | Existing source collection |
| OCR Extraction | Extract text and layout information | Implemented |
| Human Review | Approve or reject extracted content | Contracts and storage implemented |
| Normalization | Create a standard document representation | Implemented |
| Persistence | Save normalized documents | Implemented |
| Chunking | Split documents into retrieval units | Next |
| Embedding | Convert chunks into vectors | Planned |
| Vector Storage | Persist vectors and metadata | Planned |

### Important rule

Only human-approved and normalized documents may enter the chunking and indexing pipeline.

Raw OCR output must not be indexed directly.

## 4. RAG Query Pipeline

The planned RAG request flow is:

`User Query → Router → RAG Handler → Query Embedding → Vector Search → Retrieved Chunks → LLM → Answer with Sources`

The RAG handler is responsible for coordinating retrieval and answer generation.

The vector database is responsible for storing and searching vectors, not generating answers.

## 5. Replaceability and Design Principles

The following principles guide future development:

1. Keep business logic independent of API implementation.
2. Keep routing contracts independent of the selected decision model.
3. Keep document processing stages independent of the selected OCR engine.
4. Keep embedding generation separate from vector storage.
5. Keep source-specific crawling and parsing separate from market data consumers.
6. Do not index documents before human approval.
7. Preserve source metadata and document provenance throughout ingestion and retrieval.

## 6. Current Development Priorities

1. Complete document chunking.
2. Select and implement a Persian-capable embedding model.
3. Implement Qdrant vector storage.
4. Implement retrieval.
5. Connect retrieval to the RAG handler.
6. Test the complete document-to-answer pipeline.

## 7. Scope and Implementation Status

This document describes the current architectural direction.

Some components are implemented, while others are planned. A planned component must not be considered production-ready until its implementation and integration have been tested.

The architecture should evolve incrementally without unnecessary restructuring of working modules.