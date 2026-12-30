"""Question pipeline: deterministic bank + optional validated LLM supplement."""
from dataclasses import dataclass, replace
from hashlib import sha256
from uuid import uuid4
from backend.models.question import Question
from backend.models.interview_session import InterviewSession
from backend.services.question_bank import load_question_bank, text_key
from backend.services.question_matcher import rank_questions, diversify

LOCAL = "Local question bank"
HYBRID = "OpenAI + local question bank"

def project_question(context, difficulty):
    if not context.projects:
        return None
    project = context.projects[0]
    prompts = {
        "Easy": 'In your project “{title}”, what problem did you solve and what was your own contribution?',
        "Medium": 'In your project “{title}”, explain one technical design decision, why you made it, and how you verified that it worked.',
        "Hard": 'If your project “{title}” had to handle substantially more users or data, what bottleneck would you investigate first and how would you validate an improvement?',
    }
    digest = sha256((project.title + difficulty).encode()).hexdigest()[:12]
    return Question(f"project-{digest}", prompts[difficulty].format(title=project.title),
                    "Technical", difficulty, "Resume project", project.technologies, (), "project")

@dataclass(frozen=True)
class QuestionPlan:
    questions: tuple[Question, ...]
    engine: str
    warning: str | None = None

    def start(self):
        return InterviewSession(self.questions, self.engine, self.warning)

class QuestionService:
    def __init__(self, bank=None):
        self.bank = tuple(bank) if bank is not None else load_question_bank()

    def local_plan(self, context, request):
        plan = request.category_plan
        selected = {}
        for category in dict.fromkeys(plan):
            count = plan.count(category)
            pool = [q for q in self.bank if q.category == category and q.difficulty == request.difficulty]
            chosen = []
            # Include one actual resume-project prompt when possible.
            if category == "Technical":
                project = project_question(context, request.difficulty)
                if project is not None:
                    chosen.append(project)
            chosen.extend(diversify(rank_questions(pool, context), count - len(chosen)))
            if len(chosen) != count:
                raise ValueError(f"Not enough {request.difficulty} {category} questions.")
            selected[category] = iter(chosen)
        result = tuple(next(selected[category]) for category in plan)
        if len({q.id for q in result}) != len(result):
            raise ValueError("Duplicate question IDs in interview.")
        return QuestionPlan(result, LOCAL)

    def generate(self, context, request, *, engine=LOCAL, consent=False, provider=None):
        if engine not in (LOCAL, HYBRID):
            raise ValueError("Unknown question engine.")
        if engine == HYBRID and not consent:
            raise ValueError("Consent is required before using the external question generator.")
        local = self.local_plan(context, request)
        if engine == LOCAL:
            return local
        # Replace at most two bank questions. Keep actual project questions local.
        slots = [i for i, q in enumerate(local.questions) if q.source == "bank"][:2]
        expected = [{"slot": i, "category": local.questions[i].category,
                     "difficulty": request.difficulty} for i in slots]
        try:
            if provider is None:
                from backend.services.llm_question_generator import OpenAIQuestionGenerator
                provider = OpenAIQuestionGenerator()
            generated = provider.generate(context, expected)
            if len(generated) != len(slots):
                raise ValueError("Unexpected number of model questions.")
            result = list(local.questions)
            seen = {text_key(q.text) for q in result}
            seen_slots = set()
            for row in generated:
                slot = row["slot"]
                if type(slot) is not int or slot not in slots or slot in seen_slots:
                    raise ValueError("Invalid or duplicate slot.")
                if row["category"] != result[slot].category or row["difficulty"] != request.difficulty:
                    raise ValueError("Question metadata does not match the request.")
                q = Question("llm-" + uuid4().hex, row["text"], result[slot].category,
                             request.difficulty, row["topic"], (), (), "llm")
                if text_key(q.text) in seen:
                    raise ValueError("Duplicate generated question.")
                seen.add(text_key(q.text))
                seen_slots.add(slot)
                result[slot] = q
            return QuestionPlan(tuple(result), HYBRID)
        except Exception:
            # Local interview stays usable; do not expose API errors, keys or personal inputs.
            return replace(local, warning="AI generation was unavailable or failed validation. "
                           "This interview uses only the local question bank. Check the optional API setup.")
