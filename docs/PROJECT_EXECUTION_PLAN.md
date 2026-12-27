cat > docs/PROJECT_EXECUTION_PLAN.md <<'EOF'
# Project Execution Plan
## Persian Gold and Currency Assistant

## 1. Product Objective

Build a multi-route Persian assistant that can:

- Answer knowledge questions using approved sources and traceable citations.
- Retrieve gold and currency prices from authorized sources.
- Perform deterministic financial calculations.
- Search Divar listings through read-only access when explicitly requested.
- Request clarification when user intent or required inputs are ambiguous.
- Abstain when a request is out of scope or evidence is insufficient.

The system must keep knowledge documents, live market data, and Divar listings separate.

## 2. Architectural Principles

1. Preserve the existing modular monolith architecture.
2. Keep routing separate from execution.
3. The router classifies user intent; it does not execute tools or generate domain answers.
4. Tool execution must be validated by the host against tool name, schema, intent, and access permissions.
5. Knowledge retrieval must provide source-level and chunk-level provenance.
6. Financial calculations must use deterministic code.
7. External access must respect approved sources, permissions, and rate limits.
8. Prefer extending existing modules over unnecessary structural refactoring.

## 3. Implementation Phases

### Phase 0 — Feasibility

Objective: verify the feasibility of the required external services and data sources.

Tasks:
- Verify Divar MCP connectivity and supported read-only operations.
- Verify Gmail MCP connectivity with draft-only permissions.
- Document source access permissions and approved URLs.
- Preserve provenance when collecting approved source content.
- Build a small, traceable Qdrant vector KB proof of concept.
- Test Persian retrieval queries.
- Validate price extraction, units, source URLs, and retrieval timestamps.
- Record feasibility evidence and limitations.

Current status:
- Price ingestion pipeline: implemented.
- TGJU and Estjt price extraction: implemented.
- Market data service and REST endpoints: implemented.
- General HTML crawling and document extraction: implemented.
- MCP connectivity checks: pending verification.
- Vector KB proof of concept: pending.
- Consolidated feasibility evidence: pending.

### Phase 1 — Jev Router

Objective: implement and evaluate the assistant's routing layer before full knowledge-base ingestion.

The router must support six routes:

1. `rag` — knowledge questions.
2. `quote` — authorized gold and currency price retrieval.
3. `calculation` — deterministic calculations.
4. `divar_search` — explicitly requested, read-only listing search.
5. `clarification` — ambiguous intent or missing required inputs.
6. `out_of_scope` — unsupported requests or insufficient evidence.

Tasks:
- Define the routing contract and structured output.
- Define route descriptions and decision boundaries.
- Build a labeled Persian benchmark dataset.
- Implement the Jev-based router.
- Implement transparent rule-based and LLM baselines.
- Evaluate all approaches on the same benchmark.
- Measure accuracy, macro-F1, confusion matrix, ambiguity errors, latency, and cost.
- Document model selection and evaluation results.

Deliverables:
- `docs/JEV_ROUTER_DESIGN.md`
- `data/benchmark/benchmark_v1.jsonl`
- `reports/phase-1-routes.csv`
- `reports/phase-1-metrics.csv`
- `reports/phase-1.md`

### Phase 2 — Full Knowledge Ingestion

Objective: build a reliable ingestion pipeline for approved knowledge sources.

Tasks:
- Support HTML, PDF, scanned documents, and images.
- Apply OCR where required.
- Preserve document structure, headings, tables, page boundaries, and source locations.
- Compare fixed-size, structure-aware, and semantic chunking strategies.
- Define stable chunk identifiers and metadata.
- Preserve source permissions, document versions, and content hashes.

### Phase 3 — Baseline RAG

Objective: implement a traceable retrieval-augmented generation pipeline.

Tasks:
- Build the approved knowledge corpus.
- Configure Qdrant and embedding models.
- Implement retrieval and grounded answer generation.
- Return source and chunk citations.
- Support abstention when evidence is insufficient.
- Keep live prices and Divar listings outside the knowledge index.

### Phase 4 — Retrieval and RAG Optimization

Tasks:
- Compare vector, BM25, and hybrid retrieval.
- Evaluate embedding models.
- Test query rewriting.
- Compare reranking approaches.
- Evaluate retrieval quality and answer quality.
- Record experiments and decisions.

### Phase 5 — MCP and Tool Execution

Tasks:
- Implement authorized price retrieval.
- Implement deterministic calculation tools.
- Implement read-only Divar search.
- Implement Gmail draft creation only after explicit user request and confirmation.
- Validate every proposed tool call in the host before execution.
- Ensure model-generated text cannot directly control tool execution.

### Phase 6 — API and Deployment

Tasks:
- Implement the unified chat endpoint.
- Expose quote, calculation, Divar search, and email draft endpoints.
- Add health checks and API documentation.
- Implement caching and freshness policies.
- Prepare Docker and Docker Compose configuration.
- Configure persistent storage and environment variables.
- Test service failures and fallback behavior.

## 4. Execution Rules

- Complete and test one meaningful task before starting the next.
- Do not refactor working modules without a demonstrated requirement.
- Add tests for new behavior.
- Run the relevant tests before committing.
- Commit completed, verified work in small functional increments.
- Update this document when a phase or significant deliverable changes status.
- Do not mark an external integration as complete based only on a local mock.

## 5. Immediate Next Steps

1. Define the Jev Router contract and six route boundaries.
2. Verify the exact Jev model/library and its integration requirements.
3. Design the Persian routing benchmark.
4. Implement and test the Jev router.
5. Compare it against rule-based and LLM baselines.

The full knowledge-base ingestion must not begin before the routing design and implementation are sufficiently established.
EOF