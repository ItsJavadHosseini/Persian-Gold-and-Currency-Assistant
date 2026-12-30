import json

import pytest

from persian_gold_and_currency_assistant.divar.contracts import (
    DivarProviderError,
)
from persian_gold_and_currency_assistant.divar.mcp_provider import (
    DivarMCPProvider,
)


class FakeContent:
    def __init__(self, text=None):
        self.text = text


class FakeMCPResult:
    def __init__(self, content=None, is_error=False):
        self.content = content or []
        self.is_error = is_error


class FakeMCPSession:
    def __init__(self, result):
        self.result = result
        self.last_tool_name = None
        self.last_arguments = None

    async def call_tool(self, tool_name, arguments):
        self.last_tool_name = tool_name
        self.last_arguments = arguments
        return self.result


def create_provider(result=None):
    provider = DivarMCPProvider()
    provider._session = FakeMCPSession(
        result
        or FakeMCPResult(
            content=[
                FakeContent(
                    json.dumps(
                        {
                            "items": [],
                            "returned": 0,
                            "candidates": 0,
                        }
                    )
                )
            ]
        )
    )
    return provider


@pytest.mark.asyncio
async def test_call_tool_returns_valid_json_payload():
    provider = create_provider()

    result = await provider._call_tool(
        tool_name="search_ads",
        arguments={"query": "پراید"},
    )

    assert result["items"] == []
    assert result["returned"] == 0


@pytest.mark.asyncio
async def test_call_tool_rejects_unknown_tools():
    provider = create_provider()

    with pytest.raises(DivarProviderError):
        await provider._call_tool(
            tool_name="ad_details",
            arguments={"token": "ad-001"},
        )


@pytest.mark.asyncio
async def test_call_tool_rejects_disconnected_provider():
    provider = DivarMCPProvider()

    with pytest.raises(
        DivarProviderError,
        match="not connected",
    ):
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )


@pytest.mark.asyncio
async def test_call_tool_raises_when_mcp_returns_error():
    provider = create_provider(
        FakeMCPResult(
            content=[FakeContent("MCP internal error")],
            is_error=True,
        )
    )

    with pytest.raises(
        DivarProviderError,
        match="tool execution failed",
    ) as exc_info:
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )

    assert "MCP internal error" not in str(exc_info.value)

@pytest.mark.asyncio
async def test_call_tool_rejects_invalid_json():
    provider = create_provider(
        FakeMCPResult(
            content=[FakeContent("not valid json")]
        )
    )

    with pytest.raises(
        DivarProviderError,
        match="invalid JSON",
    ):
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )


@pytest.mark.asyncio
async def test_call_tool_rejects_non_object_response():
    provider = create_provider(
        FakeMCPResult(
            content=[FakeContent(json.dumps(["ad-001"]))]
        )
    )

    with pytest.raises(
        DivarProviderError,
        match="unexpected response structure",
    ):
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )


@pytest.mark.asyncio
async def test_call_tool_rejects_response_without_items():
    provider = create_provider(
        FakeMCPResult(
            content=[
                FakeContent(json.dumps({"returned": 0}))
            ]
        )
    )

    with pytest.raises(
        DivarProviderError,
        match="valid items list",
    ):
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )


@pytest.mark.asyncio
async def test_call_tool_rejects_non_list_items():
    provider = create_provider(
        FakeMCPResult(
            content=[
                FakeContent(
                    json.dumps({"items": {"token": "ad-001"}})
                )
            ]
        )
    )

    with pytest.raises(
        DivarProviderError,
        match="valid items list",
    ):
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )

@pytest.mark.asyncio
async def test_call_tool_rejects_invalid_listing_items():
    provider = create_provider(
        FakeMCPResult(
            content=[
                FakeContent(
                    json.dumps(
                        {
                            "items": [
                                {"token": "ad-001", "title": "پراید"},
                                "unexpected text",
                                None,
                                123,
                            ]
                        }
                    )
                )
            ]
        )
    )

    with pytest.raises(
        DivarProviderError,
        match="invalid listing items",
    ):
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )

@pytest.mark.asyncio
async def test_call_tool_rejects_response_without_text_payload():
    provider = create_provider(
        FakeMCPResult(content=[])
    )

    with pytest.raises(
        DivarProviderError,
        match="text payload",
    ):
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )


@pytest.mark.asyncio
async def test_search_ads_sends_validated_arguments():
    provider = create_provider()

    result = await provider.search_ads(
        query="  پراید  ",
        city="tehran",
        limit=5,
        min_price_toman=100_000_000,
        max_price_toman=500_000_000,
    )

    assert result["items"] == []

    assert provider._session.last_tool_name == "search_ads"

    assert provider._session.last_arguments == {
        "query": "پراید",
        "city": "tehran",
        "limit": 5,
        "min_price_toman": 100_000_000,
        "max_price_toman": 500_000_000,
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kwargs",
    [
        {"query": ""},
        {"query": "پراید", "limit": 0},
        {"query": "پراید", "limit": 31},
        {"query": "پراید", "min_price_toman": -1},
        {"query": "پراید", "max_price_toman": -1},
        {
            "query": "پراید",
            "min_price_toman": 500,
            "max_price_toman": 100,
        },
    ],
)
async def test_search_ads_rejects_invalid_arguments(kwargs):
    provider = create_provider()

    with pytest.raises(ValueError):
        await provider.search_ads(**kwargs)


@pytest.mark.asyncio
async def test_call_tool_rejects_oversized_response():
    oversized_payload = json.dumps(
        {
            "items": [
                {
                    "token": "ad-001",
                    "title": "x" * (2 * 1024 * 1024),
                }
            ]
        }
    )

    provider = create_provider(
        FakeMCPResult(
            content=[FakeContent(oversized_payload)]
        )
    )

    with pytest.raises(
        DivarProviderError,
        match="maximum allowed size",
    ):
        await provider._call_tool(
            tool_name="search_ads",
            arguments={"query": "پراید"},
        )