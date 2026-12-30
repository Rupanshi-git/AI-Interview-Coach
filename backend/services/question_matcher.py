"""TF-IDF/cosine similarity plus role/skill matching and topic diversity."""
from dataclasses import dataclass
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ALIASES = [
    (r"(?<!\w)c\+\+(?!\w)", " cpp "),
    (r"(?<!\w)c#(?!\w)", " csharp "),
    (r"\bscikit[ -]learn\b|\bsklearn\b", " scikit learn "),
    (r"\bai\s*[/&-]\s*ml\b", " artificial intelligence machine learning "),
    (r"\bai\b", " artificial intelligence "),
    (r"\bml\b", " machine learning "),
    (r"\bnlp\b", " natural language processing "),
    (r"\bdsa\b", " data structures and algorithms "),
    (r"\bdbms\b", " database management systems "),
    (r"\boop\b", " object oriented programming "),
    (r"\bjs\b", " javascript "),
    (r"\bpostgres\b", " postgresql "),
    (r"\bos\b", " operating systems "),
]

def normalize_terms(value):
    value = value.casefold()
    for pattern, replacement in ALIASES:
        value = re.sub(pattern, replacement, value)
    return " ".join(re.findall(r"[a-z0-9]+", value))

def role_families(role):
    role = normalize_terms(role)
    words = set(role.split())
    found = set()
    if ("machine learning" in role or "artificial intelligence" in role or
        "natural language processing" in role or "computer vision" in role or "mle" in words):
        found.add("ai")
    if "data" in words or "analytics" in words or "analyst" in words:
        found.add("data")
    if "backend" in words or "back end" in role or "full stack" in role or "fullstack" in words:
        found.add("backend")
    if "frontend" in words or "front end" in role or "full stack" in role or "fullstack" in words:
        found.add("frontend")
    if words & {"software", "sde", "developer", "programmer"}:
        found.add("software")
    return found

@dataclass(frozen=True)
class RankedQuestion:
    question: object
    score: float
    similarity: float
    matched_skills: tuple[str, ...]
    role_match: bool

def rank_questions(questions, context):
    questions = list(questions)
    if not questions:
        return []
    candidate_skills = {normalize_terms(s) for s in context.skills}
    candidate_skills.update(normalize_terms(t) for p in context.projects for t in p.technologies)
    roles = role_families(context.target_role)
    query = normalize_terms(" ".join([context.target_role, *context.skills, *sorted(candidate_skills)]))
    documents = [
        normalize_terms(" ".join([q.text, q.topic, *q.skills, *q.roles]))
        for q in questions
    ]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b", sublinear_tf=True)
    bank_vectors = vectorizer.fit_transform(documents)
    query_vector = vectorizer.transform([query])
    similarities = cosine_similarity(query_vector, bank_vectors)[0]
    ranked = []
    for q, similarity in zip(questions, similarities):
        matches = tuple(s for s in q.skills if normalize_terms(s) in candidate_skills)
        role_match = bool(roles.intersection(q.roles))
        general = q.category == "Technical" and not q.skills and not q.roles
        # Unrelated domain questions are excluded; general engineering questions
        # always remain as a fallback if the bank has no suitable specialised topic.
        if q.category == "Technical" and not general and not (matches or role_match or similarity >= 0.12):
            continue
        score = (0.65 * float(similarity) + 0.25 * bool(matches) +
                 0.10 * role_match + 0.04 * general)
        ranked.append(RankedQuestion(q, score, float(similarity), matches, role_match))
    return sorted(ranked, key=lambda item: (-item.score, item.question.id))

def diversify(ranked, count):
    """Greedy rank selection with a modest penalty for repeated topics."""
    candidates = list(ranked)
    chosen, topics = [], {}
    for _ in range(min(count, len(candidates))):
        best = max(candidates, key=lambda r: r.score - .09 * topics.get(r.question.topic, 0))
        candidates.remove(best)
        chosen.append(best.question)
        topics[best.question.topic] = topics.get(best.question.topic, 0) + 1
    return chosen
