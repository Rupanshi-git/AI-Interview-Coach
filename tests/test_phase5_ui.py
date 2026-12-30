from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from backend.repositories.history_repository import HistoryRepository, HistoryStorageError
from backend.models.interview_session import InterviewSession
from backend.services.question_bank import load_question_bank
from test_phase5_history import example
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None
APP = str(Path(__file__).resolve().parents[1]/"frontend"/"app.py")

@unittest.skipIf(AppTest is None, "Install requirements-frontend.txt")
class TestPhase5UI(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.repo = HistoryRepository(sqlite_path=Path(self.temp.name)/"history.sqlite3")
        self.patcher = patch.object(HistoryRepository, "from_env", return_value=self.repo)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.temp.cleanup()

    def app(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        self.assertFalse(app.exception)
        return app

    def test_empty_history(self):
        app = self.app()
        app.button(key="nav-history").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Your progress starts" in h.value for h in app.subheader))
        self.assertFalse(app.metric)

    def test_saved_history(self):
        self.repo.save(example())
        app = self.app()
        app.button(key="nav-history").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "1")
        self.assertEqual(app.metric[1].value, "60/100")

    def test_cohort_filter(self):
        from dataclasses import replace
        first = example("a", 25)
        second = replace(example("b", 75), difficulty="Hard")
        self.repo.save(first)
        self.repo.save(second)
        app = self.app()
        app.button(key="nav-history").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[1].value, "75/100")
        app.selectbox(key="history-cohort").set_value(first.cohort).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[1].value, "25/100")

    def test_save_explicit_and_persistent(self):
        app = self.app()
        q = load_question_bank()[0]
        interview = InterviewSession((q,))
        interview.submit_answer("A sample private response.")
        app.session_state["interview_session"] = interview
        app.session_state["review_data"] = {"target_role": "Engineer"}
        app.session_state["interview_config"] = {"difficulty": q.difficulty, "interview_type": q.category}
        app.button(key="nav-results").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(self.repo.list_all(), ())
        app.button(key="save-history").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(self.repo.list_all()), 1)
        app.button(key="save-history").click().run()
        self.assertEqual(len(self.repo.list_all()), 1)
        fresh = self.app()
        fresh.button(key="nav-history").click().run()
        self.assertFalse(fresh.exception)
        self.assertEqual(fresh.metric[0].value, "1")

    def test_save_all_skipped_without_score(self):
        app = self.app()
        q = load_question_bank()[0]
        interview = InterviewSession((q,))
        interview.skip()
        app.session_state["interview_session"] = interview
        app.session_state["review_data"] = {"target_role": "Engineer"}
        app.session_state["interview_config"] = {"difficulty": q.difficulty, "interview_type": q.category}
        app.button(key="nav-results").click().run()
        self.assertFalse(app.exception)
        app.button(key="save-history").click().run()
        self.assertFalse(app.exception)
        self.assertIsNone(self.repo.list_all()[0].score)
        app.button(key="results-history").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[1].value, "Not scored")

    def test_clear_session_preserves_history(self):
        self.repo.save(example())
        app = self.app()
        app.button(key="clear-session").click().run()
        self.assertFalse(app.exception)
        app.button(key="nav-history").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "1")

    def test_delete_confirmation(self):
        self.repo.save(example())
        app = self.app()
        app.button(key="nav-history").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.button(key="history-delete-test-1").disabled)
        app.checkbox(key="history-delete-confirm-test-1").check().run()
        app.button(key="history-delete-test-1").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(self.repo.list_all(), ())

    def test_error_does_not_expose_credentials(self):
        app = self.app()
        with patch.object(HistoryRepository, "from_env", side_effect=HistoryStorageError("Database unavailable.")):
            app.button(key="nav-history").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Database unavailable" in e.value for e in app.error))
