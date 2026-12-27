import argparse
import asyncio
import json
import math
import statistics
import sys
import time

from datetime import datetime, timezone
from pathlib import Path

from persian_gold_and_currency_assistant.routing.contracts import (
    ConversationMessage,
    Route,
    RoutingInput,
)
from persian_gold_and_currency_assistant.routing.qwen_local import (
    QwenLocalRouter,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ROUTE_LABELS = [route.value for route in Route]
ERROR_LABEL = "ERROR"


def resolve_path(path: str) -> Path:
    """Resolve relative paths from the project root."""

    candidate = Path(path)

    if candidate.is_absolute():
        return candidate

    return PROJECT_ROOT / candidate


def load_dataset(path: Path) -> list[dict]:
    """Load and validate the routing evaluation dataset."""

    with path.open("r", encoding="utf-8") as file:
        samples = json.load(file)

    if not isinstance(samples, list) or not samples:
        raise ValueError("Evaluation dataset must be a non-empty JSON list.")

    validated_samples = []
    seen_ids = set()

    for index, sample in enumerate(samples):
        if not isinstance(sample, dict):
            raise ValueError(f"Sample at index {index} must be an object.")

        sample_id = sample.get("id")
        message = sample.get("message")
        history = sample.get("history", [])
        expected_route = sample.get("expected_route")

        if not isinstance(sample_id, str) or not sample_id.strip():
            raise ValueError(f"Sample at index {index} has an invalid ID.")

        if sample_id in seen_ids:
            raise ValueError(f"Duplicate sample ID: {sample_id}")

        seen_ids.add(sample_id)

        if not isinstance(message, str) or not message.strip():
            raise ValueError(f"Sample {sample_id} has an invalid message.")

        if not isinstance(history, list):
            raise ValueError(f"Sample {sample_id} has invalid history.")

        try:
            expected_route = Route(expected_route)
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Sample {sample_id} has an invalid expected route."
            ) from exc

        conversation_history = []

        for history_item in history:
            if not isinstance(history_item, dict):
                raise ValueError(
                    f"Sample {sample_id} contains an invalid history item."
                )

            conversation_history.append(
                ConversationMessage(
                    role=history_item["role"],
                    content=history_item["content"],
                )
            )

        validated_samples.append(
            {
                "id": sample_id,
                "routing_input": RoutingInput(
                    message=message,
                    conversation_history=tuple(conversation_history),
                ),
                "expected_route": expected_route,
            }
        )

    return validated_samples


def calculate_metrics(records: list[dict]) -> dict:
    """Calculate classification and latency metrics."""

    labels = ROUTE_LABELS + [ERROR_LABEL]

    confusion = {
        actual: {predicted: 0 for predicted in labels}
        for actual in ROUTE_LABELS
    }

    for record in records:
        actual = record["expected_route"]
        predicted = record["predicted_route"]
        confusion[actual][predicted] += 1

    total = len(records)

    correct = sum(
        record["correct"]
        for record in records
    )

    accuracy = correct / total if total else 0.0

    per_route = {}
    f1_scores = []

    for route in ROUTE_LABELS:
        true_positive = confusion[route][route]

        support = sum(confusion[route].values())

        predicted_count = sum(
            confusion[actual][route]
            for actual in ROUTE_LABELS
        )

        false_positive = predicted_count - true_positive
        false_negative = support - true_positive

        precision = (
            true_positive / predicted_count
            if predicted_count
            else 0.0
        )

        recall = (
            true_positive / support
            if support
            else 0.0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )

        f1_scores.append(f1)

        per_route[route] = {
            "support": support,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

    macro_f1 = statistics.mean(f1_scores)

    latencies = [
        record["latency_ms"]
        for record in records
    ]

    sorted_latencies = sorted(latencies)

    p95_index = max(
        0,
        math.ceil(0.95 * len(sorted_latencies)) - 1,
    )

    return {
        "total_samples": total,
        "successful_predictions": sum(
            record["predicted_route"] != ERROR_LABEL
            for record in records
        ),
        "failed_predictions": sum(
            record["predicted_route"] == ERROR_LABEL
            for record in records
        ),
        "correct_predictions": correct,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "per_route": per_route,
        "confusion_matrix": confusion,
        "latency_ms": {
            "mean": statistics.mean(latencies),
            "median": statistics.median(latencies),
            "p95": sorted_latencies[p95_index],
            "min": min(latencies),
            "max": max(latencies),
        },
    }


async def evaluate(
    samples: list[dict],
    router: QwenLocalRouter,
) -> list[dict]:
    """Run the actual model against every evaluation sample."""

    records = []

    for index, sample in enumerate(samples, start=1):
        sample_id = sample["id"]
        routing_input = sample["routing_input"]
        expected = sample["expected_route"].value

        started_at = time.perf_counter()

        try:
            decision = await router.classify(routing_input)
            predicted = decision.route.value
            error = None

        except Exception as exc:
            predicted = ERROR_LABEL
            error = f"{type(exc).__name__}: {exc}"

        latency_ms = (
            time.perf_counter() - started_at
        ) * 1000

        correct = predicted == expected

        record = {
            "id": sample_id,
            "expected_route": expected,
            "predicted_route": predicted,
            "correct": correct,
            "latency_ms": round(latency_ms, 2),
            "error": error,
        }

        records.append(record)

        status = (
            "CORRECT"
            if correct
            else "ERROR"
            if predicted == ERROR_LABEL
            else "WRONG"
        )

        print(
            f"[{index}/{len(samples)}] "
            f"{sample_id:<20} "
            f"expected={expected:<15} "
            f"predicted={predicted:<15} "
            f"latency={latency_ms / 1000:.2f}s "
            f"{status}",
            flush=True,
        )

        if error:
            print(f"    Error: {error}", flush=True)

    return records


def print_report(metrics: dict) -> None:
    """Print a readable evaluation report."""

    print("\n" + "=" * 70)
    print("QWEN ROUTER EVALUATION REPORT")
    print("=" * 70)

    print(f"Total samples:          {metrics['total_samples']}")
    print(f"Successful predictions: {metrics['successful_predictions']}")
    print(f"Failed predictions:     {metrics['failed_predictions']}")
    print(f"Correct predictions:    {metrics['correct_predictions']}")

    print(f"\nAccuracy:               {metrics['accuracy']:.2%}")
    print(f"Macro F1:               {metrics['macro_f1']:.4f}")

    print("\nPER-ROUTE METRICS")
    print("-" * 70)

    print(
        f"{'Route':<18}"
        f"{'Support':>9}"
        f"{'Precision':>13}"
        f"{'Recall':>11}"
        f"{'F1':>11}"
    )

    for route, values in metrics["per_route"].items():
        print(
            f"{route:<18}"
            f"{values['support']:>9}"
            f"{values['precision']:>13.3f}"
            f"{values['recall']:>11.3f}"
            f"{values['f1']:>11.3f}"
        )

    print("\nCONFUSION MATRIX")
    print("-" * 70)

    labels = ROUTE_LABELS + [ERROR_LABEL]

    header = f"{'Actual / Pred':<18}"

    for label in labels:
        header += f"{label[:12]:>14}"

    print(header)

    matrix = metrics["confusion_matrix"]

    for actual in ROUTE_LABELS:
        row = f"{actual:<18}"

        for predicted in labels:
            row += f"{matrix[actual][predicted]:>14}"

        print(row)

    latency = metrics["latency_ms"]

    print("\nLATENCY")
    print("-" * 70)
    print(f"Mean:   {latency['mean'] / 1000:.2f} seconds")
    print(f"Median: {latency['median'] / 1000:.2f} seconds")
    print(f"P95:    {latency['p95'] / 1000:.2f} seconds")
    print(f"Min:    {latency['min'] / 1000:.2f} seconds")
    print(f"Max:    {latency['max'] / 1000:.2f} seconds")


async def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate the local Qwen routing model."
    )

    parser.add_argument(
        "--dataset",
        default="data/routing_eval.json",
    )

    parser.add_argument(
        "--report",
        default="reports/routing_eval_report.json",
    )

    parser.add_argument(
        "--model",
        default="qwen3-4b-local",
    )

    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:11434",
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
    )

    args = parser.parse_args()

    dataset_path = resolve_path(args.dataset)
    report_path = resolve_path(args.report)

    try:
        samples = load_dataset(dataset_path)

    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(
            f"Could not load evaluation dataset: {exc}",
            file=sys.stderr,
        )
        return 1

    print(f"Model: {args.model}")
    print(f"Dataset: {dataset_path}")
    print(f"Samples: {len(samples)}")
    print("\nStarting evaluation...\n")

    router = QwenLocalRouter(
        model=args.model,
        base_url=args.base_url,
        timeout=args.timeout,
    )

    records = await evaluate(samples, router)

    metrics = calculate_metrics(records)

    print_report(metrics)

    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model": args.model,
        "dataset": str(Path(args.dataset)),
        "metrics": metrics,
        "results": records,
    }

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print(f"\nDetailed report saved to: {report_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))