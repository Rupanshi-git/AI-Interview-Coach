
"""Practice JSON serialization and deserialization."""

import json

from datetime import datetime, timezone
from pathlib import Path
from pprint import pprint

from backend.services.candidate_profile import (
    create_candidate_profile
)

from backend.services.file_utils import SAMPLES_DIR


# ----------------------------------------
# 1. Create candidate profile
# ----------------------------------------

candidate = create_candidate_profile(
    name="Alex",
    target_role="AI/ML Engineer",
    degree="B.Tech CSE",
    specialization="AI/ML",
    skills=[
        "Python",
        "Machine Learning",
        "NLP",
        "SQL"
    ],
    projects=[
        {
            "title": "Sign Language Translator",
            "description": "Real-time sign recognition",
            "technologies": [
                "Python",
                "MediaPipe"
            ]
        },
        {
            "title": "Climate Stance Detection",
            "description": "Multilingual NLP",
            "technologies": [
                "Transformers",
                "PyTorch"
            ]
        }
    ]
)

print("\n----- Original Candidate Profile -----")

pprint(candidate, sort_dicts=False)


# ----------------------------------------
# 2. Python dictionary to JSON string
# ----------------------------------------

json_data = json.dumps(
    candidate,
    indent=4,
    ensure_ascii=False,
    allow_nan=False
)

print("\n----- Serialized JSON -----")

print(json_data)

print("Type:", type(json_data))


# ----------------------------------------
# 3. JSON string to Python dictionary
# ----------------------------------------

restored_data = json.loads(json_data)

print("\n----- Deserialized Data -----")

print("Type:", type(restored_data))

print("Candidate:", restored_data["name"])

print(
    "Data preserved:",
    candidate == restored_data
)


# ----------------------------------------
# 4. Save JSON file
# ----------------------------------------

SAMPLES_DIR.mkdir(
    parents=True,
    exist_ok=True
)

file_path = (
    SAMPLES_DIR / "candidate_profile_demo.json"
)

with file_path.open(
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        candidate,
        file,
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    )

print("\n----- File Saved -----")

print("Filename:", file_path.name)

print("Exists:", file_path.exists())


# ----------------------------------------
# 5. Load JSON file
# ----------------------------------------

with file_path.open(
    "r",
    encoding="utf-8"
) as file:

    loaded_candidate = json.load(file)

print("\n----- Loaded Candidate -----")

print("Name:", loaded_candidate["name"])

print("Skills:", loaded_candidate["skills"])

print(
    "First project:",
    loaded_candidate["projects"][0]["title"]
)

print(
    "Difficulty:",
    loaded_candidate[
        "interview_preferences"
    ]["difficulty"]
)

print(
    "Round trip successful:",
    candidate == loaded_candidate
)


# ----------------------------------------
# 6. Custom object serialization
# ----------------------------------------

class PracticeInterviewResult:

    def __init__(
        self,
        session_id: str,
        candidate_name: str,
        scores: dict[str, float]
    ):

        self.session_id = session_id

        self.candidate_name = candidate_name

        self.scores = scores.copy()

        self.created_at = datetime.now(
            timezone.utc
        )

    def calculate_average(self) -> float:

        if not self.scores:
            return 0.0

        return round(
            sum(self.scores.values())
            / len(self.scores),
            2
        )

    def to_dict(self) -> dict:

        return {
            "session_id": self.session_id,
            "candidate_name": self.candidate_name,
            "scores": self.scores.copy(),
            "average_score": self.calculate_average(),
            "created_at": self.created_at.isoformat()
        }

    @classmethod
    def from_dict(cls, data: dict):

        result = cls(
            session_id=data["session_id"],
            candidate_name=data["candidate_name"],
            scores=data["scores"]
        )

        result.created_at = datetime.fromisoformat(
            data["created_at"]
        )

        return result


result = PracticeInterviewResult(
    session_id="INT001",
    candidate_name="Alex",
    scores={
        "Python": 90,
        "NLP": 85,
        "SQL": 65,
        "Machine Learning": 80
    }
)

result_json = json.dumps(
    result.to_dict(),
    indent=4,
    allow_nan=False
)

print("\n----- Serialized Object -----")

print(result_json)


# ----------------------------------------
# 7. Restore custom object
# ----------------------------------------

restored_result = (
    PracticeInterviewResult.from_dict(
        json.loads(result_json)
    )
)

print("\n----- Restored Object -----")

print("Session:", restored_result.session_id)

print("Candidate:", restored_result.candidate_name)

print(
    "Average:",
    restored_result.calculate_average()
)

print(
    "Object data preserved:",
    result.to_dict() == restored_result.to_dict()
)


# ----------------------------------------
# 8. JSON error handling
# ----------------------------------------

print("\n----- Invalid JSON Test -----")

invalid_json = '{"name": "Alex",}'

try:

    json.loads(invalid_json)

except json.JSONDecodeError as error:

    print("Invalid JSON detected.")

    print("Reason:", error.msg)

    print("Line:", error.lineno)

    print("Column:", error.colno)


# ----------------------------------------
# 9. Unsupported data type
# ----------------------------------------

print("\n----- Set Serialization Test -----")

unique_skills = {
    "Python",
    "NLP",
    "SQL"
}

try:

    json.dumps(unique_skills)

except TypeError:

    print("Sets are not directly serializable.")

    print(
        "Converted JSON:",
        json.dumps(sorted(unique_skills))
    )


# ----------------------------------------
# 10. Missing file handling
# ----------------------------------------

print("\n----- Missing File Test -----")

missing_file = (
    SAMPLES_DIR / "nonexistent_profile.json"
)

try:

    with missing_file.open(
        "r",
        encoding="utf-8"
    ) as file:

        json.load(file)

except FileNotFoundError:

    print("File not found. Handled successfully.")

except json.JSONDecodeError:

    print("Invalid JSON file.")

except UnicodeDecodeError:

    print("Invalid file encoding.")

except OSError:

    print("Unable to access file.")


print("\n----- JSON Practice Completed -----")
