
"""Local JSON storage for candidate profiles."""

import json
import re

from pathlib import Path
from math import isfinite
from uuid import uuid4

from backend.models.candidate import CandidateProfile

from backend.services.file_utils import DATA_DIR

from backend.exceptions import (
    ProfileStorageError,
    ProfileNotFoundError,
    ProfileAlreadyExistsError,
    InvalidProfileDataError,
    InvalidProfileIDError
)


DEFAULT_STORAGE_DIR = (
    DATA_DIR / "private" / "profiles"
)

MAX_PROFILE_SIZE = 1024 * 1024


class ProfileStorage:
    """Manage candidate profiles using local JSON files."""

    def __init__(
        self,
        storage_dir: str | Path = DEFAULT_STORAGE_DIR
    ):

        self._storage_dir = Path(storage_dir)

        try:

            self._storage_dir.mkdir(
                parents=True,
                exist_ok=True
            )

        except OSError as error:

            raise ProfileStorageError(
                "Unable to create profile storage directory."
            ) from error

    # ------------------------------------
    # Profile ID management
    # ------------------------------------

    @staticmethod
    def generate_profile_id() -> str:
        """Generate a unique candidate profile ID."""

        return uuid4().hex

    @staticmethod
    def validate_profile_id(profile_id: str) -> None:
        """Validate a safe profile identifier."""

        if not isinstance(profile_id, str):

            raise InvalidProfileIDError(
                "Profile ID must be a string."
            )

        if not re.fullmatch(
            r"[a-z0-9_-]{1,64}",
            profile_id
        ):

            raise InvalidProfileIDError(
                "Profile ID must contain 1-64 lowercase "
                "letters, digits, underscores or hyphens."
            )

        reserved_names = {
            "con", "prn", "aux", "nul",
            *(f"com{i}" for i in range(1, 10)),
            *(f"lpt{i}" for i in range(1, 10))
        }

        if profile_id in reserved_names:

            raise InvalidProfileIDError(
                "Profile ID uses a reserved filename."
            )

    def _get_profile_path(
        self,
        profile_id: str
    ) -> Path:
        """Return the JSON path for a valid profile ID."""

        self.validate_profile_id(profile_id)

        path = self._storage_dir / f"{profile_id}.json"

        if path.is_symlink():

            raise ProfileStorageError(
                "Symbolic links are not supported."
            )

        return path

    # ------------------------------------
    # Stored data validation
    # ------------------------------------

    @staticmethod
    def _validate_data(data: dict) -> None:
        """Validate the structure of stored profile data."""

        if not isinstance(data, dict):
            raise ValueError("Profile must be a dictionary.")

        for key in ("name", "target_role"):

            if not isinstance(data[key], str):
                raise ValueError(f"{key} must be a string.")

        skills = data["skills"]

        if not isinstance(skills, list) or not all(
            isinstance(skill, str) for skill in skills
        ):
            raise ValueError("Skills must be a list of strings.")

        education = data["education"]

        if not isinstance(education, dict):
            raise ValueError("Education must be a dictionary.")

        for key in ("degree", "specialization"):

            if not isinstance(education[key], str):
                raise ValueError(
                    f"{key} must be a string."
                )

        experience = data["experience_years"]

        if (
            isinstance(experience, bool)
            or not isinstance(experience, (int, float))
            or not isfinite(experience)
            or experience < 0
        ):
            raise ValueError("Invalid experience value.")

        projects = data["projects"]

        if not isinstance(projects, list):
            raise ValueError("Projects must be a list.")

        for project in projects:

            if not isinstance(project, dict):
                raise ValueError(
                    "Each project must be a dictionary."
                )

            for key in ("title", "description"):

                if not isinstance(project[key], str):
                    raise ValueError(
                        f"Project {key} must be a string."
                    )

            technologies = project["technologies"]

            if not isinstance(technologies, list) or not all(
                isinstance(item, str)
                for item in technologies
            ):
                raise ValueError(
                    "Technologies must be a list of strings."
                )

        preferences = data["interview_preferences"]

        if not isinstance(preferences, dict):
            raise ValueError(
                "Preferences must be a dictionary."
            )

        for key in (
            "difficulty",
            "interview_type",
            "answer_mode"
        ):

            if not isinstance(preferences[key], str):
                raise ValueError(
                    f"{key} must be a string."
                )

    # ------------------------------------
    # Save profile
    # ------------------------------------

    def save_profile(
        self,
        candidate: CandidateProfile,
        profile_id: str | None = None,
        overwrite: bool = False
    ) -> str:
        """Save a candidate profile and return its ID."""

        if not isinstance(candidate, CandidateProfile):

            raise TypeError(
                "Candidate must be a CandidateProfile object."
            )

        if profile_id is None:
            profile_id = self.generate_profile_id()

        path = self._get_profile_path(profile_id)

        data = candidate.to_dict()

        try:

            self._validate_data(data)

            json_text = json.dumps(
                data,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            )

            encoded_data = json_text.encode("utf-8")

        except (
            KeyError,
            TypeError,
            ValueError,
            OverflowError
        ) as error:

            raise InvalidProfileDataError(
                "Candidate profile cannot be serialized."
            ) from error

        if len(encoded_data) > MAX_PROFILE_SIZE:

            raise InvalidProfileDataError(
                "Candidate profile exceeds the size limit."
            )

        mode = "wb" if overwrite else "xb"

        try:

            with path.open(mode) as file:

                file.write(encoded_data)

        except FileExistsError as error:

            raise ProfileAlreadyExistsError(
                f"Profile already exists: {profile_id}"
            ) from error

        except OSError as error:

            raise ProfileStorageError(
                "Unable to save candidate profile."
            ) from error

        return profile_id

    # ------------------------------------
    # Load profile
    # ------------------------------------

    def load_profile(
        self,
        profile_id: str
    ) -> CandidateProfile:
        """Load and reconstruct a candidate profile."""

        path = self._get_profile_path(profile_id)

        try:

            with path.open("rb") as file:

                content = file.read(
                    MAX_PROFILE_SIZE + 1
                )

        except FileNotFoundError as error:

            raise ProfileNotFoundError(
                f"Profile not found: {profile_id}"
            ) from error

        except OSError as error:

            raise ProfileStorageError(
                "Unable to read candidate profile."
            ) from error

        if len(content) > MAX_PROFILE_SIZE:

            raise InvalidProfileDataError(
                "Stored profile exceeds the size limit."
            )

        try:

            data = json.loads(
                content.decode("utf-8")
            )

            self._validate_data(data)

            return CandidateProfile.from_dict(data)

        except (
            UnicodeDecodeError,
            KeyError,
            TypeError,
            ValueError,
            OverflowError,
            RecursionError
        ) as error:

            raise InvalidProfileDataError(
                "Stored candidate profile contains invalid data."
            ) from error

    # ------------------------------------
    # Check profile existence
    # ------------------------------------

    def profile_exists(
        self,
        profile_id: str
    ) -> bool:
        """Check whether a profile file exists."""

        path = self._get_profile_path(profile_id)

        return path.is_file()

    # ------------------------------------
    # List saved profiles
    # ------------------------------------

    def list_profiles(self) -> list[str]:
        """Return valid stored profile IDs."""

        profile_ids = []

        try:

            for path in self._storage_dir.glob("*.json"):

                if path.is_symlink() or not path.is_file():
                    continue

                try:

                    self.validate_profile_id(path.stem)

                except InvalidProfileIDError:

                    continue

                profile_ids.append(path.stem)

        except OSError as error:

            raise ProfileStorageError(
                "Unable to list candidate profiles."
            ) from error

        return sorted(profile_ids)

    # ------------------------------------
    # Delete profile
    # ------------------------------------

    def delete_profile(
        self,
        profile_id: str
    ) -> None:
        """Delete a stored candidate profile."""

        path = self._get_profile_path(profile_id)

        try:

            path.unlink()

        except FileNotFoundError as error:

            raise ProfileNotFoundError(
                f"Profile not found: {profile_id}"
            ) from error

        except OSError as error:

            raise ProfileStorageError(
                "Unable to delete candidate profile."
            ) from error


if __name__ == "__main__":

    from tempfile import TemporaryDirectory

    from pprint import pprint

    candidate = CandidateProfile(
        name="Alex",
        target_role="AI/ML Engineer",
        degree="B.Tech CSE",
        specialization="AI/ML",
        skills=[
            "Python",
            "Machine Learning",
            "NLP",
            "SQL"
        ]
    )

    # Use temporary storage for a safe demonstration.

    with TemporaryDirectory() as temp_dir:

        storage = ProfileStorage(temp_dir)

        print("----- Saving Profile -----")

        profile_id = storage.save_profile(
            candidate,
            profile_id="candidate_001"
        )

        print("Profile ID:", profile_id)

        print(
            "Profile exists:",
            storage.profile_exists(profile_id)
        )

        print("\n----- Loading Profile -----")

        restored = storage.load_profile(profile_id)

        print(restored)

        pprint(
            restored.to_dict(),
            sort_dicts=False
        )

        print(
            "Data preserved:",
            candidate.to_dict() == restored.to_dict()
        )

        print("\n----- Overwrite Protection -----")

        try:

            storage.save_profile(
                candidate,
                profile_id=profile_id
            )

        except ProfileAlreadyExistsError:

            print("Duplicate profile prevented.")

        print("\n----- Updating Saved Profile -----")

        restored.add_skill("Git")

        storage.save_profile(
            restored,
            profile_id=profile_id,
            overwrite=True
        )

        updated = storage.load_profile(profile_id)

        print("Updated skills:", updated.skills)

        print("\n----- Available Profiles -----")

        print(storage.list_profiles())

        print("\n----- Deleting Profile -----")

        storage.delete_profile(profile_id)

        print(
            "Profile exists:",
            storage.profile_exists(profile_id)
        )

        print("\n----- Missing Profile Test -----")

        try:

            storage.load_profile(profile_id)

        except ProfileNotFoundError:

            print("Missing profile handled successfully.")

    print("\n----- Storage Demo Completed -----")
