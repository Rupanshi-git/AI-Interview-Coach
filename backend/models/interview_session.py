"""State machine for an unscored, session-local text interview."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4
from backend.models.question import Question

MAX_ANSWER_LENGTH = 8000

@dataclass
class InterviewSession:
    questions: tuple[Question, ...]
    engine: str = "Local question bank"
    warning: str | None = None
    id: str = field(default_factory=lambda: uuid4().hex)
    current_index: int = 0
    answers: dict[str, str] = field(default_factory=dict, init=False)
    skipped: set[str] = field(default_factory=set, init=False)
    completed: bool = field(default=False, init=False)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc), init=False)
    completed_at: datetime | None = field(default=None, init=False)

    def __post_init__(self):
        self.questions = tuple(self.questions)
        if not self.questions or len({q.id for q in self.questions}) != len(self.questions):
            raise ValueError("An interview needs unique questions.")
        if self.current_index != 0:
            raise ValueError("A new interview must start at the first question.")

    @property
    def current_question(self):
        return self.questions[self.current_index]

    @property
    def answered_count(self):
        return len(self.answers)

    @property
    def skipped_count(self):
        return len(self.skipped)

    @property
    def handled_count(self):
        return self.answered_count + self.skipped_count

    @property
    def progress(self):
        return self.handled_count / len(self.questions)

    def _active(self):
        if self.completed:
            raise ValueError("This interview has already finished.")

    def _advance(self):
        if self.current_index == len(self.questions) - 1:
            if self.handled_count != len(self.questions):
                raise ValueError("Every question must be answered or skipped.")
            self.completed = True
            self.completed_at = datetime.now(timezone.utc)
        else:
            self.current_index += 1

    def submit_answer(self, answer):
        self._active()
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Write an answer or choose Skip.")
        answer = answer.strip()
        if len(answer) > MAX_ANSWER_LENGTH:
            raise ValueError(f"Answers must be at most {MAX_ANSWER_LENGTH} characters.")
        question_id = self.current_question.id
        self.answers[question_id] = answer
        self.skipped.discard(question_id)
        self._advance()

    def skip(self):
        self._active()
        question_id = self.current_question.id
        self.answers.pop(question_id, None)
        self.skipped.add(question_id)
        self._advance()

    def previous(self):
        self._active()
        if self.current_index == 0:
            raise ValueError("You are at the first question.")
        self.current_index -= 1
