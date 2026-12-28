
"""Object-oriented candidate profile model."""

from copy import deepcopy

from backend.services.candidate_profile import (
    create_candidate_profile
)


class CandidateProfile:
    """Represent a validated candidate profile."""

    def __init__(
        self,
        name: str,
        target_role: str,
        skills: list[str],
        degree: str = "",
        specialization: str = "",
        experience_years: float = 0,
        projects: list[dict] | None = None,
        difficulty: str = "Medium",
        interview_type: str = "Technical",
        answer_mode: str = "Text"
    ):

        self._profile = create_candidate_profile(
            name=name,
            target_role=target_role,
            skills=skills,
            degree=degree,
            specialization=specialization,
            experience_years=experience_years,
            projects=projects,
            difficulty=difficulty,
            interview_type=interview_type,
            answer_mode=answer_mode
        )

    # ------------------------------------
    # Read-only properties
    # ------------------------------------

    @property
    def name(self) -> str:
        return self._profile["name"]

    @property
    def target_role(self) -> str:
        return self._profile["target_role"]

    @property
    def skills(self) -> list[str]:
        return self._profile["skills"].copy()

    @property
    def education(self) -> dict:
        return deepcopy(self._profile["education"])

    @property
    def experience_years(self) -> float:
        return self._profile["experience_years"]

    @property
    def projects(self) -> list[dict]:
        return deepcopy(self._profile["projects"])

    @property
    def interview_preferences(self) -> dict:
        return deepcopy(
            self._profile["interview_preferences"]
        )

    @property
    def skill_count(self) -> int:
        return len(self._profile["skills"])

    # ------------------------------------
    # Skill management
    # ------------------------------------

    def add_skill(self, skill: str) -> bool:
        """Add a nonempty, unique skill."""

        skill = skill.strip()

        if not skill:
            raise ValueError("Skill cannot be empty.")

        existing_skills = {
            item.casefold()
            for item in self._profile["skills"]
        }

        if skill.casefold() in existing_skills:
            return False

        self._profile["skills"].append(skill)

        return True

    def remove_skill(self, skill: str) -> bool:
        """Remove a skill without leaving an empty profile."""

        normalized_skill = skill.strip().casefold()

        for index, existing_skill in enumerate(
            self._profile["skills"]
        ):

            if existing_skill.casefold() == normalized_skill:

                if self.skill_count == 1:
                    raise ValueError(
                        "At least one skill is required."
                    )

                self._profile["skills"].pop(index)

                return True

        return False

    # ------------------------------------
    # Profile updates
    # ------------------------------------

    def update_target_role(self, target_role: str) -> None:
        """Update the candidate's target role."""

        target_role = target_role.strip()

        if not target_role:
            raise ValueError(
                "Target job role is required."
            )

        self._profile["target_role"] = target_role

    def update_preferences(
        self,
        difficulty: str | None = None,
        interview_type: str | None = None,
        answer_mode: str | None = None
    ) -> None:
        """Update preferences after validating all changes."""

        updated_data = self.to_dict()

        preferences = updated_data[
            "interview_preferences"
        ]

        if difficulty is not None:
            preferences["difficulty"] = difficulty

        if interview_type is not None:
            preferences["interview_type"] = interview_type

        if answer_mode is not None:
            preferences["answer_mode"] = answer_mode

        updated_candidate = type(self).from_dict(
            updated_data
        )

        self._profile = updated_candidate.to_dict()

    # ------------------------------------
    # Serialization
    # ------------------------------------

    def to_dict(self) -> dict:
        """Return an independent copy of profile data."""

        return deepcopy(self._profile)

    @classmethod
    def from_dict(cls, data: dict):
        """Reconstruct a candidate from dictionary data."""

        education = data["education"]

        preferences = data["interview_preferences"]

        return cls(
            name=data["name"],
            target_role=data["target_role"],
            skills=data["skills"],
            degree=education["degree"],
            specialization=education["specialization"],
            experience_years=data["experience_years"],
            projects=data["projects"],
            difficulty=preferences["difficulty"],
            interview_type=preferences["interview_type"],
            answer_mode=preferences["answer_mode"]
        )

    # ------------------------------------
    # Object representation
    # ------------------------------------

    def __str__(self) -> str:

        return (
            f"{self.name} | "
            f"{self.target_role} | "
            f"{self.skill_count} skills"
        )


if __name__ == "__main__":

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
            "SQL",
            "python"
        ],
        projects=[
            {
                "title": "Climate Stance Detection",
                "description": "Multilingual stance detection",
                "technologies": [
                    "Python",
                    "Transformers",
                    "PyTorch"
                ]
            }
        ]
    )

    print("----- Candidate Profile -----")
    print(candidate)

    print("\n----- Adding Skills -----")
    print("Git added:", candidate.add_skill("Git"))
    print("Python added:", candidate.add_skill("Python"))

    print("\n----- Removing Skills -----")
    print("SQL removed:", candidate.remove_skill("SQL"))

    print("\n----- Updating Preferences -----")

    candidate.update_preferences(
        difficulty="Hard",
        answer_mode="Voice"
    )

    print(candidate.interview_preferences)

    print("\n----- Candidate Dictionary -----")

    pprint(
        candidate.to_dict(),
        sort_dicts=False
    )

    print("\n----- Restored Candidate -----")

    restored = CandidateProfile.from_dict(
        candidate.to_dict()
    )

    print(restored)

    print(
        "Data preserved:",
        candidate.to_dict() == restored.to_dict()
    )
