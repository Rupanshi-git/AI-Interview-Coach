
"""
File handling utilities for AI Interview Coach.

Provides reusable functions for file validation,
metadata extraction, text and binary reading,
text cleaning, and report generation.
"""

from pathlib import Path
from stat import S_ISREG

from backend.exceptions import (
    ResumeValidationError,
    UnsupportedFileTypeError,
    FileSizeLimitError,
    EmptyFileError,
    ResumeReadError
)


# --------------------------------------------------
# Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"

SAMPLES_DIR = DATA_DIR / "samples"

MAX_FILE_SIZE = 5 * 1024 * 1024

ALLOWED_RESUME_EXTENSIONS = frozenset({
    ".pdf",
    ".txt"
})


# --------------------------------------------------
# File validation
# --------------------------------------------------

def validate_file_exists(
    file_path: str | Path
) -> Path:
    """Ensure the provided path points to a regular file."""

    path = Path(file_path)

    try:
        metadata = path.stat()

    except FileNotFoundError as error:

        raise ResumeValidationError(
            f"File does not exist: {path.name}"
        ) from error

    except OSError as error:

        raise ResumeValidationError(
            "Unable to access the file."
        ) from error

    if not S_ISREG(metadata.st_mode):

        raise ResumeValidationError(
            "Provided path is not a regular file."
        )

    return path


def validate_file_extension(
    file_path: str | Path,
    allowed_extensions: set[str] | frozenset[str]
    = ALLOWED_RESUME_EXTENSIONS
) -> str:
    """Validate and return the normalized file extension."""

    path = Path(file_path)

    extension = path.suffix.lower()

    normalized_extensions = {
        ext.lower()
        for ext in allowed_extensions
    }

    if extension not in normalized_extensions:

        raise UnsupportedFileTypeError(
            f"Unsupported file extension: "
            f"{extension or '(none)'}. "
            f"Allowed extensions: "
            f"{', '.join(sorted(normalized_extensions))}"
        )

    return extension


def validate_file_size(
    file_path: str | Path,
    max_size: int = MAX_FILE_SIZE
) -> int:
    """Validate that a file is non-empty and within the size limit."""

    if max_size <= 0:

        raise ValueError(
            "Maximum file size must be positive."
        )

    path = validate_file_exists(file_path)

    try:

        size_bytes = path.stat().st_size

    except OSError as error:

        raise ResumeValidationError(
            "Unable to determine file size."
        ) from error

    if size_bytes == 0:

        raise EmptyFileError(
            "The provided file is empty."
        )

    if size_bytes > max_size:

        raise FileSizeLimitError(
            f"File size {size_bytes} bytes exceeds "
            f"the permitted limit of {max_size} bytes."
        )

    return size_bytes


# --------------------------------------------------
# File metadata
# --------------------------------------------------

def get_file_metadata(
    file_path: str | Path
) -> dict:
    """Return basic metadata for an existing file."""

    path = validate_file_exists(file_path)

    try:

        size_bytes = path.stat().st_size

    except OSError as error:

        raise ResumeValidationError(
            "Unable to retrieve file metadata."
        ) from error

    return {
        "filename": path.name,
        "stem": path.stem,
        "extension": path.suffix.lower(),
        "size_bytes": size_bytes,
        "size_kib": round(size_bytes / 1024, 4),
        "size_mib": round(
            size_bytes / (1024 ** 2), 6
        )
    }


def validate_resume_file(
    file_path: str | Path,
    max_size: int = MAX_FILE_SIZE
) -> dict:
    """Perform preliminary resume file validation."""

    path = validate_file_exists(file_path)

    validate_file_extension(path)

    validate_file_size(path, max_size)

    return get_file_metadata(path)


# --------------------------------------------------
# File reading
# --------------------------------------------------

def read_text_file(
    file_path: str | Path,
    encoding: str = "utf-8",
    max_size: int = MAX_FILE_SIZE
) -> str:
    """Read a supported text file safely."""

    path = validate_file_exists(file_path)

    validate_file_extension(path, {".txt"})

    validate_file_size(path, max_size)

    try:

        with path.open("rb") as file:

            content = file.read(max_size + 1)

    except OSError as error:

        raise ResumeReadError(
            "Unable to read the text file."
        ) from error

    if not content:

        raise EmptyFileError(
            "The provided file is empty."
        )

    if len(content) > max_size:

        raise FileSizeLimitError(
            "File exceeds the permitted size limit."
        )

    try:

        return content.decode(encoding)

    except UnicodeDecodeError as error:

        raise ResumeReadError(
            "Unable to decode the text file."
        ) from error


def read_binary_file(
    file_path: str | Path,
    max_size: int = MAX_FILE_SIZE
) -> bytes:
    """Read binary file content within the size limit."""

    path = validate_file_exists(file_path)

    validate_file_size(path, max_size)

    try:

        with path.open("rb") as file:

            content = file.read(max_size + 1)

    except OSError as error:

        raise ResumeReadError(
            "Unable to read the binary file."
        ) from error

    if not content:

        raise EmptyFileError(
            "The provided file is empty."
        )

    if len(content) > max_size:

        raise FileSizeLimitError(
            "File exceeds the permitted size limit."
        )

    return content


# --------------------------------------------------
# Text preprocessing
# --------------------------------------------------

def clean_extracted_text(text: str) -> str:
    """Remove empty lines and unnecessary whitespace."""

    cleaned_lines = []

    for line in text.splitlines():

        cleaned_line = " ".join(line.split())

        if cleaned_line:

            cleaned_lines.append(cleaned_line)

    return "\n".join(cleaned_lines)


# --------------------------------------------------
# File writing
# --------------------------------------------------

def write_text_file(
    file_path: str | Path,
    content: str,
    encoding: str = "utf-8",
    overwrite: bool = False
) -> Path:
    """Write text, protecting existing files by default."""

    path = Path(file_path)

    validate_file_extension(path, {".txt"})

    mode = "w" if overwrite else "x"

    with path.open(mode, encoding=encoding) as file:

        file.write(content)

    return path


# --------------------------------------------------
# Demonstration
# --------------------------------------------------

if __name__ == "__main__":

    from pprint import pprint

    from backend.exceptions import InterviewCoachError

    resume_path = SAMPLES_DIR / "sample_resume.txt"

    try:

        print("----- Resume Validation -----")

        metadata = validate_resume_file(resume_path)

        pprint(metadata, sort_dicts=False)

        print("\n----- Resume Content -----")

        content = read_text_file(resume_path)

        print(content)

        print("\n----- Cleaned Resume -----")

        cleaned_content = clean_extracted_text(content)

        print(cleaned_content)

        print("\n----- Binary File Information -----")

        binary_content = read_binary_file(resume_path)

        print("Data Type:", type(binary_content))

        print("Total Bytes:", len(binary_content))

        print("\n----- Saving Cleaned Resume -----")

        output_path = SAMPLES_DIR / "cleaned_resume_demo.txt"

        saved_path = write_text_file(
            output_path,
            cleaned_content,
            overwrite=True
        )

        print("Saved File:", saved_path.name)

        print("\nAll file operations completed successfully.")

    except (InterviewCoachError, OSError) as error:

        print("File operation failed:", error)
