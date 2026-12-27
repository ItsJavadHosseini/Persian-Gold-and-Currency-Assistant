# Requirements Traceability Matrix

**Project:** Persian Gold and Currency Assistant
**Requirements source:** Project Definition 4, Version 8
**Repository branch:** develop
**Baseline commit:** 3c8741b
**Last audit:** 2026-12-20

## 1. Purpose

This document maps the official project requirements to implementation,
artifacts, acceptance criteria, and reproducible evidence.

The official Version 8 project definition is the source of truth.
Existing implementation is preserved where valid, but existing code or
passing unit tests do not automatically satisfy a phase gate.

### Status definitions

- DONE: Implemented and supported by sufficient reproducible evidence.
- PARTIAL: Some implementation exists, but required evidence or functionality is incomplete.
- NOT_STARTED: No implementation evidence has been identified.
- NEEDS_REVIEW: Existing implementation or artifact requires inspection.
- BLOCKED: Cannot proceed until an external dependency or permission is resolved.

## 2. Repository baseline

| Area | Existing implementation | Initial assessment |
|---|---|---|
| Price ingestion | TGJU and Estjt extractors, price service, validation, normalization, JSONL storage | Implemented; Phase 0 evidence needs completion |
| Crawl infrastructure | ingestion/crawl_sources.py and source adapters | Partial; real repeatability and permission scope need evidence |
| Quality reporting | quality_report.py and generated JSON report | Implemented; report freshness and reproducibility need review |
| Market data | Models, repository, service, freshness | Implemented |
| REST API | FastAPI price endpoints and tests | Partial relative to final product requirements |
| Qdrant | No implementation identified in baseline audit | Not started |
| Benchmark | No shared benchmark identified | Not started |
| Router | No Jev, LLM, or rule-based comparison identified | Not started |
| Document ingestion | No complete PDF/OCR/chunking pipeline identified | Not started |
| RAG | No runnable baseline identified | Not started |
| MCP integrations | No verified Divar/Gmail connectivity evidence | Not started |
| Cache | No phase-compliant cache evidence identified | Not started |
| Docker deployment | No required Docker artifacts identified | Not started |

Existing tests cover ingestion, market data, and API behavior. Their results must be recorded with the relevant requirement and test command.

## 3. Phase 0 — Feasibility, sources, and project plan

| ID | Official requirement | Required artifact / location | Acceptance criteria | Current evidence | Status | Next action |
|---|---|---|---|---|---|---|
| P0-01 | Check Divar MCP access with minimal non-destructive calls | reports/phase-0-mcp-checks.csv | Reachability, available tools, permissions, date, and failure reason recorded | No verified connectivity evidence identified | NOT_STARTED | Inspect Divar MCP access |
| P0-02 | Check approved Gmail MCP access; verify draft creation only | reports/phase-0-mcp-checks.csv | Draft capability and minimum permissions verified; no mail reading or sending | No verified connectivity evidence identified | NOT_STARTED | Inspect Gmail MCP access |
| P0-03 | Register approved Estjt/TGJU URLs and access permissions | docs/SOURCE_REGISTER.csv; docs/ACCESS_AND_PERMISSIONS.md | Owner, purpose, exact URLs, permission evidence, access route, content type, and check date recorded | SOURCE_REGISTER.csv exists; permission evidence needs clarification | PARTIAL | Verify exact approved URLs and methods |
| P0-04 | Implement reproducible, permission-compliant crawling | src/persian_gold_and_currency_assistant/ingestion/crawl_sources.py | Approved URLs only; provenance, content hash, retrieval time, and rate limits preserved | Crawl infrastructure and unit tests exist; real reproducibility evidence incomplete | PARTIAL | Add or record repeatable crawl evidence |
| P0-05 | Build a small traceable Qdrant vector KB | docs/PHASE0_VECTOR_KB.md; reports/phase-0-vector-retrieval.csv; data/processed/phase0-vector-kb.sample.jsonl | Approved content embedded, stored in Qdrant, and retrieved with source/chunk provenance | No Qdrant prototype identified | NOT_STARTED | Build a small Qdrant proof of concept |
| P0-06 | Extract latest prices from approved sources or fixtures | src/persian_gold_and_currency_assistant/ingestion/; reports/phase-0-rate-extraction.csv | Value, unit/currency, source URL, retrieval time, parse status, and stale/ambiguous flags recorded | TGJU and Estjt extraction, validation, JSONL storage, and quality reporting exist | PARTIAL | Produce auditable Phase 0 extraction report |
| P0-07 | Define a shared route, answerability, retrieval, and tool benchmark | docs/BENCHMARK_SCHEMA.md; data/benchmark/benchmark_v1.jsonl | Versioned Persian cases with labels, expected route, answerability, and evaluation fields | No shared benchmark identified | NOT_STARTED | Define benchmark schema and initial cases |
| P0-08 | Research embedding, reranking, generation/judge LLM, and Jev candidates | docs/MODEL_SELECTION.md; reports/model-benchmark-evidence.csv | Public evidence and controlled project-test fields recorded for each model role | No model selection evidence identified | NOT_STARTED | Create candidate research and evidence records |
| P0-09 | Submit project plan and architecture | docs/PROJECT_PLAN.md; docs/ARCHITECTURE.md | Scope, phases, dependencies, architecture, risks, and acceptance gates documented | Existing architecture draft requires reconciliation; official project plan not identified | NEEDS_REVIEW | Reconcile architecture and write project plan |
| P0-10 | Create conceptual architecture artifacts | images/Project-Definition4-conceptual-architecture.svg; images/Project-Definition4-conceptual-architecture.mmd | SVG and editable Mermaid represent the approved project scope | No artifacts identified in repository tree | NOT_STARTED | Create after architecture reconciliation |

### Phase 0 gate

Do not declare Phase 0 complete until the following are evidenced:

- MCP feasibility checks, or documented instructor-approved fixture substitutions.
- Permission register and approved source URLs/access methods.
- Reproducible crawl or documented approved snapshot substitution.
- Qdrant prototype with source provenance and Persian retrieval examples.
- Auditable rate extraction.
- Shared benchmark definition.
- Model research plan and evidence records.
- Project plan and architecture.

## 4. Phase 1 — Jev router before ingestion

| ID | Official requirement | Required artifact | Acceptance criteria | Current evidence | Status | Next action |
|---|---|---|---|---|---|---|
| P1-01 | Define route labels | docs/JEV_ROUTER_DESIGN.md | Six required routes defined with boundaries and examples | No router design identified | NOT_STARTED | Define route taxonomy |
| P1-02 | Prepare labeled Persian route cases | reports/phase-1-routes.csv | Phase 0 cases include paraphrases and ambiguous requests | Benchmark not yet identified | NOT_STARTED | Extend shared benchmark |
| P1-03 | Evaluate Jev as a classifier | reports/phase-1-metrics.csv | Reproducible Jev predictions on shared cases | No evidence identified | NOT_STARTED | Implement Jev baseline |
| P1-04 | Compare an LLM router | reports/phase-1-metrics.csv | Same examples and labels used for comparison | No evidence identified | NOT_STARTED | Implement LLM baseline |
| P1-05 | Compare a transparent rule-based baseline | reports/phase-1-metrics.csv | Same examples and labels used for comparison | No evidence identified | NOT_STARTED | Implement rules baseline |
| P1-06 | Report router quality, ambiguity, latency, and cost | reports/phase-1.md | Accuracy, macro-F1, confusion matrix, errors, latency, and cost reported | No evidence identified | NOT_STARTED | Run controlled comparison |

### Phase 1 gate

Justify Jev using measured results against both LLM and rule-based alternatives
before beginning full ingestion.

## 5. Phase 2 — Ingestion, OCR, chunking, and metadata

| ID | Official requirement | Required artifact | Acceptance criteria | Current evidence | Status | Next action |
|---|---|---|---|---|---|---|
| P2-01 | Ingest approved text/Markdown and Estjt pages | docs/INGESTION_PIPELINE.md | Reproducible extraction with source provenance | Price ingestion exists; document ingestion not established | PARTIAL | Design document ingestion |
| P2-02 | Process a table-containing PDF | docs/INGESTION_PIPELINE.md | Table structure and headers preserved where practical | No evidence identified | NOT_STARTED | Select approved PDF fixture |
| P2-03 | OCR at least one scanned page/image | reports/phase-2.md | OCR output visually reviewed and quality recorded | No evidence identified | NOT_STARTED | Implement and evaluate OCR |
| P2-04 | Implement fixed-size chunking with overlap | docs/CHUNKING_EXPERIMENTS.md | Configured chunk size and overlap reproducible | No evidence identified | NOT_STARTED | Implement first chunker |
| P2-05 | Implement structure-aware or semantic chunking | docs/CHUNKING_EXPERIMENTS.md | Size limits and oversized-section fallback documented | No evidence identified | NOT_STARTED | Implement second chunker |
| P2-06 | Define and validate chunk metadata | docs/CHUNK_METADATA_SCHEMA.json | Required fields, stable IDs, null unknowns, and JSON Schema validation | No evidence identified | NOT_STARTED | Define metadata schema |
| P2-07 | Compare chunking methods | reports/phase-2.md | Chunk counts, size distributions, boundaries, tables, Recall@k/MRR, lost context, and redundancy reported | No evidence identified | NOT_STARTED | Run controlled comparison |

## 6. Phase 3 — Baseline RAG and system prompt

| ID | Official requirement | Required artifact | Acceptance criteria | Current evidence | Status | Next action |
|---|---|---|---|---|---|---|
| P3-01 | Build runnable Persian baseline RAG | docs/BASELINE_RAG.md | Approved chunks, researched embedding, Qdrant, and generation LLM work together | No baseline identified | NOT_STARTED | Build after Phase 2 |
| P3-02 | Ground answers in retrieved evidence | reports/phase-3-traces.jsonl | Answers preserve source/chunk IDs and do not invent evidence | No evidence identified | NOT_STARTED | Implement evidence-grounded generation |
| P3-03 | Support citation and abstention | reports/phase-3-metrics.csv | Citations trace to supplied chunks; insufficient evidence causes abstention or clarification | No evidence identified | NOT_STARTED | Add citation and answerability tests |
| P3-04 | Design and test system prompt | prompts/system-v1.md; docs/PROMPT_DESIGN_RATIONALE.md | Role, grounding, citations, answerability, Persian style, output format, and untrusted context mapped to tests | No evidence identified | NOT_STARTED | Create prompt and indicator matrix |

## 7. Phase 4 — Controlled RAG experiments

| ID | Official requirement | Required artifact | Acceptance criteria | Current evidence | Status | Next action |
|---|---|---|---|---|---|---|
| P4-01 | Compare two embedding models | reports/phase-4-metrics.csv | Separate Qdrant collections; Recall@k/MRR/nDCG, latency, cost, and errors | No evidence identified | NOT_STARTED | Select candidates and define protocol |
| P4-02 | Compare vector, BM25, and hybrid retrieval | reports/phase-4-metrics.csv | Same corpus and benchmark used | No evidence identified | NOT_STARTED | Implement retrieval variants |
| P4-03 | Compare original queries and query rewriting | reports/phase-4.md | Retrieval impact measured on identical cases | No evidence identified | NOT_STARTED | Add rewrite experiment |
| P4-04 | Compare cross-encoder and LLM rerankers | reports/phase-4-metrics.csv | Same candidate passages; quality, latency, and cost reported | No evidence identified | NOT_STARTED | Implement both reranker types |
| P4-05 | Evaluate generation and prompt versions | prompts/system-v2.md; reports/phase-4.md | Persian quality, reference correctness, faithfulness, citation support, and abstention measured | No evidence identified | NOT_STARTED | Define generation evaluation |
| P4-06 | Compare LLM judge with human review | prompts/llm-judge-v1.md; reports/phase-4.md | Agreement and disagreements inspected | No evidence identified | NOT_STARTED | Define judge protocol |

## 8. Phase 5 — Tool calling and MCP

| ID | Official requirement | Required artifact | Acceptance criteria | Current evidence | Status | Next action |
|---|---|---|---|---|---|---|
| P5-01 | Build authorized quote tool | schemas/mcp/quote-request.schema.json; quote-response.schema.json | Validated inputs and source/unit/time/mode returned | Price extraction exists; MCP tool contract not identified | PARTIAL | Define quote tool contract |
| P5-02 | Build deterministic calculation tool | schemas/mcp/calculate-request.schema.json; calculate-response.schema.json | Validated inputs and deterministic outputs | No calculation tool identified | NOT_STARTED | Define calculation requirements |
| P5-03 | Integrate required read-only Divar MCP | schemas/mcp/divar-search-request.schema.json; divar-search-response.schema.json | User-requested search, validated filters, URLs, asking-price labels, and retrieval times | No verified integration evidence | NOT_STARTED | Integrate after access feasibility |
| P5-04 | Handle Divar failures and ambiguity | reports/phase-5.md | Unsupported category, no result, stale service, malformed output, and rate limits handled | No evidence identified | NOT_STARTED | Define failure cases and tests |
| P5-05 | Implement Gmail draft only | schemas/mcp/gmail-draft-request.schema.json; gmail-draft-response.schema.json | Explicit user request and confirmation; draft only, never read or send mail | No verified integration evidence | NOT_STARTED | Implement after Gmail access check |
| P5-06 | Validate tool execution in Host | docs/MCP_INTEGRATION.md; reports/phase-5-tool-traces.jsonl | Tool name, schema, intent, and access validated before execution | No evidence identified | NOT_STARTED | Define Host execution boundary |

## 9. Phase 6 — Cache, API, Docker, and service readiness

| ID | Official requirement | Required artifact | Acceptance criteria | Current evidence | Status | Next action |
|---|---|---|---|---|---|---|
| P6-01 | Implement and measure cache | docs/CACHE_POLICY.md; reports/phase-6-metrics.csv | Documented TTL, freshness, invalidation, and hit/miss behavior | No phase-compliant cache evidence identified | NOT_STARTED | Design cache after core routes |
| P6-02 | Implement chat endpoint | POST /api/v1/chat | Route, answer, sources, and tool timing returned | Existing API covers prices, not chat | PARTIAL | Extend after routing and tools |
| P6-03 | Implement quote and calculation endpoints | POST /api/v1/quote; POST /api/v1/calculate | Validated schemas and clear failure statuses | Existing price endpoints are not equivalent | PARTIAL | Add after tool contracts |
| P6-04 | Implement Divar and email-draft endpoints | POST /api/v1/divar/search; POST /api/v1/email-draft | Safe behavior, explicit confirmation, and clear status handling | No evidence identified | NOT_STARTED | Add after MCP integration |
| P6-05 | Provide health and OpenAPI documentation | GET /health; openapi.json; docs/API_EXAMPLES.md | Dependency readiness without secrets; documented API examples | Health/API infrastructure exists; final contract needs review | PARTIAL | Reconcile final endpoint specification |
| P6-06 | Provide Docker and Compose deployment | Dockerfile; docker-compose.yml; .env.example | Persistent Qdrant storage, health checks, and documented run instructions | No required deployment artifacts identified | NOT_STARTED | Implement after service integration |
| P6-07 | Demonstrate streaming chat or trackable background ingestion | docs/DEPLOYMENT.md; docs/RUNBOOK.md | One approach selected, documented, and demonstrated | No evidence identified | NOT_STARTED | Select and implement one approach |
| P6-08 | Complete final evaluation | reports/final-evaluation.md; reports/final-metrics.csv; reports/final-traces.jsonl | Reproducible results, failure analysis, freshness, latency, and cost | No evidence identified | NOT_STARTED | Complete after functional phases |

## 10. Cross-phase safety and product boundaries

| ID | Requirement | Acceptance criteria |
|---|---|---|
| SAFE-01 | Authorized source access | Crawl only URLs and methods covered by permission coordination |
| SAFE-02 | Data provenance | Preserve source, URL, retrieval time, content hash, and relevant IDs |
| SAFE-03 | Personal data protection | Do not collect secrets or personal data unnecessarily |
| SAFE-04 | Divar price distinction | Seller asking prices are never represented as official rates or appraisals |
| SAFE-05 | Divar read-only behavior | Never contact sellers, reveal phone numbers, negotiate, purchase, or transact |
| SAFE-06 | Gmail restriction | Draft only after explicit request and confirmation; never read or send mail |
| SAFE-07 | Evidence integrity | Fixtures are identified as fixtures; no claim of live access when not performed |
| SAFE-08 | Reproducibility | Reports include versions, configuration, date, evidence sources, and reproduction steps |

## 11. Working rules

1. The Version 8 project definition takes precedence over informal architecture drafts.
2. Existing working code should be preserved unless a requirement or test demonstrates a reason to change it.
3. A passing unit test does not prove real external connectivity or permission.
4. Every implementation task must reference one or more Requirement IDs.
5. Every phase gate requires named artifacts and reproducible evidence.
6. Do not start a later phase merely because its infrastructure is convenient to implement.
7. Do not add optional extensions before required deliverables are satisfied.
8. Update this matrix whenever a requirement changes status.
9. Keep live data, approved fixtures, and synthetic test data clearly distinguished.
10. Review scope and acceptance evidence before each phase transition.

## 12. Immediate priorities

1. Verify exact source permissions and access methods.
2. Perform Divar and Gmail MCP feasibility checks.
3. Complete the Phase 0 project plan and architecture.
4. Build the small Qdrant vector KB proof of concept.
5. Produce auditable price extraction evidence.
6. Define the shared benchmark and model research records.

**Current project position:** Existing price ingestion, market data, and initial REST API are retained as enabling implementation. Phase 0 is not yet complete.
