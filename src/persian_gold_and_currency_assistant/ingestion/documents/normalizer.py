from datetime import datetime, timezone

from persian_gold_and_currency_assistant.ingestion.documents.contracts import (
    DocumentReview,
    NormalizedDocument,
    OCRExtraction,
    ReviewStatus,
)

class DocumentNormalizer:
    """Convert approved OCR extractions into normalized documents."""

    def normalize(
        self,
        extraction: OCRExtraction,
        review: DocumentReview,
        *,
        title: str,
    ) -> NormalizedDocument:
        if review.extraction_id != extraction.extraction_id:
            raise ValueError(
                "Review and extraction IDs do not match."
            )

        if review.status != ReviewStatus.APPROVED:
            raise ValueError(
                "Only approved documents can be normalized."
            )

        if not review.reviewed_text:
            raise ValueError(
                "Approved review must contain reviewed_text."
            )

        return NormalizedDocument.create(
            extraction_id=extraction.extraction_id,
            source_id=extraction.source_id,
            source_url=extraction.source_url,
            original_file=extraction.original_file,
            title=title,
            content=review.reviewed_text.strip(),
            normalized_at=datetime.now(timezone.utc),
            metadata={
                "ocr_engine": extraction.engine,
                "ocr_model": extraction.model,
                "ocr_extracted_at": extraction.extracted_at.isoformat(),
                "reviewer": review.reviewer,
                "reviewed_at": review.reviewed_at.isoformat(),
            },
        )