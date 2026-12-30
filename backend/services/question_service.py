"""Personalized question selection, optional rotation and validated LLM supplement."""
from dataclasses import dataclass, replace
from hashlib import sha256
from random import Random
from uuid import uuid4
from backend.models.question import Question
from backend.models.interview_session import InterviewSession
from backend.services.question_bank import load_question_bank, text_key
from backend.services.question_matcher import rank_questions, diversify

LOCAL = "Local question bank"
HYBRID = "OpenAI + local question bank"

# All variants at a difficulty assess the same concepts as Phase 4's project rubric.
PROJECT_PROMPTS = {
    "Easy": (
        'In your project “{title}”, what problem did you solve and what was your own contribution?',
        'Describe the objective of “{title}”, the part you personally built, and the final output.',
        'What challenge motivated “{title}”, what did you contribute, and what did your solution produce?',
    ),
    "Medium": (
        'In your project “{title}”, explain one technical design decision, why you made it, and how you verified that it worked.',
        'For “{title}”, describe a technology or architecture you chose over an alternative. Explain the trade-off and how you tested the choice.',
        'Pick an implementation decision in “{title}”. Explain your reasoning and what evaluation evidence supported your decision.',
    ),
    "Hard": (
        'If your project “{title}” had to handle substantially more users or data, what bottleneck would you investigate first and how would you validate an improvement?',
        'Imagine “{title}” receives ten times its current workload. Identify a likely bottleneck, propose an optimization, and explain how you would benchmark it under load.',
        'How would you profile “{title}” for scalability, prioritize a performance improvement, and test whether it improved throughput or latency under load?',
    ),
}

def question_fingerprint(question):
    """Remember only a normalized-text digest, not the question, resume or answer."""
    return sha256(text_key(question.text).encode("utf-8")).hexdigest()

def _last_seen(recent_question_sets):
    # Oldest session first; unseen questions get age 0.
    return {key: index for index, keys in enumerate(recent_question_sets, 1) for key in keys}

def project_questions(context, difficulty):
    seen = set()
    for project in context.projects:
        for variant, prompt in enumerate(PROJECT_PROMPTS[difficulty]):
            suffix = "" if variant == 0 else f"|{variant}"
            digest = sha256((project.title + difficulty + suffix).encode()).hexdigest()[:12]
            question = Question(f"project-{digest}", prompt.format(title=project.title),
                                "Technical", difficulty, "Resume project",
                                project.technologies, (), "project")
            key = question_fingerprint(question)
            if key not in seen:
                seen.add(key)
                yield question

def project_question(context, difficulty):
    """Backward-compatible deterministic project prompt."""
    return next(project_questions(context, difficulty), None)

def _choose_project(context, difficulty, last_seen, rng):
    candidates = list(project_questions(context, difficulty))
    if not candidates:
        return None
    if rng is not None:
        rng.shuffle(candidates)
    return min(candidates, key=lambda q: last_seen.get(question_fingerprint(q), 0))

def _rotate_ranked(ranked, count, last_seen, rng):
    # Keep the eligibility filter from rank_questions. Novelty comes first,
    # then relevance, topic diversity, and bounded variation among candidates.
    candidates = list(ranked)
    jitter = {r.question.id: rng.uniform(-0.07, 0.07) if rng is not None else 0.0
              for r in candidates}
    chosen, topics = [], {}
    for _ in range(min(count, len(candidates))):
        best = max(candidates, key=lambda r: (
            -last_seen.get(question_fingerprint(r.question), 0),
            r.score - .09 * topics.get(r.question.topic, 0) + jitter[r.question.id],
        ))
        candidates.remove(best)
        chosen.append(best.question)
        topics[best.question.topic] = topics.get(best.question.topic, 0) + 1
    return chosen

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

    def local_plan(self, context, request, *, recent_question_sets=(), vary=False):
        last_seen = _last_seen(recent_question_sets)
        rng = Random() if vary else None
        plan = request.category_plan
        selected = {}
        for category in dict.fromkeys(plan):
            count = plan.count(category)
            pool = [q for q in self.bank if q.category == category and q.difficulty == request.difficulty]
            chosen = []
            # Include one actual resume-project prompt when possible.
            if category == "Technical":
                project = _choose_project(context, request.difficulty, last_seen, rng)
                if project is not None:
                    chosen.append(project)
            ranked = rank_questions(pool, context)
            needed = count - len(chosen)
            if vary or last_seen:
                chosen.extend(_rotate_ranked(ranked, needed, last_seen, rng))
            else:
                chosen.extend(diversify(ranked, needed))
            if len(chosen) != count:
                raise ValueError(f"Not enough {request.difficulty} {category} questions.")
            selected[category] = iter(chosen)
        result = tuple(next(selected[category]) for category in plan)
        if len({q.id for q in result}) != len(result):
            raise ValueError("Duplicate question IDs in interview.")
        return QuestionPlan(result, LOCAL)

    def generate(self, context, request, *, engine=LOCAL, consent=False, provider=None,
                 recent_question_sets=(), vary=False):
        if engine not in (LOCAL, HYBRID):
            raise ValueError("Unknown question engine.")
        if engine == HYBRID and not consent:
            raise ValueError("Consent is required before using the external question generator.")
        local = self.local_plan(context, request, recent_question_sets=recent_question_sets, vary=vary)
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
            earlier = _last_seen(recent_question_sets)
            for row in generated:
                slot = row["slot"]
                if type(slot) is not int or slot not in slots or slot in seen_slots:
                    raise ValueError("Invalid or duplicate slot.")
                if row["category"] != result[slot].category or row["difficulty"] != request.difficulty:
                    raise ValueError("Question metadata does not match the request.")
                q = Question("llm-" + uuid4().hex, row["text"], result[slot].category,
                             request.difficulty, row["topic"], (), (), "llm")
                if text_key(q.text) in seen or question_fingerprint(q) in earlier:
                    raise ValueError("Duplicate or recently used generated question.")
                seen.add(text_key(q.text))
                seen_slots.add(slot)
                result[slot] = q
            return QuestionPlan(tuple(result), HYBRID)
        except Exception:
            # Local interview stays usable; do not expose API errors, keys or personal inputs.
            return replace(local, warning="AI generation was unavailable or failed validation. "
                           "This interview uses only the local question bank. Check the optional API setup.")
