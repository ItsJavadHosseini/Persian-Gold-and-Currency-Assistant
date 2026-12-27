# Router Design — Persian Gold and Currency Assistant

**Status:** Initial design and Qwen local baseline implemented
**Last updated:** 2026-12-23
**Related requirements:** P1-01, P1-02, P1-03, P1-04, P1-05, P1-06

---

## 1. Purpose

The Router is responsible for classifying the user's latest request and selecting the appropriate application route.

It is an intent-classification component. It does not execute tools, retrieve market data, perform financial calculations, search external services, or generate the final domain answer.

The Router must consider the latest user message and relevant conversation history when determining the appropriate route.

The initial implementation supports six routes.

## 2. Routing Architecture

The routing layer follows a provider-independent interface.

All Router implementations receive the same input contract and return the same structured decision contract.

The intended implementations are:

- Qwen Local Router — local LLM baseline.
- Jev Router — candidate classifier to be evaluated.
- Rule-Based Router — transparent deterministic baseline.

These implementations should be independently selectable and evaluated using the same benchmark dataset.

### Architectural responsibility

| Component | Responsibility |
|---|---|
| RoutingInput | Provides the latest message and conversation history |
| Router | Classifies the user request |
| RoutingDecision | Represents the selected route and provider |
| Orchestrator | Dispatches the decision to the corresponding handler |
| Route Handler | Executes the application logic for that route |
| Tool Execution Policy | Validates tool permissions, arguments, and execution conditions |

The Router must never execute tools directly.

The host application remains responsible for validating and executing any proposed external operation.

## 3. Supported Routes

### 3.1 `rag`

Purpose: Handle knowledge-based questions about gold, currency, financial concepts, and approved project knowledge sources.

Examples:

- What is the difference between 18-karat and 24-karat gold?
- Why does the domestic gold price depend on the exchange rate and global gold price?
- What is melted gold?

Boundary:

A conceptual or explanatory question belongs to `rag`, even when it mentions gold prices or currency.

A request for an actual market price belongs to `quote`.

### 3.2 `quote`

Purpose: Retrieve current or supported historical gold and currency prices from authorized market-data sources.

Examples:

- What is the current price of one gram of 18-karat gold?
- What is today's free-market dollar rate?
- How much is gold currently worth?

Boundary:

The user is asking for a market price, not a conceptual explanation.

The Router only selects this route. The market-data service is responsible for retrieval, validation, freshness, and source provenance.

### 3.3 `calculation`

Purpose: Handle deterministic mathematical calculations involving gold, currency, and related financial values.

Examples:

- Calculate the price of five grams of gold at a given unit price.
- Calculate a 10% increase on an amount.
- Convert a specified dollar amount into Iranian tomans using a supplied exchange rate.

Boundary:

The calculation must use validated inputs and deterministic application code.

The LLM must not be responsible for producing the authoritative numerical result.

### 3.4 `divar_search`

Purpose: Handle explicit requests to search supported listings on Divar.

Examples:

- Find two-bedroom apartments for rent in Shiraz.
- Search for Peugeot 206 listings in Karaj.
- Find a shop for rent in Tehranpars.

Boundary:

This route is available only for explicit user-requested searches.

The listing service must remain read-only. It must not contact sellers, reveal phone numbers, negotiate, purchase, or perform transactions.

Seller asking prices must not be presented as official market rates or appraisals.

### 3.5 `clarification`

Purpose: Handle requests whose intent or required information is insufficiently clear.

Examples:

- How much does it cost?
- Calculate it for me.
- Find a suitable option.

Boundary:

Use this route when the system cannot safely determine the intended operation or lacks information required to select the correct operation.

Conversation history should be considered before requesting clarification.

An incomplete request is not automatically out of scope.

### 3.6 `out_of_scope`

Purpose: Handle requests unrelated to the assistant's supported capabilities.

Examples:

- Write a short poem for my birthday.
- What will the weather be like in Berlin tomorrow?
- What was Bayern Munich's score last night?

Boundary:

Use this route when the requested capability is outside the product's defined scope.

Do not confuse an unsupported request with an ambiguous request that needs clarification.

## 4. Routing Contracts

The routing contracts are implemented in:

`src/persian_gold_and_currency_assistant/routing/contracts.py`

### 4.1 Route

`Route` is a string-based enumeration containing the six supported destinations:

- `rag`
- `quote`
- `calculation`
- `divar_search`
- `clarification`
- `out_of_scope`

Using an enumeration prevents arbitrary route strings from being accepted as valid destinations.

### 4.2 ConversationMessage

Represents a single message in the conversation history.

Fields:

- `role`
- `content`

Both fields are validated to ensure they contain non-empty strings.

### 4.3 RoutingInput

Represents the input shared by all Router implementations.

Fields:

- `message`: latest user message.
- `conversation_history`: immutable tuple of `ConversationMessage` objects.

The contract validates the message and history structure.

### 4.4 RoutingDecision

Represents the structured result returned by a Router.

Fields:

- `route`: selected `Route`.
- `provider`: name of the Router implementation.
- `confidence`: optional numeric confidence value between 0 and 1.
- `reason`: optional explanation.

The current implementation validates the route, provider, and confidence range.

Important: A model-generated confidence score must not be treated as a calibrated probability unless calibration has been independently evaluated.

The current Qwen implementation does not return a confidence score or reason.

## 5. Common Router Interface

The common interface is defined in:

`src/persian_gold_and_currency_assistant/routing/base.py`

It uses Python's `Protocol`:

```python
class Router(Protocol):
    async def classify(
        self,
        routing_input: RoutingInput,
    ) -> RoutingDecision:
        ...
```

This design allows different Router implementations to be substituted without changing the calling application.

Each implementation must:

1. Accept a `RoutingInput`.
2. Classify the latest request using the available conversation history.
3. Return a valid `RoutingDecision`.
4. Avoid executing application operations or external tools.

## 6. Qwen Local Baseline

### 6.1 Implementation

File:

`src/persian_gold_and_currency_assistant/routing/qwen_local.py`

The current implementation uses:

- Model: `qwen3-4b-local`
- Runtime: Ollama
- Endpoint: `POST /api/chat`
- Default address: `http://127.0.0.1:11434`
- Execution mode: Local inference
- Interface: Asynchronous HTTP using `httpx`

### 6.2 Request Design

The request contains:

- A system prompt defining the six routes and their boundaries.
- The serialized conversation history.
- The latest user message.
- A JSON Schema restricting the model output to a valid route.

Inference settings:

- `stream=False`
- `think=False`
- `temperature=0`
- `num_predict=24`

The model is required to return only a JSON object containing the `route` field.

### 6.3 Response Validation

The implementation validates:

1. HTTP response status.
2. Ollama response structure.
3. Presence and type of message content.
4. JSON validity of the generated content.
5. Exact output field set.
6. Route value against the `Route` enumeration.

Invalid responses are converted into routing-specific errors.

The resulting `RoutingDecision` identifies the provider as `qwen`.

### 6.4 Current Limitations

- The model returns only the route.
- Confidence and reasoning are not currently provided.
- The evaluation dataset is small.
- Persian ambiguity handling needs improvement.
- The model's classification quality has not yet been compared against Jev or a Rule-Based baseline.
- Local inference latency varies between requests.

## 7. Initial Qwen Evaluation

Evaluation artifacts:

- Dataset: `data/routing_eval.json`
- Evaluation script: `scripts/evaluate_qwen_router.py`
- Report: `reports/routing_eval_report.json`

Evaluation date: 2026-12-23

Model: `qwen3-4b-local`

### 7.1 Dataset

The initial evaluation contains 18 Persian examples:

| Route | Number of examples |
|---|---:|
| rag | 3 |
| quote | 3 |
| calculation | 3 |
| divar_search | 3 |
| clarification | 3 |
| out_of_scope | 3 |
| **Total** | **18** |

### 7.2 Overall Metrics

| Metric | Result |
|---|---:|
| Total samples | 18 |
| Successful predictions | 18 |
| Failed predictions | 0 |
| Correct predictions | 13 |
| Accuracy | 72.22% |
| Macro-F1 | 0.7067 |
| Mean latency | 3764.57 ms |
| Median latency | 3320.25 ms |
| P95 latency | 12343.63 ms |
| Minimum latency | 2341.67 ms |
| Maximum latency | 12343.63 ms |

### 7.3 Per-Route Metrics

| Route | Precision | Recall | F1 |
|---|---:|---:|---:|
| rag | 1.000 | 0.667 | 0.800 |
| quote | 0.600 | 1.000 | 0.750 |
| calculation | 0.750 | 1.000 | 0.857 |
| divar_search | 1.000 | 1.000 | 1.000 |
| clarification | 0.333 | 0.333 | 0.333 |
| out_of_scope | 1.000 | 0.333 | 0.500 |

### 7.4 Error Analysis

The initial results show three important weaknesses:

**Ambiguous requests**

Two of the three clarification examples were incorrectly classified as quote and calculation.

This indicates that the current model needs better handling of missing context and incomplete user requests.

**Out-of-scope requests**

Two out-of-scope examples were incorrectly classified as clarification.

The model does not consistently distinguish unsupported capabilities from incomplete requests.

**Knowledge versus price retrieval**

One conceptual question about the difference between gold karats was classified as quote instead of rag.

This suggests that the model may over-rely on gold- and price-related keywords.

### 7.5 Interpretation

The initial Qwen evaluation is an exploratory baseline, not evidence of production readiness.

The dataset is too small to support reliable generalization claims.

In particular, perfect performance on the three Divar examples does not establish reliable classification across real-world Divar requests.

The results should be retained as the initial LLM baseline and used as a starting point for controlled comparisons.

## 8. Jev Evaluation Plan

Jev is a candidate Router implementation to be evaluated against the existing Qwen baseline and a transparent Rule-Based baseline.

No Jev implementation or evaluation result is currently recorded in this document.

Before implementation, the following must be established:

- Exact model or service identity.
- Official documentation and integration method.
- Model version and availability.
- Supported languages and Persian suitability.
- Access requirements and pricing.
- Latency and operational constraints.
- Relevant published evaluation evidence.

The Jev implementation must conform to the existing `Router` interface and return the same `RoutingDecision` structure.

The evaluation must establish whether Jev offers a meaningful advantage for this project's routing task.

## 9. Rule-Based Baseline

A transparent Rule-Based Router should be implemented as an independent baseline.

Its purpose is to establish how much routing quality can be achieved using explicit rules and deterministic conditions.

The implementation should:

- Follow the same six-route taxonomy.
- Accept the same `RoutingInput`.
- Return the same `RoutingDecision`.
- Use documented and testable decision rules.
- Avoid hidden model dependencies.

Rules should be designed carefully to avoid relying exclusively on keywords.

Conversation history and ambiguity must be considered where relevant.

## 10. Controlled Comparison Protocol

All Router implementations must be evaluated using the same labeled dataset and evaluation conditions.

The comparison should include:

| Evaluation dimension | Required measurement |
|---|---|
| Classification quality | Accuracy |
| Class balance sensitivity | Macro-F1 |
| Per-route behavior | Precision, recall, and F1 |
| Error analysis | Confusion matrix and misclassified examples |
| Ambiguity | Clarification-related errors |
| Performance | Mean, median, and P95 latency |
| Operational cost | API or local execution cost |
| Reliability | Failed predictions and malformed outputs |

The benchmark should be expanded with:

- Persian paraphrases.
- Informal conversational language.
- Context-dependent follow-up messages.
- Ambiguous requests.
- Similar wording with different intended routes.
- Requests outside the supported product scope.
- Adversarial or misleading keyword combinations.

The benchmark must be versioned and identical for all Router evaluations.

A larger and more representative dataset is required before making a final model-selection decision.

## 11. Security and Execution Boundaries

Routing decisions are not authorization decisions.

A valid `divar_search` classification does not itself authorize arbitrary external requests.

The host application must independently validate:

- Whether the requested operation is supported.
- Whether the user explicitly requested the operation.
- Whether required arguments are present and valid.
- Whether the source and access method are authorized.
- Whether the operation is permitted by application policy.

The model must never directly execute tools or determine access permissions.

## 12. Current Status and Next Steps

| Item | Status |
|---|---|
| Six route definitions | Implemented in code |
| Routing contracts | Implemented |
| Common Router interface | Implemented |
| Qwen Local Router | Implemented |
| Qwen initial evaluation | Completed on 18 examples |
| Jev research and implementation | Pending |
| Rule-Based Router | Pending |
| Expanded shared benchmark | Pending |
| Controlled three-way comparison | Pending |
| Final Router selection | Pending |

### Immediate next steps

1. Preserve the current Qwen baseline and evaluation report.
2. Prepare a versioned and expanded routing benchmark.
3. Research Jev's exact integration requirements.
4. Implement the Rule-Based baseline.
5. Implement Jev using the existing Router interface if feasibility is confirmed.
6. Run all implementations on the same benchmark.
7. Document the results and justify the selected Router.

**Phase 1 must not be marked complete until Jev has been evaluated against both the LLM and Rule-Based baselines using comparable evidence.**
