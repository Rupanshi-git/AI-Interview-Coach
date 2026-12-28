"""
Candidate Profile Service.

Handles preprocessing, validation and creation
of structured candidate profiles.
"""


def clean_text(text: str) -> str:
    """Remove leading and trailing whitespace."""

    return text.strip()

def clean_skills(skills: list[str]) -> list[str]:
    """
    Clean candidate skills and remove duplicate entries.

    Preserves the original order of skills.
    """

    cleaned_skills = []
    seen_skills = set()

    for skill in skills:

        skill = clean_text(skill)

        if not skill:
            continue

        normalized_skill = skill.casefold()

        if normalized_skill not in seen_skills:

            cleaned_skills.append(skill)

            seen_skills.add(normalized_skill)

    return cleaned_skills

def clean_projects(projects: list[dict]) -> list[dict]:
    """Clean and standardize candidate project information."""

    cleaned_projects = []

    for project in projects:

        title = clean_text(
            project.get("title", "")
        )

        description = clean_text(
            project.get("description", "")
        )

        technologies = clean_skills(
            project.get("technologies", [])
        )

        if not title:
            continue

        cleaned_project = {
            "title": title,
            "description": description,
            "technologies": technologies
        }

        cleaned_projects.append(cleaned_project)

    return cleaned_projects

def validate_profile(profile: dict) -> list[str]:
    """Validate candidate information and return error messages."""

    errors = []

    if not profile.get("name"):
        errors.append("Candidate name is required")

    if not profile.get("target_role"):
        errors.append("Target job role is required")

    if not profile.get("skills"):
        errors.append("At least one skill is required")

    if profile.get("experience_years", 0) < 0:
        errors.append("Experience cannot be negative")

    preferences = profile.get(
        "interview_preferences", {}
    )

    if preferences.get("difficulty") not in (
        "Easy", "Medium", "Hard"
    ):
        errors.append("Invalid interview difficulty")

    if preferences.get("interview_type") not in (
        "Technical", "HR", "Resume-Based"
    ):
        errors.append("Invalid interview type")

    if preferences.get("answer_mode") not in (
        "Text", "Voice"
    ):
        errors.append("Invalid answer mode")

    return errors

def create_candidate_profile(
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
) -> dict:
    """
    Create and validate a structured candidate profile.

    Raises:
        ValueError: If candidate information is invalid.

    Returns:
        A dictionary containing candidate information.
    """

    if projects is None:
        projects = []

    normalized_interview_type = interview_type.strip()

    if normalized_interview_type.casefold() == "hr":
        normalized_interview_type = "HR"
    else:
        normalized_interview_type = normalized_interview_type.title()

    profile = {
        "name": clean_text(name),

        "target_role": clean_text(target_role),

        "education": {
            "degree": clean_text(degree),
            "specialization": clean_text(specialization)
        },

        "skills": clean_skills(skills),

        "experience_years": experience_years,

        "projects": clean_projects(projects),

        "interview_preferences": {
            "difficulty": difficulty.strip().title(),
            "interview_type": normalized_interview_type,
            "answer_mode": answer_mode.strip().title()
        }
    }

    errors = validate_profile(profile)

    if errors:
        raise ValueError("; ".join(errors))

    return profile


if __name__ == "__main__":

    candidate = create_candidate_profile(

        name="  Alex  ",

        target_role="AI/ML Engineer",

        degree="B.Tech CSE",

        specialization="AI/ML",

        skills=[
            " Python ",
            "Machine Learning",
            "NLP",
            "SQL",
            "python",
            ""
        ],

        experience_years=0,

        projects=[
            {
                "title": "Sign Language Translator",

                "description":
                    "Real-time sign language recognition",

                "technologies": [
                    "Python",
                    "MediaPipe",
                    "Machine Learning"
                ]
            },
            {
                "title": "Climate Stance Detection",

                "description":
                    "Multilingual climate stance classification",

                "technologies": [
                    "Python",
                    "NLP",
                    "Transformers"
                ]
            }
        ],

        difficulty="medium",

        interview_type="technical",

        answer_mode="text"
    )

    from pprint import pprint

    pprint(candidate, sort_dicts=False)