import asyncio
import json
import shutil
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from persian_gold_and_currency_assistant.divar.contracts import (
    DivarProviderError,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DIVAR_SERVER_PATH = PROJECT_ROOT / "integrations/divar-mcp/dist/index.js"


class DivarMCPProvider:
    """Read-only MCP client for the Divar MCP server."""

    ALLOWED_TOOLS = frozenset({"search_ads"})
    MAX_RESPONSE_BYTES = 2 * 1024 * 1024
    def __init__(
        self,
        server_path: Path = DIVAR_SERVER_PATH,
    ) -> None:
        self.server_path = server_path.resolve()
        self._exit_stack: AsyncExitStack | None = None
        self._session: ClientSession | None = None
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        """Start the MCP server and initialize a persistent session."""

        if self._session is not None:
            return

        node_path = shutil.which("node")

        if node_path is None:
            raise DivarProviderError(
                "Node.js was not found. Make sure Node.js is available in PATH."
            )

        if not self.server_path.is_file():
            raise DivarProviderError(
                f"Divar MCP server was not found: {self.server_path}"
            )

        stack = AsyncExitStack()

        try:
            server = StdioServerParameters(
                command=node_path,
                args=[str(self.server_path)],
                cwd=str(self.server_path.parent),
            )

            read_stream, write_stream = await stack.enter_async_context(
                stdio_client(server)
            )

            session = await stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )

            await session.initialize()

            self._exit_stack = stack
            self._session = session

        except Exception as exc:
            await stack.aclose()

            if isinstance(exc, DivarProviderError):
                raise

            raise DivarProviderError(
                f"Could not initialize the Divar MCP connection: {exc}"
            ) from exc

    async def close(self) -> None:
        """Close the MCP session and its underlying Node.js process."""

        async with self._lock:
            stack = self._exit_stack

            self._session = None
            self._exit_stack = None

            if stack is not None:
                await stack.aclose()

    async def search_ads(
        self,
        *,
        query: str,
        city: str = "tehran",
        category: str | None = None,
        min_price_toman: int | None = None,
        max_price_toman: int | None = None,
        limit: int = 10,
    ) -> dict[str, object]:
        """Execute an allowlisted read-only search tool."""

        normalized_query = query.strip()

        if not normalized_query:
            raise ValueError("Search query cannot be empty.")

        if not 1 <= limit <= 30:
            raise ValueError("Limit must be between 1 and 30.")

        if (
            min_price_toman is not None
            and min_price_toman < 0
        ):
            raise ValueError("Minimum price cannot be negative.")

        if (
            max_price_toman is not None
            and max_price_toman < 0
        ):
            raise ValueError("Maximum price cannot be negative.")

        if (
            min_price_toman is not None
            and max_price_toman is not None
            and min_price_toman > max_price_toman
        ):
            raise ValueError(
                "Minimum price cannot exceed maximum price."
            )

        arguments: dict[str, Any] = {
            "query": normalized_query,
            "city": city,
            "limit": limit,
        }

        if category is not None:
            arguments["category"] = category

        if min_price_toman is not None:
            arguments["min_price_toman"] = min_price_toman

        if max_price_toman is not None:
            arguments["max_price_toman"] = max_price_toman

        return await self._call_tool(
            tool_name="search_ads",
            arguments=arguments,
        )

    async def _call_tool(
        self,
        *,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> dict[str, object]:
        """Call an explicitly allowlisted MCP tool."""

        if tool_name not in self.ALLOWED_TOOLS:
            raise DivarProviderError(
                f"MCP tool is not allowed: {tool_name}"
            )

        async with self._lock:
            if self._session is None:
                raise DivarProviderError(
                    "Divar MCP provider is not connected."
                )

            try:
                result = await self._session.call_tool(
                    tool_name,
                    arguments,
                )

            except Exception as exc:
                raise DivarProviderError(
                    "Divar MCP request failed."
                ) from exc
        if result.is_error:
            raise DivarProviderError(
                "Divar MCP tool execution failed."
            )
        for item in result.content:
            if not hasattr(item, "text"):
                continue

            if len(item.text.encode("utf-8")) > self.MAX_RESPONSE_BYTES:
                raise DivarProviderError(
                    "Divar MCP response exceeds the maximum allowed size."
                )
            try:
                payload = json.loads(item.text)
            except json.JSONDecodeError as exc:
                raise DivarProviderError(
                    "Divar MCP returned invalid JSON."
                ) from exc

            if not isinstance(payload, dict):
                raise DivarProviderError(
                    "Divar MCP returned an unexpected response structure."
                )

            items = payload.get("items")

            if not isinstance(items, list):
                raise DivarProviderError(
                    "Divar MCP response does not contain a valid items list."
                )

            if not all(isinstance(item, dict) for item in items):
                raise DivarProviderError(
                    "Divar MCP response contains invalid listing items."
                )

            return payload
        raise DivarProviderError(
            "Divar MCP response did not contain a text payload."
        )
