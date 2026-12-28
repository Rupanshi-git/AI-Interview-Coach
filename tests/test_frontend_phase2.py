"""Run with the existing unittest suite. No real resume or filesystem needed."""
import unittest
from unittest.mock import Mock

from frontend.utils.profile_fields import (
    split_skills, normalize_projects, build_review, review_defaults,
    preparation_steps, project_table_rows,
)
from frontend.utils.backend_adapter import analyse_resume, create_candidate, save_candidate

class TestProfileFields(unittest.TestCase):
    def test_skill_normalization(self):
        self.assertEqual(split_skills("Python, python; SQL\nGit"), ["Python", "SQL", "Git"])

    def test_empty_projects_ignored(self):
        self.assertEqual(normalize_projects([{"title": "", "description": ""}]), [])

    def test_missing_project_title(self):
        with self.assertRaises(ValueError):
            normalize_projects([{"description": "An app"}])

    def test_project_technologies(self):
        result = normalize_projects([{"title": "App", "technologies": "Python, SQL"}])
        self.assertEqual(result[0]["technologies"], ["Python", "SQL"])

    def test_project_table(self):
        self.assertEqual(project_table_rows([{"title": "App", "technologies": ["Git", "SQL"]}])[0]["technologies"], "Git, SQL")

    def test_missing_name(self):
        with self.assertRaises(ValueError):
            build_review("", "Engineer", "Python", "", "", 0, [])

    def test_missing_target(self):
        with self.assertRaises(ValueError):
            build_review("Alex", "", "Python", "", "", 0, [])

    def test_missing_skills(self):
        with self.assertRaises(ValueError):
            build_review("Alex", "Engineer", "", "", "", 0, [])

    def test_negative_experience(self):
        with self.assertRaises(ValueError):
            build_review("Alex", "Engineer", "Python", "", "", -1, [])

    def test_default_fields(self):
        parsed = {"name": "Alex", "skills": ["Python"], "education": {"degree": "B.Tech"},
                  "experience": {"experience_years": 0}, "projects": []}
        defaults = review_defaults(parsed)
        self.assertEqual(defaults["name"], "Alex")
        self.assertEqual(defaults["degree"], "B.Tech")
        self.assertEqual(defaults["skills"], ["Python"])

    def test_review_validation(self):
        r = build_review(" Alex ", "Engineer", "Python, python", "B.Tech", "AI", 0, [])
        self.assertEqual(r["name"], "Alex")
        self.assertEqual(r["skills"], ["Python"])

    def test_preparation_progress(self):
        self.assertEqual([done for _, done in preparation_steps(True, True, False)], [True, True, False])

class TestBackendAdapter(unittest.TestCase):
    def test_process_calls_existing_service(self):
        service = Mock()
        service.process_bytes.return_value = {"parsed_resume": {"name": "Alex"}}
        result = analyse_resume(b"pdf", "resume.pdf", service=service)
        service.process_bytes.assert_called_once_with(b"pdf", "resume.pdf")
        self.assertEqual(result["parsed_resume"]["name"], "Alex")

    def test_non_pdf(self):
        with self.assertRaises(ValueError):
            analyse_resume(b"pdf", "resume.docx", service=Mock())

    def test_empty_pdf(self):
        with self.assertRaises(ValueError):
            analyse_resume(b"", "resume.pdf", service=Mock())

    def test_oversized_pdf(self):
        with self.assertRaises(ValueError):
            analyse_resume(b"x" * (10 * 1024 * 1024 + 1), "resume.pdf", service=Mock())

    def test_create_uses_confirmed_and_defaults(self):
        service = Mock()
        parsed = {"name": "Alex"}
        review = build_review("Alex", "Engineer", "Python", "B.Tech", "AI", 0, [])
        candidate = create_candidate(parsed, review, service=service)
        service.create_profile.assert_called_once_with(
            parsed, target_role="Engineer", name="Alex", skills=["Python"], degree="B.Tech",
            specialization="AI", experience_years=0.0, projects=[], difficulty="Medium",
            interview_type="Technical", answer_mode="Text", confirmed=True,
        )
        self.assertIs(candidate, service.create_profile.return_value)

    def test_save_does_not_overwrite(self):
        service, storage, candidate = Mock(), Mock(), Mock()
        save_candidate(candidate, service=service, storage=storage)
        service.save_confirmed_profile.assert_called_once_with(candidate, storage, overwrite=False)

if __name__ == "__main__":
    unittest.main()
