
"""
Day 4 - Object-Oriented Programming

Topic 1: Classes and Objects
"""


# ----------------------------------------
# 1. Creating a class
# ----------------------------------------

class Candidate:

    def display_profile(self):

        print("Name:", self.name)

        print("Target Role:", self.target_role)

        print("Skills:", ", ".join(self.skills))


    def add_skill(self, skill):

        if skill not in self.skills:

            self.skills.append(skill)

            print(f"{skill} added successfully.")

        else:

            print(f"{skill} already exists.")


    def count_skills(self):

        return len(self.skills)


# ----------------------------------------
# 2. Creating objects
# ----------------------------------------

candidate1 = Candidate()

candidate2 = Candidate()


# ----------------------------------------
# 3. Assigning instance attributes
# ----------------------------------------

candidate1.name = "Alex"

candidate1.target_role = "AI/ML Engineer"

candidate1.skills = [
    "Python",
    "Machine Learning",
    "NLP"
]


candidate2.name = "Sam"

candidate2.target_role = "Data Analyst"

candidate2.skills = [
    "SQL",
    "Excel",
    "Python"
]


# ----------------------------------------
# 4. Calling methods
# ----------------------------------------

print("----- Candidate 1 -----")

candidate1.display_profile()


print("\n----- Candidate 2 -----")

candidate2.display_profile()


# ----------------------------------------
# 5. Modifying an object
# ----------------------------------------

print("\n----- Adding Skills -----")

candidate1.add_skill("Git")

candidate1.add_skill("Python")


# ----------------------------------------
# 6. Returning values from methods
# ----------------------------------------

print("\nCandidate 1 Skill Count:")

print(candidate1.count_skills())


print("\nCandidate 2 Skill Count:")

print(candidate2.count_skills())


# ----------------------------------------
# 7. Checking object identity
# ----------------------------------------

print("\n----- Object Information -----")

print("Object Type:", type(candidate1))

print("Same Object:", candidate1 is candidate2)

print(
    "Same Class:",
    type(candidate1) is type(candidate2)
)


# ----------------------------------------
# 8. Display updated profiles
# ----------------------------------------

print("\n----- Updated Candidate 1 -----")

candidate1.display_profile()


print("\n----- Unchanged Candidate 2 -----")

candidate2.display_profile()



# ----------------------------------------
# Topic 2: Constructors, Attributes
# and Methods
# ----------------------------------------


class CandidateProfile:
    """Practice class representing a candidate profile."""

    # Class attributes

    platform_name = "AI Interview Coach"

    allowed_difficulties = (
        "Easy",
        "Medium",
        "Hard"
    )

    # Constructor

    def __init__(
        self,
        name: str,
        target_role: str,
        skills: list[str] | None = None,
        experience_years: float = 0,
        difficulty: str = "Medium"
    ):

        self.name = name.strip()

        self.target_role = target_role.strip()

        self.skills = (
            list(skills)
            if skills is not None
            else []
        )

        self.experience_years = experience_years

        self.difficulty = difficulty.strip().title()

        if not self.is_valid_difficulty(self.difficulty):

            raise ValueError("Invalid interview difficulty.")

    # Instance methods

    def add_skill(self, skill: str) -> bool:
        """Add a non-empty, unique skill."""

        skill = skill.strip()

        existing_skills = {
            item.casefold()
            for item in self.skills
        }

        if not skill or skill.casefold() in existing_skills:

            return False

        self.skills.append(skill)

        return True

    def count_skills(self) -> int:
        """Return the number of candidate skills."""

        return len(self.skills)

    def update_difficulty(self, difficulty: str) -> None:
        """Update the interview difficulty."""

        difficulty = difficulty.strip().title()

        if not self.is_valid_difficulty(difficulty):

            raise ValueError("Invalid interview difficulty.")

        self.difficulty = difficulty

    def to_dict(self) -> dict:
        """Convert the candidate object into a dictionary."""

        return {
            "name": self.name,
            "target_role": self.target_role,
            "skills": self.skills.copy(),
            "experience_years": self.experience_years,
            "difficulty": self.difficulty
        }

    # Class method

    @classmethod
    def from_dict(cls, data: dict):
        """Create a candidate object from a dictionary."""

        return cls(
            name=data["name"],
            target_role=data["target_role"],
            skills=data.get("skills"),
            experience_years=data.get(
                "experience_years", 0
            ),
            difficulty=data.get(
                "difficulty", "Medium"
            )
        )

    # Static method

    @staticmethod
    def is_valid_difficulty(difficulty: str) -> bool:
        """Check whether an interview difficulty is valid."""

        return difficulty in CandidateProfile.allowed_difficulties

    # Special methods

    def __str__(self) -> str:

        return f"{self.name} - {self.target_role}"

    def __repr__(self) -> str:

        return (
            f"CandidateProfile("
            f"target_role={self.target_role!r}, "
            f"skill_count={self.count_skills()})"
        )


# ----------------------------------------
# Testing the class
# ----------------------------------------

print("\n----- Topic 2: Constructors -----")

profile1 = CandidateProfile(
    name="Alex",
    target_role="AI/ML Engineer",
    skills=["Python", "NLP", "SQL"]
)

profile2 = CandidateProfile(
    name="Sam",
    target_role="Data Analyst"
)


# Test instance methods

print("\n----- Instance Methods -----")

print("Git added:", profile1.add_skill("Git"))

print("Duplicate added:", profile1.add_skill("python"))

print("Skill Count:", profile1.count_skills())

profile1.update_difficulty("hard")

print("Difficulty:", profile1.difficulty)


# Test independent skill lists

print("\n----- Independent Objects -----")

print("Candidate 1 Skills:", profile1.skills)

print("Candidate 2 Skills:", profile2.skills)


# Test static method

print("\n----- Static Method -----")

print(
    "Hard is valid:",
    CandidateProfile.is_valid_difficulty("Hard")
)

print(
    "Expert is valid:",
    CandidateProfile.is_valid_difficulty("Expert")
)


# Test class method

print("\n----- Class Method -----")

profile_data = {
    "name": "Taylor",
    "target_role": "Software Engineer",
    "skills": ["Java", "DSA"],
    "experience_years": 1,
    "difficulty": "Medium"
}

profile3 = CandidateProfile.from_dict(profile_data)

print(profile3)


# Convert object to dictionary

print("\n----- Object to Dictionary -----")

from pprint import pprint

pprint(profile3.to_dict(), sort_dicts=False)


# Test special methods

print("\n----- Special Methods -----")

print(str(profile1))

print(repr(profile1))


# Test validation

print("\n----- Invalid Difficulty -----")

try:

    profile1.update_difficulty("Expert")

except ValueError as error:

    print("Validation Error:", error)


# Verify original difficulty remains unchanged

print("Current Difficulty:", profile1.difficulty)


# ----------------------------------------
# Topic 4: Inheritance and Polymorphism
# ----------------------------------------

from abc import ABC, abstractmethod


# ----------------------------------------
# 1. Abstract parent class
# ----------------------------------------

class BaseEvaluator(ABC):
    """Common interface for evaluation strategies."""

    def __init__(self, evaluator_name: str):

        self.evaluator_name = evaluator_name

    def _normalize(self, text: str) -> str:
        """Normalize capitalization and whitespace."""

        return " ".join(text.casefold().split())

    def _tokenize(self, text: str) -> set[str]:
        """Return unique normalized words."""

        return set(self._normalize(text).split())

    @abstractmethod
    def evaluate(
        self,
        answer: str,
        reference_answer: str
    ) -> float:

        pass

    def __str__(self) -> str:

        return self.evaluator_name


# ----------------------------------------
# 2. Keyword overlap evaluator
# ----------------------------------------

class KeywordOverlapEvaluator(BaseEvaluator):

    def __init__(self):

        super().__init__("Keyword Overlap")

    def evaluate(
        self,
        answer: str,
        reference_answer: str
    ) -> float:

        answer_words = self._tokenize(answer)

        reference_words = self._tokenize(
            reference_answer
        )

        if not reference_words:
            return 0.0

        matched_words = (
            answer_words & reference_words
        )

        return (
            len(matched_words)
            / len(reference_words)
        ) * 100


# ----------------------------------------
# 3. Jaccard similarity evaluator
# ----------------------------------------

class JaccardEvaluator(BaseEvaluator):

    def __init__(self):

        super().__init__("Jaccard Similarity")

    def evaluate(
        self,
        answer: str,
        reference_answer: str
    ) -> float:

        answer_words = self._tokenize(answer)

        reference_words = self._tokenize(
            reference_answer
        )

        intersection = (
            answer_words & reference_words
        )

        union = (
            answer_words | reference_words
        )

        if not union:
            return 0.0

        return (
            len(intersection)
            / len(union)
        ) * 100


# ----------------------------------------
# 4. Exact match evaluator
# ----------------------------------------

class ExactMatchEvaluator(BaseEvaluator):

    def __init__(self):

        super().__init__("Exact Match")

    def evaluate(
        self,
        answer: str,
        reference_answer: str
    ) -> float:

        normalized_answer = self._normalize(
            answer
        )

        normalized_reference = self._normalize(
            reference_answer
        )

        if not normalized_reference:
            return 0.0

        if normalized_answer == normalized_reference:
            return 100.0

        return 0.0


# ----------------------------------------
# 5. Composition
# ----------------------------------------

class PracticeInterviewSession:
    """Interview session containing an evaluator."""

    def __init__(
        self,
        session_id: str,
        evaluator: BaseEvaluator
    ):

        self.session_id = session_id

        self.evaluator = evaluator

    def change_evaluator(
        self,
        evaluator: BaseEvaluator
    ) -> None:

        self.evaluator = evaluator

    def evaluate_answer(
        self,
        answer: str,
        reference_answer: str
    ) -> dict:

        score = self.evaluator.evaluate(
            answer,
            reference_answer
        )

        return {
            "session_id": self.session_id,
            "evaluator": str(self.evaluator),
            "score": round(score, 2)
        }


# ----------------------------------------
# 6. Polymorphism
# ----------------------------------------

def compare_evaluators(
    evaluators: list[BaseEvaluator],
    answer: str,
    reference_answer: str
) -> None:

    for evaluator in evaluators:

        score = evaluator.evaluate(
            answer,
            reference_answer
        )

        print(f"{evaluator}: {score:.2f}%")


# ----------------------------------------
# 7. Demonstrations
# ----------------------------------------

print("\n----- Topic 4: Inheritance -----")

evaluators = [
    KeywordOverlapEvaluator(),
    JaccardEvaluator(),
    ExactMatchEvaluator()
]

reference_answer = (
    "Python supports classes and objects"
)

candidate_answer = (
    "Python supports classes"
)


print("\n----- Partial Answer -----")

compare_evaluators(
    evaluators,
    candidate_answer,
    reference_answer
)


print("\n----- Exact Answer -----")

compare_evaluators(
    evaluators,
    reference_answer,
    reference_answer
)


print("\n----- Answer With Extra Words -----")

compare_evaluators(
    evaluators,
    reference_answer + " unrelated random words",
    reference_answer
)


print("\n----- Empty Answer -----")

compare_evaluators(
    evaluators,
    "",
    reference_answer
)


# ----------------------------------------
# 8. Composition demonstration
# ----------------------------------------

print("\n----- Interview Session -----")

session = PracticeInterviewSession(
    session_id="INT001",
    evaluator=KeywordOverlapEvaluator()
)

print(
    session.evaluate_answer(
        candidate_answer,
        reference_answer
    )
)


print("\n----- Changing Evaluator -----")

session.change_evaluator(
    JaccardEvaluator()
)

print(
    session.evaluate_answer(
        candidate_answer,
        reference_answer
    )
)


# ----------------------------------------
# 9. Object relationships
# ----------------------------------------

print("\n----- Object Relationships -----")

print(
    "Is instance of BaseEvaluator:",
    isinstance(
        evaluators[0],
        BaseEvaluator
    )
)

print(
    "Is subclass of BaseEvaluator:",
    issubclass(
        KeywordOverlapEvaluator,
        BaseEvaluator
    )
)


# ----------------------------------------
# 10. Method Resolution Order
# ----------------------------------------

print("\n----- Method Resolution Order -----")

print([
    cls.__name__
    for cls in KeywordOverlapEvaluator.mro()
])
