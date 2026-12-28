
"""Reusable vocabulary for rule-based resume parsing."""

SECTION_ALIASES = {
    "summary": (
        "summary", "profile", "professional summary",
        "career objective", "objective", "about me",
    ),
    "skills": (
        "skills", "technical skills", "core competencies",
        "technical expertise", "technologies",
        "programming skills", "skills and tools",
    ),
    "education": (
        "education", "academic background",
        "academic qualifications", "qualifications",
        "educational qualifications", "academics",
    ),
    "projects": (
        "projects", "academic projects", "personal projects",
        "key projects", "technical projects",
        "selected projects",
    ),
    "experience": (
        "experience", "work experience",
        "professional experience", "internships",
        "internship experience", "employment history",
        "work history",
    ),
    "certifications": (
        "certifications", "certificates",
        "professional certifications",
        "courses and certifications",
    ),
    "achievements": (
        "achievements", "awards", "honors", "honours",
        "accomplishments", "awards and achievements",
    ),
    "languages": (
        "languages", "spoken languages",
        "language proficiency",
    ),
    "activities": (
        "activities", "extracurricular activities",
        "positions of responsibility",
        "leadership", "volunteering",
    ),
    "interests": (
        "interests", "hobbies", "hobbies and interests",
    ),
    "references": ("references",),
}


SKILL_ALIASES = {
    # Programming languages
    "Python": ("Python",),
    "Java": ("Java",),
    "C": ("C",),
    "C++": ("C++", "CPP"),
    "C#": ("C#", "C Sharp"),
    "JavaScript": ("JavaScript", "JS"),
    "TypeScript": ("TypeScript", "TS"),
    "R": ("R",),
    "Go": ("Go", "Golang"),
    "Rust": ("Rust",),
    "PHP": ("PHP",),
    "MATLAB": ("MATLAB",),
    "Kotlin": ("Kotlin",),
    "Swift": ("Swift",),

    # Artificial intelligence and machine learning
    "Artificial Intelligence": (
        "Artificial Intelligence", "AI",
    ),
    "Machine Learning": (
        "Machine Learning", "ML",
    ),
    "Deep Learning": (
        "Deep Learning", "DL",
    ),
    "Natural Language Processing": (
        "Natural Language Processing", "NLP",
    ),
    "Computer Vision": ("Computer Vision",),
    "Reinforcement Learning": (
        "Reinforcement Learning", "RL",
    ),
    "Generative AI": (
        "Generative AI", "GenAI",
    ),
    "Large Language Models": (
        "Large Language Models", "LLM", "LLMs",
    ),
    "Transformers": ("Transformers",),
    "BERT": ("BERT",),
    "Prompt Engineering": ("Prompt Engineering",),
    "RAG": (
        "RAG", "Retrieval Augmented Generation",
        "Retrieval-Augmented Generation",
    ),
    "Fine-tuning": (
        "Fine-tuning",
        "Fine tuning",
        "Finetuning",
        "Fine-tuned",
        "Fine tuned",
        "Finetuned",
        "Fine-tune",
        "Fine tune",
        "Finetune",
    ),
    "LoRA": ("LoRA",),
    "QLoRA": ("QLoRA",),

    # ML and data science libraries
    "NumPy": ("NumPy",),
    "Pandas": ("Pandas",),
    "scikit-learn": ("scikit-learn", "sklearn"),
    "TensorFlow": ("TensorFlow",),
    "PyTorch": ("PyTorch",),
    "Keras": ("Keras",),
    "OpenCV": ("OpenCV",),
    "MediaPipe": ("MediaPipe",),
    "NLTK": ("NLTK",),
    "spaCy": ("spaCy",),
    "Hugging Face": ("Hugging Face", "HuggingFace"),
    "Sentence Transformers": (
        "Sentence Transformers",
        "sentence-transformers",
    ),
    "LangChain": ("LangChain",),
    "Matplotlib": ("Matplotlib",),
    "Seaborn": ("Seaborn",),
    "Plotly": ("Plotly",),
    "XGBoost": ("XGBoost",),

    # Web development
    "HTML": ("HTML", "HTML5"),
    "CSS": ("CSS", "CSS3"),
    "React": ("React", "React.js", "ReactJS"),
    "Angular": ("Angular",),
    "Vue.js": ("Vue.js", "VueJS"),
    "Node.js": ("Node.js", "NodeJS"),
    "Express.js": ("Express.js", "ExpressJS"),
    "Django": ("Django",),
    "Flask": ("Flask",),
    "FastAPI": ("FastAPI",),
    "Streamlit": ("Streamlit",),
    "REST API": (
        "REST API", "REST APIs",
        "RESTful API", "RESTful APIs",
    ),
    ".NET": (".NET", "DotNet"),

    # Databases
    "SQL": ("SQL",),
    "MySQL": ("MySQL",),
    "PostgreSQL": ("PostgreSQL", "Postgres"),
    "MongoDB": ("MongoDB",),
    "SQLite": ("SQLite",),
    "Redis": ("Redis",),
    "SQLAlchemy": ("SQLAlchemy",),
    "pgvector": ("pgvector",),
    "NoSQL": ("NoSQL",),

    # Development tools
    "Git": ("Git",),
    "GitHub": ("GitHub",),
    "GitHub Actions": ("GitHub Actions",),
    "Docker": ("Docker",),
    "Kubernetes": ("Kubernetes",),
    "Linux": ("Linux",),
    "AWS": ("AWS", "Amazon Web Services"),
    "Azure": ("Azure", "Microsoft Azure"),
    "Google Cloud": ("Google Cloud", "GCP"),
    "Postman": ("Postman",),
    "CI/CD": ("CI/CD", "CICD"),

    # Computer science fundamentals
    "Data Structures and Algorithms": (
        "Data Structures and Algorithms",
        "Data Structures", "DSA",
    ),
    "Object-Oriented Programming": (
        "Object-Oriented Programming",
        "Object Oriented Programming",
        "OOP", "OOPS",
    ),
    "Database Management Systems": (
        "Database Management Systems", "DBMS",
    ),
    "Operating Systems": (
        "Operating Systems", "Operating System",
    ),
    "Computer Networks": (
        "Computer Networks", "Computer Networking",
    ),
}


AMBIGUOUS_SKILLS = frozenset({
    "C", "R", "Go",
})


DEGREE_PATTERNS = {
    "B.Tech": (
        r"\bB\.?\s*Tech\b\.?"
        r"|\bBachelor of Technology\b"
    ),
    "M.Tech": (
        r"\bM\.?\s*Tech\b\.?"
        r"|\bMaster of Technology\b"
    ),
    "B.E.": (
        r"\bB\.?\s*E\b\.?"
        r"|\bBachelor of Engineering\b"
    ),
    "B.Sc": (
        r"\bB\.?\s*Sc\b\.?"
        r"|\bBachelor of Science\b"
    ),
    "M.Sc": (
        r"\bM\.?\s*Sc\b\.?"
        r"|\bMaster of Science\b"
    ),
    "BCA": (
        r"\bBCA\b"
        r"|\bBachelor of Computer Applications\b"
    ),
    "MCA": (
        r"\bMCA\b"
        r"|\bMaster of Computer Applications\b"
    ),
    "MBA": (
        r"\bMBA\b"
        r"|\bMaster of Business Administration\b"
    ),
    "Ph.D.": (
        r"\bPh\.?\s*D\b\.?"
        r"|\bDoctor of Philosophy\b"
    ),
}
