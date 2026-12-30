"""Deterministic NLP coaching signals; never claims to verify factual accuracy."""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from backend.models.evaluation import AnswerEvaluation, DimensionScores
from backend.services.evaluation_rubrics import STAR_GROUPS
from backend.services.question_matcher import normalize_terms

def has_phrase(normalized_text, phrase):
    normalized_phrase = normalize_terms(phrase)
    return bool(normalized_phrase and f" {normalized_phrase} " in f" {normalized_text} ")

def matching_groups(groups, answer):
    normalized = normalize_terms(answer)
    matched, missing = [], []
    for group in groups:
        target = matched if any(has_phrase(normalized, phrase) for phrase in group.phrases) else missing
        target.append(group.label)
    return tuple(matched), tuple(missing)

def lexical_similarity(question, rubric, answer):
    reference = normalize_terms(" ".join([
        question.text, question.topic, *[g.label for g in rubric.groups],
        *[phrase for g in rubric.groups for phrase in g.phrases],
    ]))
    response = normalize_terms(answer)
    if not reference or not response:
        return 0.0
    vectors = TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b").fit_transform([reference, response])
    return float(cosine_similarity(vectors[0], vectors[1])[0, 0])

DETAIL_SIGNALS = (
    ("because", "therefore", "since", "reason", "trade off", "depends"),
    ("for example", "example", "such as", "scenario"),
    ("tested", "test", "measured", "measurement", "validated", "verified", "benchmark", "result", "outcome"),
)
CONNECTORS = ("because", "however", "therefore", "first", "then", "finally", "for example", "in contrast")

def _clamp(value):
    return max(0, min(100, round(value)))

def specificity_score(answer, difficulty):
    normalized = normalize_terms(answer)
    words = normalized.split()
    if not words:
        return 0
    unique_words = len(set(words))
    target = {"Easy": 22, "Medium": 40, "Hard": 60}[difficulty]
    detail_count = sum(any(has_phrase(normalized, phrase) for phrase in group) for group in DETAIL_SIGNALS)
    if re.search(r"\b\d+(?:\.\d+)?\b", answer):
        detail_count += 1
    # A length signal alone can contribute at most 50 points. It uses unique words,
    # so repeating the same phrase does not create an unlimited score increase.
    return _clamp(50 * min(1, unique_words / target) + 50 * min(1, detail_count / 3))

def structure_score(answer, category):
    normalized = normalize_terms(answer)
    if category == "Behavioral":
        matched, _ = matching_groups(STAR_GROUPS, answer)
        return _clamp(100 * len(matched) / len(STAR_GROUPS))
    unique_words = len(set(normalized.split()))
    if not unique_words:
        return 0
    sentences = [part for part in re.split(r"[.!?;\n]+", answer) if len(part.split()) >= 3]
    has_punctuation = bool(re.search(r"[.!?;]", answer))
    connector = any(has_phrase(normalized, phrase) for phrase in CONNECTORS)
    return _clamp(35 * min(1, unique_words / 10) + 25 * has_punctuation
                  + 25 * connector + 15 * (len(sentences) >= 2))

def evaluate_answer(question, rubric, answer):
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Only nonblank answers can be evaluated.")
    matched, missing = matching_groups(rubric.groups, answer)
    coverage = _clamp(100 * len(matched) / len(rubric.groups))
    similarity = lexical_similarity(question, rubric, answer)
    # Boost small lexical signals gently, then blend with explicit rubric matches.
    relevance = _clamp(100 * (.55 * min(1, similarity * 2) + .45 * coverage / 100))
    scores = DimensionScores(coverage, relevance, specificity_score(answer, question.difficulty),
                             structure_score(answer, question.category))
    strengths, improvements = [], []
    if matched:
        strengths.append("Detected rubric cues: " + "; ".join(matched) + ".")
    if scores.relevance >= 70:
        strengths.append("The response contains substantial question-related vocabulary.")
    if scores.specificity >= 70:
        strengths.append("The response includes supporting-detail indicators.")
    if scores.structure >= 75:
        strengths.append("The response includes structure or reasoning cues.")
    if missing:
        improvements.append("Review and explain, where relevant: " + "; ".join(missing) + ".")
    if scores.relevance < 60:
        improvements.append("Address the question directly before adding supporting details.")
    if scores.specificity < 65:
        improvements.append("Add a concrete example, reason, test, result or trade-off that supports your answer.")
    if question.category == "Behavioral":
        _, star_missing = matching_groups(STAR_GROUPS, answer)
        if star_missing:
            improvements.append("Make the STAR stages explicit: " + ", ".join(star_missing) + ".")
    elif scores.structure < 65:
        improvements.append("Use a short direct explanation, then a reason or example.")
    if not improvements:
        improvements.append("Check your explanation for factual accuracy and consider a relevant limitation or alternative.")
    if not strengths:
        strengths.append("An answer was recorded, but few relevant rubric cues were detected.")
    feedback = ("Local phrase-based indicators compare your response with the "
                + rubric.kind.lower() + ". A detected phrase does not establish that its use is correct.")
    return AnswerEvaluation(question.id, question.topic, question.category, scores, rubric.kind,
                            matched, missing, tuple(strengths), tuple(improvements), feedback)
