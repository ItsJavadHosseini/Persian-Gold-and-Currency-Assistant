# Ingestion Pipeline — Technical Report

**Project:** Persian Gold and Currency Assistant  
**Module:** Data Ingestion  
**Version:** 0.1.0  
**Branch:** develop  
**Commit:** `2661c25`  
**Date:** 2026-12-19  
**Status:** Implemented and tested

---

# 1. Executive Summary

در این مرحله، زیرساخت اولیه دریافت، استخراج، اعتبارسنجی، نرمال‌سازی و ذخیره‌سازی داده‌های قیمت طلا و ارز پیاده‌سازی شد.

هدف اصلی این مرحله ایجاد یک لایه مستقل برای دریافت داده از منابع مختلف، بدون وابستگی منطق اصلی برنامه به ساختار HTML یا جزئیات اختصاصی هر منبع بود.

دو منبع داده در این نسخه پیاده‌سازی شده‌اند:

- **TGJU:** دریافت قیمت طلای ۱۸ عیار و دلار آزاد.
- **Estjt:** دریافت قیمت طلای ۱۸ عیار.

خروجی این مرحله، داده‌های ساختاریافته‌ای است که همراه با اطلاعات منبع، زمان دریافت، زمان به‌روزرسانی منبع، واحد پول و metadata ذخیره می‌شوند.

همچنین یک سیستم اعتبارسنجی کیفیت داده و گزارش‌گیری از اجرای منابع ایجاد شده است.

## دستاوردهای اصلی

1. ایجاد قراردادهای مشترک برای داده‌های دریافتی.
2. پیاده‌سازی Source Adapter مستقل برای TGJU و Estjt.
3. استخراج قیمت از HTML هر منبع.
4. اعتبارسنجی مقدار و تازگی قیمت‌ها.
5. تبدیل واحد تومان به ریال در لایه Normalization.
6. ذخیره تاریخچه قیمت‌ها در قالب JSONL.
7. ثبت گزارش کیفیت داده و خطاهای دریافت.
8. ایجاد اسکریپت اجرای مستقل برای هر منبع و اجرای ترکیبی.
9. ایجاد ۸۸ تست خودکار برای بخش Ingestion.

---

# 2. Architecture Overview

معماری این بخش به‌صورت لایه‌ای طراحی شده است.

مسیر کلی پردازش:

`Source → Fetch → Extract → Validate → Normalize → Store`

در کنار این جریان، Quality Report اطلاعات موفقیت، شکست، هشدار و مدت اجرای هر درخواست را ثبت می‌کند.

## 2.1 Architecture Diagram

```mermaid
flowchart TD
    A["TGJU Website"]
    B["Estjt Website"]

    C["TGJUSource"]
    D["EstjtSource"]

    E["FetchedPage"]
    F["TGJUPriceExtractor"]
    G["EstjtPriceExtractor"]

    H["PriceQuote"]
    I["PriceQuoteValidator"]
    J["ValidationResult"]

    K["UnitNormalizer"]
    L["NormalizedPrice"]

    M["PriceService"]
    N["PriceJSONLStore"]
    O["JSONL Price History"]

    P["QualityReportBuilder"]
    Q["price_quality_report.json"]

    A --> C
    B --> D

    C --> E
    D --> E

    E --> F
    E --> G

    F --> H
    G --> H

    H --> I
    I --> J

    J --> M
    H --> K
    K --> L

    M --> N
    N --> O

    M --> P
    P --> Q
```

**توضیح:** نمودار بالا نمای مفهومی معماری است. در پیاده‌سازی واقعی، `PriceService` هماهنگ‌کننده اصلی جریان است و Source، Extractor، Validator، Normalizer و Store را به یکدیگر متصل می‌کند.

---

# 3. Directory Structure

ساختار پیاده‌سازی‌شده:

```text
src/persian_gold_and_currency_assistant/ingestion/
│
├── __init__.py
├── contracts.py
├── crawl_sources.py
├── price_service.py
├── quality_report.py
│
├── sources/
│   ├── __init__.py
│   ├── base.py
│   ├── tgju.py
│   └── estjt.py
│
├── extractors/
│   ├── __init__.py
│   ├── html_extractor.py
│   ├── tgju_price_extractor.py
│   └── estjt_price_extractor.py
│
├── validators/
│   └── price_validator.py
│
├── normalization/
│   ├── __init__.py
│   └── unit_normalizer.py
│
└── storage/
    ├── __init__.py
    ├── jsonl_store.py
    └── price_jsonl_store.py


scripts/
├── fetch_tgju_prices.py
├── fetch_estjt_prices.py
└── fetch_all_prices.py


tests/ingestion/
├── normalization/
│   └── test_unit_normalizer.py
├── test_crawl_sources.py
├── test_estjt_price_extractor.py
├── test_html_extractor.py
├── test_jsonl_store.py
├── test_price_jsonl_store.py
├── test_price_service.py
├── test_price_validator.py
├── test_quality_report.py
├── test_sources.py
└── test_tgju_price_extractor.py


docs/
└── SOURCE_REGISTER.csv
```

---

# 4. File Responsibilities

در این بخش وظیفه هر فایل و جایگاه آن در معماری توضیح داده می‌شود.

## 4.1 Core Contracts

### `ingestion/contracts.py`

**مسئولیت:** تعریف قراردادهای مشترک داده در کل سیستم.

سه Data Contract اصلی در این فایل تعریف شده‌اند:

**FetchedPage**

نماینده صفحه دریافت‌شده از منبع است.

فیلدهای اصلی:

- `source_id`: شناسه منبع
- `requested_url`: آدرس درخواست‌شده
- `status_code`: وضعیت HTTP
- `content_type`: نوع محتوای دریافتی
- `body`: محتوای خام صفحه به‌صورت bytes
- `retrieved_at`: زمان دریافت

**CrawledDocument**

نماینده یک سند استخراج‌شده از منبع است.

شامل عنوان، محتوا، URL اصلی و canonical، نوع محتوا، زمان دریافت، هش محتوا و metadata است.

**PriceQuote**

قرارداد اصلی برای قیمت استخراج‌شده است.

فیلدهای مهم:

- `source_id`
- `instrument`
- `value`
- `unit`
- `source_url`
- `retrieved_at`
- `source_updated_at`
- `raw_value`
- `metadata`

این قرارداد با `frozen=True` تعریف شده تا پس از ایجاد، مقدار فیلدهای آن قابل تغییر نباشد.

همچنین اعتبارسنجی اولیه مقادیر ضروری و مثبت بودن قیمت در `__post_init__` انجام می‌شود.

**اهمیت معماری:** سایر بخش‌های سیستم به‌جای وابستگی مستقیم به ساختار سایت‌ها، با این قراردادها کار می‌کنند.

## 4.2 Source Adapters

### `ingestion/sources/base.py`

**مسئولیت:** تعریف رفتار مشترک Source Adapterها.

این فایل پایه‌ای برای دریافت داده از منابع مختلف فراهم می‌کند.

وظایف اصلی:

- تعریف رابط مشترک Source
- کنترل URLهای مجاز
- ایجاد رفتار قابل استفاده مجدد برای منابع

### `ingestion/sources/tgju.py`

**مسئولیت:** ارتباط HTTP با سایت TGJU.

وظایف:

- دریافت صفحه از URL تأییدشده
- جلوگیری از درخواست به URLهای خارج از محدوده مجاز
- مدیریت درخواست HTTP
- مدیریت خطاهای موقت شبکه و Retry
- جلوگیری از دنبال کردن Redirectهای خارج از کنترل

### `ingestion/sources/estjt.py`

**مسئولیت:** ارتباط HTTP با سایت Estjt.

وظایف اصلی مشابه TGJU است، اما تنظیمات و URLهای مجاز آن مستقل هستند.

**اصل طراحی:** Source Adapter فقط مسئول دریافت محتواست، نه تفسیر قیمت.

## 4.3 Extractors

### `ingestion/extractors/html_extractor.py`

**مسئولیت:** استخراج محتوای متنی از HTML.

این ماژول برای مسیر دریافت اسناد و محتوا استفاده می‌شود.

وظایف:

- بررسی نوع محتوای دریافتی
- پردازش HTML
- استخراج عنوان و متن
- تولید ساختار `CrawledDocument`

### `ingestion/extractors/tgju_price_extractor.py`

**مسئولیت:** استخراج قیمت از HTML سایت TGJU.

وظایف:

- شناسایی ردیف قیمت موردنظر
- استخراج مقدار فعلی قیمت
- تبدیل ارقام فارسی و عربی به ارقام استاندارد
- پاک‌سازی جداکننده‌های عددی
- استخراج واحد پول
- ثبت زمان به‌روزرسانی اعلام‌شده توسط منبع
- ایجاد `PriceQuote`

قیمت‌های داخلی TGJU در این پیاده‌سازی با واحد `IRR` ثبت می‌شوند.

زمان به‌روزرسانی منبع با منطقه زمانی تهران تفسیر می‌شود.

در صورت نامعتبر یا غایب بودن ساعت به‌روزرسانی، مقدار `source_updated_at` برابر `None` خواهد بود و قیمت همچنان می‌تواند استخراج شود.

### `ingestion/extractors/estjt_price_extractor.py`

**مسئولیت:** استخراج قیمت طلای ۱۸ عیار از جدول قیمت Estjt.

وظایف:

- پیدا کردن جدول قیمت
- شناسایی ردیف طلای ۱۸ عیار
- استخراج مقدار قیمت
- بررسی معتبر بودن مقدار
- ایجاد `PriceQuote`
- ثبت metadata مربوط به واحد

واحد قیمت‌های داخلی Estjt در این نسخه با تأیید کاربر `IRT` در نظر گرفته شده است.

بنابراین Extractor مقدار خام تومان را نگه می‌دارد و خودش تبدیل به ریال انجام نمی‌دهد.

## 4.4 Price Service

### `ingestion/price_service.py`

**مسئولیت:** هماهنگ‌کننده اصلی پردازش قیمت.

این ماژول اجزای مختلف را به هم متصل می‌کند.

ترتیب اجرای آن:

1. دریافت صفحه از Source.
2. بررسی موفق بودن HTTP.
3. استخراج `PriceQuote`.
4. اعتبارسنجی Quote.
5. رد قیمت نامعتبر.
6. نرمال‌سازی واحد قیمت.
7. ذخیره Quote اصلی در صورت تنظیم Store.
8. برگرداندن نتیجه پردازش.

دو خروجی مهم:

**`PriceServiceResult`**

شامل:

- `quote`
- `validation`
- `normalized_price`

**`PriceValidationError`**

در صورت نامعتبر بودن قیمت، این Exception نتیجه اعتبارسنجی را در اختیار لایه بالاتر قرار می‌دهد.

دو متد اصلی:

- `get_quote()`: دریافت Quote اصلی.
- `get_quote_with_validation()`: دریافت Quote همراه با نتیجه اعتبارسنجی و قیمت نرمال‌شده.

نکته مهم: Store قیمت خام منبع را ذخیره می‌کند، نه مقدار نرمال‌شده را.

## 4.5 Validators

### `ingestion/validators/price_validator.py`

**مسئولیت:** ارزیابی کیفیت و قابلیت استفاده از PriceQuote.

دو محدودیت زمانی قابل تنظیم دارد:

- `max_age`: حداکثر عمر زمان دریافت داده.
- `max_source_age`: حداکثر عمر زمان به‌روزرسانی اعلام‌شده توسط منبع.

مقادیر پیش‌فرض هر دو پنج دقیقه هستند.

موارد بررسی:

1. Timezone-aware بودن timestampها.
2. قرار نداشتن زمان دریافت در آینده.
3. قرار نداشتن زمان به‌روزرسانی منبع در آینده.
4. تازگی زمان دریافت.
5. تازگی زمان به‌روزرسانی منبع.
6. مشخص بودن واحد قیمت.
7. مثبت و finite بودن مقدار قیمت.

خروجی:

**`ValidationResult`**

شامل:

- `is_valid`
- `errors`
- `warnings`

تفاوت مهم:

- Error یعنی داده برای پردازش قابل قبول نیست.
- Warning یعنی داده ممکن است قابل استفاده باشد، اما محدودیت کیفیت دارد.

برای مثال، timestamp قدیمی Warning ایجاد می‌کند؛ اما timestamp آینده Error است.

## 4.6 Normalization

### `ingestion/normalization/unit_normalizer.py`

**مسئولیت:** تبدیل واحد قیمت‌ها به واحد استاندارد داخلی.

واحد استاندارد فعلی:

`IRR`

ضریب تبدیل:

| Original Unit | Target Unit | Factor |
|---|---|---:|
| IRR | IRR | 1 |
| IRT | IRR | 10 |

رابطه:

\[
1\ IRT = 10\ IRR
\]

کلاس `NormalizedPrice` شامل:

- `original_quote`
- `value`
- `unit`
- `conversion_factor`

همچنین با `original_value` و `original_unit` امکان دسترسی به مقادیر اصلی فراهم شده است.

**تصمیم معماری:** مقدار اصلی PriceQuote تغییر نمی‌کند. تبدیل فقط برای پردازش داخلی انجام می‌شود.

## 4.7 Storage

### `ingestion/storage/price_jsonl_store.py`

**مسئولیت:** ذخیره و بازیابی تاریخچه قیمت‌ها.

فرمت ذخیره‌سازی JSONL است.

هر خط یک PriceQuote مستقل است.

متدهای اصلی:

- `write()`: ذخیره یک Quote
- `write_many()`: ذخیره چند Quote
- `read_all()`: خواندن تمام Quoteها
- `iter_quotes()`: خواندن تدریجی Quoteها

ویژگی‌ها:

- ذخیره Decimal به‌صورت String برای حفظ دقت.
- ذخیره timestampها به فرمت ISO 8601.
- ایجاد خودکار پوشه مقصد.
- استفاده از Lock برای هماهنگی نوشتن درون یک نمونه Store.
- حفظ تاریخچه با روش Append.

فایل‌های runtime:

```text
data/prices/tgju_prices.jsonl
data/prices/estjt_prices.jsonl
```

نکته: Lock فعلی تضمین‌کننده هماهنگی بین چند Process مستقل نیست؛ برای معماری چندپردازه‌ای یا چندنمونه‌ای باید راهکار ذخیره‌سازی قوی‌تری در نظر گرفته شود.

### `ingestion/storage/jsonl_store.py`

**مسئولیت:** ذخیره‌سازی اسناد استخراج‌شده در JSONL.

این Store برای `CrawledDocument` طراحی شده و از Store قیمت جداست.

## 4.8 Crawling

### `ingestion/crawl_sources.py`

**مسئولیت:** هماهنگ‌سازی دریافت و استخراج اسناد متنی از منابع.

این ماژول از Source Adapter و HTML Extractor استفاده می‌کند.

مسیر کلی:

`Source → FetchedPage → HTML Extractor → CrawledDocument → Storage`

این مسیر با مسیر استخراج قیمت متفاوت است.

قیمت و سند متنی دو نوع داده مستقل هستند و منطق استخراج و ذخیره‌سازی اختصاصی خود را دارند.

## 4.9 Quality Reporting

### `ingestion/quality_report.py`

**مسئولیت:** ثبت و تجمیع نتایج اجرای دریافت قیمت‌ها.

کلاس‌های اصلی:

- `PriceQualityRecord`
- `QualityReportBuilder`

اطلاعات ثبت‌شده:

- منبع
- ابزار مالی
- وضعیت موفقیت یا شکست
- زمان اجرا
- مدت اجرا
- اطلاعات قیمت در صورت موفقیت
- زمان به‌روزرسانی منبع
- Warningها
- Errorها

خروجی گزارش:

`data/reports/price_quality_report.json`

این گزارش وضعیت آخرین اجرای اسکریپت ترکیبی را نمایش می‌دهد؛ تاریخچه اجراها در آن تجمیع نمی‌شود.

---

# 5. Script Responsibilities

اسکریپت‌ها نقطه ورود اجرای دستی Pipeline هستند.

### `scripts/fetch_tgju_prices.py`

دریافت قیمت طلای ۱۸ عیار و دلار آزاد از TGJU.

مراحل:

1. تعریف URLهای مجاز.
2. ایجاد TGJUSource.
3. ایجاد TGJUPriceExtractor.
4. ایجاد PriceJSONLStore.
5. ایجاد PriceService.
6. دریافت و ذخیره قیمت‌ها.
7. چاپ اطلاعات دریافت.

### `scripts/fetch_estjt_prices.py`

دریافت قیمت طلای ۱۸ عیار از Estjt.

ساختار مشابه اسکریپت TGJU دارد، اما فقط یک ابزار مالی را استخراج می‌کند.

### `scripts/fetch_all_prices.py`

نقطه ورود اجرای ترکیبی منابع.

وظایف:

- اجرای مستقل دریافت TGJU
- اجرای مستقل دریافت Estjt
- ثبت نتیجه هر درخواست
- ثبت مدت اجرا
- ساخت گزارش کیفیت
- ذخیره گزارش JSON
- نمایش خلاصه اجرا
- خروج با کد غیرصفر در صورت وجود شکست

شکست یک منبع نباید مانع تلاش برای دریافت داده از منبع دیگر شود.

---

# 6. End-to-End Data Flow

نمودار زیر مسیر واقعی پردازش یک قیمت را نشان می‌دهد:

```mermaid
sequenceDiagram
    participant Script
    participant Service as PriceService
    participant Source
    participant Extractor
    participant Validator
    participant Normalizer
    participant Store

    Script->>Service: get_quote_with_validation(url)
    Service->>Source: fetch(url)
    Source-->>Service: FetchedPage

    Service->>Service: Check HTTP status
    Service->>Extractor: extract(page)
    Extractor-->>Service: PriceQuote

    Service->>Validator: validate(quote)
    Validator-->>Service: ValidationResult

    alt Invalid Quote
        Service-->>Script: PriceValidationError
    else Valid Quote
        Service->>Normalizer: normalize(quote)
        Normalizer-->>Service: NormalizedPrice

        opt Store configured
            Service->>Store: write(original quote)
            Store-->>Service: Stored
        end

        Service-->>Script: PriceServiceResult
    end
```

## 6.1 Example: TGJU

ورودی:

```text
Source: TGJU
Instrument: gold_18k
Price: 252027000
Unit: IRR
```

خروجی نرمال‌شده:

```text
Value: 252027000
Unit: IRR
Conversion Factor: 1
```

## 6.2 Example: Estjt

ورودی:

```text
Source: Estjt
Instrument: gold_18k
Price: 25063500
Unit: IRT
```

خروجی نرمال‌شده:

```text
Value: 250635000
Unit: IRR
Conversion Factor: 10
```

این تبدیل به معنی یکسان بودن قیمت بازار در دو منبع نیست؛ صرفاً واحد اندازه‌گیری را یکسان می‌کند.

---

# 7. Data Persistence and Quality

## 7.1 Price History

قیمت‌ها به‌صورت Append ذخیره می‌شوند.

بنابراین:

- اطلاعات قبلی حذف نمی‌شود.
- هر دریافت موفق یک رکورد جدید می‌سازد.
- امکان بررسی روند قیمت در آینده وجود دارد.
- قیمت خام منبع حفظ می‌شود.

## 7.2 Data Quality

سیستم سه وضعیت عملیاتی دارد:

**Valid:** قیمت بدون Error اعتبارسنجی شده است.

**Valid with Warnings:** قیمت قابل قبول است، اما یک یا چند هشدار کیفیت دارد.

**Invalid:** قیمت دارای Error است و نباید ذخیره شود.

## 7.3 Source Timestamp vs Retrieval Timestamp

این دو مفهوم نباید با هم اشتباه گرفته شوند:

- `retrieved_at`: زمان دریافت صفحه توسط برنامه.
- `source_updated_at`: زمان به‌روزرسانی قیمت اعلام‌شده توسط منبع.

ممکن است صفحه همین الان دریافت شده باشد، اما قیمت داخل آن قدیمی باشد.

به همین دلیل سیستم هر دو timestamp را مستقل بررسی می‌کند.

---

# 8. Test Coverage

تست‌های فعلی:

| Test Module | Responsibility |
|---|---|
| `test_sources.py` | Source Adapter behavior |
| `test_crawl_sources.py` | Document crawling |
| `test_html_extractor.py` | HTML extraction |
| `test_tgju_price_extractor.py` | TGJU price extraction |
| `test_estjt_price_extractor.py` | Estjt price extraction |
| `test_price_validator.py` | Price validation |
| `test_unit_normalizer.py` | Unit conversion |
| `test_price_service.py` | Service integration |
| `test_price_jsonl_store.py` | Price persistence |
| `test_jsonl_store.py` | Document persistence |
| `test_quality_report.py` | Quality reporting |

**آخرین نتیجه ثبت‌شده:**

```text
88 passed in 0.19s
```

اجرای مجدد:

```bash
uv run pytest -v
```

---

# 9. Runtime Outputs

خروجی‌های محلی Pipeline:

```text
data/
├── prices/
│   ├── tgju_prices.jsonl
│   └── estjt_prices.jsonl
│
└── reports/
    └── price_quality_report.json
```

این فایل‌ها داده‌های runtime هستند و در Git نگهداری نمی‌شوند.

قوانین مربوط به آن‌ها در `.gitignore` ثبت شده‌اند.

---

# 10. Known Limitations and Technical Decisions

محدودیت‌ها و تصمیمات فعلی:

1. استخراج قیمت بر اساس ساختار HTML فعلی سایت‌ها انجام می‌شود؛ تغییر HTML ممکن است Extractor را نیازمند اصلاح کند.
2. برای Estjt زمان به‌روزرسانی قیمت هنوز به‌صورت قابل اتکا استخراج نشده است.
3. قیمت دارای Warning ذخیره می‌شود، اما قیمت دارای Error ذخیره نمی‌شود.
4. واحدهای پشتیبانی‌شده در UnitNormalizer فعلاً فقط IRR و IRT هستند.
5. NormalizedPrice در JSONL ذخیره نمی‌شود؛ داده خام منبع حفظ می‌شود.
6. Quality Report فعلاً گزارش آخرین اجرای ترکیبی است، نه تاریخچه تمام اجراها.
7. JSONL برای مرحله فعلی مناسب است، اما با افزایش حجم داده و نیازهای Query، ممکن است به دیتابیس نیاز داشته باشیم.
8. Lock فعلی برای هماهنگی Threadها در یک نمونه Store است، نه مدیریت هم‌زمانی چند Process.
9. منطق فعلی، تبدیل واحد را انجام می‌دهد؛ مقایسه و انتخاب بهترین قیمت هنوز پیاده‌سازی نشده است.
10. ثبت منبع در SOURCE_REGISTER به معنی اثبات مستقل مجوز حقوقی یا فنی دسترسی نیست؛ وضعیت مجوز باید مطابق شواهد واقعی نگهداری شود.

---

# 11. Architecture Boundaries

در طراحی فعلی، مسئولیت‌ها از هم جدا شده‌اند:

| Layer | Responsibility |
|---|---|
| Sources | دریافت داده از وب |
| Extractors | استخراج داده ساختاریافته |
| Contracts | تعریف شکل استاندارد داده |
| Validators | ارزیابی کیفیت داده |
| Normalization | تبدیل واحد |
| Price Service | هماهنگی مراحل پردازش |
| Storage | نگهداری داده |
| Quality Report | گزارش وضعیت اجرای Pipeline |
| Scripts | نقطه ورود اجرای دستی |

این جداسازی باعث می‌شود افزودن یک منبع جدید، تا حد زیادی بدون تغییر در منطق اصلی PriceService امکان‌پذیر باشد.

---

# 12. Next Development Stage

مرحله بعدی:

**Market Data Access Layer**

هدف این مرحله، فراهم کردن یک رابط مستقل برای خواندن قیمت‌ها و تاریخچه ذخیره‌شده است.

مسئولیت‌های مورد انتظار:

1. خواندن داده از JSONL Store.
2. دریافت آخرین قیمت هر ابزار مالی.
3. دریافت تاریخچه قیمت.
4. فیلتر بر اساس Source و Instrument.
5. ارائه مقدار خام و مقدار نرمال‌شده.
6. تشخیص وضعیت تازگی داده:
   - `fresh`
   - `stale`
   - `unknown`
7. مستقل بودن از جزئیات TGJU و Estjt.

معماری مورد انتظار:

```mermaid
flowchart TD
    A["TGJU / Estjt"]
    B["Ingestion Pipeline"]
    C["Price JSONL Storage"]

    D["Market Data Access Layer"]
    E["Latest Price"]
    F["Price History"]
    G["Freshness Status"]

    H["Future API Layer"]
    I["Application / User"]

    A --> B
    B --> C
    C --> D

    D --> E
    D --> F
    D --> G

    E --> H
    F --> H
    G --> H

    H --> I
```

API نباید مستقیماً فایل JSONL را بخواند؛ باید از Market Data Access Layer استفاده کند.

---

# 13. Final Summary

در این مرحله، زیرساخت اولیه دریافت و پردازش قیمت بازار پیاده‌سازی شده است.

Pipeline فعلی می‌تواند:

- از دو منبع مستقل داده دریافت کند.
- HTML را به داده ساختاریافته تبدیل کند.
- کیفیت و تازگی داده را بررسی کند.
- واحد قیمت را به استاندارد داخلی تبدیل کند.
- تاریخچه قیمت خام را ذخیره کند.
- خطاها و هشدارهای اجرایی را گزارش دهد.

**Git Commit:**

`2661c25`

`feat(ingestion): implement price data ingestion pipeline`

**Test Status:** 88 passed

**Working Tree:** Clean at the time of commit.

این مرحله پایه داده‌ای لازم برای ساخت Market Data Access Layer و سپس API را فراهم کرده است.
