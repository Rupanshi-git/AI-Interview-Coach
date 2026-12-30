from dataclasses import replace
from datetime import datetime, timezone
import unittest
from backend.models.history import SavedMetric
from backend.models.evaluation import DimensionScores, LLM_EVALUATION
from backend.services.history_analytics import summarize, export_csv
from test_phase5_history import example

class TestAnalytics(unittest.TestCase):
    def test_average_and_latest_change(self):
        earlier = example("a", 40)
        later = example("b", 80, at=datetime(2026, 1, 2, tzinfo=timezone.utc))
        s = summarize([later, earlier])
        self.assertEqual((s.sessions, s.scored_sessions, s.average, s.best, s.latest_change), (2, 2, 60, 80, 40))
        self.assertEqual(s.answer_rate, 50)

    def test_topic_counts(self):
        s = summarize([example("1", 20), example("2", 60)])
        by_name = {t.topic: t for t in s.topics}
        self.assertEqual((by_name["Python"].score, by_name["Python"].answered), (40, 2))
        self.assertIsNone(by_name["SQL"].score)
        self.assertEqual(by_name["SQL"].skipped, 2)

    def test_dimensions_weighted_by_answer_count(self):
        a = example("a", 40)
        b = replace(example("b", 80), metrics=(example(score=80).metrics[0],
                    SavedMetric(2, "SQL", "Technical", DimensionScores(80,80,80,80))))
        s = summarize([a,b])
        self.assertEqual(s.dimensions["structure"], 66.7)
        self.assertEqual(s.average, 60)
        self.assertEqual(s.answer_rate, 75)

    def test_all_skipped(self):
        a = replace(example(), metrics=tuple(replace(m,scores=None) for m in example().metrics))
        s = summarize([a])
        self.assertIsNone(s.average)
        self.assertIsNone(s.best)
        self.assertIsNone(s.latest_change)
        self.assertEqual(s.answer_rate, 0)
        self.assertEqual(s.dimensions, {})

    def test_skipped_session_not_zero(self):
        a = example("a", 60)
        b = replace(example("b"), metrics=tuple(replace(m,scores=None) for m in example().metrics))
        s = summarize([a,b])
        self.assertEqual(s.average, 60)
        self.assertIsNone(s.latest_change)

    def test_mismatched_cohorts(self):
        a = example("a")
        for change in [{"engine": LLM_EVALUATION}, {"role":"Data Scientist"}, {"difficulty":"Hard"},
                       {"interview_type":"Mixed"}, {"scoring_version":"v2"}, {"question_engine":"different"},
                       {"metrics":(a.metrics[0],)}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                summarize([a,replace(a, id="b", **change)])

    def test_empty(self):
        s = summarize([])
        self.assertEqual(s.sessions, 0)
        self.assertIsNone(s.average)

    def test_export_has_actual_only_and_escaped_formula(self):
        row = replace(example(), role="=1+1")
        result = export_csv([row]).decode("utf-8-sig")
        self.assertIn("'=1+1", result)
        self.assertIn("coaching_score", result)
        self.assertNotIn("private resume", result)
