"""Streamlit UI integration with real local evaluation and no live API calls."""
from pathlib import Path
import unittest
from backend.models.interview_session import InterviewSession
from backend.services.question_bank import load_question_bank
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

APP = str(Path(__file__).resolve().parents[1] / "frontend" / "app.py")
BANK = {q.id: q for q in load_question_bank()}

@unittest.skipIf(AppTest is None, "Install requirements-frontend.txt")
class TestPhase4UI(unittest.TestCase):
    def app_with_session(self, answered=True):
        app = AppTest.from_file(APP, default_timeout=30).run()
        interview = InterviewSession((BANK["q097"], BANK["q076"]))
        if answered:
            interview.submit_answer("A stack uses LIFO while a queue uses FIFO. For example, push and pop operate on a stack.")
        else:
            interview.skip()
        interview.skip()
        app.session_state["review_data"] = {"name": "Example", "target_role": "Engineer", "skills": ["Python"],
                                          "projects": [], "experience_years": 0.0}
        app.session_state["interview_config"] = {"difficulty": "Easy", "interview_type": "Technical", "answer_mode": "Text"}
        app.session_state["interview_session"] = interview
        app.session_state["page"] = "interview"
        app.run()
        self.assertFalse(app.exception)
        return app

    def test_results_guard(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.button(key="nav-results").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Your report is not ready yet" in h.value for h in app.subheader))

    def test_summary_opens_evaluation(self):
        app = self.app_with_session()
        app.button(key="evaluate-interview").click().run()
        self.assertFalse(app.exception)
        report = app.session_state["evaluation_report"]
        self.assertEqual(report.answered_count, 1)
        self.assertEqual(report.skipped_count, 1)
        self.assertIsNotNone(report.overall_score)

    def test_all_skipped_no_coaching_score(self):
        app = self.app_with_session(False)
        app.button(key="evaluate-interview").click().run()
        self.assertFalse(app.exception)
        self.assertIsNone(app.session_state["evaluation_report"].overall_score)
        self.assertTrue(any("No answered questions" in h.value for h in app.subheader))

    def test_external_button_requires_consent(self):
        app = self.app_with_session()
        app.button(key="evaluate-interview").click().run()
        self.assertTrue(app.button(key="run-ai-evaluation").disabled)
        key = "evaluation-consent-" + app.session_state["interview_session"].id
        app.checkbox(key=key).check().run()
        self.assertFalse(app.button(key="run-ai-evaluation").disabled)

    def test_report_reset_on_new_interview(self):
        app = self.app_with_session()
        app.button(key="evaluate-interview").click().run()
        self.assertIsNotNone(app.session_state["evaluation_report"])
        app.button(key="results-back").click().run()
        app.button(key="new-interview").click().run()
        self.assertFalse(app.exception)
        self.assertIsNone(app.session_state["interview_session"])
        self.assertIsNone(app.session_state["evaluation_report"])

    def test_progress_shows_current_report(self):
        app = self.app_with_session()
        app.button(key="evaluate-interview").click().run()
        app.button(key="results-progress").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Latest coaching score" for m in app.metric))
