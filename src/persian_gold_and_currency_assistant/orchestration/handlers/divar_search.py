import re
from urllib.parse import urlparse
from persian_gold_and_currency_assistant.divar.contracts import (
    DivarProviderError,
    DivarSearchProvider,
)


def extract_search_query(message: str) -> str:
    """Extract the actual listing query from a Persian user message."""

    query = message.strip()

    # Remove common Persian search-intent prefixes.
    query = re.sub(r"^(?:لطفاً\s*)?", "", query)
    query = re.sub(r"^(?:(?:در|تو)\s+دیوار\s+)?", "", query)
    query = re.sub(r"^(?:(?:دنبال|جستجوی|جست‌وجوی)\s+)", "", query)
    query = re.sub(r"^(?:(?:آگهی(?:‌های)?|مورد)\s+)", "", query)

    # Remove common search-intent suffixes.
    query = re.sub(
        r"\s+(?:را\s+)?(?:پیدا\s+کن|پیدا\s+کنید|بگرد|جستجو\s+کن|جست‌وجو\s+کن)$",
        "",
        query,
    )

    query = re.sub(
        r"\s+در\s+(?:شهر\s+)?(?:تهران|کرج|مشهد|اصفهان|شیراز|تبریز|قم|رشت)$",
        "",
        query,
    )

    query = re.sub(
        r"\s+تو\s+(?:تهران|کرج|مشهد|اصفهان|شیراز|تبریز|قم|رشت)$",
        "",
        query,
    )

    query = re.sub(r"^[\s،,.؛:!?؟]+|[\s،,.؛:!?؟]+$", "", query)
    query = re.sub(r"\s+", " ", query)

    # Reject generic search commands without a listing subject.
    generic_terms = {
        "بگرد",
        "جستجو کن",
        "جست‌وجو کن",
        "پیدا کن",
        "پیدا کنید",
    }

    if query in generic_terms:
        return ""

    return query.strip()

def is_safe_http_url(value: object) -> bool:
    """Return whether a URL uses a safe HTTP or HTTPS scheme."""

    if not isinstance(value, str) or not value.strip():
        return False

    try:
        parsed = urlparse(value.strip())
        hostname = parsed.hostname

        return (
            parsed.scheme.lower() in {"http", "https"}
            and bool(parsed.netloc)
            and bool(hostname)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False

class DivarSearchHandler:
    """Handle read-only searches across public Divar listings."""

    def __init__(
        self,
        provider: DivarSearchProvider,
    ) -> None:
        self.provider = provider

    async def handle(
        self,
        message: str,
        *,
        city: str = "tehran",
        category: str | None = None,
        min_price_toman: int | None = None,
        max_price_toman: int | None = None,
        limit: int = 10,
    ) -> dict[str, object]:
        """Search listings and produce a user-facing response."""

        search_query = extract_search_query(message)

        if not search_query:
            return {
                "message": "لطفاً مشخص کنید دنبال چه آگهی‌ای هستید.",
                "data": {
                    "status": "invalid_query",
                    "route": "divar_search",
                    "query": message,
                },
            }

        try:
            result = await self.provider.search_ads(
                query=search_query,
                city=city,
                category=category,
                min_price_toman=min_price_toman,
                max_price_toman=max_price_toman,
                limit=limit,
            )

        except DivarProviderError:
            return {
                "message": (
                    "در حال حاضر امکان دریافت آگهی‌های دیوار وجود ندارد. "
                    "لطفاً کمی بعد دوباره تلاش کنید."
                ),
                "data": {
                    "status": "provider_unavailable",
                    "route": "divar_search",
                },
            }

        raw_items = result.get("items", [])

        if not isinstance(raw_items, list):
            raise ValueError("Invalid Divar provider response: items.")

        ads: list[dict[str, object]] = []

        for item in raw_items:
            if not isinstance(item, dict):
                continue

            token = item.get("token")
            title = item.get("title")
            url = item.get("url")

            if not (
                isinstance(token, str)
                and token.strip()
                and isinstance(title, str)
                and title.strip()
                and is_safe_http_url(url)
            ):
                continue

            raw_price = item.get("price_toman")
            placeholder = item.get("price_is_placeholder") is True

            price_toman = (
                raw_price
                if isinstance(raw_price, int)
                and not isinstance(raw_price, bool)
                and raw_price >= 0
                and not placeholder
                else None
            )

            ad: dict[str, object] = {
                "token": token,
                "title": title,
                "price_toman": price_toman,
                "price_label": (
                    f"قیمت پیشنهادی فروشنده: {price_toman:,} تومان"
                    if price_toman is not None
                    else "قیمت معتبر درج نشده است"
                ),
                "price_is_placeholder": placeholder,
                "negotiable": item.get("negotiable") is True,
                "city": item.get("city"),
                "district": item.get("district"),
                "time_ago": item.get("time_ago"),
                "image_count": item.get("image_count", 0),
                "thumbnail": (
                    item.get("thumbnail")
                    if is_safe_http_url(item.get("thumbnail"))
                    else None
                ),
                "url": url,
            }

            ads.append(ad)

        returned = result.get("returned", len(ads))
        candidates = result.get("candidates", returned)

        # Preserve the provider's city-scope validation metadata.
        city_applied = result.get("city_applied")
        city_applied_note = result.get("city_applied_note")

        city_warning = (
            isinstance(city_applied, bool)
            and city_applied is False
        )

        if not ads:
            message_text = (
                "آگهی‌ای مطابق عبارت جست‌وجوی شما پیدا نشد. "
                "می‌توانید عبارت یا محدوده جست‌وجو را تغییر دهید."
            )
        else:
            message_text = (
                f"{len(ads)} آگهی مرتبط در دیوار پیدا شد. "
                "قیمت‌های نمایش‌داده‌شده، قیمت پیشنهادی فروشندگان هستند "
                "و لزوماً قیمت معامله‌شده یا قیمت رسمی بازار نیستند."
            )

        if city_warning:
            warning_text = (
                "هشدار: محدوده شهر در نتایج دیوار به‌درستی اعمال نشده است. "
                "ممکن است بعضی آگهی‌ها متعلق به شهرهای دیگری باشند."
            )

            message_text = f"{message_text} {warning_text}"

        data: dict[str, object] = {
            "status": "success",
            "route": "divar_search",
            "query": message,
            "search_query": search_query,
            "city": city,
            "returned": returned,
            "candidates": candidates,
            "has_next_page": result.get("has_next_page", False),
            "ads": ads,
            "attribution": (
                "منبع: آگهی‌های عمومی دیوار. "
                "قیمت و موجودی آگهی‌ها ممکن است تغییر کند؛ "
                "اطلاعات را در صفحه اصلی آگهی بررسی کنید."
            ),
        }

        if isinstance(city_applied, bool):
            data["city_applied"] = city_applied

        if isinstance(city_applied_note, str) and city_applied_note.strip():
            data["city_applied_note"] = city_applied_note

        return {
            "message": message_text,
            "data": data,
        }