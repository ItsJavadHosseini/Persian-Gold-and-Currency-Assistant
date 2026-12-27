from datetime import datetime, timezone
from pathlib import Path

from persian_gold_and_currency_assistant.ingestion.documents.contracts import (
    OCRExtraction,
    OCRRegion,
)


class PaddleOCRExtractor:
    """Extract text and layout information from images using PaddleOCR."""

    ENGINE_NAME = "PaddleOCR"
    MODEL_NAME = "arabic_PP-OCRv5_mobile_rec"

    def __init__(
        self,
        *,
        language: str = "fa",
        device: str = "cpu",
    ) -> None:
        self.language = language
        self.device = device
        self._ocr = None

    def _initialize(self) -> None:
        """Initialize PaddleOCR lazily."""

        if self._ocr is not None:
            return

        try:
            from paddleocr import PaddleOCR
        except ImportError as error:
            raise RuntimeError(
                "PaddleOCR is not installed in the active Python environment. "
                "Run this extractor using the PaddleOCR environment."
            ) from error

        self._ocr = PaddleOCR(
            lang=self.language,
            device=self.device,
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
        )

    def extract(
        self,
        image_path: str | Path,
        *,
        source_id: str,
        source_url: str,
    ) -> OCRExtraction:
        """Extract text regions and create an immutable OCR result."""

        path = Path(image_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"Image file does not exist: {path}"
            )

        self._initialize()

        results = self._ocr.predict(input=str(path))

        regions: list[OCRRegion] = []
        text_lines: list[str] = []

        for result in results:
            data = result.json

            if callable(data):
                data = data()

            if "res" in data:
                data = data["res"]

            texts = data.get("rec_texts", [])
            scores = data.get("rec_scores", [])
            polygons = data.get("rec_polys", [])
            boxes = data.get("rec_boxes", [])

            for text, score, polygon, box in zip(
                texts,
                scores,
                polygons,
                boxes,
            ):
                normalized_text = str(text).strip()

                if not normalized_text:
                    continue

                region = OCRRegion(
                    text=normalized_text,
                    confidence=float(score),
                    polygon=tuple(
                        (int(point[0]), int(point[1]))
                        for point in polygon
                    ),
                    bounding_box=tuple(
                        int(coordinate)
                        for coordinate in box
                    ),
                )

                regions.append(region)
                text_lines.append(normalized_text)

        raw_text = "\n".join(text_lines)

        return OCRExtraction.create(
            source_id=source_id,
            source_url=source_url,
            original_file=str(path),
            engine=self.ENGINE_NAME,
            model=self.MODEL_NAME,
            extracted_at=datetime.now(timezone.utc),
            raw_text=raw_text,
            regions=tuple(regions),
            metadata={
                "language": self.language,
                "device": self.device,
                "orientation_classification": False,
                "document_unwarping": False,
                "region_count": len(regions),
            },
        )