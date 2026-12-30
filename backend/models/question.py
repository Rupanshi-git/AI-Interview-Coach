"""Phase 3 — immutable question and request data models."""
from dataclasses import dataclass
from collections.abc import Mapping

DIFFICULTIES = ("Easy", "Medium", "Hard")
CATEGORIES = ("Technical", "HR", "Behavioral")
INTERVIEW_TYPES = (*CATEGORIES, "Mixed")
QUESTION_COUNTS = (3, 5, 8)

def _text(value, label, minimum=1, maximum=500):
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text.")
    value = " ".join(value.split())
    if not minimum <= len(value) <= maximum:
        raise ValueError(f"{label} must contain {minimum}–{maximum} characters.")
    return value

def _choice(value, choices, label):
    if not isinstance(value, str):
        raise ValueError(f"Invalid {label}.")
    for choice in choices:
        if value.strip().casefold() == choice.casefold():
            return choice
    raise ValueError(f"Invalid {label}: choose from {', '.join(choices)}.")

def _tags(values, label):
    if not isinstance(values, (tuple, list)):
        raise ValueError(f"{label} must be a list or tuple.")
    seen, cleaned = set(), []
    for value in values:
        value = _text(value, label, maximum=100)
        if value.casefold() not in seen:
            cleaned.append(value)
            seen.add(value.casefold())
    return tuple(cleaned)

@dataclass(frozen=True, slots=True)
class Question:
    id: str
    text: str
    category: str
    difficulty: str
    topic: str
    skills: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    source: str = "bank"

    def __post_init__(self):
        object.__setattr__(self, "id", _text(self.id, "Question ID", maximum=80))
        if any(char.isspace() for char in self.id):
            raise ValueError("Question IDs cannot contain spaces.")
        object.__setattr__(self, "text", _text(self.text, "Question", minimum=12))
        object.__setattr__(self, "category", _choice(self.category, CATEGORIES, "category"))
        object.__setattr__(self, "difficulty", _choice(self.difficulty, DIFFICULTIES, "difficulty"))
        object.__setattr__(self, "topic", _text(self.topic, "Topic", maximum=100))
        object.__setattr__(self, "skills", _tags(self.skills, "Skill"))
        object.__setattr__(self, "roles", _tags(self.roles, "Role"))
        object.__setattr__(self, "source", _choice(self.source, ("bank", "project", "llm"), "source"))

    @classmethod
    def from_dict(cls, data: Mapping):
        return cls(id=data["id"], text=data["text"], category=data["category"],
                   difficulty=data["difficulty"], topic=data["topic"],
                   skills=data.get("skills", ()), roles=data.get("roles", ()),
                   source=data.get("source", "bank"))

@dataclass(frozen=True, slots=True)
class QuestionRequest:
    difficulty: str
    interview_type: str
    count: int = 5

    def __post_init__(self):
        object.__setattr__(self, "difficulty", _choice(self.difficulty, DIFFICULTIES, "difficulty"))
        object.__setattr__(self, "interview_type", _choice(self.interview_type, INTERVIEW_TYPES, "interview type"))
        if type(self.count) is not int or self.count not in QUESTION_COUNTS:
            raise ValueError(f"Question count must be one of {QUESTION_COUNTS}.")

    @classmethod
    def from_config(cls, config, count=5):
        return cls(config["difficulty"], config["interview_type"], count)

    @property
    def category_plan(self):
        if self.interview_type != "Mixed":
            return (self.interview_type,) * self.count
        cycle = ("Technical", "Behavioral", "HR")
        return tuple(cycle[i % len(cycle)] for i in range(self.count))

@dataclass(frozen=True, slots=True)
class ProjectContext:
    title: str
    technologies: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class CandidateContext:
    """Only interview-relevant fields. No name, email, raw resume or answers."""
    target_role: str
    skills: tuple[str, ...]
    projects: tuple[ProjectContext, ...] = ()

    @classmethod
    def from_review(cls, review):
        role = _text(review.get("target_role", ""), "Target role", maximum=160)
        skills = _tags(review.get("skills", []), "Skill")
        if not skills:
            raise ValueError("Confirm at least one skill first.")
        projects = []
        for row in review.get("projects", []):
            title = " ".join(str(row.get("title") or "").split())[:120]
            if title:
                projects.append(ProjectContext(title, _tags(row.get("technologies", []), "Technology")))
        return cls(role, skills, tuple(projects))
