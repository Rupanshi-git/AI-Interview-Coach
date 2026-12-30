"""Regression tests for rotating questions while retaining Phase 3 constraints."""
import unittest
from unittest.mock import Mock

from backend.models.question import CandidateContext, QuestionRequest
from backend.services.question_matcher import rank_questions
from backend.services.question_service import (
    HYBRID, LOCAL, QuestionService, question_fingerprint, project_questions,
)

REVIEW = {
    "target_role": "AI/ML Engineer",
    "skills": ["Python", "Machine Learning", "NLP", "SQL", "Computer Vision"],
    "projects": [
        {"title": "Gesture translator", "technologies": ["Python", "MediaPipe"]},
        {"title": "Climate stance detection", "technologies": ["Python", "NLP"]},
    ],
}


def keys(plan):
    return tuple(question_fingerprint(q) for q in plan.questions)


class TestQuestionRotation(unittest.TestCase):
    def setUp(self):
        self.context = CandidateContext.from_review(REVIEW)
        self.service = QuestionService()
        self.request = QuestionRequest("Medium", "Technical", 5)

    def test_repeat_uses_unseen_questions_when_available(self):
        first = self.service.generate(self.context, self.request, vary=True)
        second = self.service.generate(
            self.context, self.request, recent_question_sets=(keys(first),), vary=True
        )
        self.assertFalse(set(keys(first)) & set(keys(second)))

    def test_variations_are_unique_and_difficulty_aligned(self):
        for difficulty in ("Easy", "Medium", "Hard"):
            variants = tuple(project_questions(self.context, difficulty))
            self.assertEqual(len(variants), 6)
            self.assertEqual(len({q.id for q in variants}), 6)
            self.assertEqual(len({question_fingerprint(q) for q in variants}), 6)
            self.assertTrue(all(q.source == "project" and q.difficulty == difficulty for q in variants))
            self.assertEqual({title for title in ("Gesture translator", "Climate stance detection")
                              if any(title in q.text for q in variants)},
                             {"Gesture translator", "Climate stance detection"})

    def test_project_only_changes_after_repeat_even_with_one_project(self):
        context = CandidateContext.from_review({**REVIEW, "projects": REVIEW["projects"][:1]})
        first = self.service.generate(context, self.request)
        second = self.service.generate(context, self.request, recent_question_sets=(keys(first),))
        self.assertEqual(first.questions[0].source, "project")
        self.assertEqual(second.questions[0].source, "project")
        self.assertNotEqual(first.questions[0].text, second.questions[0].text)

    def test_rotated_questions_remain_eligible_and_balanced(self):
        for kind in ("Technical", "Behavioral", "HR", "Mixed"):
            req = QuestionRequest("Hard", kind, 8)
            first = self.service.generate(self.context, req, vary=True)
            next_plan = self.service.generate(
                self.context, req, recent_question_sets=(keys(first),), vary=True
            )
            eligible = {r.question.id for r in rank_questions(
                [q for q in self.service.bank if q.category == "Technical" and q.difficulty == "Hard"],
                self.context
            )}
            self.assertEqual(tuple(q.category for q in next_plan.questions), req.category_plan)
            self.assertEqual(len({q.id for q in next_plan.questions}), 8)
            self.assertTrue(all(q.difficulty == "Hard" for q in next_plan.questions))
            self.assertTrue(all(q.id in eligible for q in next_plan.questions
                                if q.category == "Technical" and q.source == "bank"))

    def test_pool_exhaustion_reuses_older_questions(self):
        request = QuestionRequest("Easy", "HR", 8)
        previous = []
        for _ in range(6):
            plan = self.service.generate(
                self.context, request, recent_question_sets=tuple(previous), vary=True
            )
            self.assertEqual(len(set(keys(plan))), 8)
            previous.append(keys(plan))
        self.assertTrue(set(previous[0]) & set(previous[2]))

    def test_hybrid_exact_repeat_falls_back_without_sending_history(self):
        first = self.service.generate(self.context, self.request)
        provider = Mock()
        provider.generate.side_effect = lambda ctx, slots: [
            {**slot, "text": first.questions[i+1].text, "topic": "Review"}
            for i, slot in enumerate(slots)
        ]
        plan = self.service.generate(
            self.context, self.request, engine=HYBRID, consent=True, provider=provider,
            recent_question_sets=(keys(first),), vary=True
        )
        self.assertEqual(plan.engine, LOCAL)
        self.assertIsNotNone(plan.warning)
        self.assertEqual(len(provider.generate.call_args.args), 2)


try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None


@unittest.skipIf(AppTest is None, "Install requirements-frontend.txt")
class TestQuestionRotationUI(unittest.TestCase):
    def test_repeat_and_upload_keep_recent_sets(self):
        from pathlib import Path
        from unittest.mock import patch
        from frontend.utils import session_state

        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend/app.py"),
                                default_timeout=30).run()
        app.session_state["review_data"] = {**REVIEW, "name": "Practice candidate"}
        app.session_state["resume_result"] = {"parsed_resume": {}, "warnings": []}
        app.session_state["resume_filename"] = "sample.pdf"
        app.session_state["interview_config"] = {"difficulty": "Medium", "interview_type": "Technical", "answer_mode": "Text"}
        app.session_state["page"] = "interview"
        app.run()
        app.button(key="generate-interview").click().run()
        self.assertFalse(app.exception)
        first = tuple(question_fingerprint(q) for q in app.session_state["interview_session"].questions)
        self.assertEqual(app.session_state["recent_question_sets"], (first,))
        app.button(key="discard-interview").click().run()
        self.assertFalse(app.exception)
        app.button(key="generate-interview").click().run()
        self.assertFalse(app.exception)
        second = tuple(question_fingerprint(q) for q in app.session_state["interview_session"].questions)
        self.assertFalse(set(first) & set(second))
        self.assertEqual(app.session_state["recent_question_sets"], (first, second))

        # Unit-check the upload/reset helpers independently using a fake state
        # mapping, so the test does not need to upload a real private PDF.
        class State(dict):
            __getattr__ = dict.__getitem__
            __setattr__ = dict.__setitem__
        fake = State(resume_version=0, recent_question_sets=(first, second))
        with patch.object(session_state.st, "session_state", fake):
            session_state.accept_resume({"parsed_resume": {}}, "sample.pdf")
            self.assertEqual(fake.recent_question_sets, (first, second))
            session_state.clear_session()
            self.assertEqual(fake.recent_question_sets, ())


if __name__ == "__main__":
    unittest.main()
