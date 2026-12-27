from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import uuid4


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class OCRRegion:
    """A detected text region returned by an OCR engine."""

    text: str
    confidence: float
    polygon: tuple[tuple[int, int], ...]
    bounding_box: tuple[int, int, int, int]

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Confidence must be between 0 and 1.")

        if not self.polygon:
            raise ValueError("Polygon cannot be empty.")

        if len(self.bounding_box) != 4:
            raise ValueError("Bounding box must contain four coordinates.")


@dataclass(frozen=True, slots=True)
class OCRExtraction:
    """Immutable raw OCR output with source and model provenance."""

    extraction_id: str
    source_id: str
    source_url: str
    original_file: str
    engine: str
    model: str
    extracted_at: datetime
    raw_text: str
    regions: tuple[OCRRegion, ...]
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.extraction_id:
            raise ValueError("extraction_id cannot be empty.")

        if not self.source_id:
            raise ValueError("source_id cannot be empty.")

        if not self.original_file:
            raise ValueError("original_file cannot be empty.")

        if not self.engine:
            raise ValueError("OCR engine cannot be empty.")

        if not self.model:
            raise ValueError("OCR model cannot be empty.")

        if self.extracted_at.tzinfo is None:
            raise ValueError("extracted_at must be timezone-aware.")

    @classmethod
    def create(
        cls,
        *,
        source_id: str,
        source_url: str,
        original_file: str,
        engine: str,
        model: str,
        extracted_at: datetime,
        raw_text: str,
        regions: tuple[OCRRegion, ...],
        metadata: dict[str, object] | None = None,
    ) -> "OCRExtraction":
        return cls(
            extraction_id=str(uuid4()),
            source_id=source_id,
            source_url=source_url,
            original_file=original_file,
            engine=engine,
            model=model,
            extracted_at=extracted_at,
            raw_text=raw_text,
            regions=regions,
            metadata=metadata or {},
        )


@dataclass(frozen=True, slots=True)
class DocumentReview:
    """Human review result associated with an OCR extraction."""

    extraction_id: str
    status: ReviewStatus
    reviewed_text: str | None = None
    reviewer: str | None = None
    reviewed_at: datetime | None = None
    notes: str | None = None

    def __post_init__(self) -> None:
        if not self.extraction_id:
            raise ValueError("extraction_id cannot be empty.")

        if self.status == ReviewStatus.APPROVED:
            if self.reviewed_text is None or not self.reviewed_text.strip():
                raise ValueError(
                    "Approved documents must have reviewed_text."
                )

        if self.status != ReviewStatus.PENDING:
            if not self.reviewer:
                raise ValueError(
                    "Reviewed documents must have a reviewer."
                )

            if self.reviewed_at is None or self.reviewed_at.tzinfo is None:
                raise ValueError(
                    "Reviewed documents need a timezone-aware reviewed_at."
                )


@dataclass(frozen=True, slots=True)
class NormalizedDocument:
    """Human-reviewed document ready for chunking and indexing."""

    document_id: str
    extraction_id: str
    source_id: str
    source_url: str
    original_file: str
    title: str
    content: str
    normalized_at: datetime
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.document_id:
            raise ValueError("document_id cannot be empty.")

        if not self.extraction_id:
            raise ValueError("extraction_id cannot be empty.")

        if not self.source_id:
            raise ValueError("source_id cannot be empty.")

        if not self.title.strip():
            raise ValueError("Document title cannot be empty.")

        if not self.content.strip():
            raise ValueError("Document content cannot be empty.")

        if self.normalized_at.tzinfo is None:
            raise ValueError("normalized_at must be timezone-aware.")

    @classmethod
    def create(
        cls,
        *,
        extraction_id: str,
        source_id: str,
        source_url: str,
        original_file: str,
        title: str,
        content: str,
        normalized_at: datetime,
        metadata: dict[str, object] | None = None,
    ) -> "NormalizedDocument":
        return cls(
            document_id=str(uuid4()),
            extraction_id=extraction_id,
            source_id=source_id,
            source_url=source_url,
            original_file=original_file,
            title=title,
            content=content,
            normalized_at=normalized_at,
            metadata=metadata or {},
        )


@dataclass(frozen=True, slots=True)
class DocumentChunk:
    """A searchable text segment derived from a normalized document."""

    chunk_id: str
    document_id: str
    source_id: str
    source_url: str
    original_file: str
    title: str
    chunk_index: int
    text: str
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.chunk_id:
            raise ValueError("chunk_id cannot be empty.")

        if not self.document_id:
            raise ValueError("document_id cannot be empty.")

        if not self.source_id:
            raise ValueError("source_id cannot be empty.")

        if not self.title.strip():
            raise ValueError("Chunk title cannot be empty.")

        if self.chunk_index < 0:
            raise ValueError("chunk_index cannot be negative.")

        if not self.text.strip():
            raise ValueError("Chunk text cannot be empty.")

    @classmethod
    def create(
        cls,
        *,
        document_id: str,
        source_id: str,
        source_url: str,
        original_file: str,
        title: str,
        chunk_index: int,
        text: str,
        metadata: dict[str, object] | None = None,
    ) -> "DocumentChunk":
        return cls(
            chunk_id=str(uuid4()),
            document_id=document_id,
            source_id=source_id,
            source_url=source_url,
            original_file=original_file,
            title=title,
            chunk_index=chunk_index,
            text=text,
            metadata=metadata or {},
        )