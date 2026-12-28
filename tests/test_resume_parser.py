
"""Unit tests for rule-based resume parsing."""

import unittest

from backend.exceptions import EmptyResumeTextError

from backend.services.resume_parser import (
    ResumeParser,
    unique_values,
    detect_sections,
    extract_name,
    extract_contact_information,
    extract_skills,
    extract_education,
    extract_projects,
    extract_experience,
)


SAMPLE_RESUME = """
Name: Alex Morgan
alex@example.com

EDUCATION
B.Tech in Computer Science and Engineering
Specialization: Artificial Intelligence and Machine Learning
CGPA: 8.75/10
Expected Graduation: 2028

TECHNICAL SKILLS
Python, Machine Learning, NLP, SQL, Git, PyTorch

PROJECTS
1. Sign Language Translator
Developed a real-time gesture recognition system.
Technologies: Python, MediaPipe, scikit-learn

2. Climate Stance Detection
Fine-tuned multilingual transformer models.
Technologies: Python, PyTorch, NLP

EXPERIENCE
Fresher
"""


class TestResumeParser(unittest.TestCase):

    def setUp(self):
        self.parser = ResumeParser()

    # --------------------------------------------------
    # Utility and section detection tests
    # --------------------------------------------------

    def test_unique_values(self):
        result = unique_values([
            "Python",
            "python",
            " SQL ",
            "",
            "Git",
        ])

        self.assertEqual(
            result,
            ["Python", "SQL", "Git"],
        )

    def test_detect_standard_sections(self):
        sections = detect_sections(
            "Alex Morgan\n"
            "SKILLS\nPython\n"
            "EDUCATION\nB.Tech\n"
            "EXPERIENCE\nFresher"
        )

        self.assertEqual(
            sections["header"],
            ["Alex Morgan"],
        )

        self.assertEqual(
            sections["skills"],
            ["Python"],
        )

        self.assertEqual(
            sections["education"],
            ["B.Tech"],
        )

        self.assertEqual(
            sections["experience"],
            ["Fresher"],
        )

    def test_inline_section_content(self):
        sections = detect_sections(
            "Skills: Python, SQL\n"
            "Experience: 2 years"
        )

        self.assertEqual(
            sections["skills"],
            ["Python, SQL"],
        )

        self.assertEqual(
            sections["experience"],
            ["2 years"],
        )

    def test_section_aliases(self):
        sections = detect_sections(
            "Technical Skills\nPython\n"
            "Academic Background\nB.Tech\n"
            "Internships\nSoftware Intern"
        )

        self.assertIn("skills", sections)
        self.assertIn("education", sections)
        self.assertIn("experience", sections)

    # --------------------------------------------------
    # Candidate name tests
    # --------------------------------------------------

    def test_explicit_candidate_name(self):
        result = extract_name([
            "Name: Alex Morgan",
            "AI/ML Engineer",
        ])

        self.assertEqual(result, "Alex Morgan")

    def test_heuristic_candidate_name(self):
        result = extract_name([
            "RESUME",
            "Alex Morgan",
            "Software Engineer",
        ])

        self.assertEqual(result, "Alex Morgan")

    def test_missing_candidate_name(self):
        result = extract_name([
            "RESUME",
            "Software Engineer",
            "alex@example.com",
        ])

        self.assertIsNone(result)

    # --------------------------------------------------
    # Contact information tests
    # --------------------------------------------------

    def test_email_extraction(self):
        result = extract_contact_information(
            "Contact: alex@example.com"
        )

        self.assertEqual(
            result["email"],
            "alex@example.com",
        )

    def test_phone_extraction(self):
        result = extract_contact_information(
            "Phone: +91 9876543210"
        )

        self.assertEqual(
            result["phone"],
            "+91 9876543210",
        )

    def test_social_links_extraction(self):
        result = extract_contact_information(
            "https://github.com/example\n"
            "https://www.linkedin.com/in/example"
        )

        self.assertEqual(
            result["github"],
            ["https://github.com/example"],
        )

        self.assertEqual(
            result["linkedin"],
            ["https://www.linkedin.com/in/example"],
        )

    # --------------------------------------------------
    # Technical skill tests
    # --------------------------------------------------

    def test_skill_canonicalization(self):
        skills, _ = extract_skills({
            "skills": [
                "NLP, sklearn, Postgres, JS"
            ]
        })

        expected = {
            "Natural Language Processing",
            "scikit-learn",
            "PostgreSQL",
            "JavaScript",
        }

        self.assertEqual(set(skills), expected)

    def test_duplicate_skill_removal(self):
        skills, _ = extract_skills({
            "skills": [
                "Python, python, PYTHON"
            ]
        })

        self.assertEqual(skills, ["Python"])

    def test_skill_word_boundaries(self):
        skills, _ = extract_skills({
            "skills": ["JavaScript, C++, C#"]
        })

        self.assertIn("JavaScript", skills)
        self.assertIn("C++", skills)
        self.assertIn("C#", skills)

        self.assertNotIn("Java", skills)
        self.assertNotIn("C", skills)

    def test_ambiguous_skill_filtering(self):
        skills, _ = extract_skills({
            "projects": [
                "Go to the next step using Python."
            ]
        })

        self.assertIn("Python", skills)
        self.assertNotIn("Go", skills)

    def test_skill_evidence(self):
        skills, evidence = extract_skills({
            "skills": ["Python, SQL"],
            "projects": ["Developed using Python"],
        })

        self.assertIn("Python", skills)

        self.assertEqual(
            evidence["Python"],
            ["skills", "projects"],
        )

        self.assertEqual(
            evidence["SQL"],
            ["skills"],
        )

    def test_fine_tuning_variations(self):
        for variation in [
            "Fine-tuned",
            "Fine tuning",
            "Finetune",
            "Fine-tuning",
        ]:
            with self.subTest(variation=variation):

                skills, _ = extract_skills({
                    "projects": [variation]
                })

                self.assertIn(
                    "Fine-tuning",
                    skills,
                )

    def test_transformer_variations(self):
        for variation in [
            "Transformer",
            "Transformers",
        ]:
            with self.subTest(variation=variation):

                skills, _ = extract_skills({
                    "projects": [variation]
                })

                self.assertIn(
                    "Transformers",
                    skills,
                )

    # --------------------------------------------------
    # Education tests
    # --------------------------------------------------

    def test_degree_normalization(self):
        for degree in [
            "BTech",
            "B.Tech",
            "Bachelor of Technology",
        ]:
            with self.subTest(degree=degree):

                result = extract_education(
                    [degree]
                )

                self.assertEqual(
                    result["degree"],
                    "B.Tech",
                )

    def test_education_details(self):
        result = extract_education([
            "B.Tech",
            "Specialization: AI and ML",
            "CGPA: 8.75/10",
            "Expected Graduation: 2028",
        ])

        self.assertEqual(
            result["degree"],
            "B.Tech",
        )

        self.assertEqual(
            result["specialization"],
            "AI and ML",
        )

        self.assertEqual(result["cgpa"], 8.75)

        self.assertEqual(
            result["cgpa_scale"],
            10.0,
        )

        self.assertEqual(
            result["graduation_year"],
            2028,
        )

    # --------------------------------------------------
    # Project extraction tests
    # --------------------------------------------------

    def test_single_project_extraction(self):
        projects = extract_projects([
            "Project: Text Classification",
            "Description: Built an NLP model.",
            "Technologies: Python, PyTorch",
        ])

        self.assertEqual(len(projects), 1)

        self.assertEqual(
            projects[0]["title"],
            "Text Classification",
        )

        self.assertIn(
            "Python",
            projects[0]["technologies"],
        )

        self.assertIn(
            "PyTorch",
            projects[0]["technologies"],
        )

    def test_project_technologies_regression(self):
        """Prevent technology labels from ending projects."""

        result = self.parser.parse(SAMPLE_RESUME)

        projects = result["projects"]

        self.assertEqual(len(projects), 2)

        self.assertEqual(
            projects[0]["title"],
            "Sign Language Translator",
        )

        self.assertEqual(
            projects[1]["title"],
            "Climate Stance Detection",
        )

        self.assertEqual(
            set(projects[0]["technologies"]),
            {
                "Python",
                "MediaPipe",
                "scikit-learn",
            },
        )

        self.assertEqual(
            set(projects[1]["technologies"]),
            {
                "Python",
                "Natural Language Processing",
                "Transformers",
                "Fine-tuning",
                "PyTorch",
            },
        )

    # --------------------------------------------------
    # Experience tests
    # --------------------------------------------------

    def test_explicit_experience(self):
        result = extract_experience([
            "2.5 years of professional experience"
        ])

        self.assertEqual(
            result["experience_years"],
            2.5,
        )

    def test_fresher_experience(self):
        result = extract_experience(["Fresher"])

        self.assertEqual(
            result["experience_years"],
            0.0,
        )

    # --------------------------------------------------
    # Complete parser tests
    # --------------------------------------------------

    def test_empty_resume_text(self):
        for text in ["", " ", "\n\t"]:
            with self.subTest(text=text):

                with self.assertRaises(
                    EmptyResumeTextError
                ):
                    self.parser.parse(text)

    def test_complete_resume_parsing(self):
        result = self.parser.parse(SAMPLE_RESUME)

        self.assertEqual(
            result["name"],
            "Alex Morgan",
        )

        self.assertEqual(
            result["contact"]["email"],
            "alex@example.com",
        )

        self.assertEqual(
            result["education"]["degree"],
            "B.Tech",
        )

        self.assertEqual(
            result["education"]["cgpa"],
            8.75,
        )

        self.assertEqual(
            len(result["skills"]),
            11,
        )

        self.assertEqual(
            len(result["projects"]),
            2,
        )

        self.assertEqual(
            result["experience"]["experience_years"],
            0.0,
        )

        self.assertEqual(
            result["warnings"],
            [],
        )


if __name__ == "__main__":
    unittest.main()
