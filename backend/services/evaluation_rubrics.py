"""Question-specific phrase checklists with a transparent generic fallback."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json

RUBRIC_PATH = Path(__file__).resolve().parents[1] / "resources" / "answer_rubrics.json"

@dataclass(frozen=True, slots=True)
class ConceptGroup:
    label: str
    phrases: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class Rubric:
    kind: str
    groups: tuple[ConceptGroup, ...]

def _groups(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("A rubric must contain concept groups.")
    groups = []
    for row in rows:
        label, phrases = row["label"], row["phrases"]
        if (not isinstance(label, str) or not label.strip() or
                not isinstance(phrases, list) or not phrases or
                any(not isinstance(p, str) or not p.strip() for p in phrases)):
            raise ValueError("Invalid concept group.")
        groups.append(ConceptGroup(label.strip(), tuple(p.strip() for p in phrases)))
    if len({group.label.casefold() for group in groups}) != len(groups):
        raise ValueError("Repeated rubric group labels.")
    return tuple(groups)

def load_rubrics(path=RUBRIC_PATH):
    try:
        with Path(path).open(encoding="utf-8") as file:
            rows = json.load(file)
        if not isinstance(rows, dict) or not rows:
            raise ValueError("Rubric bank must be a nonempty object.")
        validated = {}
        for question_id, row in rows.items():
            if not isinstance(row, dict):
                raise ValueError("Invalid rubric entry.")
            digest = row["question_hash"]
            if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("Invalid question hash.")
            validated[question_id] = (digest, _groups(row["groups"]))
        return validated
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Could not load the answer rubrics. Check answer_rubrics.json.") from exc

def _group(label, *phrases):
    return ConceptGroup(label, tuple(phrases))

STAR_GROUPS = (
    _group("Situation", "during", "when", "at the time", "project", "team", "situation"),
    _group("Task", "responsible", "responsibility", "goal", "task", "needed", "objective"),
    _group("Action", "implemented", "decided", "created", "organized", "organised", "changed",
           "explained", "asked", "worked", "analyzed", "analysed", "led", "acted"),
    _group("Result", "result", "outcome", "improved", "learned", "completed", "delivered", "resolved"),
)

PROJECT_GROUPS = {
    "Easy": (
        _group("Problem and objective", "problem", "objective", "goal", "challenge", "aim"),
        _group("Individual contribution", "i developed", "i implemented", "my role", "my contribution", "i built", "i designed"),
        _group("What the project produced", "result", "system", "prototype", "output", "application"),
    ),
    "Medium": (
        _group("Technical design decision", "chose", "selected", "designed", "used", "implemented", "architecture"),
        _group("Reason or trade-off", "because", "trade off", "reason", "advantage", "compared", "instead"),
        _group("Validation evidence", "tested", "evaluated", "measured", "validation", "accuracy", "benchmark", "verified"),
    ),
    "Hard": (
        _group("Identify bottleneck", "bottleneck", "latency", "memory", "throughput", "scalability", "profiling"),
        _group("Proposed improvement", "optimize", "optimise", "cache", "batch", "parallel", "scale", "design"),
        _group("Verification under load", "load test", "benchmark", "measure", "baseline", "latency", "throughput"),
    ),
}

GENERIC = (
    _group("Direct explanation", "means", "is a", "refers to", "approach", "would", "works"),
    _group("Reasoning or trade-off", "because", "therefore", "however", "trade off", "reason", "depends"),
    _group("Example or supporting evidence", "example", "tested", "measured", "result", "observed", "implemented"),
)
GENERIC_HR = (
    _group("Clear personal response", "i would", "i prefer", "my goal", "i am", "i want"),
    _group("Reason", "because", "reason", "helps", "important"),
    _group("Action or evidence", "example", "experience", "plan", "learn", "contribute"),
)

def rubric_for(question, bank):
    if question.source == "project":
        return Rubric("Project checklist", PROJECT_GROUPS[question.difficulty])
    if question.source == "bank" and question.id in bank:
        digest, groups = bank[question.id]
        if digest == sha256(question.text.encode("utf-8")).hexdigest():
            return Rubric("Curated question rubric", groups)
    # Generated/edited questions have no verified reference concept list.
    groups = STAR_GROUPS if question.category == "Behavioral" else GENERIC_HR if question.category == "HR" else GENERIC
    return Rubric("Generic coaching checklist", groups)
