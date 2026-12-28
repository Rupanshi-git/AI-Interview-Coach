# Candidate skills

skills = ["Python", "Machine Learning", "NLP"]

skills.append("SQL")
skills.extend(["Git", "Deep Learning"])

print("Technical Skills:", skills)
print("Total Skills:", len(skills))

# Candidate projects

projects = [
    "Sign Language Translator",
    "Climate Stance Detection",
    "AI Interview Coach"
]

print("Candidate Projects:", projects)
print("Total Projects:", len(projects))

# Interview configuration

difficulty_levels = ("Easy", "Medium", "Hard")
interview_types = ("Technical", "HR", "Resume-Based")
answer_modes = ("Text", "Voice")

print("Available Difficulty Levels:", difficulty_levels)
print("Available Interview Types:", interview_types)
print("Available Answer Modes:", answer_modes)

# Dynamic skill input

raw_skills = input("Enter your technical skills: ")

candidate_skills = raw_skills.split(",")

candidate_skills = [
    skill.strip() for skill in candidate_skills
    if skill.strip()
]

print("Processed Skills:", candidate_skills)
print("Total Skills:", len(candidate_skills))

# dictionaries

# Candidate profile using dictionaries

candidate = {
    "personal_information": {
        "name": "Alex",
        "email": "alex@example.com"
    },

    "education": {
        "degree": "B.Tech CSE",
        "specialization": "AI/ML",
        "cgpa": 8.5
    },

    "skills": [
        "Python",
        "Machine Learning",
        "NLP"
    ],

    "projects": [
        {
            "title": "Sign Language Translator",
            "technologies": ["Python", "MediaPipe"]
        },
        {
            "title": "Climate Stance Detection",
            "technologies": ["NLP", "Transformers"]
        }
    ],

    "interview_preferences": {
        "target_role": "AI/ML Engineer",
        "difficulty": "Medium",
        "interview_type": "Technical"
    }
}

# Access candidate information

print("Name:", candidate["personal_information"]["name"])
print("CGPA:", candidate["education"]["cgpa"])
print("Skills:", candidate["skills"])

# Access optional information

print(
    "Phone:",
    candidate["personal_information"].get(
        "phone", "Not provided"
    )
)

# Update candidate information

candidate["skills"].append("SQL")

candidate["interview_preferences"]["difficulty"] = "Hard"

# Add new information

candidate["experience_years"] = 0

# Access project information

print("First Project:", candidate["projects"][0]["title"])

# Display updated information

print("Updated Skills:", candidate["skills"])

print(
    "Difficulty:",
    candidate["interview_preferences"]["difficulty"]
)

print("Experience:", candidate["experience_years"])

print("Complete Profile:", candidate)

# conditional
# Conditional statements and candidate validation

candidate = {
    "name": "Alex",
    "skills": ["Python", "Machine Learning", "NLP"],
    "cgpa": 8.5,
    "target_role": "AI/ML Engineer",
    "difficulty": "Medium"
}

valid_difficulties = ("Easy", "Medium", "Hard")

# Validate candidate profile

if not candidate["name"].strip():
    print("Error: Candidate name is required")

elif not candidate["skills"]:
    print("Error: Technical skills are required")

elif not 0 <= candidate["cgpa"] <= 10:
    print("Error: Invalid CGPA")

elif candidate["difficulty"] not in valid_difficulties:
    print("Error: Invalid difficulty")

else:
    print("Candidate profile validated successfully")

# Identify interview topics

if "Python" in candidate["skills"]:
    print("Include Python questions")

if "Machine Learning" in candidate["skills"]:
    print("Include Machine Learning questions")

if "NLP" in candidate["skills"]:
    print("Include NLP questions")

# Classify interview performance

score = 82

if score >= 90:
    performance = "Excellent"
elif score >= 80:
    performance = "Very Good"
elif score >= 70:
    performance = "Good"
elif score >= 60:
    performance = "Average"
else:
    performance = "Needs Improvement"

print("Interview Score:", score)
print("Performance:", performance)

# loops
# Loops and candidate data processing

raw_skills = [
    " Python ",
    "SQL",
    "",
    "NLP",
    "Python",
    "Machine Learning",
    "  "
]

# Step 1: Clean skills

cleaned_skills = []

for skill in raw_skills:

    skill = skill.strip()

    if not skill:
        continue

    if skill not in cleaned_skills:
        cleaned_skills.append(skill)

print("Cleaned Skills:", cleaned_skills)

# Step 2: Display skills with numbering

for number, skill in enumerate(cleaned_skills, start=1):
    print(f"{number}. {skill}")

# Step 3: Process topic-wise interview scores

topic_scores = {
    "Python": 85,
    "SQL": 65,
    "NLP": 90,
    "Machine Learning": 55
}

weak_topics = []
strong_topics = []
total_score = 0

for topic, score in topic_scores.items():

    total_score += score

    if score < 70:
        weak_topics.append(topic)
    else:
        strong_topics.append(topic)

# Step 4: Calculate average score

average_score = total_score / len(topic_scores)

# Step 5: Display performance report

print("Strong Topics:", strong_topics)
print("Weak Topics:", weak_topics)
print("Average Score:", average_score)

# Step 6: Generate practice question placeholders

for topic in weak_topics:

    for number in range(1, 4):

        print(f"{topic} - Practice Question {number}")
