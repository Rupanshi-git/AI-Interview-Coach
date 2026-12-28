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