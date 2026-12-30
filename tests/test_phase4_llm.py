"""Optional SDK adapter: mocked, with no paid requests."""
import json
import unittest
from unittest.mock import Mock
try:
    from backend.services.llm_answer_evaluator import OpenAIAnswerEvaluator, AIEvaluationBatch
except ImportError:
    OpenAIAnswerEvaluator = None

@unittest.skipIf(OpenAIAnswerEvaluator is None, "Install optional requirements-llm.txt")
class TestEvaluationLLM(unittest.TestCase):
    def test_structured_payload_and_store_flag(self):
        client = Mock()
        client.responses.parse.return_value.status = "completed"
        client.responses.parse.return_value.output_parsed = AIEvaluationBatch.model_validate({
            "evaluations": [{"question_id": "q1",
            "scores": {"concept_coverage": 70, "relevance": 80, "specificity": 60, "structure": 50},
            "feedback": "Add a specific example.", "evidence": "sample answer",
            "strengths": ["Direct wording."], "improvements": ["Explain your reasoning."]}]})
        adapter = OpenAIAnswerEvaluator(client=client, model="test-model")
        payload = [{"question_id": "q1", "question": "Question?", "answer": "sample answer"}]
        self.assertEqual(adapter.evaluate(payload)[0]["question_id"], "q1")
        kwargs = client.responses.parse.call_args.kwargs
        self.assertEqual(json.loads(kwargs["input"][1]["content"]), payload)
        self.assertFalse(kwargs["store"])

    def test_incomplete_response(self):
        client = Mock()
        client.responses.parse.return_value.status = "incomplete"
        client.responses.parse.return_value.output_parsed = None
        with self.assertRaises(ValueError):
            OpenAIAnswerEvaluator(client=client, model="test-model").evaluate([])
