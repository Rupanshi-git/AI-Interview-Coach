
"""Unit tests for the CandidateProfile model."""

import unittest

from backend.models.candidate import CandidateProfile


class TestCandidateModel(unittest.TestCase):

    def setUp(self):

        self.candidate = CandidateProfile(
            name="Alex",
            target_role="AI/ML Engineer",
            degree="B.Tech CSE",
            specialization="AI/ML",
            skills=["Python", "NLP", "SQL"],
            projects=[
                {
                    "title": "Climate Stance Detection",
                    "description": "Multilingual NLP",
                    "technologies": [
                        "Python",
                        "Transformers"
                    ]
                }
            ]
        )

    # ------------------------------------
    # Object creation and validation
    # ------------------------------------

    def test_valid_candidate_creation(self):

        self.assertEqual(
            self.candidate.name,
            "Alex"
        )

        self.assertEqual(
            self.candidate.target_role,
            "AI/ML Engineer"
        )

        self.assertEqual(
            self.candidate.skill_count,
            3
        )

    def test_candidate_normalization(self):

        candidate = CandidateProfile(
            name=" Alex ",
            target_role=" AI Engineer ",
            skills=[" Python ", "python", "NLP"]
        )

        self.assertEqual(candidate.name, "Alex")

        self.assertEqual(
            candidate.target_role,
            "AI Engineer"
        )

        self.assertEqual(
            candidate.skills,
            ["Python", "NLP"]
        )

    def test_invalid_candidate_name(self):

        with self.assertRaises(ValueError):

            CandidateProfile(
                name="",
                target_role="AI Engineer",
                skills=["Python"]
            )

    def test_empty_candidate_skills(self):

        with self.assertRaises(ValueError):

            CandidateProfile(
                name="Alex",
                target_role="AI Engineer",
                skills=[]
            )

    def test_negative_experience(self):

        with self.assertRaises(ValueError):

            CandidateProfile(
                name="Alex",
                target_role="AI Engineer",
                skills=["Python"],
                experience_years=-2
            )

    # ------------------------------------
    # Encapsulation
    # ------------------------------------

    def test_skills_property_returns_copy(self):

        skills = self.candidate.skills

        skills.append("Java")

        self.assertNotIn(
            "Java",
            self.candidate.skills
        )

    def test_education_property_returns_copy(self):

        education = self.candidate.education

        education["degree"] = "Modified"

        self.assertEqual(
            self.candidate.education["degree"],
            "B.Tech CSE"
        )

    def test_projects_property_returns_deepcopy(self):

        projects = self.candidate.projects

        projects[0]["technologies"].append("Java")

        self.assertNotIn(
            "Java",
            self.candidate.projects[0]["technologies"]
        )

    def test_preferences_property_returns_copy(self):

        preferences = self.candidate.interview_preferences

        preferences["difficulty"] = "Invalid"

        self.assertEqual(
            self.candidate.interview_preferences["difficulty"],
            "Medium"
        )

    def test_to_dict_returns_deepcopy(self):

        data = self.candidate.to_dict()

        data["skills"].append("Java")

        data["projects"][0]["technologies"].append("Git")

        self.assertNotIn(
            "Java",
            self.candidate.skills
        )

        self.assertNotIn(
            "Git",
            self.candidate.projects[0]["technologies"]
        )

    # ------------------------------------
    # Skill management
    # ------------------------------------

    def test_add_new_skill(self):

        result = self.candidate.add_skill("Git")

        self.assertTrue(result)

        self.assertIn(
            "Git",
            self.candidate.skills
        )

        self.assertEqual(
            self.candidate.skill_count,
            4
        )

    def test_add_duplicate_skill(self):

        result = self.candidate.add_skill("Python")

        self.assertFalse(result)

        self.assertEqual(
            self.candidate.skill_count,
            3
        )

    def test_case_insensitive_duplicate(self):

        result = self.candidate.add_skill(" python ")

        self.assertFalse(result)

    def test_add_empty_skill(self):

        with self.assertRaises(ValueError):

            self.candidate.add_skill("   ")

    def test_remove_existing_skill(self):

        result = self.candidate.remove_skill("SQL")

        self.assertTrue(result)

        self.assertNotIn(
            "SQL",
            self.candidate.skills
        )

    def test_remove_nonexistent_skill(self):

        result = self.candidate.remove_skill("Java")

        self.assertFalse(result)

        self.assertEqual(
            self.candidate.skill_count,
            3
        )

    def test_cannot_remove_last_skill(self):

        candidate = CandidateProfile(
            name="Alex",
            target_role="AI Engineer",
            skills=["Python"]
        )

        with self.assertRaises(ValueError):

            candidate.remove_skill("python")

        self.assertEqual(
            candidate.skills,
            ["Python"]
        )

    # ------------------------------------
    # Target role updates
    # ------------------------------------

    def test_update_target_role(self):

        self.candidate.update_target_role(
            " Data Scientist "
        )

        self.assertEqual(
            self.candidate.target_role,
            "Data Scientist"
        )

    def test_invalid_target_role_update(self):

        with self.assertRaises(ValueError):

            self.candidate.update_target_role(" ")

        self.assertEqual(
            self.candidate.target_role,
            "AI/ML Engineer"
        )

    # ------------------------------------
    # Preference updates
    # ------------------------------------

    def test_update_preferences(self):

        self.candidate.update_preferences(
            difficulty="hard",
            interview_type="HR",
            answer_mode="voice"
        )

        self.assertEqual(
            self.candidate.interview_preferences,
            {
                "difficulty": "Hard",
                "interview_type": "Hr",
                "answer_mode": "Voice"
            }
        )

    def test_partial_preference_update(self):

        self.candidate.update_preferences(
            difficulty="Easy"
        )

        self.assertEqual(
            self.candidate.interview_preferences,
            {
                "difficulty": "Easy",
                "interview_type": "Technical",
                "answer_mode": "Text"
            }
        )

    def test_invalid_update_preserves_state(self):

        original = self.candidate.to_dict()

        with self.assertRaises(ValueError):

            self.candidate.update_preferences(
                difficulty="Hard",
                answer_mode="Invalid"
            )

        self.assertEqual(
            self.candidate.to_dict(),
            original
        )

    def test_update_preferences(self):

      self.candidate.update_preferences(
        difficulty="hard",
        interview_type="HR",
        answer_mode="voice"
      )

      self.assertEqual(
        self.candidate.interview_preferences,
        {
            "difficulty": "Hard",
            "interview_type": "HR",
            "answer_mode": "Voice"
        }
      )

    # ------------------------------------
    # Serialization and representation
    # ------------------------------------

    def test_from_dict_round_trip(self):

        restored = CandidateProfile.from_dict(
            self.candidate.to_dict()
        )

        self.assertEqual(
            restored.to_dict(),
            self.candidate.to_dict()
        )

    def test_restored_object_is_independent(self):

        restored = CandidateProfile.from_dict(
            self.candidate.to_dict()
        )

        restored.add_skill("Git")

        self.assertIsNot(
            restored,
            self.candidate
        )

        self.assertNotIn(
            "Git",
            self.candidate.skills
        )

    def test_string_representation(self):

        self.assertEqual(
            str(self.candidate),
            "Alex | AI/ML Engineer | 3 skills"
        )


if __name__ == "__main__":

    unittest.main()
