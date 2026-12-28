import unittest

from backend.services.candidate_profile import (
    clean_text,
    clean_skills,
    clean_projects,
    validate_profile,
    create_candidate_profile
)

class TestTextPreprocessing(unittest.TestCase):

    def test_remove_whitespace(self):

        self.assertEqual(
            clean_text("   Alex   "),
            "Alex"
        )

    def test_empty_text(self):

        self.assertEqual(
            clean_text("   "),
            ""
        )

    def test_normal_text(self):

        self.assertEqual(
            clean_text("Python"),
            "Python"
        )

class TestSkillPreprocessing(unittest.TestCase):

    def test_remove_duplicate_skills(self):

        skills = [
            "Python",
            "SQL",
            "Python",
            "NLP"
        ]

        expected = ["Python", "SQL", "NLP"]

        self.assertEqual(
            clean_skills(skills),
            expected
        )

    def test_case_insensitive_duplicates(self):

        skills = [
            "Python",
            "PYTHON",
            "python",
            "SQL"
        ]

        self.assertEqual(
            clean_skills(skills),
            ["Python", "SQL"]
        )

    def test_remove_empty_skills(self):

        skills = ["Python", "", "  ", "SQL"]

        self.assertEqual(
            clean_skills(skills),
            ["Python", "SQL"]
        )

    def test_remove_skill_whitespace(self):

        skills = [" Python ", " SQL ", " NLP "]

        self.assertEqual(
            clean_skills(skills),
            ["Python", "SQL", "NLP"]
        )

    def test_empty_skill_list(self):

        self.assertEqual(
            clean_skills([]),
            []
        )

    def test_preserve_original_order(self):

        skills = ["SQL", "Python", "NLP", "SQL"]

        self.assertEqual(
            clean_skills(skills),
            ["SQL", "Python", "NLP"]
        )

class TestProjectPreprocessing(unittest.TestCase):

    def test_clean_project_information(self):

        projects = [
            {
                "title": "  AI Interview Coach  ",
                "description": "  Mock interview system  ",
                "technologies": [
                    "Python",
                    "NLP",
                    "python"
                ]
            }
        ]

        expected = [
            {
                "title": "AI Interview Coach",
                "description": "Mock interview system",
                "technologies": ["Python", "NLP"]
            }
        ]

        self.assertEqual(
            clean_projects(projects),
            expected
        )

    def test_skip_empty_project_title(self):

        projects = [
            {
                "title": "",
                "description": "Example",
                "technologies": ["Python"]
            }
        ]

        self.assertEqual(
            clean_projects(projects),
            []
        )

    def test_optional_project_fields(self):

        projects = [
            {"title": "AI Interview Coach"}
        ]

        expected = [
            {
                "title": "AI Interview Coach",
                "description": "",
                "technologies": []
            }
        ]

        self.assertEqual(
            clean_projects(projects),
            expected
        )

    def test_empty_project_list(self):

        self.assertEqual(
            clean_projects([]),
            []
        )

class TestCandidateProfile(unittest.TestCase):

    def test_valid_profile(self):

        profile = create_candidate_profile(
            name="Alex",
            target_role="AI/ML Engineer",
            skills=["Python", "NLP"]
        )

        self.assertEqual(profile["name"], "Alex")

        self.assertEqual(
            profile["target_role"],
            "AI/ML Engineer"
        )

        self.assertEqual(
            profile["skills"],
            ["Python", "NLP"]
        )

        self.assertEqual(
            validate_profile(profile),
            []
        )

    def test_missing_name(self):

        with self.assertRaises(ValueError):

            create_candidate_profile(
                name="",
                target_role="AI/ML Engineer",
                skills=["Python"]
            )

    def test_missing_target_role(self):

        with self.assertRaises(ValueError):

            create_candidate_profile(
                name="Alex",
                target_role="",
                skills=["Python"]
            )

    def test_missing_skills(self):

        with self.assertRaises(ValueError):

            create_candidate_profile(
                name="Alex",
                target_role="AI/ML Engineer",
                skills=[]
            )

    def test_negative_experience(self):

        with self.assertRaises(ValueError):

            create_candidate_profile(
                name="Alex",
                target_role="AI/ML Engineer",
                skills=["Python"],
                experience_years=-2
            )

    def test_invalid_difficulty(self):

        with self.assertRaises(ValueError):

            create_candidate_profile(
                name="Alex",
                target_role="AI/ML Engineer",
                skills=["Python"],
                difficulty="Expert"
            )

    def test_invalid_interview_type(self):

        with self.assertRaises(ValueError):

            create_candidate_profile(
                name="Alex",
                target_role="AI/ML Engineer",
                skills=["Python"],
                interview_type="Unknown"
            )

    def test_invalid_answer_mode(self):

        with self.assertRaises(ValueError):

            create_candidate_profile(
                name="Alex",
                target_role="AI/ML Engineer",
                skills=["Python"],
                answer_mode="Video"
            )

    def test_preference_normalization(self):

        profile = create_candidate_profile(
            name="Alex",
            target_role="AI/ML Engineer",
            skills=["Python"],
            difficulty="medium",
            interview_type="technical",
            answer_mode="voice"
        )

        self.assertEqual(
            profile["interview_preferences"],
            {
                "difficulty": "Medium",
                "interview_type": "Technical",
                "answer_mode": "Voice"
            }
        )

    def test_optional_fields(self):

        profile = create_candidate_profile(
            name="Alex",
            target_role="AI/ML Engineer",
            skills=["Python"]
        )

        self.assertEqual(profile["projects"], [])

        self.assertEqual(profile["experience_years"], 0)

        self.assertEqual(
            profile["education"]["degree"],
            ""
        )

    def test_multiple_validation_errors(self):

        with self.assertRaises(ValueError) as context:

            create_candidate_profile(
                name="",
                target_role="",
                skills=[]
            )

        error_message = str(context.exception)

        self.assertIn(
            "Candidate name is required",
            error_message
        )

        self.assertIn(
            "Target job role is required",
            error_message
        )

        self.assertIn(
            "At least one skill is required",
            error_message
        )

if __name__ == "__main__":
    unittest.main()