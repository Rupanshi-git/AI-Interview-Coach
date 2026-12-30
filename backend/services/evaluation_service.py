"""Evaluation pipeline, validated LLM override and safe local fallback."""
from dataclasses import replace
from backend.models.evaluation import (
    DimensionScores, EvaluationReport, LOCAL_EVALUATION, LLM_EVALUATION,
)
from backend.services.answer_evaluator import evaluate_answer
from backend.services.evaluation_rubrics import load_rubrics, rubric_for

def _short_text(value, label, maximum):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"Invalid {label}.")
    return value.strip()

def _list_text(values, label):
    if not isinstance(values, (list, tuple)) or not 1 <= len(values) <= 3:
        raise ValueError(f"Invalid {label}.")
    return tuple(_short_text(v, label, 350) for v in values)

class EvaluationService:
    def __init__(self, rubrics=None):
        self.rubrics = load_rubrics() if rubrics is None else rubrics

    def evaluate(self, interview, *, engine=LOCAL_EVALUATION, consent=False, provider=None):
        if not interview.completed:
            raise ValueError("Finish the interview before evaluating answers.")
        if engine not in (LOCAL_EVALUATION, LLM_EVALUATION):
            raise ValueError("Unknown evaluation engine.")
        if engine == LLM_EVALUATION and not consent:
            raise ValueError("Consent is required before sending answers to the external evaluator.")
        ids = {q.id for q in interview.questions}
        if (set(interview.answers) & interview.skipped or
                set(interview.answers) | interview.skipped != ids):
            raise ValueError("The interview does not account for each question.")
        results, skipped, payload = [], [], []
        for q in interview.questions:
            if q.id in interview.skipped:
                skipped.append(q.id)
                continue
            answer = interview.answers[q.id]
            rubric = rubric_for(q, self.rubrics)
            local = evaluate_answer(q, rubric, answer)
            results.append(local)
            # Only these explicitly consented fields are sent by the optional adapter.
            payload.append({
                "question_id": q.id,
                "question": q.text,
                "category": q.category,
                "difficulty": q.difficulty,
                "rubric_kind": rubric.kind,
                "criteria": [group.label for group in rubric.groups],
                "answer": answer,
            })
        report = EvaluationReport(interview.id, tuple(results), tuple(skipped), len(interview.questions))
        if engine == LOCAL_EVALUATION:
            return report
        if not payload:
            return replace(report, warning="No answered questions to send for evaluation.")
        try:
            if provider is None:
                from backend.services.llm_answer_evaluator import OpenAIAnswerEvaluator
                provider = OpenAIAnswerEvaluator()
            rows = provider.evaluate(payload)
            if not isinstance(rows, list) or len(rows) != len(payload):
                raise ValueError("Unexpected evaluation count.")
            by_id = {}
            expected = {item["question_id"]: item for item in payload}
            for row in rows:
                question_id = row["question_id"]
                if question_id not in expected or question_id in by_id:
                    raise ValueError("Invalid or repeated question ID.")
                scores = DimensionScores(**row["scores"])
                feedback = _short_text(row["feedback"], "feedback", 800)
                evidence = _short_text(row["evidence"], "evidence", 250)
                if evidence not in expected[question_id]["answer"]:
                    raise ValueError("Quoted evidence was not found in the submitted answer.")
                by_id[question_id] = (scores, feedback, evidence,
                                      _list_text(row["strengths"], "strengths"),
                                      _list_text(row["improvements"], "improvements"))
            assessed = []
            for local in report.evaluations:
                scores, feedback, evidence, strengths, improvements = by_id[local.question_id]
                assessed.append(replace(local, scores=scores, feedback=feedback, evidence=evidence,
                                        strengths=strengths, improvements=improvements, source=LLM_EVALUATION))
            return replace(report, evaluations=tuple(assessed), engine=LLM_EVALUATION)
        except Exception:
            # Do not show raw API error content or personal information.
            return replace(report, warning="AI evaluation was unavailable or failed validation. "
                           "Showing the local rubric report instead. Check the optional API setup.")
