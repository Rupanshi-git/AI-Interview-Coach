"""Optional structured-output adapter tests; use a mock, never the network."""
import unittest
from unittest.mock import Mock
import json
from backend.models.question import CandidateContext
try:
    from backend.services.llm_question_generator import OpenAIQuestionGenerator, GeneratedQuestions
except ImportError:
    OpenAIQuestionGenerator = None

@unittest.skipIf(OpenAIQuestionGenerator is None, "Install optional requirements-llm.txt")
class TestLLMAdapter(unittest.TestCase):
    def test_payload_is_minimized_and_structured(self):
        context = CandidateContext.from_review({
            "name": "PRIVATE NAME", "target_role": "ML Engineer",
            "skills": ["Python"], "projects": [{"title": "PRIVATE PROJECT", "technologies": ["Python"]}],
        })
        client = Mock()
        client.responses.parse.return_value.status = "completed"
        client.responses.parse.return_value.output_parsed = GeneratedQuestions.model_validate({
            "questions": [{"slot": 0, "category": "Technical", "difficulty": "Easy",
                           "topic": "Python", "text": "Explain Python's list type."}]
        })
        adapter = OpenAIQuestionGenerator(client=client, model="test-model")
        result = adapter.generate(context, [{"slot": 0, "category": "Technical", "difficulty": "Easy"}])
        kwargs = client.responses.parse.call_args.kwargs
        payload = json.loads(kwargs["input"][1]["content"])
        self.assertEqual(set(payload), {"target_role", "skills", "requested_slots"})
        self.assertNotIn("PRIVATE", json.dumps(payload))
        self.assertFalse(kwargs["store"])
        self.assertEqual(result[0]["slot"], 0)

    def test_incomplete_response_rejected(self):
        client = Mock()
        client.responses.parse.return_value.status = "incomplete"
        client.responses.parse.return_value.output_parsed = None
        adapter = OpenAIQuestionGenerator(client=client, model="test-model")
        context = CandidateContext.from_review({"target_role": "ML Engineer", "skills": ["Python"]})
        with self.assertRaises(ValueError):
            adapter.generate(context, [])
