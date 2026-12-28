from pathlib import Path

from backend.exceptions import (
    ResumeValidationError,
    UnsupportedFileTypeError,
    FileSizeLimitError,
    EmptyFileError,
    ResumeReadError
)


MAX_FILE_SIZE = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {".pdf", ".txt"}


def validate_resume_metadata(
    filename: str,
    size_bytes: int
) -> None:
    """Validate resume filename and size metadata."""

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:

        raise UnsupportedFileTypeError(
            f"Unsupported file extension: {extension}"
        )

    if size_bytes < 0:

        raise ResumeValidationError(
            "File size cannot be negative."
        )

    if size_bytes == 0:

        raise EmptyFileError(
            "Resume file is empty."
        )

    if size_bytes > MAX_FILE_SIZE:

        raise FileSizeLimitError(
            "Resume exceeds the 5 MiB size limit."
        )


# Test custom exceptions

test_cases = [
    ("resume.pdf", 250000),
    ("resume.png", 250000),
    ("resume.pdf", 0),
    ("resume.pdf", 7 * 1024 * 1024),
    ("resume.PDF", 500000),
    ("resume.txt", -100)
]


print("----- Custom Exception Testing -----")


for filename, size in test_cases:

    print(f"\nTesting: {filename}")

    print(f"Size: {size} bytes")

    try:

        validate_resume_metadata(filename, size)

    except UnsupportedFileTypeError as error:

        print("Unsupported File Type:", error)

    except EmptyFileError as error:

        print("Empty File:", error)

    except FileSizeLimitError as error:

        print("File Size Error:", error)

    except ResumeValidationError as error:

        print("Validation Error:", error)

    else:

        print("Validation Passed")


# Test exception chaining

def read_resume_text(file_path: Path) -> str:
    """Read text and convert file errors into ResumeReadError."""

    try:

        return file_path.read_text(
            encoding="utf-8"
        )

    except (OSError, UnicodeDecodeError) as error:

        raise ResumeReadError(
            "Unable to read resume content."
        ) from error


print("\n----- Exception Chaining -----")


try:

    read_resume_text(
        Path("data/samples/missing_resume.txt")
    )

except ResumeReadError as error:

    print("Application Error:", error)

    print(
        "Original Exception:",
        type(error.__cause__).__name__
    )