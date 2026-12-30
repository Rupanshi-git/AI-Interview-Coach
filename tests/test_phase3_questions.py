"""Question model, bank, NLP and generation pipeline regression tests."""
import unittest
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import Mock
from backend.models.question import CandidateContext, Question, QuestionRequest
from backend.services.question_bank import load_question_bank
from backend.services.question_matcher import normalize_terms, role_families, rank_questions
from backend.services.question_service import QuestionService, LOCAL, HYBRID

REVIEW = {
    "name": "Private Name", "target_role": "AI/ML Engineer",
    "skills": ["Python", "Machine Learning", "scikit-learn", "SQL"],
    "projects": [{"title": "Gesture translator", "description": "Private description",
                  "technologies": ["Python", "MediaPipe"]}],
}
def context():
    return CandidateContext.from_review(REVIEW)

class TestQuestionModel(unittest.TestCase):
    def test_model_normalizes_choices(self):
        q = Question("id", "What is an array?", " technical ", "easy", "DSA", ["Python", "python"])
        self.assertEqual(q.category, "Technical")
        self.assertEqual(q.difficulty, "Easy")
        self.assertEqual(q.skills, ("Python",))

    def test_invalid_question_category(self):
        with self.assertRaises(ValueError):
            Question("id", "What is an array?", "Other", "Easy", "DSA")

    def test_blank_question(self):
        with self.assertRaises(ValueError):
            Question("id", " ", "Technical", "Easy", "DSA")

    def test_invalid_request(self):
        for args in [("Invalid", "Technical", 5), ("Easy", "Invalid", 5), ("Easy", "Technical", 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                QuestionRequest(*args)

    def test_mixed_category_plan(self):
        self.assertEqual(QuestionRequest("Medium", "Mixed", 5).category_plan,
                         ("Technical", "Behavioral", "HR", "Technical", "Behavioral"))

    def test_context_excludes_private_fields(self):
        c = context()
        self.assertFalse(hasattr(c, "name"))
        self.assertFalse(hasattr(c.projects[0], "description"))

    def test_missing_skills(self):
        with self.assertRaises(ValueError):
            CandidateContext.from_review({"target_role": "Engineer", "skills": []})

class TestBankAndNLP(unittest.TestCase):
    def test_bank_coverage(self):
        bank = load_question_bank()
        self.assertEqual(len(bank), 120)
        self.assertEqual(len(set(q.id for q in bank)), 120)
        for cat in ("Technical", "HR", "Behavioral"):
            for d in ("Easy", "Medium", "Hard"):
                self.assertGreaterEqual(sum(q.category == cat and q.difficulty == d for q in bank), 8)

    def test_duplicate_id_rejected(self):
        data = json.loads(Path(__file__).resolve().parents[1].joinpath("backend/resources/question_bank.json").read_text())
        data[1]["id"] = data[0]["id"]
        with TemporaryDirectory() as temp:
            path = Path(temp) / "bank.json"
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                load_question_bank(path)

    def test_missing_bank(self):
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                load_question_bank(Path(temp) / "missing.json")

    def test_aliases(self):
        self.assertEqual(normalize_terms("C++"), "cpp")
        self.assertEqual(normalize_terms("sklearn"), normalize_terms("scikit-learn"))
        self.assertIn("machine learning", normalize_terms("AI/ML"))
        self.assertIn("natural language processing", normalize_terms("NLP"))

    def test_role_families(self):
        self.assertIn("ai", role_families("AI/ML Engineer"))
        self.assertIn("backend", role_families("Full-stack developer"))

    def test_skill_match(self):
        bank = [q for q in load_question_bank() if q.category == "Technical" and q.difficulty == "Medium"]
        ranked = rank_questions(bank, context())
        self.assertTrue(ranked[0].matched_skills)
        self.assertGreaterEqual(ranked[0].similarity, 0)
        self.assertLessEqual(ranked[0].similarity, 1.000000001)

class TestQuestionService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = QuestionService()

    def test_every_combination(self):
        for difficulty in ("Easy", "Medium", "Hard"):
            for kind in ("Technical", "HR", "Behavioral", "Mixed"):
                for n in (3, 5, 8):
                    with self.subTest(difficulty=difficulty, kind=kind, n=n):
                        request = QuestionRequest(difficulty, kind, n)
                        result = self.service.generate(context(), request)
                        self.assertEqual(tuple(q.category for q in result.questions), request.category_plan)
                        self.assertEqual(len({q.id for q in result.questions}), n)
                        self.assertTrue(all(q.difficulty == difficulty for q in result.questions))
                        self.assertEqual(result.engine, LOCAL)

    def test_resume_project_question(self):
        result = self.service.generate(context(), QuestionRequest("Medium", "Technical"))
        self.assertEqual(sum(q.source == "project" for q in result.questions), 1)
        self.assertIn("Gesture translator", result.questions[0].text)

    def test_hr_no_project_question(self):
        result = self.service.generate(context(), QuestionRequest("Easy", "HR"))
        self.assertTrue(all(q.source == "bank" for q in result.questions))

    def test_unknown_role_and_skills_general_fallback(self):
        c = CandidateContext.from_review({"target_role": "Unfamiliar Role", "skills": ["Zyzzyx"]})
        result = self.service.generate(c, QuestionRequest("Hard", "Technical", 8))
        self.assertEqual(len(result.questions), 8)
        self.assertTrue(all(q.topic == "Engineering fundamentals" for q in result.questions))

    def test_repeat_is_deterministic(self):
        request = QuestionRequest("Medium", "Technical")
        self.assertEqual(self.service.generate(context(), request), self.service.generate(context(), request))

    def test_local_never_calls_provider(self):
        provider = Mock()
        self.service.generate(context(), QuestionRequest("Easy", "HR"), provider=provider)
        provider.generate.assert_not_called()

    def test_no_consent_no_external_call(self):
        provider = Mock()
        with self.assertRaises(ValueError):
            self.service.generate(context(), QuestionRequest("Easy", "HR"), engine=HYBRID, provider=provider)
        provider.generate.assert_not_called()

    def test_hybrid_replaces_two_questions_and_keeps_project(self):
        provider = Mock()
        def generated(_, slots):
            return [{**slot, "text": f"Explain a specific trade-off in example case number {slot['slot']}?",
                     "topic": "Design trade-offs"} for slot in slots]
        provider.generate.side_effect = generated
        result = self.service.generate(context(), QuestionRequest("Medium", "Technical"),
                                       engine=HYBRID, consent=True, provider=provider)
        self.assertEqual(result.engine, HYBRID)
        self.assertEqual(sum(q.source == "llm" for q in result.questions), 2)
        self.assertEqual(sum(q.source == "project" for q in result.questions), 1)

    def test_api_failure_falls_back(self):
        provider = Mock()
        provider.generate.side_effect = RuntimeError("secret error")
        result = self.service.generate(context(), QuestionRequest("Easy", "HR"),
                                       engine=HYBRID, consent=True, provider=provider)
        self.assertEqual(result.engine, LOCAL)
        self.assertNotIn("secret error", result.warning)

    def test_invalid_metadata_falls_back(self):
        provider = Mock()
        provider.generate.side_effect = lambda _, slots: [
            {**slot, "category": "Technical", "text": "What is a data structure?", "topic": "DSA"} for slot in slots]
        result = self.service.generate(context(), QuestionRequest("Easy", "HR"),
                                       engine=HYBRID, consent=True, provider=provider)
        self.assertEqual(result.engine, LOCAL)
        self.assertIsNotNone(result.warning)

    def test_duplicate_model_questions_fall_back(self):
        provider = Mock()
        provider.generate.side_effect = lambda _, slots: [
            {**slot, "text": "What is your preferred approach to feedback?", "topic": "Feedback"} for slot in slots]
        result = self.service.generate(context(), QuestionRequest("Easy", "HR"),
                                       engine=HYBRID, consent=True, provider=provider)
        self.assertEqual(result.engine, LOCAL)
