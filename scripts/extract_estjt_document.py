from pathlib import Path

from persian_gold_and_currency_assistant.ingestion.documents.ocr_extractor import (
    PaddleOCRExtractor,
)
from persian_gold_and_currency_assistant.ingestion.storage.document_jsonl_store import (
    DocumentJSONLStore,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent

IMAGE_PATH = (
    PROJECT_ROOT
    / "data/raw/estjt/notices/notice_3_invoice.jpg"
)

EXTRACTIONS_PATH = (
    PROJECT_ROOT
    / "data/documents/extractions.jsonl"
)

REVIEWS_PATH = (
    PROJECT_ROOT
    / "data/documents/reviews.jsonl"
)

SOURCE_ID = "estjt"

SOURCE_URL = (
    "https://www.estjt.ir/2023/09/03/"
    "%d8%a7%d8%b7%d9%84%d8%a7%d8%b9%db%8c%d9%87-3-"
    "%d8%a7%d8%b7%d9%84%d8%a7%d8%b9%d8%a7%d8%aa-"
    "%d8%b6%d8%b1%d9%88%d8%b1%db%8c-%d8%af%d8%b1-"
    "%d9%81%d8%a7%da%a9%d8%aa%d9%88%d8%b1/"
)


def main() -> None:
    if not IMAGE_PATH.is_file():
        raise FileNotFoundError(
            f"Source image not found: {IMAGE_PATH}"
        )

    extractor = PaddleOCRExtractor(
        language="fa",
        device="cpu",
    )

    store = DocumentJSONLStore(
        extraction_path=EXTRACTIONS_PATH,
        review_path=REVIEWS_PATH,
    )

    print("Starting OCR extraction...")

    extraction = extractor.extract(
        IMAGE_PATH,
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
    )

    store.write_extraction(extraction)

    mean_confidence = (
        sum(region.confidence for region in extraction.regions)
        / len(extraction.regions)
        if extraction.regions
        else 0.0
    )

    print("\nOCR extraction completed.")
    print(f"Extraction ID: {extraction.extraction_id}")
    print(f"Engine: {extraction.engine}")
    print(f"Model: {extraction.model}")
    print(f"Regions: {len(extraction.regions)}")
    print(f"Mean confidence: {mean_confidence:.4f}")
    print(f"Raw text length: {len(extraction.raw_text)}")
    print(f"Saved to: {EXTRACTIONS_PATH}")


if __name__ == "__main__":
    main()
