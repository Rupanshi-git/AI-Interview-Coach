"""Pure analytics on one comparable cohort. No dummy data or fabricated scores."""
from collections import defaultdict
from dataclasses import dataclass
import csv
from io import StringIO
from backend.models.evaluation import WEIGHTS

@dataclass(frozen=True)
class TopicSummary:
    topic: str
    score: float | None
    answered: int
    skipped: int

@dataclass(frozen=True)
class HistorySummary:
    sessions: int
    scored_sessions: int
    average: float | None
    best: float | None
    answer_rate: float
    latest_change: float | None
    dimensions: dict
    topics: tuple[TopicSummary, ...]

def summarize(records):
    records = sorted(records, key=lambda r: (r.completed_at, r.id))
    if len({r.cohort for r in records}) > 1:
        raise ValueError("Select comparable interviews before calculating coaching analytics.")
    scores = [r.score for r in records if r.score is not None]
    metrics = [m for r in records for m in r.metrics]
    answered = [m for m in metrics if m.scores is not None]
    groups = defaultdict(list)
    for m in metrics:
        groups[m.topic].append(m)
    topics = []
    for topic, items in groups.items():
        values = [m.scores.total for m in items if m.scores is not None]
        topics.append(TopicSummary(topic, round(sum(values)/len(values), 1) if values else None,
                                   len(values), len(items)-len(values)))
    # Compare the two most recent actual sessions only if both have a score.
    change = (round(records[-1].score - records[-2].score, 1)
              if len(records) >= 2 and records[-1].score is not None
              and records[-2].score is not None else None)
    return HistorySummary(
        len(records), len(scores), round(sum(scores)/len(scores), 1) if scores else None,
        max(scores) if scores else None, round(100*len(answered)/len(metrics), 1) if metrics else 0.0,
        change, {key: round(sum(getattr(m.scores, key) for m in answered)/len(answered), 1)
                 for key in WEIGHTS} if answered else {},
        tuple(sorted(topics, key=lambda t: (t.score is None, t.score or 0, t.topic.casefold()))),
    )

def _safe_cell(value):
    # Protect spreadsheet exports from user-controlled formula text.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r", "\n")):
        return "'" + value
    return value

def export_csv(records):
    target = StringIO(newline="")
    writer = csv.writer(target)
    writer.writerow(["interview_id", "completed_at_utc", "role", "difficulty", "interview_type",
                     "evaluation_engine", "question_engine", "scoring_version", "questions", "answered",
                     "skipped", "answer_rate_percent", "coaching_score"])
    for r in records:
        writer.writerow([_safe_cell(v) for v in (r.id, r.completed_at.isoformat(), r.role, r.difficulty,
                         r.interview_type, r.engine, r.question_engine, r.scoring_version, r.total,
                         r.answered, r.skipped, r.answer_rate, r.score)])
    return target.getvalue().encode("utf-8-sig")
