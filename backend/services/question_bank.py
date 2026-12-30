"""Load and validate the original, bundled question bank."""
from pathlib import Path
import json
from backend.models.question import Question, CATEGORIES, DIFFICULTIES

DEFAULT_BANK = Path(__file__).resolve().parents[1] / "resources" / "question_bank.json"

def text_key(text):
    return " ".join(text.casefold().split()).rstrip("?.!")

def load_question_bank(path=DEFAULT_BANK):
    try:
        with Path(path).open(encoding="utf-8") as file:
            rows = json.load(file)
        if not isinstance(rows, list) or not rows:
            raise ValueError("Question bank must be a nonempty list.")
        questions = tuple(Question.from_dict(row) for row in rows)
        if any(q.source != "bank" for q in questions):
            raise ValueError("Question bank entries must have source 'bank'.")
        if len({q.id for q in questions}) != len(questions):
            raise ValueError("Question bank contains duplicate IDs.")
        if len({text_key(q.text) for q in questions}) != len(questions):
            raise ValueError("Question bank contains duplicate questions.")
        for category in CATEGORIES:
            for difficulty in DIFFICULTIES:
                if sum(q.category == category and q.difficulty == difficulty for q in questions) < 8:
                    raise ValueError(f"Insufficient {difficulty} {category} questions.")
        return questions
    except (OSError, KeyError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        raise ValueError("Could not load the question bank. Check its path and structure.") from exc
