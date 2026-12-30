"""Minimal, validated historical snapshot. No raw resume, answers or feedback."""
from dataclasses import dataclass
from datetime import datetime, timezone
from backend.models.evaluation import DimensionScores, LOCAL_EVALUATION, LLM_EVALUATION
from backend.models.question import DIFFICULTIES, INTERVIEW_TYPES, CATEGORIES

SCORING_VERSION = "phase4-v1"

def _label(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
        raise ValueError("Invalid history label.")
    return value.strip()

@dataclass(frozen=True, slots=True)
class SavedMetric:
    number: int
    topic: str
    category: str
    scores: DimensionScores | None

    def __post_init__(self):
        if type(self.number) is not int or self.number < 1:
            raise ValueError("Invalid question number.")
        object.__setattr__(self, "topic", _label(self.topic, 100))
        if self.category not in CATEGORIES:
            raise ValueError("Invalid question category.")
        if self.scores is not None and not isinstance(self.scores, DimensionScores):
            raise ValueError("Invalid scores.")

@dataclass(frozen=True, slots=True)
class SavedInterview:
    id: str
    completed_at: datetime
    role: str
    difficulty: str
    interview_type: str
    engine: str
    question_engine: str
    scoring_version: str
    metrics: tuple[SavedMetric, ...]

    def __post_init__(self):
        object.__setattr__(self, "id", _label(self.id, 80))
        object.__setattr__(self, "role", _label(self.role, 160))
        object.__setattr__(self, "question_engine", _label(self.question_engine, 100))
        object.__setattr__(self, "scoring_version", _label(self.scoring_version, 80))
        if not isinstance(self.completed_at, datetime) or self.completed_at.utcoffset() is None:
            raise ValueError("Completion time must include a timezone.")
        object.__setattr__(self, "completed_at", self.completed_at.astimezone(timezone.utc))
        if self.difficulty not in DIFFICULTIES or self.interview_type not in INTERVIEW_TYPES:
            raise ValueError("Invalid interview preferences.")
        if self.engine not in (LOCAL_EVALUATION, LLM_EVALUATION):
            raise ValueError("Invalid evaluation method.")
        object.__setattr__(self, "metrics", tuple(self.metrics))
        if not self.metrics or [m.number for m in self.metrics] != list(range(1, len(self.metrics) + 1)):
            raise ValueError("Every question must appear exactly once, in order.")

    @property
    def total(self):
        return len(self.metrics)

    @property
    def answered(self):
        return sum(m.scores is not None for m in self.metrics)

    @property
    def skipped(self):
        return self.total - self.answered

    @property
    def score(self):
        values = [m.scores.total for m in self.metrics if m.scores is not None]
        return round(sum(values) / len(values), 1) if values else None

    @property
    def answer_rate(self):
        return round(100 * self.answered / self.total, 1)

    @property
    def cohort(self):
        # Compare consistent settings, actual engine and scoring version only.
        return (self.role, self.difficulty, self.interview_type, self.engine,
                self.question_engine, self.scoring_version, self.total)

    @classmethod
    def from_report(cls, interview, report, review, config):
        if not interview.completed or interview.completed_at is None:
            raise ValueError("Finish the interview before saving history.")
        if report.interview_id != interview.id:
            raise ValueError("Report belongs to a different interview.")
        evaluated = {item.question_id: item for item in report.evaluations}
        answered = set(interview.answers)
        skipped = set(interview.skipped)
        question_ids = {q.id for q in interview.questions}
        if (set(evaluated) != answered or set(report.skipped_ids) != skipped
                or answered & skipped or answered | skipped != question_ids
                or report.total_questions != len(interview.questions)):
            raise ValueError("Report does not match completed responses.")
        if any(q.difficulty != config["difficulty"] for q in interview.questions):
            raise ValueError("Interview difficulty does not match its question settings.")
        if config["interview_type"] != "Mixed" and any(q.category != config["interview_type"] for q in interview.questions):
            raise ValueError("Interview type does not match its question settings.")
        metrics = []
        for n, q in enumerate(interview.questions, 1):
            item = evaluated.get(q.id)
            if item is not None and (item.topic != q.topic or item.category != q.category):
                raise ValueError("Report question metadata mismatch.")
            # Use only metadata and numeric indicators; never copy answer text.
            metrics.append(SavedMetric(n, q.topic, q.category, item.scores if item else None))
        return cls(interview.id, interview.completed_at, review["target_role"], config["difficulty"],
                   config["interview_type"], report.engine, interview.engine,
                   SCORING_VERSION, tuple(metrics))
