
"""PDF text extraction service for AI Interview Coach."""

import unicodedata
from pathlib import Path

import pymupdf

from backend.exceptions import (
    EmptyFileError,
    FileSizeLimitError,
    InvalidPDFError,
    PasswordProtectedPDFError,
    NoExtractableTextError,
    PDFPageLimitError,
    PDFTextLimitError,
    PDFExtractionError,
)

from backend.services.file_utils import (
    MAX_FILE_SIZE,
    validate_file_extension,
    read_binary_file,
    clean_extracted_text,
)


MAX_PDF_PAGES = 20
MAX_EXTRACTED_CHARACTERS = 200_000


def normalize_pdf_text(text: str) -> str:
    """Normalize extracted PDF text while preserving line structure."""

    text = unicodedata.normalize("NFKC", text)

    unwanted_characters = (
        "\x00",
        "\u200b",
        "\ufeff",
        "\u00ad",
    )

    for character in unwanted_characters:
        text = text.replace(character, "")

    return clean_extracted_text(text)


class PDFExtractor:
    """Extract readable text from PDF files or uploaded PDF bytes."""

    def __init__(
        self,
        max_file_size: int = MAX_FILE_SIZE,
        max_pages: int = MAX_PDF_PAGES,
        max_characters: int = MAX_EXTRACTED_CHARACTERS,
    ) -> None:

        limits = {
            "Maximum file size": max_file_size,
            "Maximum page count": max_pages,
            "Maximum character count": max_characters,
        }

        for name, value in limits.items():
            if type(value) is not int or value <= 0:
                raise ValueError(
                    f"{name} must be a positive integer."
                )

        self.max_file_size = max_file_size
        self.max_pages = max_pages
        self.max_characters = max_characters

    def extract_from_file(
        self,
        file_path: str | Path,
    ) -> dict:
        """Validate and extract text from a local PDF file."""

        path = Path(file_path)

        validate_file_extension(path, {".pdf"})

        pdf_bytes = read_binary_file(
            path,
            max_size=self.max_file_size,
        )

        return self.extract_from_bytes(
            pdf_bytes,
            filename=path.name,
        )

    def extract_from_bytes(
        self,
        pdf_bytes: bytes,
        filename: str = "resume.pdf",
    ) -> dict:
        """Validate and extract text from uploaded PDF bytes."""

        if not isinstance(pdf_bytes, bytes):
            raise TypeError("PDF content must be bytes.")

        validate_file_extension(filename, {".pdf"})

        if not pdf_bytes:
            raise EmptyFileError("The PDF file is empty.")

        if len(pdf_bytes) > self.max_file_size:
            raise FileSizeLimitError(
                "PDF exceeds the permitted file size."
            )

        try:
            with pymupdf.open(
                stream=pdf_bytes,
                filetype="pdf",
            ) as document:

                if not document.is_pdf:
                    raise InvalidPDFError(
                        "The provided content is not a PDF."
                    )

                if document.needs_pass:
                    raise PasswordProtectedPDFError(
                        "Please upload an unlocked PDF resume."
                    )

                page_count = document.page_count

                if page_count > self.max_pages:
                    raise PDFPageLimitError(
                        f"PDF contains {page_count} pages. "
                        f"Maximum allowed: {self.max_pages}."
                    )

                if page_count == 0:
                    raise NoExtractableTextError(
                        "The PDF contains no pages."
                    )

                page_texts = []
                empty_pages = []
                total_characters = 0

                for page_number, page in enumerate(
                    document,
                    start=1,
                ):

                    raw_page_text = page.get_text(
                        "text",
                        sort=True,
                    )

                    total_characters += len(raw_page_text)

                    if page_number > 1:
                        total_characters += 1

                    if total_characters > self.max_characters:
                        raise PDFTextLimitError(
                            "Extracted text exceeds "
                            "the permitted character limit."
                        )

                    cleaned_page_text = normalize_pdf_text(
                        raw_page_text
                    )

                    if not cleaned_page_text:
                        empty_pages.append(page_number)

                    page_texts.append(
                        {
                            "page_number": page_number,
                            "raw_text": raw_page_text,
                            "cleaned_text": cleaned_page_text,
                            "character_count": len(
                                cleaned_page_text
                            ),
                        }
                    )

                raw_text = "\n".join(
                    page["raw_text"]
                    for page in page_texts
                )

                cleaned_text = "\n\n".join(
                    page["cleaned_text"]
                    for page in page_texts
                    if page["cleaned_text"]
                )

                if not cleaned_text.strip():
                    raise NoExtractableTextError(
                        "No readable text was found. "
                        "The PDF may be blank or scanned. "
                        "Please upload a text-based resume."
                    )

                if len(cleaned_text) > self.max_characters:
                    raise PDFTextLimitError(
                        "Normalized text exceeds "
                        "the permitted character limit."
                    )

                warnings = []

                if empty_pages:
                    warnings.append(
                        "Some pages contain no extractable text. "
                        "These pages may be blank or image-based."
                    )

                if document.is_repaired:
                    warnings.append(
                        "The PDF was repaired during opening."
                    )

                return {
                    "filename": Path(filename).name,
                    "file_type": "pdf",
                    "file_size_bytes": len(pdf_bytes),
                    "page_count": page_count,
                    "raw_text": raw_text,
                    "cleaned_text": cleaned_text,
                    "character_count": len(cleaned_text),
                    "word_count": len(cleaned_text.split()),
                    "pages": page_texts,
                    "pages_without_text": empty_pages,
                    "warnings": warnings,
                }

        except PDFExtractionError:
            raise

        except (
            pymupdf.FileDataError,
            pymupdf.EmptyFileError,
        ) as error:
            raise InvalidPDFError(
                "The PDF is invalid or damaged."
            ) from error

        except (RuntimeError, ValueError) as error:
            raise PDFExtractionError(
                "Unable to process the PDF resume."
            ) from error
