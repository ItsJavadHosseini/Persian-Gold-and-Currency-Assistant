import re

from persian_gold_and_currency_assistant.ingestion.documents.contracts import (
    DocumentChunk,
    NormalizedDocument,
)


class DocumentChunker:
    """Split normalized documents into searchable text chunks."""

    def __init__(
        self,
        *,
        max_chunk_size: int = 1000,
        overlap: int = 150,
    ) -> None:
        if max_chunk_size <= 0:
            raise ValueError("max_chunk_size must be positive.")

        if overlap < 0:
            raise ValueError("overlap cannot be negative.")

        if overlap >= max_chunk_size:
            raise ValueError(
                "overlap must be smaller than max_chunk_size."
            )

        self.max_chunk_size = max_chunk_size
        self.overlap = overlap

    def chunk(
        self,
        document: NormalizedDocument,
    ) -> list[DocumentChunk]:
        """Split a normalized document into ordered chunks."""

        paragraphs = self._split_paragraphs(document.content)

        units: list[str] = []

        for paragraph in paragraphs:
            units.extend(
                self._split_long_paragraph(paragraph)
            )

        if not units:
            return []

        chunks: list[str] = []
        current = ""

        for unit in units:
            candidate = (
                f"{current}\n\n{unit}"
                if current
                else unit
            )

            if len(candidate) <= self.max_chunk_size:
                current = candidate
                continue

            if current:
                chunks.append(current)

            current = self._get_overlap(current)

            candidate = (
                f"{current}\n\n{unit}"
                if current
                else unit
            )

            if len(candidate) > self.max_chunk_size:
                # Preserve the size limit even if overlap cannot fit.
                current = ""
                candidate = unit

            current = candidate

        if current:
            chunks.append(current)

        return [
            DocumentChunk.create(
                document_id=document.document_id,
                source_id=document.source_id,
                source_url=document.source_url,
                original_file=document.original_file,
                title=document.title,
                chunk_index=index,
                text=chunk_text,
                metadata={
                    "extraction_id": document.extraction_id,
                    "normalized_at": document.normalized_at.isoformat(),
                    "document_metadata": document.metadata,
                },
            )
            for index, chunk_text in enumerate(chunks)
        ]

    @staticmethod
    def _split_paragraphs(text: str) -> list[str]:
        """Split text using blank lines as paragraph boundaries."""

        return [
            paragraph.strip()
            for paragraph in re.split(r"\n\s*\n", text)
            if paragraph.strip()
        ]

    def _split_long_paragraph(
        self,
        paragraph: str,
    ) -> list[str]:
        """Split oversized paragraphs using sentence and word boundaries."""

        if len(paragraph) <= self.max_chunk_size:
            return [paragraph]

        sentences = re.split(
            r"(?<=[.!?؟])\s+",
            paragraph,
        )

        units: list[str] = []
        current = ""

        for sentence in sentences:
            sentence = sentence.strip()

            if not sentence:
                continue

            if len(sentence) > self.max_chunk_size:
                if current:
                    units.append(current)
                    current = ""

                units.extend(
                    self._split_long_sentence(sentence)
                )
                continue

            candidate = (
                f"{current} {sentence}"
                if current
                else sentence
            )

            if len(candidate) <= self.max_chunk_size:
                current = candidate
            else:
                if current:
                    units.append(current)

                current = sentence

        if current:
            units.append(current)

        return units

    def _split_long_sentence(
        self,
        sentence: str,
    ) -> list[str]:
        """Split a long sentence at word boundaries."""

        words = sentence.split()
        units: list[str] = []
        current = ""

        for word in words:
            if len(word) > self.max_chunk_size:
                raise ValueError(
                    "A single word exceeds max_chunk_size."
                )

            candidate = (
                f"{current} {word}"
                if current
                else word
            )

            if len(candidate) <= self.max_chunk_size:
                current = candidate
            else:
                if current:
                    units.append(current)

                current = word

        if current:
            units.append(current)

        return units

    def _get_overlap(self, text: str) -> str:
        """Return the trailing text used as context for the next chunk."""

        if self.overlap == 0:
            return ""

        if len(text) <= self.overlap:
            return text

        overlap_text = text[-self.overlap:]

        # Avoid starting the overlap in the middle of a word.
        first_space = overlap_text.find(" ")

        if first_space != -1:
            overlap_text = overlap_text[first_space + 1:]

        return overlap_text.strip()