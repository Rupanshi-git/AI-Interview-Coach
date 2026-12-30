"""Rubric coverage, NLP scoring and report invariants."""
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from backend.models.evaluation import DimensionScores, LOCAL_EVALUATION, LLM_EVALUATION
from backend.models.question import Question
from backend.models.interview_session import InterviewSession
from backend.services.question_bank import load_question_bank
from backend.services.evaluation_rubrics import load_rubrics, rubric_for, ConceptGroup
from backend.services.answer_evaluator import (
    has_phrase, matching_groups, evaluate_answer, lexical_similarity, specificity_score, structure_score,
)
from backend.services.evaluation_service import EvaluationService

BANK = {q.id: q for q in load_question_bank()}
RUBRICS = load_rubrics()
GOOD = ("A stack follows LIFO, last in first out, while a queue follows FIFO, first in first out. "
        "For example, push and pop operate on the stack; enqueue and dequeue operate on a queue.")

def session(answer=GOOD, second=None):
    interview = InterviewSession((BANK["q097"], BANK["q076"]))
    if answer is None: interview.skip()
    else: interview.submit_answer(answer)
    if second is None: interview.skip()
    else: interview.submit_answer(second)
    return interview

class TestRubrics(unittest.TestCase):
    def test_all_120_exact_question_rubrics(self):
        self.assertEqual(set(BANK), set(RUBRICS))
        for q in BANK.values():
            self.assertEqual(rubric_for(q, RUBRICS).kind, "Curated question rubric")
            self.assertEqual(len(rubric_for(q, RUBRICS).groups), 3)

    def test_missing_rubric_file(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                load_rubrics(Path(tmp) / "missing.json")

    def test_bad_rubric_json(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text('{"q001": {"question_hash": "bad", "groups": []}}')
            with self.assertRaises(ValueError):
                load_rubrics(path)

    def test_edited_bank_question_uses_generic_checklist(self):
        q = replace(BANK["q097"], text="What is an array and how would you use it?")
        self.assertEqual(rubric_for(q, RUBRICS).kind, "Generic coaching checklist")

    def test_llm_question_uses_generic_checklist(self):
        q = Question("llm-x", "What is the purpose of caching?", "Technical", "Medium", "Caching", source="llm")
        self.assertEqual(rubric_for(q, RUBRICS).kind, "Generic coaching checklist")

    def test_project_question_uses_project_checklist(self):
        q = Question("project-x", "Explain a design decision in your project.", "Technical", "Medium",
                     "Resume project", source="project")
        self.assertEqual(rubric_for(q, RUBRICS).kind, "Project checklist")

class TestSignals(unittest.TestCase):
    def test_weighted_score(self):
        self.assertEqual(DimensionScores(80, 90, 75, 85).total, 82.5)

    def test_invalid_score_type_and_range(self):
        for v in (-1, 101, True, 80.0, "70"):
            with self.subTest(v=v), self.assertRaises(ValueError):
                DimensionScores(v, 0, 0, 0)

    def test_phrase_boundary(self):
        self.assertFalse(has_phrase("javascript", "java"))
        self.assertTrue(has_phrase("java and python", "java"))

    def test_aliases(self):
        matched, _ = matching_groups([ConceptGroup("ML", ("Machine Learning",))], "I studied ML.")
        self.assertEqual(matched, ("ML",))

    def test_good_concept_coverage(self):
        result = evaluate_answer(BANK["q097"], rubric_for(BANK["q097"], RUBRICS), GOOD)
        self.assertEqual(result.scores.concept_coverage, 100)
        self.assertEqual(result.missing, ())

    def test_wrong_topic_has_low_coverage(self):
        result = evaluate_answer(BANK["q097"], rubric_for(BANK["q097"], RUBRICS), "The weather is sunny.")
        self.assertEqual(result.scores.concept_coverage, 0)
        self.assertEqual(result.scores.relevance, 0)

    def test_relevant_answer_ranks_higher(self):
        q = BANK["q097"]
        rubric = rubric_for(q, RUBRICS)
        self.assertGreater(evaluate_answer(q, rubric, GOOD).scores.total,
                           evaluate_answer(q, rubric, "I do not know.").scores.total)
        self.assertGreater(lexical_similarity(q, rubric, GOOD), lexical_similarity(q, rubric, "weather"))

    def test_blank_answer_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_answer(BANK["q097"], rubric_for(BANK["q097"], RUBRICS), " ")

    def test_star_structural_cues(self):
        reply = "During a team project, I was responsible for a task. I implemented a fix. The result improved."
        self.assertEqual(structure_score(reply, "Behavioral"), 100)

    def test_repetition_not_unlimited_specificity(self):
        self.assertLess(specificity_score("python " * 100, "Medium"), 10)

    def test_local_feedback_explicit_limit(self):
        result = evaluate_answer(BANK["q097"], rubric_for(BANK["q097"], RUBRICS), GOOD)
        self.assertIn("does not establish", result.feedback)
        self.assertTrue(result.improvements)

class TestEvaluationService(unittest.TestCase):
    def setUp(self):
        self.service = EvaluationService()

    def test_unfinished_rejected(self):
        with self.assertRaises(ValueError):
            self.service.evaluate(InterviewSession((BANK["q097"],)))

    def test_skip_is_not_zero_score(self):
        report = self.service.evaluate(session())
        self.assertEqual(report.answered_count, 1)
        self.assertEqual(report.skipped_count, 1)
        self.assertEqual(report.answer_rate, 50.0)
        self.assertEqual(report.overall_score, report.evaluations[0].scores.total)

    def test_all_skipped_no_score(self):
        report = self.service.evaluate(session(None))
        self.assertIsNone(report.overall_score)
        self.assertEqual(report.dimension_averages, {})
        self.assertEqual(report.topics, ())
        self.assertEqual(report.answer_rate, 0)

    def test_report_aggregates_and_uses_real_topics(self):
        second = "Supervised learning uses labeled data for classification. Unsupervised learning finds patterns in unlabeled data, such as clustering."
        report = self.service.evaluate(session(GOOD, second))
        self.assertEqual(report.answered_count, 2)
        self.assertEqual(report.overall_score, round(sum(x.scores.total for x in report.evaluations)/2, 1))
        self.assertEqual({x.topic for x in report.topics}, {"Algorithms", "Machine learning"})
        self.assertEqual(set(report.dimension_averages), {"concept_coverage", "relevance", "specificity", "structure"})
        self.assertEqual(report.for_question("q097").question_id, "q097")
        self.assertIsNone(report.for_question("q999"))

    def test_invalid_session_consistency(self):
        s = session()
        s.skipped.add("q097")
        with self.assertRaises(ValueError):
            self.service.evaluate(s)

    def test_local_never_calls_provider(self):
        provider = Mock()
        self.service.evaluate(session(), provider=provider)
        provider.evaluate.assert_not_called()

    def test_consent_required(self):
        provider = Mock()
        with self.assertRaises(ValueError):
            self.service.evaluate(session(), engine=LLM_EVALUATION, provider=provider)
        provider.evaluate.assert_not_called()

    def test_empty_external_not_called(self):
        provider = Mock()
        report = self.service.evaluate(session(None), engine=LLM_EVALUATION, consent=True, provider=provider)
        provider.evaluate.assert_not_called()
        self.assertIsNone(report.overall_score)

    def valid_provider(self):
        provider = Mock()
        def response(items):
            return [{"question_id": item["question_id"],
                     "scores": {"concept_coverage": 80, "relevance": 90, "specificity": 75, "structure": 85},
                     "feedback": "Clear distinction; expand on applications.",
                     "evidence": item["answer"][:20], "strengths": ["Direct response."],
                     "improvements": ["Add another concrete example."]} for item in items]
        provider.evaluate.side_effect = response
        return provider

    def test_valid_external_result_and_payload(self):
        provider = self.valid_provider()
        report = self.service.evaluate(session(), engine=LLM_EVALUATION, consent=True, provider=provider)
        self.assertEqual(report.engine, LLM_EVALUATION)
        self.assertEqual(report.overall_score, 82.5)
        self.assertEqual(report.evaluations[0].source, LLM_EVALUATION)
        payload = provider.evaluate.call_args.args[0]
        self.assertEqual(set(payload[0]), {"question_id", "question", "category", "difficulty", "rubric_kind", "criteria", "answer"})

    def test_api_error_fallback(self):
        provider = Mock()
        provider.evaluate.side_effect = RuntimeError("secret API details")
        report = self.service.evaluate(session(), engine=LLM_EVALUATION, consent=True, provider=provider)
        self.assertEqual(report.engine, LOCAL_EVALUATION)
        self.assertNotIn("secret API details", report.warning)

    def test_out_of_bounds_fallback(self):
        provider = self.valid_provider()
        original = provider.evaluate.side_effect
        def invalid(items):
            rows = original(items)
            rows[0]["scores"]["relevance"] = 110
            return rows
        provider.evaluate.side_effect = invalid
        self.assertEqual(self.service.evaluate(session(), engine=LLM_EVALUATION, consent=True, provider=provider).engine, LOCAL_EVALUATION)

    def test_fabricated_quote_fallback(self):
        provider = self.valid_provider()
        original = provider.evaluate.side_effect
        def invalid(items):
            rows = original(items)
            rows[0]["evidence"] = "invented quote"
            return rows
        provider.evaluate.side_effect = invalid
        self.assertEqual(self.service.evaluate(session(), engine=LLM_EVALUATION, consent=True, provider=provider).engine, LOCAL_EVALUATION)

    def test_unknown_id_fallback(self):
        provider = self.valid_provider()
        original = provider.evaluate.side_effect
        def invalid(items):
            rows = original(items)
            rows[0]["question_id"] = "unknown"
            return rows
        provider.evaluate.side_effect = invalid
        self.assertEqual(self.service.evaluate(session(), engine=LLM_EVALUATION, consent=True, provider=provider).engine, LOCAL_EVALUATION)

    def test_wrong_count_fallback(self):
        provider = Mock()
        provider.evaluate.return_value = []
        self.assertEqual(self.service.evaluate(session(), engine=LLM_EVALUATION, consent=True, provider=provider).engine, LOCAL_EVALUATION)
