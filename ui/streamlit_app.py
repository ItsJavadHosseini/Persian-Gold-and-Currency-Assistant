
import os
from typing import Any

import httpx
import streamlit as st


API_BASE_URL = os.getenv(
    "ASSISTANT_API_URL",
    "http://127.0.0.1:8001",
).rstrip("/")

CHAT_ENDPOINT = f"{API_BASE_URL}/api/v1/chat"
PRICES_ENDPOINT = f"{API_BASE_URL}/api/v1/prices/latest"
GMAIL_DRAFT_ENDPOINT = f"{API_BASE_URL}/api/v1/gmail/drafts"


ROUTE_LABELS = {
    "rag": "پاسخ مبتنی بر اسناد",
    "quote": "استعلام قیمت",
    "calculation": "محاسبات",
    "divar_search": "جست‌وجوی دیوار",
    "email_draft": "آماده‌سازی ایمیل",
    "clarification": "نیازمند توضیح بیشتر",
    "out_of_scope": "خارج از حوزه دستیار",
}


FRESHNESS_LABELS = {
    "fresh": "به‌روز",
    "stale": "قدیمی",
    "unknown": "نامشخص",
}


st.set_page_config(
    page_title="دستیار هوشمند طلا و ارز",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)


def initialize_session() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "conversation_history" not in st.session_state:
        st.session_state.conversation_history = []


def format_number(value: Any) -> str:
    try:
        return f"{float(value):,.0f}"
    except (TypeError, ValueError):
        return str(value)


def api_get(endpoint: str) -> Any:
    response = httpx.get(endpoint, timeout=20)
    response.raise_for_status()
    return response.json()


def send_message(
    message: str,
    history: list[dict[str, str]],
) -> dict[str, Any]:
    payload = {
        "message": message,
        "conversation_history": history,
    }

    response = httpx.post(
        CHAT_ENDPOINT,
        json=payload,
        timeout=180,
    )
    response.raise_for_status()

    return response.json()


def create_gmail_draft(
    *,
    to: str,
    subject: str,
    body: str,
) -> dict[str, Any]:
    payload = {
        "to": to,
        "subject": subject,
        "body": body,
        "confirmed": True,
    }

    response = httpx.post(
        GMAIL_DRAFT_ENDPOINT,
        json=payload,
        timeout=30,
    )
    response.raise_for_status()

    return response.json()


def render_price_data(data: dict[str, Any]) -> None:
    quotes = data.get("quotes", [])

    if not quotes:
        return

    st.markdown("#### جزئیات قیمت")

    for quote in quotes:
        with st.container(border=True):
            col1, col2, col3 = st.columns(3)

            col1.metric(
                "قیمت پیشنهادی ثبت‌شده",
                f"{format_number(quote.get('value_toman'))} تومان",
            )

            col2.metric(
                "منبع",
                str(quote.get("source_id", "نامشخص")),
            )

            freshness = quote.get("freshness", "unknown")
            col3.metric(
                "تازگی داده",
                FRESHNESS_LABELS.get(freshness, freshness),
            )

            st.caption(
                f"زمان دریافت: {quote.get('retrieved_at', 'نامشخص')}"
            )

            source_url = quote.get("source_url")
            if source_url:
                st.markdown(f"[مشاهده منبع]({source_url})")


def render_calculation_data(data: dict[str, Any]) -> None:
    calculation_type = data.get("calculation_type")

    if not calculation_type:
        return

    labels = {
        "total": "محاسبه ارزش کل",
        "conversion": "تبدیل مبلغ",
        "comparison": "مقایسه قیمت‌ها",
    }

    st.markdown(
        f"#### {labels.get(calculation_type, 'نتیجه محاسبه')}"
    )

    if calculation_type == "total":
        col1, col2, col3 = st.columns(3)
        col1.metric("مقدار", data.get("quantity", "-"))
        col2.metric("قیمت واحد", format_number(data.get("unit_price")))
        col3.metric("ارزش کل", format_number(data.get("result")))

    elif calculation_type == "conversion":
        col1, col2, col3 = st.columns(3)
        col1.metric("مبلغ اولیه", format_number(data.get("amount")))
        col2.metric("قیمت هر واحد", format_number(data.get("unit_price")))
        col3.metric("مقدار قابل خرید", data.get("result", "-"))

    elif calculation_type == "comparison":
        col1, col2, col3 = st.columns(3)
        col1.metric("قیمت اول", format_number(data.get("first_price")))
        col2.metric("قیمت دوم", format_number(data.get("second_price")))
        col3.metric("اختلاف", format_number(data.get("difference")))

        st.caption(
            f"درصد اختلاف: {data.get('percentage_difference', '-')}٪"
        )


def render_divar_data(data: dict[str, Any]) -> None:
    ads = data.get("ads", [])

    if not ads:
        return

    st.markdown(f"#### آگهی‌های دیوار ({len(ads)})")

    if data.get("city_applied") is False:
        st.warning(
            "محدوده شهر به‌درستی اعمال نشده است؛ "
            "پیش از تصمیم‌گیری، شهر هر آگهی را بررسی کنید."
        )

        note = data.get("city_applied_note")
        if note:
            st.caption(note)

    for ad in ads:
        with st.container(border=True):
            col1, col2 = st.columns([1, 3])

            thumbnail = ad.get("thumbnail")
            if thumbnail:
                col1.image(thumbnail, width=150)

            with col2:
                st.markdown(f"**{ad.get('title', 'بدون عنوان')}**")

                st.write(ad.get("price_label", "قیمت معتبر درج نشده است"))

                location = "، ".join(
                    str(value)
                    for value in [
                        ad.get("city"),
                        ad.get("district"),
                    ]
                    if value
                )

                if location:
                    st.caption(location)

                url = ad.get("url")
                if url:
                    st.markdown(f"[مشاهده آگهی در دیوار]({url})")

    attribution = data.get("attribution")
    if attribution:
        st.caption(attribution)


def render_rag_data(data: dict[str, Any]) -> None:
    chunks = data.get("retrieved_chunks", [])

    if not chunks:
        return

    with st.expander(
        f"منابع استفاده‌شده ({len(chunks)})",
        expanded=False,
    ):
        for index, chunk in enumerate(chunks, start=1):
            st.markdown(
                f"**{index}. {chunk.get('title', 'بدون عنوان')}**"
            )

            score = chunk.get("score")
            if score is not None:
                st.caption(f"امتیاز بازیابی: {score:.3f}")

            source_url = chunk.get("source_url")
            if source_url:
                st.markdown(f"[مشاهده منبع]({source_url})")

            st.divider()


def render_email_draft_data(
    data: dict[str, Any],
    message_index: int,
) -> None:
    status = data.get("status")

    if status == "created":
        st.success("پیش‌نویس ایمیل با موفقیت در Gmail ذخیره شد.")

        draft_id = data.get("draft_id")
        if draft_id:
            st.caption(f"Draft ID: {draft_id}")

        return

    if status != "pending_confirmation":
        if status == "not_configured":
            st.warning("قابلیت آماده‌سازی ایمیل در دسترس نیست.")
        return

    st.markdown("#### بررسی و ویرایش پیش‌نویس ایمیل")

    recipient_key = f"email_to_{message_index}"
    subject_key = f"email_subject_{message_index}"
    body_key = f"email_body_{message_index}"
    button_key = f"save_email_draft_{message_index}"

    recipient = st.text_input(
        "گیرنده ایمیل",
        value=data.get("to") or "",
        key=recipient_key,
        placeholder="example@gmail.com",
    )

    subject = st.text_input(
        "موضوع ایمیل",
        value=data.get("subject", ""),
        key=subject_key,
    )

    body = st.text_area(
        "متن ایمیل",
        value=data.get("body", ""),
        height=250,
        key=body_key,
    )

    st.caption(
        "با تأیید شما، پیش‌نویس در حساب Gmail متصل‌شده ذخیره می‌شود. "
        "هیچ ایمیلی ارسال نخواهد شد."
    )

    if st.button(
        "تأیید و ذخیره پیش‌نویس در Gmail",
        key=button_key,
        type="primary",
        use_container_width=True,
    ):
        recipient = recipient.strip()
        subject = subject.strip()
        body = body.strip()

        if not recipient or not subject or not body:
            st.warning(
                "لطفاً گیرنده، موضوع و متن ایمیل را تکمیل کنید."
            )
            return

        try:
            with st.spinner("در حال ذخیره پیش‌نویس در Gmail..."):
                result = create_gmail_draft(
                    to=recipient,
                    subject=subject,
                    body=body,
                )

            data["status"] = "created"
            data["draft_id"] = result.get("draft_id")
            data["thread_id"] = result.get("thread_id")

            st.success("پیش‌نویس با موفقیت ذخیره شد.")
            st.rerun()

        except httpx.HTTPStatusError as exc:
            st.error(
                "ذخیره پیش‌نویس ناموفق بود. "
                f"کد وضعیت API: {exc.response.status_code}"
            )

        except httpx.HTTPError:
            st.error(
                "ارتباط با Gmail API برقرار نشد. "
                "وضعیت اتصال Backend را بررسی کنید."
            )


def render_response_data(
    route: str,
    data: dict[str, Any],
    message_index: int | None = None,
) -> None:
    if route == "quote":
        render_price_data(data)

    elif route == "calculation":
        render_calculation_data(data)

    elif route == "divar_search":
        render_divar_data(data)

    elif route == "rag":
        render_rag_data(data)

    elif route == "email_draft" and message_index is not None:
        render_email_draft_data(data, message_index)


def render_assistant_message(
    message: dict[str, Any],
    message_index: int,
) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message["role"] != "assistant":
            return

        route = message.get("route")
        data = message.get("data", {})

        if route:
            st.caption(
                f"مسیر پردازش: {ROUTE_LABELS.get(route, route)}"
            )

        if data:
            render_response_data(
                route,
                data,
                message_index=message_index,
            )


def render_sidebar() -> None:
    with st.sidebar:
        st.title("دستیار طلا و ارز")

        st.caption(
            "سامانه هوشمند قیمت، محاسبات، اسناد و آگهی‌های دیوار"
        )

        st.divider()

        if st.button("گفت‌وگوی جدید", use_container_width=True):
            st.session_state.messages = []
            st.session_state.conversation_history = []
            st.rerun()

        st.markdown("### وضعیت سرویس")

        if st.button("بررسی اتصال API", use_container_width=True):
            try:
                result = api_get(f"{API_BASE_URL}/health")
                st.success(f"API: {result.get('status', 'available')}")
            except httpx.HTTPError:
                st.error("ارتباط با API برقرار نشد.")

        st.divider()

        st.markdown("### قیمت‌های بازار")

        if st.button("دریافت آخرین قیمت‌ها", use_container_width=True):
            try:
                prices = api_get(PRICES_ENDPOINT)
                st.session_state.latest_prices = prices
            except httpx.HTTPError:
                st.error("دریافت قیمت‌ها ناموفق بود.")

        for instrument in st.session_state.get("latest_prices", []):
            st.markdown(f"**{instrument.get('instrument', '')}**")

            for quote in instrument.get("quotes", []):
                normalized = quote.get("normalized_price", {})
                freshness = quote.get("freshness", {}).get(
                    "status",
                    "unknown",
                )

                value = normalized.get("value")
                unit = normalized.get("unit", "")

                st.write(
                    f"{format_number(value)} {unit}"
                )
                st.caption(
                    f"{quote.get('quote', {}).get('source_id', '')}"
                    f" | {FRESHNESS_LABELS.get(freshness, freshness)}"
                )


def main() -> None:
    initialize_session()
    render_sidebar()

    st.title("دستیار هوشمند طلا و ارز")
    st.caption(
        "پرسش خود را درباره قیمت طلا، ارز، محاسبات، اسناد، "
        "آگهی‌های دیوار یا نوشتن ایمیل مطرح کنید."
    )

    for index, message in enumerate(st.session_state.messages):
        render_assistant_message(message, index)

    prompt = st.chat_input("پیام خود را بنویسید...")

    if not prompt or not prompt.strip():
        return

    prompt = prompt.strip()

    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt,
        }
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("در حال پردازش درخواست..."):
            try:
                result = send_message(
                    prompt,
                    st.session_state.conversation_history,
                )

                answer = result["message"]
                decision = result["routing_decision"]
                data = result.get("data", {})
                route = decision["route"]

                st.markdown(answer)

                st.caption(
                    f"مسیر پردازش: "
                    f"{ROUTE_LABELS.get(route, route)}"
                    f" | مدل: {decision.get('provider', 'نامشخص')}"
                )

                message_index = len(st.session_state.messages)

                render_response_data(
                    route,
                    data,
                    message_index=message_index,
                )

                assistant_message = {
                    "role": "assistant",
                    "content": answer,
                    "route": route,
                    "data": data,
                }

                st.session_state.messages.append(
                    assistant_message
                )

                st.session_state.conversation_history.extend(
                    [
                        {
                            "role": "user",
                            "content": prompt,
                        },
                        {
                            "role": "assistant",
                            "content": answer,
                        },
                    ]
                )

            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                st.error(
                    f"API درخواست را نپذیرفت. "
                    f"کد وضعیت: {status_code}"
                )

            except httpx.HTTPError:
                st.error(
                    "ارتباط با Backend برقرار نشد. "
                    "مطمئن شوید FastAPI در حال اجرا است."
                )

            except (KeyError, TypeError, ValueError):
                st.error(
                    "ساختار پاسخ دریافتی از API معتبر نیست."
                )


if __name__ == "__main__":
    main()
