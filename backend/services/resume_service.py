
"""Coordinate resume extraction, parsing and profile creation."""

from pathlib import Path
from math import isfinite

from backend.exceptions import (
    EmptyFileError,
    FileSizeLimitError,
    ResumeReadError,
    ResumeParsingError,
    EmptyResumeTextError,
)

from backend.models.candidate import CandidateProfile

from backend.services.file_utils import (
    MAX_FILE_SIZE,
    validate_file_extension,
    read_binary_file,
)

from backend.services.pdf_extractor import (
    PDFExtractor,
    normalize_pdf_text,
)

from backend.services.resume_parser import ResumeParser

from backend.services.profile_storage import ProfileStorage


class ResumeService:
    """Provide a unified resume processing interface."""

    def __init__(
        self,
        max_file_size: int = MAX_FILE_SIZE,
    ) -> None:

        if type(max_file_size) is not int or max_file_size <= 0:
            raise ValueError(
                "Maximum file size must be a positive integer."
            )

        self.max_file_size = max_file_size

        self.pdf_extractor = PDFExtractor(
            max_file_size=max_file_size
        )

        self.parser = ResumeParser()

    def process_file(
        self,
        file_path: str | Path,
    ) -> dict:
        """Read and parse a local PDF or TXT resume."""

        path = Path(file_path)

        validate_file_extension(
            path,
            {".pdf", ".txt"},
        )

        content = read_binary_file(
            path,
            max_size=self.max_file_size,
        )

        return self.process_bytes(
            content,
            filename=path.name,
        )

    def process_bytes(
        self,
        content: bytes,
        filename: str,
    ) -> dict:
        """Process an uploaded PDF or TXT resume."""

        if not isinstance(content, bytes):
            raise TypeError(
                "Resume content must be bytes."
            )

        extension = validate_file_extension(
            filename,
            {".pdf", ".txt"},
        )

        if not content:
            raise EmptyFileError(
                "The resume file is empty."
            )

        if len(content) > self.max_file_size:
            raise FileSizeLimitError(
                "Resume exceeds the permitted file size."
            )

        if extension == ".pdf":

            extraction = (
                self.pdf_extractor.extract_from_bytes(
                    content,
                    filename=filename,
                )
            )

        else:

            try:

                raw_text = content.decode("utf-8-sig")

            except UnicodeDecodeError as error:

                raise ResumeReadError(
                    "TXT resumes must use UTF-8 encoding."
                ) from error

            cleaned_text = normalize_pdf_text(raw_text)

            if not cleaned_text:
                raise EmptyResumeTextError(
                    "TXT resume contains no usable text."
                )

            if (
                len(raw_text)
                > self.pdf_extractor.max_characters
                or len(cleaned_text)
                > self.pdf_extractor.max_characters
            ):
                raise ResumeParsingError(
                    "Resume text exceeds the character limit."
                )

            extraction = {
                "filename": Path(filename).name,
                "file_type": "txt",
                "file_size_bytes": len(content),
                "page_count": None,
                "raw_text": raw_text,
                "cleaned_text": cleaned_text,
                "character_count": len(cleaned_text),
                "word_count": len(cleaned_text.split()),
                "pages": [],
                "pages_without_text": [],
                "warnings": [],
            }

        parsed_resume = self.parser.parse(
            extraction["cleaned_text"]
        )

        return {
            "extraction": extraction,
            "parsed_resume": parsed_resume,
            "warnings": (
                extraction["warnings"]
                + parsed_resume["warnings"]
            ),
            "requires_review": True,
        }

    def create_profile(
        self,
        parsed_resume: dict,
        target_role: str,
        *,
        name: str | None = None,
        skills: list[str] | None = None,
        degree: str | None = None,
        specialization: str | None = None,
        experience_years: float | None = None,
        projects: list[dict] | None = None,
        difficulty: str = "Medium",
        interview_type: str = "Technical",
        answer_mode: str = "Text",
        confirmed: bool = False,
    ) -> CandidateProfile:
        """Create a profile after candidate review."""

        if confirmed is not True:
            raise ValueError(
                "Review and confirm the extracted information "
                "before creating a candidate profile."
            )

        education = parsed_resume.get(
            "education", {}
        )

        experience = parsed_resume.get(
            "experience", {}
        )

        final_name = (
            name
            if name is not None
            else parsed_resume.get("name")
        )

        final_skills = (
            skills
            if skills is not None
            else parsed_resume.get("skills", [])
        )

        final_degree = (
            degree
            if degree is not None
            else education.get("degree")
        )

        final_specialization = (
            specialization
            if specialization is not None
            else education.get("specialization")
        )

        final_experience = (
            experience_years
            if experience_years is not None
            else experience.get("experience_years")
        )

        final_projects = (
            projects
            if projects is not None
            else parsed_resume.get("projects", [])
        )

        if not final_name:
            raise ValueError(
                "Candidate name requires confirmation."
            )

        if final_experience is None:
            raise ValueError(
                "Please provide years of experience."
            )

        if (
            isinstance(final_experience, bool)
            or not isinstance(
                final_experience, (int, float)
            )
            or not isfinite(final_experience)
            or final_experience < 0
        ):
            raise ValueError(
                "Experience must be a finite, "
                "non-negative number."
            )

        return CandidateProfile(
            name=final_name,
            target_role=target_role,
            skills=final_skills,
            degree=final_degree or "",
            specialization=final_specialization or "",
            experience_years=final_experience,
            projects=final_projects,
            difficulty=difficulty,
            interview_type=interview_type,
            answer_mode=answer_mode,
        )

    def save_confirmed_profile(
        self,
        candidate: CandidateProfile,
        storage: ProfileStorage,
        profile_id: str | None = None,
        overwrite: bool = False,
    ) -> str:
        """Persist a reviewed candidate profile."""

        return storage.save_profile(
            candidate,
            profile_id=profile_id,
            overwrite=overwrite,
        )
