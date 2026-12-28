
"""Integration tests for resume processing services."""

import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf

from backend.exceptions import (
    EmptyFileError,
    EmptyResumeTextError,
    FileSizeLimitError,
    ResumeReadError,
    UnsupportedFileTypeError,
    ResumeValidationError,
)

from backend.models.candidate import CandidateProfile

from backend.services.resume_service import ResumeService

from backend.services.profile_storage import ProfileStorage


SAMPLE_RESUME = """
Name: Alex Morgan

EDUCATION
B.Tech
Specialization: AI and ML

TECHNICAL SKILLS
Python, NLP, SQL

PROJECTS
Project: Text Classification
Developed a classification model.
Technologies: Python, PyTorch

EXPERIENCE
Fresher
"""


class TestResumeService(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.addCleanup(
            self.temp_dir.cleanup
        )

        self.directory = Path(
            self.temp_dir.name
        )

        self.service = ResumeService()

        self.resume_bytes = SAMPLE_RESUME.encode(
            "utf-8"
        )

    def get_parsed_resume(self):
        """Return parsed information for a sample resume."""

        result = self.service.process_bytes(
            self.resume_bytes,
            filename="resume.txt",
        )

        return result["parsed_resume"]

    # --------------------------------------------------
    # Resume processing tests
    # --------------------------------------------------

    def test_process_txt_bytes(self):

        result = self.service.process_bytes(
            self.resume_bytes,
            filename="resume.txt",
        )

        self.assertEqual(
            result["parsed_resume"]["name"],
            "Alex Morgan",
        )

        self.assertTrue(
            result["requires_review"]
        )

        self.assertEqual(
            result["extraction"]["file_type"],
            "txt",
        )

    def test_process_local_txt_file(self):

        path = self.directory / "resume.txt"

        path.write_text(
            SAMPLE_RESUME,
            encoding="utf-8",
        )

        result = self.service.process_file(path)

        self.assertEqual(
            result["parsed_resume"]["name"],
            "Alex Morgan",
        )

    def test_process_pdf_bytes(self):

        with pymupdf.open() as document:

            page = document.new_page()

            page.insert_text(
                (50, 50),
                SAMPLE_RESUME,
                fontsize=11,
            )

            pdf_bytes = document.tobytes()

        result = self.service.process_bytes(
            pdf_bytes,
            filename="resume.pdf",
        )

        self.assertEqual(
            result["parsed_resume"]["name"],
            "Alex Morgan",
        )

        self.assertIn(
            "Python",
            result["parsed_resume"]["skills"],
        )

        self.assertEqual(
            len(result["parsed_resume"]["projects"]),
            1,
        )

        self.assertTrue(
            result["requires_review"]
        )

    # --------------------------------------------------
    # Error handling tests
    # --------------------------------------------------

    def test_unsupported_file_type(self):

        with self.assertRaises(
            UnsupportedFileTypeError
        ):

            self.service.process_bytes(
                b"Sample content",
                filename="resume.exe",
            )

    def test_empty_file(self):

        with self.assertRaises(
            EmptyFileError
        ):

            self.service.process_bytes(
                b"",
                filename="resume.txt",
            )

    def test_oversized_file(self):

        service = ResumeService(
            max_file_size=100
        )

        with self.assertRaises(
            FileSizeLimitError
        ):

            service.process_bytes(
                b"A" * 101,
                filename="resume.txt",
            )

    def test_invalid_txt_encoding(self):

        with self.assertRaises(
            ResumeReadError
        ):

            self.service.process_bytes(
                b"\xff\xfe\xff",
                filename="resume.txt",
            )

    def test_whitespace_only_resume(self):

        with self.assertRaises(
            EmptyResumeTextError
        ):

            self.service.process_bytes(
                b"  \n\t ",
                filename="resume.txt",
            )

    def test_missing_local_file(self):

        path = self.directory / "missing.pdf"

        with self.assertRaises(
            ResumeValidationError
        ):

            self.service.process_file(path)

    # --------------------------------------------------
    # Candidate profile creation tests
    # --------------------------------------------------

    def test_profile_requires_confirmation(self):

        parsed = self.get_parsed_resume()

        with self.assertRaises(ValueError):

            self.service.create_profile(
                parsed,
                target_role="AI/ML Engineer",
            )

    def test_create_confirmed_profile(self):

        parsed = self.get_parsed_resume()

        candidate = self.service.create_profile(
            parsed,
            target_role="AI/ML Engineer",
            confirmed=True,
        )

        self.assertIsInstance(
            candidate,
            CandidateProfile,
        )

        self.assertEqual(
            candidate.name,
            "Alex Morgan",
        )

        self.assertEqual(
            candidate.target_role,
            "AI/ML Engineer",
        )

        self.assertEqual(
            candidate.experience_years,
            0.0,
        )

    def test_candidate_corrections(self):

        parsed = self.get_parsed_resume()

        candidate = self.service.create_profile(
            parsed,
            target_role="Data Scientist",
            name="Alex Smith",
            skills=["Python", "SQL", "Pandas"],
            experience_years=1.5,
            difficulty="Hard",
            interview_type="HR",
            answer_mode="Voice",
            confirmed=True,
        )

        self.assertEqual(
            candidate.name,
            "Alex Smith",
        )

        self.assertEqual(
            candidate.skills,
            ["Python", "SQL", "Pandas"],
        )

        self.assertEqual(
            candidate.experience_years,
            1.5,
        )

        self.assertEqual(
            candidate.interview_preferences,
            {
                "difficulty": "Hard",
                "interview_type": "HR",
                "answer_mode": "Voice",
            },
        )

    def test_unknown_experience_requires_input(self):

        parsed = self.get_parsed_resume()

        parsed["experience"]["experience_years"] = None

        with self.assertRaises(ValueError):

            self.service.create_profile(
                parsed,
                target_role="AI/ML Engineer",
                confirmed=True,
            )

        candidate = self.service.create_profile(
            parsed,
            target_role="AI/ML Engineer",
            experience_years=0,
            confirmed=True,
        )

        self.assertEqual(
            candidate.experience_years,
            0,
        )

    def test_invalid_experience_values(self):

        parsed = self.get_parsed_resume()

        for value in [
            -1,
            float("nan"),
            float("inf"),
            True,
            "two",
        ]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.service.create_profile(
                        parsed,
                        target_role="AI/ML Engineer",
                        experience_years=value,
                        confirmed=True,
                    )

    # --------------------------------------------------
    # Storage integration test
    # --------------------------------------------------

    def test_profile_storage_round_trip(self):

        parsed = self.get_parsed_resume()

        candidate = self.service.create_profile(
            parsed,
            target_role="AI/ML Engineer",
            confirmed=True,
        )

        storage = ProfileStorage(
            self.directory / "profiles"
        )

        profile_id = (
            self.service.save_confirmed_profile(
                candidate,
                storage,
            )
        )

        self.assertTrue(
            storage.profile_exists(profile_id)
        )

        restored = storage.load_profile(
            profile_id
        )

        self.assertEqual(
            restored.to_dict(),
            candidate.to_dict(),
        )


if __name__ == "__main__":
    unittest.main()
