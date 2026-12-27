from typing import Protocol

from persian_gold_and_currency_assistant.routing.contracts import (
    RoutingDecision,
    RoutingInput,
)


class Router(Protocol):
    """Common interface for all router implementations."""

    async def classify(
        self,
        routing_input: RoutingInput,
    ) -> RoutingDecision:
        """Classify a user request and return a routing decision."""
        ...