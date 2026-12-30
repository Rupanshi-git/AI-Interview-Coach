"""Validated, immutable evaluation records. Scores are coaching indicators."""
from dataclasses import dataclass
from collections import defaultdict

WEIGHTS = {"concept_coverage": .40, "relevance": .30, "specificity": .20, "structure": .10}
DIMENSION_LABELS = {
    "concept_coverage": "Concept coverage",
    "relevance": "Relevance",
    "specificity": "Specificity",
    "structure": "Structure",
}
LOCAL_EVALUATION = "Local rubric evaluator"
LLM_EVALUATION = "OpenAI-assisted evaluator"

@dataclass(frozen=True, slots=True)
class DimensionScores:
    concept_coverage: int
    relevance: int
    specificity: int
    structure: int

    def __post_init__(self):
        for value in self.as_dict().values():
            if type(value) is not int or not 0 <= value <= 100:
                raise ValueError("Every dimension must be an integer from 0 to 100.")

    def as_dict(self):
        return {name: getattr(self, name) for name in WEIGHTS}

    @property
    def total(self):
        return round(sum(value * WEIGHTS[name] for name, value in self.as_dict().items()), 1)

@dataclass(frozen=True, slots=True)
class AnswerEvaluation:
    question_id: str
    topic: str
    category: str
    scores: DimensionScores
    rubric_kind: str
    matched: tuple[str, ...]
    missing: tuple[str, ...]
    strengths: tuple[str, ...]
    improvements: tuple[str, ...]
    feedback: str
    source: str = LOCAL_EVALUATION
    evidence: str = ""

@dataclass(frozen=True, slots=True)
class TopicPerformance:
    topic: str
    score: float
    questions: int

@dataclass(frozen=True, slots=True)
class EvaluationReport:
    interview_id: str
    evaluations: tuple[AnswerEvaluation, ...]
    skipped_ids: tuple[str, ...]
    total_questions: int
    engine: str = LOCAL_EVALUATION
    warning: str | None = None

    def __post_init__(self):
        ids = [item.question_id for item in self.evaluations] + list(self.skipped_ids)
        if self.total_questions <= 0 or len(ids) != self.total_questions or len(set(ids)) != len(ids):
            raise ValueError("Report must account for each question exactly once.")

    @property
    def answered_count(self):
        return len(self.evaluations)

    @property
    def skipped_count(self):
        return len(self.skipped_ids)

    @property
    def answer_rate(self):
        return round(100 * self.answered_count / self.total_questions, 1)

    @property
    def overall_score(self):
        if not self.evaluations:
            return None
        return round(sum(item.scores.total for item in self.evaluations) / self.answered_count, 1)

    @property
    def dimension_averages(self):
        if not self.evaluations:
            return {}
        return {
            key: round(sum(getattr(item.scores, key) for item in self.evaluations) / self.answered_count, 1)
            for key in WEIGHTS
        }

    @property
    def topics(self):
        groups = defaultdict(list)
        for item in self.evaluations:
            groups[item.topic].append(item.scores.total)
        return tuple(sorted(
            (TopicPerformance(topic, round(sum(values) / len(values), 1), len(values))
             for topic, values in groups.items()),
            key=lambda item: (-item.score, item.topic.casefold()),
        ))

    @property
    def practice_priorities(self):
        """Actual weakest answered topics, not fabricated historical trends."""
        return tuple(sorted(self.topics, key=lambda item: (item.score, item.topic.casefold()))[:3])

    def for_question(self, question_id):
        return next((item for item in self.evaluations if item.question_id == question_id), None)
