"""
Custom exceptions for the AI Interview Coach application.

Provides application-specific exceptions for resume
validation and file processing operations.
"""


class InterviewCoachError(Exception):
    """Base exception for AI Interview Coach."""

    pass


class ResumeValidationError(InterviewCoachError):
    """Raised when resume validation fails."""

    pass


class UnsupportedFileTypeError(ResumeValidationError):
    """Raised when an unsupported file type is provided."""

    pass


class FileSizeLimitError(ResumeValidationError):
    """Raised when a file exceeds the permitted size."""

    pass


class EmptyFileError(ResumeValidationError):
    """Raised when an uploaded file is empty."""

    pass


class ResumeReadError(InterviewCoachError):
    """Raised when resume content cannot be read."""

    pass



class ProfileStorageError(InterviewCoachError):
    """Base exception for candidate profile storage errors."""


class ProfileNotFoundError(ProfileStorageError):
    """Raised when a saved candidate profile does not exist."""


class ProfileAlreadyExistsError(ProfileStorageError):
    """Raised when a candidate profile already exists."""


class InvalidProfileDataError(ProfileStorageError):
    """Raised when stored candidate profile data is invalid."""


class InvalidProfileIDError(ProfileStorageError):
    """Raised when a candidate profile ID is invalid."""


class PDFExtractionError(ResumeReadError):
    """Base exception for PDF text extraction failures."""


class InvalidPDFError(PDFExtractionError):
    """Raised when a PDF cannot be opened or parsed."""


class PasswordProtectedPDFError(PDFExtractionError):
    """Raised when a PDF requires a password."""


class NoExtractableTextError(PDFExtractionError):
    """Raised when a PDF contains no usable text."""


class PDFPageLimitError(PDFExtractionError):
    """Raised when a PDF exceeds the permitted page count."""


class PDFTextLimitError(PDFExtractionError):
    """Raised when extracted text exceeds the permitted limit."""


class ResumeParsingError(InterviewCoachError):
    """Raised when resume information cannot be parsed."""


class EmptyResumeTextError(ResumeParsingError):
    """Raised when no usable resume text is available."""