"""AppTest tests for the real local question engine and interview state."""
import unittest
from pathlib import Path
from unittest.mock import patch
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

APP = str(Path(__file__).resolve().parents[1] / "frontend" / "app.py")

@unittest.skipIf(AppTest is None, "Install requirements-frontend.txt")
class TestPhase3UI(unittest.TestCase):
    def ready_app(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.session_state["review_data"] = {
            "name": "Fictional Candidate", "target_role": "AI/ML Engineer",
            "experience_years": 0.0, "skills": ["Python", "Machine Learning"],
            "degree": "B.Tech", "specialization": "AI", "projects": [],
        }
        app.session_state["resume_result"] = {"parsed_resume": {}, "warnings": []}
        app.session_state["resume_filename"] = "fictional.pdf"
        app.session_state["interview_config"] = {"difficulty": "Medium", "interview_type": "Technical", "answer_mode": "Text"}
        app.session_state["page"] = "interview"
        app.run()
        self.assertFalse(app.exception)
        return app

    def test_interview_requires_profile(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.button(key="nav-interview").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Your interview needs a profile" in x.value for x in app.subheader))

    def test_external_source_requires_consent(self):
        app = self.ready_app()
        app.radio(key="question-engine").set_value("OpenAI + local question bank").run()
        self.assertTrue(app.button(key="generate-interview").disabled)
        app.checkbox(key="question-api-consent").check().run()
        self.assertFalse(app.button(key="generate-interview").disabled)

    def test_local_interview_flow(self):
        app = self.ready_app()
        app.selectbox(key="question-count").set_value(3).run()
        app.button(key="generate-interview").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["interview_session"].current_index, 0)
        # Empty input is rejected rather than advancing.
        next(b for b in app.button if b.label == "Save answer and next").click().run()
        self.assertEqual(app.session_state["interview_session"].current_index, 0)
        self.assertTrue(any("Write an answer" in e.value for e in app.error))
        app.text_area[0].set_value("A sample text response.")
        next(b for b in app.button if b.label == "Save answer and next").click().run()
        self.assertFalse(app.exception)
        next(b for b in app.button if b.label == "Skip question").click().run()
        self.assertFalse(app.exception)
        app.text_area[0].set_value("My final response.")
        next(b for b in app.button if b.label == "Save answer and finish").click().run()
        self.assertFalse(app.exception)
        session = app.session_state["interview_session"]
        self.assertTrue(session.completed)
        self.assertEqual((session.answered_count, session.skipped_count), (2, 1))
        app.button(key="summary-progress").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Interview completed" in m.value for m in app.markdown))

    def test_pause_and_resume(self):
        app = self.ready_app()
        app.button(key="generate-interview").click().run()
        session_id = app.session_state["interview_session"].id
        app.button(key="pause-interview").click().run()
        app.button(key="progress-current-interview").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["interview_session"].id, session_id)

    def test_confirm_preferences_resets_interview(self):
        app = self.ready_app()
        app.button(key="generate-interview").click().run()
        app.button(key="nav-setup").click().run()
        with patch("frontend.views.interview_setup.create_candidate", return_value={"name": "Fictional"}):
            next(b for b in app.button if b.label == "Confirm interview preferences").click().run()
        self.assertFalse(app.exception)
        self.assertIsNone(app.session_state["interview_session"])
