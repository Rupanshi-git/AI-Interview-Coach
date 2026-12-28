# File Handling Fundamentals
# AI Interview Coach


file = open(
    "data/samples/sample_resume.txt",
    "r",
    encoding="utf-8"
)

resume_content = file.read()

print("----- Resume Content -----")

print(resume_content)

print("----- Resume Information -----")

print("Data Type:", type(resume_content))

print("Total Characters:", len(resume_content))

print("Total Words:", len(resume_content.split()))

file.close()

print("File Closed:", file.closed)


# Topic 2: File Modes and Operations

resume_path = "data/samples/sample_resume.txt"
report_path = "data/samples/sample_report.txt"


# 1. Reading individual lines

file = open(resume_path, "r", encoding="utf-8")

print("\n----- Reading Individual Lines -----")

print(file.readline().strip())
print(file.readline().strip())

file.close()


# 2. Reading all lines

file = open(resume_path, "r", encoding="utf-8")

lines = file.readlines()

print("\n----- Reading All Lines -----")

print("Total Lines:", len(lines))

file.close()


# 3. Creating an interview report

file = open(report_path, "w", encoding="utf-8")

report_lines = [
    "AI Interview Coach Report\n",
    "Candidate: Alex\n",
    "Technical Score: 90\n",
    "Communication Score: 80\n",
    "Overall Score: 85\n"
]

file.writelines(report_lines)

file.close()

print("\nReport created successfully")


# 4. Appending feedback

file = open(report_path, "a", encoding="utf-8")

file.write("Performance: Very Good\n")
file.write("Weak Topic: SQL\n")
file.write("Recommendation: Practice SQL queries\n")

file.close()


# 5. Reading the generated report

file = open(report_path, "r", encoding="utf-8")

print("\n----- Generated Report -----")

print(file.read())

file.close()


# 6. File pointer operations

file = open(resume_path, "r", encoding="utf-8")

print("\n----- File Pointer Operations -----")

print("Initial Position:", file.tell())

print("First Four Characters:", file.read(4))

print("Current Position:", file.tell())

file.seek(0)

print("Position After Reset:", file.tell())

print("First Line:", file.readline().strip())

file.close()


# 7. Reading in binary mode

file = open(resume_path, "rb")

binary_content = file.read()

print("\n----- Binary File Reading -----")

print("Data Type:", type(binary_content))

print("Total Bytes:", len(binary_content))

print("First 20 Bytes:", binary_content[:20])

file.close()

# Topic 3: Context Managers

resume_path = "data/samples/sample_resume.txt"

report_path = "data/samples/sample_report.txt"

cleaned_path = "data/samples/cleaned_resume.txt"


# 1. Automatic file closure

print("\n----- Context Manager -----")

with open(
    resume_path,
    "r",
    encoding="utf-8"
) as file:

    resume_content = file.read()

    print("Inside Block:", file.closed)


print("Outside Block:", file.closed)

print("Total Words:", len(resume_content.split()))


# 2. Generate an interview report

with open(
    report_path,
    "w",
    encoding="utf-8"
) as file:

    file.write("AI Interview Coach Report\n")
    file.write("Candidate: Alex\n")
    file.write("Technical Score: 90\n")
    file.write("Communication Score: 80\n")
    file.write("Overall Score: 85\n")


print("\nReport generated successfully")


# 3. Append interview feedback

with open(
    report_path,
    "a",
    encoding="utf-8"
) as file:

    file.write("Performance: Very Good\n")
    file.write("Weak Topic: SQL\n")


# 4. Read the complete report

with open(
    report_path,
    "r",
    encoding="utf-8"
) as file:

    report_content = file.read()


print("\n----- Interview Report -----")

print(report_content)


# 5. Work with multiple files

with (
    open(
        resume_path,
        "r",
        encoding="utf-8"
    ) as source,

    open(
        cleaned_path,
        "w",
        encoding="utf-8"
    ) as destination
):

    original_content = source.read()

    cleaned_lines = []

    for line in original_content.splitlines():

        line = line.strip()

        if line:
            cleaned_lines.append(line)

    cleaned_content = "\n".join(cleaned_lines)

    destination.write(cleaned_content)


print("\n----- Resume Cleaning -----")

print("Source Closed:", source.closed)

print("Destination Closed:", destination.closed)

print("Cleaned resume saved successfully")

print(cleaned_content)

# Topic 4: File Paths and pathlib

from pathlib import Path


# 1. Locate the project root dynamically

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"

SAMPLES_DIR = DATA_DIR / "samples"

resume_path = SAMPLES_DIR / "sample_resume.txt"


print("\n----- Project Paths -----")

print("Current Working Directory:", Path.cwd())

print("Project Root:", PROJECT_ROOT)

print("Samples Directory:", SAMPLES_DIR)

print("Resume Path:", resume_path)


# 2. Extract file information

print("\n----- File Information -----")

print("Filename:", resume_path.name)

print("Stem:", resume_path.stem)

print("Extension:", resume_path.suffix)

print("Parent Directory:", resume_path.parent)

print("File Exists:", resume_path.exists())

print("Is File:", resume_path.is_file())

print("Is Directory:", resume_path.is_dir())


# 3. Check file extension

ALLOWED_EXTENSIONS = {".txt", ".pdf"}

extension = resume_path.suffix.lower()

print("\n----- Extension Validation -----")

if extension in ALLOWED_EXTENSIONS:

    print("Supported File Extension:", extension)

else:

    print("Unsupported File Extension:", extension)


# 4. Check file size

MAX_FILE_SIZE = 5 * 1024 * 1024

print("\n----- File Size Validation -----")

if resume_path.is_file():

    size_bytes = resume_path.stat().st_size

    size_kib = size_bytes / 1024

    size_mib = size_bytes / (1024 ** 2)

    print("Size in Bytes:", size_bytes)

    print(f"Size in KiB: {size_kib:.2f}")

    print(f"Size in MiB: {size_mib:.4f}")

    if 0 < size_bytes <= MAX_FILE_SIZE:

        print("File Size Validation: Passed")

    else:

        print("File Size Validation: Failed")

else:

    print("Resume file not found")


# 5. Read text using pathlib

if resume_path.is_file():

    content = resume_path.read_text(
        encoding="utf-8"
    )

    print("\n----- Resume Content -----")

    print(content)


# 6. Create a generated reports directory

GENERATED_DIR = SAMPLES_DIR / "generated"

GENERATED_DIR.mkdir(
    parents=True,
    exist_ok=True
)

print("\nGenerated Directory:", GENERATED_DIR)


# 7. Generate a report using pathlib

report_path = GENERATED_DIR / "pathlib_report.txt"

report_content = (
    "AI Interview Coach Report\n"
    "Candidate: Alex\n"
    "Overall Score: 85\n"
    "Weak Topic: SQL\n"
)

report_path.write_text(
    report_content,
    encoding="utf-8"
)

print("\nReport generated successfully")

print(report_path.read_text(encoding="utf-8"))


# 8. List all sample files

print("\n----- Available Sample Files -----")

for item in SAMPLES_DIR.iterdir():

    if item.is_file():

        print("File:", item.name)

    elif item.is_dir():

        print("Directory:", item.name)


# 9. Recursively find all text files

print("\n----- All Text Files -----")

for file in SAMPLES_DIR.rglob("*.txt"):

    if file.is_file():

        print(file.relative_to(PROJECT_ROOT))

# Topic 5: Exception Handling

from pathlib import Path
import math


PROJECT_ROOT = Path(__file__).resolve().parents[1]

SAMPLES_DIR = PROJECT_ROOT / "data" / "samples"


# 1. Handle missing resume files

print("\n----- Safe Resume Reading -----")


def read_resume_safely(file_path: Path) -> str | None:
    """Read a text resume and handle common file errors."""

    try:

        content = file_path.read_text(
            encoding="utf-8"
        )

    except FileNotFoundError:

        print("Error: Resume file does not exist.")

        return None

    except PermissionError:

        print("Error: Permission denied.")

        return None

    except UnicodeDecodeError:

        print("Error: Unable to decode resume text.")

        return None

    except OSError:

        print("Error: Unable to access resume file.")

        return None

    else:

        print("Resume read successfully.")

        return content

    finally:

        print("Resume reading attempt completed.")


valid_resume = SAMPLES_DIR / "sample_resume.txt"

missing_resume = SAMPLES_DIR / "missing_resume.txt"


content = read_resume_safely(valid_resume)

if content is not None:

    print("Total Words:", len(content.split()))


read_resume_safely(missing_resume)


# 2. Validate interview scores

print("\n----- Score Validation -----")


def validate_score(score: float) -> None:
    """Ensure an interview score is between 0 and 100."""

    if not math.isfinite(score):

        raise ValueError("Score must be finite.")

    if not 0 <= score <= 100:

        raise ValueError(
            "Score must be between 0 and 100."
        )


sample_scores = ["85", "abc", "120", "-10", "75.5", "nan"]


for raw_score in sample_scores:

    try:

        score = float(raw_score)

        validate_score(score)

    except ValueError as error:

        print(f"{raw_score}: Invalid - {error}")

    else:

        print(f"{raw_score}: Valid score")


# 3. Safely calculate interview averages

print("\n----- Average Score Calculation -----")


def calculate_average(scores: list[float]) -> float:
    """Calculate the average of valid interview scores."""

    if not scores:

        raise ValueError("Score list cannot be empty.")

    for score in scores:

        validate_score(score)

    return sum(scores) / len(scores)


test_cases = [
    [90, 80, 70],
    [],
    [90, 120, 80]
]


for scores in test_cases:

    try:

        average = calculate_average(scores)

    except ValueError as error:

        print(f"{scores}: Error - {error}")

    else:

        print(f"{scores}: Average = {average:.2f}")


# 4. Handle missing candidate information

print("\n----- Candidate Information -----")


candidate = {
    "name": "Alex",
    "skills": ["Python", "SQL"]
}


try:

    target_role = candidate["target_role"]

except KeyError:

    print("Target role has not been provided.")

else:

    print("Target Role:", target_role)

finally:

    print("Candidate information check completed.")


print("\nException handling practice completed.")