
"""
Unit tests for the AI Interview Coach file handling utilities.

Tests file validation, metadata extraction, text and binary
reading, text cleaning, and overwrite protection.
"""

import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from backend.exceptions import (
    ResumeValidationError,
    UnsupportedFileTypeError,
    FileSizeLimitError,
    EmptyFileError,
    ResumeReadError
)

from backend.services.file_utils import (
    validate_file_exists,
    validate_file_extension,
    validate_file_size,
    get_file_metadata,
    validate_resume_file,
    read_text_file,
    read_binary_file,
    clean_extracted_text,
    write_text_file
)


# --------------------------------------------------
# Shared testing environment
# --------------------------------------------------

class FileTestCase(unittest.TestCase):
    """Provide an isolated temporary directory for each test."""

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.addCleanup(self.temp_dir.cleanup)

        self.test_dir = Path(self.temp_dir.name)

        self.sample_text = (
            "Name: Alex\n"
            "Skills: Python, NLP, SQL\n"
            "Target Role: AI/ML Engineer"
        )

        self.valid_file = (
            self.test_dir / "sample_resume.txt"
        )

        self.valid_file.write_text(
            self.sample_text,
            encoding="utf-8"
        )


# --------------------------------------------------
# 1. File existence validation
# --------------------------------------------------

class TestFileExists(FileTestCase):

    def test_existing_file(self):

        result = validate_file_exists(self.valid_file)

        self.assertEqual(result, self.valid_file)


    def test_string_path(self):

        result = validate_file_exists(
            str(self.valid_file)
        )

        self.assertIsInstance(result, Path)


    def test_missing_file(self):

        missing_file = (
            self.test_dir / "missing_resume.pdf"
        )

        with self.assertRaises(ResumeValidationError):

            validate_file_exists(missing_file)


    def test_directory_instead_of_file(self):

        with self.assertRaises(ResumeValidationError):

            validate_file_exists(self.test_dir)


# --------------------------------------------------
# 2. File extension validation
# --------------------------------------------------

class TestFileExtension(unittest.TestCase):

    def test_pdf_extension(self):

        self.assertEqual(
            validate_file_extension("resume.pdf"),
            ".pdf"
        )


    def test_txt_extension(self):

        self.assertEqual(
            validate_file_extension("resume.txt"),
            ".txt"
        )


    def test_uppercase_extension(self):

        self.assertEqual(
            validate_file_extension("resume.PDF"),
            ".pdf"
        )


    def test_unsupported_extension(self):

        with self.assertRaises(UnsupportedFileTypeError):

            validate_file_extension("resume.png")


    def test_missing_extension(self):

        with self.assertRaises(UnsupportedFileTypeError):

            validate_file_extension("resume")


    def test_custom_allowed_extensions(self):

        result = validate_file_extension(
            "answer.WAV",
            {".wav", ".mp3"}
        )

        self.assertEqual(result, ".wav")


# --------------------------------------------------
# 3. File size validation
# --------------------------------------------------

class TestFileSize(FileTestCase):

    def test_valid_file_size(self):

        size = validate_file_size(self.valid_file)

        self.assertEqual(
            size,
            self.valid_file.stat().st_size
        )


    def test_empty_file(self):

        empty_file = self.test_dir / "empty.txt"

        empty_file.touch()

        with self.assertRaises(EmptyFileError):

            validate_file_size(empty_file)


    def test_oversized_file(self):

        large_file = self.test_dir / "large.txt"

        large_file.write_bytes(b"A" * 101)

        with self.assertRaises(FileSizeLimitError):

            validate_file_size(
                large_file,
                max_size=100
            )


    def test_exact_size_limit(self):

        boundary_file = (
            self.test_dir / "boundary.txt"
        )

        boundary_file.write_bytes(b"A" * 100)

        result = validate_file_size(
            boundary_file,
            max_size=100
        )

        self.assertEqual(result, 100)


    def test_invalid_maximum_size(self):

        with self.assertRaises(ValueError):

            validate_file_size(
                self.valid_file,
                max_size=0
            )


# --------------------------------------------------
# 4. File metadata extraction
# --------------------------------------------------

class TestFileMetadata(FileTestCase):

    def test_metadata_filename(self):

        metadata = get_file_metadata(self.valid_file)

        self.assertEqual(
            metadata["filename"],
            "sample_resume.txt"
        )

        self.assertEqual(
            metadata["stem"],
            "sample_resume"
        )

        self.assertEqual(
            metadata["extension"],
            ".txt"
        )


    def test_metadata_file_size(self):

        file_path = self.test_dir / "metadata.txt"

        file_path.write_bytes(b"A" * 1024)

        metadata = get_file_metadata(file_path)

        self.assertEqual(
            metadata["size_bytes"],
            1024
        )

        self.assertAlmostEqual(
            metadata["size_kib"],
            1.0
        )


    def test_metadata_missing_file(self):

        missing_file = self.test_dir / "missing.txt"

        with self.assertRaises(ResumeValidationError):

            get_file_metadata(missing_file)


# --------------------------------------------------
# 5. Complete resume validation
# --------------------------------------------------

class TestResumeValidation(FileTestCase):

    def test_valid_resume(self):

        metadata = validate_resume_file(self.valid_file)

        self.assertEqual(
            metadata["extension"],
            ".txt"
        )

        self.assertGreater(
            metadata["size_bytes"],
            0
        )


    def test_missing_resume(self):

        missing_file = self.test_dir / "missing.pdf"

        with self.assertRaises(ResumeValidationError):

            validate_resume_file(missing_file)


    def test_unsupported_resume(self):

        unsupported_file = (
            self.test_dir / "resume.png"
        )

        unsupported_file.write_bytes(b"sample data")

        with self.assertRaises(UnsupportedFileTypeError):

            validate_resume_file(unsupported_file)


    def test_empty_resume(self):

        empty_file = self.test_dir / "empty.pdf"

        empty_file.touch()

        with self.assertRaises(EmptyFileError):

            validate_resume_file(empty_file)


    def test_oversized_resume(self):

        with self.assertRaises(FileSizeLimitError):

            validate_resume_file(
                self.valid_file,
                max_size=1
            )


# --------------------------------------------------
# 6. Text file reading
# --------------------------------------------------

class TestReadTextFile(FileTestCase):

    def test_read_valid_text(self):

        file_path = self.test_dir / "read_test.txt"

        file_path.write_bytes(
            self.sample_text.encode("utf-8")
        )

        result = read_text_file(file_path)

        self.assertEqual(result, self.sample_text)


    def test_read_unicode_text(self):

        file_path = self.test_dir / "unicode.txt"

        content = "Python, हिंदी, বাংলা"

        file_path.write_text(
            content,
            encoding="utf-8"
        )

        self.assertEqual(
            read_text_file(file_path),
            content
        )


    def test_invalid_text_encoding(self):

        invalid_file = (
            self.test_dir / "invalid_encoding.txt"
        )

        invalid_file.write_bytes(b"\xff\xfe\xff")

        with self.assertRaises(ResumeReadError) as context:

            read_text_file(invalid_file)

        self.assertIsInstance(
            context.exception.__cause__,
            UnicodeDecodeError
        )


    def test_read_unsupported_text_extension(self):

        pdf_file = self.test_dir / "resume.pdf"

        pdf_file.write_bytes(b"sample binary data")

        with self.assertRaises(UnsupportedFileTypeError):

            read_text_file(pdf_file)


    def test_read_empty_text_file(self):

        empty_file = self.test_dir / "empty.txt"

        empty_file.touch()

        with self.assertRaises(EmptyFileError):

            read_text_file(empty_file)


# --------------------------------------------------
# 7. Binary file reading
# --------------------------------------------------

class TestReadBinaryFile(FileTestCase):

    def test_read_binary_content(self):

        binary_file = self.test_dir / "sample.bin"

        original_content = b"\x00\x01\x02\xff"

        binary_file.write_bytes(original_content)

        result = read_binary_file(binary_file)

        self.assertIsInstance(result, bytes)

        self.assertEqual(result, original_content)


    def test_read_empty_binary_file(self):

        empty_file = self.test_dir / "empty.bin"

        empty_file.touch()

        with self.assertRaises(EmptyFileError):

            read_binary_file(empty_file)


    def test_read_oversized_binary_file(self):

        binary_file = self.test_dir / "large.bin"

        binary_file.write_bytes(b"A" * 101)

        with self.assertRaises(FileSizeLimitError):

            read_binary_file(
                binary_file,
                max_size=100
            )


# --------------------------------------------------
# 8. Text preprocessing
# --------------------------------------------------

class TestCleanExtractedText(unittest.TestCase):

    def test_remove_extra_whitespace(self):

        original = "  Skills:    Python,   NLP  "

        expected = "Skills: Python, NLP"

        self.assertEqual(
            clean_extracted_text(original),
            expected
        )


    def test_remove_empty_lines(self):

        original = "Python\n\n   \nNLP\n\nSQL"

        expected = "Python\nNLP\nSQL"

        self.assertEqual(
            clean_extracted_text(original),
            expected
        )


    def test_empty_text(self):

        self.assertEqual(
            clean_extracted_text("   \n\n\t"),
            ""
        )


    def test_preserve_technical_punctuation(self):

        original = "  C++   C#   .NET   Node.js  "

        expected = "C++ C# .NET Node.js"

        self.assertEqual(
            clean_extracted_text(original),
            expected
        )


# --------------------------------------------------
# 9. Text file writing
# --------------------------------------------------

class TestWriteTextFile(FileTestCase):

    def test_create_new_text_file(self):

        output_file = self.test_dir / "report.txt"

        content = "Candidate: Alex"

        result = write_text_file(
            output_file,
            content
        )

        self.assertEqual(result, output_file)

        self.assertTrue(output_file.exists())

        self.assertEqual(
            output_file.read_text(encoding="utf-8"),
            content
        )


    def test_prevent_accidental_overwrite(self):

        original_content = self.valid_file.read_bytes()

        with self.assertRaises(FileExistsError):

            write_text_file(
                self.valid_file,
                "New content"
            )

        self.assertEqual(
            self.valid_file.read_bytes(),
            original_content
        )


    def test_allow_explicit_overwrite(self):

        write_text_file(
            self.valid_file,
            "Updated content",
            overwrite=True
        )

        self.assertEqual(
            self.valid_file.read_text(encoding="utf-8"),
            "Updated content"
        )


    def test_unsupported_output_extension(self):

        output_file = self.test_dir / "report.pdf"

        with self.assertRaises(UnsupportedFileTypeError):

            write_text_file(
                output_file,
                "Sample report"
            )

        self.assertFalse(output_file.exists())


    def test_missing_output_directory(self):

        output_file = (
            self.test_dir
            / "missing_directory"
            / "report.txt"
        )

        with self.assertRaises(FileNotFoundError):

            write_text_file(
                output_file,
                "Sample report"
            )


# --------------------------------------------------
# Execute tests
# --------------------------------------------------

if __name__ == "__main__":

    unittest.main()
