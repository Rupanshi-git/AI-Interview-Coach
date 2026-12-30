import unittest
from backend.models.question import Question
from backend.models.interview_session import InterviewSession, MAX_ANSWER_LENGTH

def session():
    return InterviewSession(tuple(Question(f"q{i}", f"Explain technical concept number {i}.",
                                          "Technical", "Medium", "Fundamentals") for i in range(3)))

class TestInterviewSession(unittest.TestCase):
    def test_empty_interview(self):
        with self.assertRaises(ValueError):
            InterviewSession(())

    def test_duplicate_id(self):
        q = session().questions[0]
        with self.assertRaises(ValueError):
            InterviewSession((q, q))

    def test_initial_state(self):
        s = session()
        self.assertEqual(s.current_index, 0)
        self.assertEqual(s.progress, 0)
        self.assertFalse(s.completed)

    def test_empty_answer_does_not_advance(self):
        s = session()
        with self.assertRaises(ValueError):
            s.submit_answer("   ")
        self.assertEqual(s.current_index, 0)

    def test_long_answer_does_not_advance(self):
        s = session()
        with self.assertRaises(ValueError):
            s.submit_answer("a" * (MAX_ANSWER_LENGTH + 1))
        self.assertEqual(s.answered_count, 0)

    def test_save_and_skip(self):
        s = session()
        s.submit_answer("First answer")
        s.skip()
        self.assertEqual(s.answered_count, 1)
        self.assertEqual(s.skipped_count, 1)
        self.assertAlmostEqual(s.progress, 2 / 3)

    def test_previous_and_replace_answer(self):
        s = session()
        s.submit_answer("First")
        s.previous()
        s.submit_answer("Revised")
        self.assertEqual(s.answers["q0"], "Revised")
        self.assertEqual(s.answered_count, 1)

    def test_answer_previously_skipped(self):
        s = session()
        s.skip()
        s.previous()
        s.submit_answer("I can answer now")
        self.assertEqual(s.skipped_count, 0)
        self.assertEqual(s.answered_count, 1)

    def test_skip_replaces_previous_answer(self):
        s = session()
        s.submit_answer("First")
        s.previous()
        s.skip()
        self.assertNotIn("q0", s.answers)
        self.assertEqual(s.skipped_count, 1)

    def test_finish_and_guard(self):
        s = session()
        s.submit_answer("First")
        s.skip()
        s.submit_answer("Last")
        self.assertTrue(s.completed)
        self.assertEqual(s.progress, 1)
        self.assertIsNotNone(s.completed_at)
        with self.assertRaises(ValueError):
            s.submit_answer("Cannot alter a completed interview")

    def test_cannot_go_before_first(self):
        with self.assertRaises(ValueError):
            session().previous()
