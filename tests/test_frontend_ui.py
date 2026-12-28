"""Optional Streamlit AppTest smoke tests. Skips if Streamlit isn't installed."""
import unittest
from pathlib import Path
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

APP = str(Path(__file__).resolve().parents[1] / "frontend" / "app.py")

@unittest.skipIf(AppTest is None, "Install requirements-frontend.txt to run UI tests")
class TestFrontendUI(unittest.TestCase):
    def test_home_and_navigation(self):
        app = AppTest.from_file(APP, default_timeout=20).run()
        self.assertFalse(app.exception)
        app.button(key="hero-start").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["page"], "resume")
        self.assertTrue(app.button(key="analyse").disabled)

    def test_review_is_guarded(self):
        app = AppTest.from_file(APP, default_timeout=20).run()
        app.button(key="nav-review").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["page"], "review")
        self.assertTrue(any("Upload a resume first" in h.value for h in app.subheader))

    def test_preparation_empty_state(self):
        app = AppTest.from_file(APP, default_timeout=20).run()
        app.button(key="nav-progress").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "0 / 3")

    def test_review_setup_progress_and_save_with_mocked_backend(self):
        from unittest.mock import patch
        app = AppTest.from_file(APP, default_timeout=20).run()
        app.session_state["resume_result"] = {
            "parsed_resume": {
                "name": "Alex Morgan",
                "skills": ["Python", "SQL"],
                "education": {"degree": "B.Tech", "specialization": "AI"},
                "experience": {"experience_years": 0},
                "projects": [{"title": "Test app", "description": "Example", "technologies": ["Python"]}],
            },
            "warnings": [],
        }
        app.session_state["resume_filename"] = "fictional-resume.pdf"
        app.session_state["page"] = "review"
        app.run()
        self.assertFalse(app.exception)
        role = next(x for x in app.text_input if x.label == "Target job role")
        role.set_value("Machine Learning Engineer")
        app.checkbox[0].check()
        with patch("frontend.views.candidate_review.create_candidate", return_value={"name": "Alex"}) as create:
            next(x for x in app.button if x.label == "Confirm profile and continue").click().run()
            self.assertFalse(app.exception)
            create.assert_called_once()
        self.assertEqual(app.session_state["page"], "setup")
        self.assertEqual(app.session_state["review_data"]["target_role"], "Machine Learning Engineer")
        with patch("frontend.views.interview_setup.create_candidate", return_value={"name": "Alex"}) as create:
            next(x for x in app.button if x.label == "Confirm interview preferences").click().run()
            self.assertFalse(app.exception)
            create.assert_called_once()
        self.assertEqual(app.session_state["interview_config"]["difficulty"], "Medium")
        with patch("frontend.views.interview_setup.save_candidate") as save:
            app.button(key="save-profile").click().run()
            self.assertFalse(app.exception)
            save.assert_called_once()
        self.assertTrue(app.session_state["saved_profile"])
        app.button(key="setup-progress").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "3 / 3")
