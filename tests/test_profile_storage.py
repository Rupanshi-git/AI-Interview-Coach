
"""Unit tests for JSON candidate profile storage."""

import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from backend.models.candidate import CandidateProfile

from backend.services.profile_storage import (
    ProfileStorage,
    MAX_PROFILE_SIZE
)

from backend.exceptions import (
    ProfileStorageError,
    ProfileNotFoundError,
    ProfileAlreadyExistsError,
    InvalidProfileDataError,
    InvalidProfileIDError
)


class TestProfileStorage(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.storage_dir = (
            Path(self.temp_dir.name) / "profiles"
        )

        self.storage = ProfileStorage(self.storage_dir)

        self.candidate = CandidateProfile(
            name="Alex",
            target_role="AI/ML Engineer",
            degree="B.Tech CSE",
            specialization="AI/ML",
            skills=["Python", "NLP", "SQL"]
        )

        self.profile_id = "candidate_001"

    def write_raw_profile(self, content: bytes):
        """Create a test file containing raw data."""

        path = (
            self.storage_dir
            / f"{self.profile_id}.json"
        )

        path.write_bytes(content)
        return path

    # ------------------------------------
    # Initialization and profile IDs
    # ------------------------------------

    def test_storage_directory_creation(self):
        self.assertTrue(self.storage_dir.is_dir())

    def test_generate_profile_id(self):
        profile_id = self.storage.generate_profile_id()

        self.assertEqual(len(profile_id), 32)
        self.assertRegex(profile_id, r"^[a-f0-9]{32}$")

    def test_valid_custom_profile_ids(self):
        valid_ids = [
            "candidate_001",
            "alex-2026",
            "abc123",
            "a" * 64
        ]

        for profile_id in valid_ids:
            with self.subTest(profile_id=profile_id):
                self.storage.validate_profile_id(profile_id)

    def test_invalid_profile_ids(self):
        invalid_ids = [
            "",
            "../candidate",
            "folder/candidate",
            "folder\\candidate",
            "Alex",
            "alex smith",
            "candidate.json",
            "a" * 65,
            None,
            123
        ]

        for profile_id in invalid_ids:
            with self.subTest(profile_id=profile_id):
                with self.assertRaises(InvalidProfileIDError):
                    self.storage.validate_profile_id(profile_id)

    def test_reserved_windows_names(self):
        for profile_id in [
            "con", "nul", "aux",
            "prn", "com1", "lpt1"
        ]:
            with self.subTest(profile_id=profile_id):
                with self.assertRaises(InvalidProfileIDError):
                    self.storage.validate_profile_id(profile_id)

    def test_invalid_storage_directory(self):
        file_path = (
            Path(self.temp_dir.name)
            / "existing_file.txt"
        )

        file_path.write_text(
            "Not a directory",
            encoding="utf-8"
        )

        with self.assertRaises(ProfileStorageError):
            ProfileStorage(file_path)

    # ------------------------------------
    # Saving profiles
    # ------------------------------------

    def test_save_profile(self):
        profile_id = self.storage.save_profile(
            self.candidate,
            self.profile_id
        )

        self.assertEqual(profile_id, self.profile_id)

        self.assertTrue(
            (self.storage_dir / f"{profile_id}.json").is_file()
        )

    def test_save_with_generated_id(self):
        profile_id = self.storage.save_profile(
            self.candidate
        )

        self.assertEqual(len(profile_id), 32)

        self.assertTrue(
            self.storage.profile_exists(profile_id)
        )

    def test_duplicate_profile_prevention(self):
        self.storage.save_profile(
            self.candidate,
            self.profile_id
        )

        self.candidate.add_skill("Git")

        with self.assertRaises(ProfileAlreadyExistsError):
            self.storage.save_profile(
                self.candidate,
                self.profile_id
            )

        restored = self.storage.load_profile(self.profile_id)

        self.assertNotIn("Git", restored.skills)

    def test_explicit_overwrite(self):
        self.storage.save_profile(
            self.candidate,
            self.profile_id
        )

        self.candidate.add_skill("Git")

        self.storage.save_profile(
            self.candidate,
            self.profile_id,
            overwrite=True
        )

        restored = self.storage.load_profile(self.profile_id)

        self.assertIn("Git", restored.skills)

    def test_reject_non_candidate_object(self):
        with self.assertRaises(TypeError):
            self.storage.save_profile(
                {"name": "Alex"},
                self.profile_id
            )

    def test_reject_oversized_profile_on_save(self):
        candidate = CandidateProfile(
            name="Alex",
            target_role="AI Engineer",
            skills=["x" * MAX_PROFILE_SIZE]
        )

        with self.assertRaises(InvalidProfileDataError):
            self.storage.save_profile(
                candidate,
                self.profile_id
            )

        self.assertFalse(
            self.storage.profile_exists(self.profile_id)
        )

    # ------------------------------------
    # Loading profiles
    # ------------------------------------

    def test_save_load_round_trip(self):
        self.storage.save_profile(
            self.candidate,
            self.profile_id
        )

        restored = self.storage.load_profile(self.profile_id)

        self.assertIsInstance(restored, CandidateProfile)

        self.assertEqual(
            restored.to_dict(),
            self.candidate.to_dict()
        )

    def test_persistence_across_storage_instances(self):
        self.storage.save_profile(
            self.candidate,
            self.profile_id
        )

        new_storage = ProfileStorage(self.storage_dir)

        restored = new_storage.load_profile(self.profile_id)

        self.assertEqual(
            restored.to_dict(),
            self.candidate.to_dict()
        )

    def test_unicode_profile_round_trip(self):
        candidate = CandidateProfile(
            name="आर्या",
            target_role="AI Engineer",
            skills=["Python", "বাংলা"]
        )

        self.storage.save_profile(
            candidate,
            self.profile_id
        )

        restored = self.storage.load_profile(self.profile_id)

        self.assertEqual(
            restored.to_dict(),
            candidate.to_dict()
        )

    def test_load_missing_profile(self):
        with self.assertRaises(ProfileNotFoundError):
            self.storage.load_profile("nonexistent")

    def test_load_malformed_json(self):
        self.write_raw_profile(b'{"name": "Alex",}')

        with self.assertRaises(InvalidProfileDataError):
            self.storage.load_profile(self.profile_id)

    def test_load_invalid_utf8(self):
        self.write_raw_profile(b"\xff\xfe\xff")

        with self.assertRaises(InvalidProfileDataError):
            self.storage.load_profile(self.profile_id)

    def test_load_invalid_profile_data(self):
        invalid_profiles = [
            [],
            {},
            {
                **self.candidate.to_dict(),
                "skills": "Python"
            },
            {
                **self.candidate.to_dict(),
                "skills": []
            },
            {
                **self.candidate.to_dict(),
                "experience_years": -5
            },
            {
                **self.candidate.to_dict(),
                "experience_years": True
            },
            {
                **self.candidate.to_dict(),
                "experience_years": float("nan")
            },
            {
                **self.candidate.to_dict(),
                "name": ""
            }
        ]

        for data in invalid_profiles:
            with self.subTest(data=data):

                self.write_raw_profile(
                    json.dumps(data).encode("utf-8")
                )

                with self.assertRaises(InvalidProfileDataError):
                    self.storage.load_profile(self.profile_id)

    def test_load_oversized_profile(self):
        self.write_raw_profile(
            b"x" * (MAX_PROFILE_SIZE + 1)
        )

        with self.assertRaises(InvalidProfileDataError):
            self.storage.load_profile(self.profile_id)

    # ------------------------------------
    # Existence, listing and deletion
    # ------------------------------------

    def test_profile_exists(self):
        self.assertFalse(
            self.storage.profile_exists(self.profile_id)
        )

        self.storage.save_profile(
            self.candidate,
            self.profile_id
        )

        self.assertTrue(
            self.storage.profile_exists(self.profile_id)
        )

    def test_list_empty_storage(self):
        self.assertEqual(
            self.storage.list_profiles(),
            []
        )

    def test_list_profiles_sorted(self):
        for profile_id in [
            "candidate_003",
            "candidate_001",
            "candidate_002"
        ]:
            self.storage.save_profile(
                self.candidate,
                profile_id
            )

        (self.storage_dir / "notes.txt").write_text(
            "Notes",
            encoding="utf-8"
        )

        (self.storage_dir / "Invalid.json").write_text(
            "{}",
            encoding="utf-8"
        )

        (self.storage_dir / "directory.json").mkdir()

        self.assertEqual(
            self.storage.list_profiles(),
            [
                "candidate_001",
                "candidate_002",
                "candidate_003"
            ]
        )

    def test_delete_existing_profile(self):
        self.storage.save_profile(
            self.candidate,
            self.profile_id
        )

        self.storage.delete_profile(self.profile_id)

        self.assertFalse(
            self.storage.profile_exists(self.profile_id)
        )

    def test_delete_missing_profile(self):
        with self.assertRaises(ProfileNotFoundError):
            self.storage.delete_profile("nonexistent")


if __name__ == "__main__":
    unittest.main()
