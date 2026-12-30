import pytest

from persian_gold_and_currency_assistant.divar.contracts import (
    DivarProviderError,
)
from persian_gold_and_currency_assistant.orchestration.handlers.divar_search import (
    DivarSearchHandler,
    extract_search_query,
    is_safe_http_url,
)

class FakeDivarProvider:
    """Fake provider for isolated handler tests."""

    def __init__(self, result=None, error=None):
        self.result = result or {}
        self.error = error
        self.last_query = None

    async def search_ads(self, **kwargs):
        self.last_query = kwargs

        if self.error:
            raise self.error

        return self.result


@pytest.mark.asyncio
async def test_handler_returns_valid_ads_and_filters_invalid_items():
    provider = FakeDivarProvider(
        result={
            "items": [
                {
                    "token": "ad-001",
                    "title": "پراید مدل ۱۳۹۹",
                    "price_toman": 750_000_000,
                    "price_is_placeholder": False,
                    "negotiable": False,
                    "city": "تهران",
                    "district": "تهرانسر",
                    "time_ago": "۱ ساعت پیش",
                    "image_count": 3,
                    "url": "https://divar.ir/v/ad-001",
                    "phone": "09120000000",
                    "latitude": 35.0,
                    "longitude": 51.0,
                },
                {
                    "token": "ad-002",
                    "title": "پراید مدل ۱۳۹۸",
                    "price_toman": 1000,
                    "price_is_placeholder": True,
                    "negotiable": False,
                    "url": "https://divar.ir/v/ad-002",
                },
                {
                    "token": "ad-003",
                    "title": "آگهی بدون لینک",
                    "price_toman": 500_000_000,
                },
            ],
            "returned": 3,
            "candidates": 20,
            "has_next_page": True,
        }
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("پراید")

    assert result["data"]["status"] == "success"

    ads = result["data"]["ads"]

    # Only listings with valid token, title, and URL should remain.
    assert len(ads) == 2

    assert ads[0]["token"] == "ad-001"
    assert ads[0]["price_toman"] == 750_000_000
    assert ads[0]["price_label"] == "قیمت پیشنهادی فروشنده: 750,000,000 تومان"

    # Placeholder prices must not be presented as valid prices.
    assert ads[1]["token"] == "ad-002"
    assert ads[1]["price_toman"] is None
    assert ads[1]["price_is_placeholder"] is True

    # Sensitive or unnecessary raw fields must not be exposed.
    assert "phone" not in ads[0]
    assert "latitude" not in ads[0]
    assert "longitude" not in ads[0]

    assert provider.last_query["query"] == "پراید"


@pytest.mark.asyncio
async def test_handler_returns_safe_message_when_provider_fails():
    provider = FakeDivarProvider(
        error=DivarProviderError("MCP connection failed")
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("پراید")

    assert result["data"]["status"] == "provider_unavailable"
    assert "دیوار" in result["message"]


@pytest.mark.asyncio
async def test_handler_handles_empty_search_results():
    provider = FakeDivarProvider(
        result={
            "items": [],
            "returned": 0,
            "candidates": 0,
            "has_next_page": False,
        }
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("خودروی پیدا نشد")

    assert result["data"]["status"] == "success"
    assert result["data"]["ads"] == []
    assert "پیدا نشد" in result["message"]


@pytest.mark.asyncio
async def test_handler_uses_default_city_and_limit():
    provider = FakeDivarProvider(
        result={
            "items": [],
            "returned": 0,
            "candidates": 0,
        }
    )

    handler = DivarSearchHandler(provider)
    await handler.handle("پراید")

    assert provider.last_query["city"] == "tehran"
    assert provider.last_query["limit"] == 10


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("در دیوار دنبال پراید در تهران بگرد", "پراید"),
        ("دنبال پژو ۲۰۶ بگرد", "پژو ۲۰۶"),
        ("آگهی‌های آپارتمان در تهران", "آپارتمان"),
        ("تو دیوار دنبال لپ‌تاپ بگرد", "لپ‌تاپ"),
        ("پراید", "پراید"),
    ],
)
def test_extract_search_query(message, expected):
    assert extract_search_query(message) == expected


@pytest.mark.asyncio
async def test_handler_sends_extracted_query_to_provider():
    provider = FakeDivarProvider(
        result={
            "items": [],
            "returned": 0,
            "candidates": 0,
        }
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("در دیوار دنبال پراید در تهران بگرد")

    assert result["data"]["status"] == "success"
    assert provider.last_query["query"] == "پراید"
    assert result["data"]["query"] == "در دیوار دنبال پراید در تهران بگرد"
    assert result["data"]["search_query"] == "پراید"


@pytest.mark.asyncio
async def test_handler_rejects_empty_extracted_query():
    provider = FakeDivarProvider()
    handler = DivarSearchHandler(provider)

    result = await handler.handle("در دیوار دنبال بگرد")

    assert result["data"]["status"] == "invalid_query"
    assert provider.last_query is None

@pytest.mark.asyncio
async def test_handler_discloses_when_requested_city_was_not_applied():
    provider = FakeDivarProvider(
        result={
            "items": [],
            "returned": 0,
            "candidates": 0,
            "city_applied": False,
            "city_applied_note": (
                "Requested Tehran, but results include Karaj."
            ),
        }
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("پراید", city="tehran")

    assert result["data"]["status"] == "success"
    assert result["data"]["city_applied"] is False
    assert "Karaj" in result["data"]["city_applied_note"]
    assert "محدوده شهر" in result["message"]


@pytest.mark.asyncio
async def test_handler_does_not_add_city_warning_when_city_was_applied():
    provider = FakeDivarProvider(
        result={
            "items": [],
            "returned": 0,
            "candidates": 0,
        }
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("پراید", city="tehran")

    assert result["data"]["status"] == "success"
    assert "city_applied" not in result["data"]
    assert "محدوده شهر" not in result["message"]


@pytest.mark.asyncio
async def test_handler_exposes_only_allowlisted_ad_fields():
    provider = FakeDivarProvider(
        result={
            "items": [
                {
                    "token": "safe-token",
                    "title": "پراید مدل ۱۳۹۹",
                    "price_toman": 750_000_000,
                    "price_is_placeholder": False,
                    "negotiable": False,
                    "city": "تهران",
                    "district": "تهرانسر",
                    "time_ago": "۱ ساعت پیش",
                    "image_count": 3,
                    "thumbnail": "https://example.com/image.jpg",
                    "url": "https://divar.ir/v/safe-token",

                    # Sensitive or unnecessary fields must never reach the API.
                    "phone": "09120000000",
                    "contact_uuid": "private-contact-id",
                    "latitude": 35.0,
                    "longitude": 51.0,
                    "location": {"lat": 35.0, "lng": 51.0},
                    "map": {"coordinates": [51.0, 35.0]},
                    "description": "Private seller information",
                    "seller_name": "Private Seller",
                    "seller_id": "private-seller-id",
                    "chat_url": "https://example.com/chat",
                }
            ],
            "returned": 1,
            "candidates": 1,
        }
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("پراید")

    assert result["data"]["status"] == "success"

    ad = result["data"]["ads"][0]

    expected_fields = {
        "token",
        "title",
        "price_toman",
        "price_label",
        "price_is_placeholder",
        "negotiable",
        "city",
        "district",
        "time_ago",
        "image_count",
        "thumbnail",
        "url",
    }

    assert set(ad.keys()) == expected_fields

    serialized_ad = str(ad)

    forbidden_values = [
        "09120000000",
        "private-contact-id",
        "private-seller-id",
        "Private Seller",
        "Private seller information",
        "35.0",
        "51.0",
        "chat_url",
    ]

    for value in forbidden_values:
        assert value not in serialized_ad
@pytest.mark.parametrize(
    "url",
    [
        "https://divar.ir/v/ad-001",
        "http://divar.ir/v/ad-001",
        "https://example.com/image.jpg",
        " https://divar.ir/v/ad-001 ",
    ],
)
def test_is_safe_http_url_accepts_valid_urls(url):
    assert is_safe_http_url(url) is True


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "data:image/png;base64,AAAA",
        "file:///etc/passwd",
        "/v/ad-001",
        "ftp://example.com/file",
        "https://user:password@divar.ir/v/ad-001",
        "https://user@divar.ir/v/ad-001",
        "https://[",
        "http://",
        "",
        None,
        123,
    ],
)
def test_is_safe_http_url_rejects_unsafe_urls(url):
    assert is_safe_http_url(url) is False


@pytest.mark.asyncio
async def test_handler_rejects_ads_with_unsafe_urls():
    provider = FakeDivarProvider(
        result={
            "items": [
                {
                    "token": "unsafe-ad",
                    "title": "Unsafe listing",
                    "url": "javascript:alert(1)",
                },
                {
                    "token": "safe-ad",
                    "title": "Safe listing",
                    "url": "https://divar.ir/v/safe-ad",
                },
            ],
            "returned": 2,
            "candidates": 2,
        }
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("پراید")

    ads = result["data"]["ads"]

    assert len(ads) == 1
    assert ads[0]["token"] == "safe-ad"


@pytest.mark.asyncio
async def test_handler_removes_unsafe_thumbnail_urls():
    provider = FakeDivarProvider(
        result={
            "items": [
                {
                    "token": "ad-001",
                    "title": "پراید مدل ۱۳۹۹",
                    "url": "https://divar.ir/v/ad-001",
                    "thumbnail": "javascript:alert(1)",
                }
            ],
            "returned": 1,
            "candidates": 1,
        }
    )

    handler = DivarSearchHandler(provider)
    result = await handler.handle("پراید")

    ads = result["data"]["ads"]

    assert len(ads) == 1
    assert ads[0]["thumbnail"] is None