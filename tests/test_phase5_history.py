import os
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from contextlib import closing

from backend.models.evaluation import DimensionScores, LOCAL_EVALUATION, LLM_EVALUATION
from backend.models.history import SavedInterview, SavedMetric
from backend.models.interview_session import InterviewSession
from backend.services.question_bank import load_question_bank
from backend.services.evaluation_service import EvaluationService
from backend.repositories.history_repository import HistoryRepository, HistoryStorageError

def example(id="test-1", score=60, *, at=None):
    return SavedInterview(id, at or datetime(2026, 1, 1, tzinfo=timezone.utc), "AI/ML Engineer",
                          "Medium", "Technical", LOCAL_EVALUATION, "Local question bank",
                          "phase4-v1", (SavedMetric(1, "Python", "Technical", DimensionScores(*([score]*4))),
                                        SavedMetric(2, "SQL", "Technical", None)))

class TestHistory(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "history.sqlite3"
        self.repo = HistoryRepository(sqlite_path=self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_empty_and_initialize_twice(self):
        self.repo.initialize()
        self.repo.initialize()
        self.assertEqual(self.repo.list_all(), ())

    def test_round_trip_across_connections(self):
        original = example()
        self.repo.save(original)
        self.assertEqual(HistoryRepository(sqlite_path=self.path).list_all(), (original,))

    def test_duplicate_save_idempotent(self):
        self.repo.save(example())
        self.repo.save(example())
        self.assertEqual(len(self.repo.list_all()), 1)

    def test_replace_evaluation(self):
        self.repo.save(example())
        replacement = replace(example(score=75), engine=LLM_EVALUATION)
        self.repo.save(replacement)
        self.assertEqual(self.repo.list_all(), (replacement,))

    def test_delete_cascade(self):
        self.repo.save(example())
        self.assertTrue(self.repo.delete("test-1"))
        self.assertFalse(self.repo.delete("test-1"))
        self.assertEqual(self.repo.list_all(), ())
        with closing(sqlite3.connect(self.path)) as conn, conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM coach_answer_metrics").fetchone()[0], 0)

    def test_delete_does_not_affect_other_interviews(self):
        a, b = example(), example("test-2")
        self.repo.save(a)
        self.repo.save(b)
        self.repo.delete(a.id)
        self.assertEqual(self.repo.list_all(), (b,))

    def test_parameterized_sql(self):
        record = replace(example(), role="Engineer'); DROP TABLE coach_interviews; --")
        self.repo.save(record)
        self.assertEqual(self.repo.list_all(), (record,))

    def test_sorting_utc(self):
        later = example("later", at=datetime(2026, 1, 1, 3, tzinfo=timezone(timedelta(hours=-5))))
        earlier = example("earlier")
        self.repo.save(later)
        self.repo.save(earlier)
        self.assertEqual([r.id for r in self.repo.list_all()], ["earlier", "later"])

    def test_constraint_and_fk(self):
        self.repo.initialize()
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("PRAGMA foreign_keys=ON")
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO coach_answer_metrics VALUES ('missing',1,'Python','Technical',1,1,1,1)")
        self.repo.save(example())
        with closing(sqlite3.connect(self.path)) as conn, conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE coach_answer_metrics SET relevance=101 WHERE number=1")
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE coach_answer_metrics SET relevance=NULL WHERE number=1")

    def test_rollback_failed_replace(self):
        original = example()
        self.repo.save(original)
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("""CREATE TRIGGER reject_metric BEFORE INSERT ON coach_answer_metrics
                          WHEN NEW.topic = 'Rejected'
                          BEGIN SELECT RAISE(ABORT, 'test failure'); END;""")
        bad = replace(original, role="Updated", metrics=(replace(original.metrics[0], topic="Rejected"), original.metrics[1]))
        with self.assertRaises(HistoryStorageError):
            self.repo.save(bad)
        self.assertEqual(self.repo.list_all(), (original,))

    def test_corrupt_empty_parent_fails_safely(self):
        self.repo.save(example())
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("DELETE FROM coach_answer_metrics")
        with self.assertRaises(HistoryStorageError):
            self.repo.list_all()

    def test_explicit_postgres_config_required(self):
        with patch.dict(os.environ, {"COACH_HISTORY_BACKEND": "postgres", "COACH_DATABASE_URL": ""}):
            with self.assertRaises(HistoryStorageError):
                HistoryRepository.from_env()

    def test_postgres_no_silent_fallback(self):
        import sys
        with patch.dict(sys.modules, {"psycopg": None}):
            repo = HistoryRepository(postgres_dsn="secret")
            with self.assertRaisesRegex(HistoryStorageError, "requirements-postgres"):
                repo.list_all()
        self.assertEqual(repo.backend_label, "PostgreSQL")

    def test_invalid_backend(self):
        with patch.dict(os.environ, {"COACH_HISTORY_BACKEND": "other"}):
            with self.assertRaises(HistoryStorageError):
                HistoryRepository.from_env()

    def test_snapshot_contains_no_raw_response(self):
        bank = load_question_bank()
        questions = tuple(q for q in bank if q.difficulty == bank[0].difficulty and q.category == bank[0].category)[:2]
        interview = InterviewSession(questions)
        interview.submit_answer("Unique private answer text. My phone number is [private].")
        interview.skip()
        report = EvaluationService().evaluate(interview)
        record = SavedInterview.from_report(interview, report,
                     {"target_role": "Engineer", "name": "Private Name"},
                     {"difficulty": questions[0].difficulty, "interview_type": questions[0].category})
        self.repo.save(record)
        self.assertEqual(record.score, report.overall_score)
        self.assertEqual(record.answered, 1)
        self.assertEqual(record.skipped, 1)
        self.assertNotIn(b"Unique private answer", self.path.read_bytes())
        self.assertNotIn(b"Private Name", self.path.read_bytes())
        self.assertNotIn(questions[0].text.encode(), self.path.read_bytes())

    def test_wrong_report_rejected(self):
        interview = InterviewSession(load_question_bank()[:1])
        interview.skip()
        report = EvaluationService().evaluate(interview)
        with self.assertRaises(ValueError):
            SavedInterview.from_report(interview, replace(report, interview_id="different"),
                                       {"target_role": "Engineer"}, {"difficulty": "Easy", "interview_type": "Technical"})

    def test_invalid_model(self):
        with self.assertRaises(ValueError):
            replace(example(), completed_at=datetime(2026, 1, 1))
        with self.assertRaises(ValueError):
            replace(example(), metrics=())
        with self.assertRaises(ValueError):
            replace(example(), metrics=(example().metrics[1],))

    def test_all_skipped_preserved(self):
        record = replace(example(), metrics=(SavedMetric(1, "Python", "Technical", None),))
        self.repo.save(record)
        loaded = self.repo.list_all()[0]
        self.assertIsNone(loaded.score)
        self.assertEqual(loaded.answer_rate, 0)

@unittest.skipUnless(os.getenv("COACH_TEST_POSTGRES_URL"), "Optional dedicated PostgreSQL integration database")
class TestPostgresIntegration(unittest.TestCase):
    def test_round_trip_replace_delete(self):
        # Set only to a dedicated disposable test DB; uses unique test ID.
        from uuid import uuid4
        repo = HistoryRepository(postgres_dsn=os.environ["COACH_TEST_POSTGRES_URL"])
        record = example("test-" + uuid4().hex)
        try:
            repo.save(record)
            self.assertIn(record, repo.list_all())
            changed = replace(record, metrics=example(score=90).metrics)
            repo.save(changed)
            self.assertIn(changed, repo.list_all())
        finally:
            repo.delete(record.id)
        self.assertNotIn(record.id, [r.id for r in repo.list_all()])
