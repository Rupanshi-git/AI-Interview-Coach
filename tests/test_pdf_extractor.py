
"""Unit tests for PDF text extraction."""

import tempfile
import unittest
from pathlib import Path

import pymupdf

from backend.exceptions import (
    EmptyFileError,
    FileSizeLimitError,
    UnsupportedFileTypeError,
    ResumeValidationError,
    InvalidPDFError,
    PasswordProtectedPDFError,
    NoExtractableTextError,
    PDFPageLimitError,
    PDFTextLimitError,
)

from backend.services.pdf_extractor import (
    PDFExtractor,
    normalize_pdf_text,
)


def create_test_pdf(page_contents: list[str]) -> bytes:
    """Create an in-memory PDF containing fictional text."""

    with pymupdf.open() as document:

        for content in page_contents:
            page = document.new_page()

            if content:
                page.insert_text(
                    (72, 72),
                    content,
                    fontsize=11,
                )

        return document.tobytes()


class TestPDFTextNormalization(unittest.TestCase):

    def test_whitespace_normalization(self):
        result = normalize_pdf_text("Python    SQL")

        self.assertEqual(result, "Python SQL")

    def test_empty_line_removal(self):
        result = normalize_pdf_text(
            "Python\n\n\nSQL"
        )

        self.assertEqual(result, "Python\nSQL")

    def test_unicode_normalization(self):
        result = normalize_pdf_text(
            "Ｐｙｔｈｏｎ"
        )

        self.assertEqual(result, "Python")

    def test_invisible_character_removal(self):
        result = normalize_pdf_text(
            "\ufeffPy\u200bthon\x00"
        )

        self.assertEqual(result, "Python")

    def test_preserve_technical_punctuation(self):
        result = normalize_pdf_text(
            "C++ C# .NET Node.js"
        )

        self.assertEqual(
            result,
            "C++ C# .NET Node.js",
        )


class TestPDFExtractorConfiguration(unittest.TestCase):

    def test_default_configuration(self):
        extractor = PDFExtractor()

        self.assertEqual(
            extractor.max_file_size,
            5 * 1024 * 1024,
        )
        self.assertEqual(extractor.max_pages, 20)
        self.assertEqual(
            extractor.max_characters,
            200_000,
        )

    def test_custom_configuration(self):
        extractor = PDFExtractor(
            max_file_size=10000,
            max_pages=5,
            max_characters=5000,
        )

        self.assertEqual(
            extractor.max_file_size,
            10000,
        )
        self.assertEqual(extractor.max_pages, 5)
        self.assertEqual(
            extractor.max_characters,
            5000,
        )

    def test_invalid_numeric_limits(self):
        for value in [0, -1]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):
                    PDFExtractor(max_pages=value)

                with self.assertRaises(ValueError):
                    PDFExtractor(max_file_size=value)

                with self.assertRaises(ValueError):
                    PDFExtractor(max_characters=value)

    def test_invalid_limit_types(self):
        for value in [True, 1.5, "10", None]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):
                    PDFExtractor(max_pages=value)


class TestPDFExtraction(unittest.TestCase):

    def setUp(self):
        self.extractor = PDFExtractor()

        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.sample_pdf = create_test_pdf(
            [
                "Alex Morgan\n"
                "Skills: Python, NLP, SQL\n"
                "Education: B.Tech CSE"
            ]
        )

    def test_extract_single_page(self):
        result = self.extractor.extract_from_bytes(
            self.sample_pdf
        )

        self.assertEqual(result["page_count"], 1)

        self.assertIn(
            "Alex Morgan",
            result["cleaned_text"],
        )

    def test_extract_multiple_pages(self):
        pdf = create_test_pdf(
            ["Education", "Technical Skills"]
        )

        result = self.extractor.extract_from_bytes(pdf)

        self.assertEqual(result["page_count"], 2)
        self.assertIn(
            "Education",
            result["cleaned_text"],
        )
        self.assertIn(
            "Technical Skills",
            result["cleaned_text"],
        )

    def test_extract_from_local_file(self):
        path = Path(self.temp_dir.name) / "resume.pdf"

        path.write_bytes(self.sample_pdf)

        result = self.extractor.extract_from_file(path)

        self.assertEqual(
            result["filename"],
            "resume.pdf",
        )

        self.assertIn(
            "Python",
            result["cleaned_text"],
        )

    def test_file_metadata(self):
        result = self.extractor.extract_from_bytes(
            self.sample_pdf,
            filename="candidate.pdf",
        )

        self.assertEqual(
            result["filename"],
            "candidate.pdf",
        )
        self.assertEqual(result["file_type"], "pdf")
        self.assertEqual(
            result["file_size_bytes"],
            len(self.sample_pdf),
        )

    def test_character_count(self):
        result = self.extractor.extract_from_bytes(
            self.sample_pdf
        )

        self.assertEqual(
            result["character_count"],
            len(result["cleaned_text"]),
        )

    def test_word_count(self):
        pdf = create_test_pdf(["Python SQL NLP"])

        result = self.extractor.extract_from_bytes(pdf)

        self.assertEqual(result["word_count"], 3)

    def test_page_level_information(self):
        pdf = create_test_pdf(["First", "Second"])

        result = self.extractor.extract_from_bytes(pdf)

        self.assertEqual(len(result["pages"]), 2)

        self.assertEqual(
            result["pages"][0]["page_number"],
            1,
        )
        self.assertEqual(
            result["pages"][1]["page_number"],
            2,
        )

        self.assertEqual(
            result["pages"][1]["cleaned_text"],
            "Second",
        )

    def test_raw_and_cleaned_text(self):
        pdf = create_test_pdf(
            ["Python     SQL"]
        )

        result = self.extractor.extract_from_bytes(pdf)

        self.assertIn("raw_text", result)
        self.assertEqual(
            result["cleaned_text"],
            "Python SQL",
        )

    def test_no_warnings_for_readable_pdf(self):
        result = self.extractor.extract_from_bytes(
            self.sample_pdf
        )

        self.assertEqual(
            result["pages_without_text"],
            [],
        )
        self.assertEqual(result["warnings"], [])

    def test_empty_pdf_bytes(self):
        with self.assertRaises(EmptyFileError):
            self.extractor.extract_from_bytes(b"")

    def test_invalid_pdf_bytes(self):
        with self.assertRaises(InvalidPDFError):
            self.extractor.extract_from_bytes(
                b"This is not a PDF."
            )

    def test_invalid_filename_extension(self):
        with self.assertRaises(
            UnsupportedFileTypeError
        ):
            self.extractor.extract_from_bytes(
                self.sample_pdf,
                filename="resume.txt",
            )

    def test_uppercase_pdf_extension(self):
        result = self.extractor.extract_from_bytes(
            self.sample_pdf,
            filename="RESUME.PDF",
        )

        self.assertEqual(result["page_count"], 1)

    def test_invalid_content_type(self):
        with self.assertRaises(TypeError):
            self.extractor.extract_from_bytes(
                "Not bytes"
            )

    def test_missing_local_file(self):
        path = (
            Path(self.temp_dir.name)
            / "missing.pdf"
        )

        with self.assertRaises(
            ResumeValidationError
        ):
            self.extractor.extract_from_file(path)

    def test_oversized_pdf(self):
        extractor = PDFExtractor(
            max_file_size=10
        )

        with self.assertRaises(FileSizeLimitError):
            extractor.extract_from_bytes(
                self.sample_pdf
            )

    def test_blank_pdf(self):
        pdf = create_test_pdf([""])

        with self.assertRaises(
            NoExtractableTextError
        ):
            self.extractor.extract_from_bytes(pdf)

    def test_partially_blank_pdf(self):
        pdf = create_test_pdf(
            ["Python and SQL", "", "Projects"]
        )

        result = self.extractor.extract_from_bytes(pdf)

        self.assertEqual(result["page_count"], 3)

        self.assertEqual(
            result["pages_without_text"],
            [2],
        )

        self.assertTrue(result["warnings"])

    def test_page_limit(self):
        pdf = create_test_pdf(
            ["Page one", "Page two"]
        )

        extractor = PDFExtractor(max_pages=1)

        with self.assertRaises(PDFPageLimitError):
            extractor.extract_from_bytes(pdf)

    def test_character_limit(self):
        extractor = PDFExtractor(
            max_characters=5
        )

        with self.assertRaises(PDFTextLimitError):
            extractor.extract_from_bytes(
                self.sample_pdf
            )

    def test_password_protected_pdf(self):
        with pymupdf.open() as document:

            page = document.new_page()

            page.insert_text(
                (72, 72),
                "Private resume",
            )

            pdf = document.tobytes(
                encryption=pymupdf.PDF_ENCRYPT_AES_256,
                owner_pw="owner-test-password",
                user_pw="user-test-password",
            )

        with self.assertRaises(
            PasswordProtectedPDFError
        ):
            self.extractor.extract_from_bytes(pdf)


if __name__ == "__main__":
    unittest.main()
