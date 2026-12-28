
"""Rule-based extraction of structured resume information."""

import re
from urllib.parse import urlparse

from backend.exceptions import EmptyResumeTextError

from backend.resources.resume_vocabulary import (
    SECTION_ALIASES,
    SKILL_ALIASES,
    AMBIGUOUS_SKILLS,
    DEGREE_PATTERNS,
)

from backend.services.pdf_extractor import normalize_pdf_text


# ==========================================================
# REGULAR EXPRESSION PATTERNS
# ==========================================================

EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9._%+-]+"
    r"@[A-Za-z0-9.-]+"
    r"\.[A-Za-z]{2,}"
)

PHONE_PATTERN = re.compile(
    r"(?<!\w)"
    r"(?:\+91[ -]?)?"
    r"[6-9]\d{4}[ -]?\d{5}"
    r"(?!\w)"
)

URL_PATTERN = re.compile(
    r"(?:https?://|www\.|"
    r"(?:github\.com|linkedin\.com)/)"
    r"[^\s<>\"']+",
    flags=re.IGNORECASE,
)


# ==========================================================
# SECTION AND PROJECT CONFIGURATION
# ==========================================================

HEADING_LOOKUP = {
    alias.casefold(): section
    for section, aliases in SECTION_ALIASES.items()
    for alias in aliases
}

DESCRIPTION_VERBS = frozenset({
    "developed",
    "built",
    "created",
    "designed",
    "implemented",
    "trained",
    "used",
    "worked",
    "achieved",
    "integrated",
    "deployed",
    "improved",
    "performed",
    "fine-tuned",
})

PROJECT_FIELD_LABELS = frozenset({
    "technologies",
    "technology",
    "tech stack",
    "tools",
    "skills",
    "description",
    "project",
    "project title",
    "title",
})


# ==========================================================
# UTILITY FUNCTIONS
# ==========================================================

def unique_values(values: list[str]) -> list[str]:
    """Remove duplicates while preserving original order."""

    result = []
    seen = set()

    for value in values:

        value = value.strip()
        key = value.casefold()

        if value and key not in seen:

            result.append(value)
            seen.add(key)

    return result


# ==========================================================
# SECTION DETECTION
# ==========================================================

def detect_sections(text: str) -> dict:
    """Group resume lines under standardized sections."""

    sections = {"header": []}
    current_section = "header"

    for raw_line in text.splitlines():

        line = raw_line.strip()

        if not line:
            continue

        heading, separator, content = line.partition(":")

        normalized_heading = heading.strip().casefold()

        # IMPORTANT FIX:
        # Preserve project-specific fields inside the
        # projects section instead of switching sections.

        if (
            current_section == "projects"
            and separator
            and normalized_heading in PROJECT_FIELD_LABELS
            and content.strip()
        ):

            sections[current_section].append(line)
            continue

        detected_section = HEADING_LOOKUP.get(
            normalized_heading
        )

        if detected_section:

            current_section = detected_section

            sections.setdefault(
                current_section,
                []
            )

            if separator and content.strip():

                sections[current_section].append(
                    content.strip()
                )

        else:

            sections[current_section].append(line)

    return sections


# ==========================================================
# CONTACT INFORMATION EXTRACTION
# ==========================================================

def extract_contact_information(text: str) -> dict:
    """Extract common email, phone and website formats."""

    emails = unique_values(
        EMAIL_PATTERN.findall(text)
    )

    phone_numbers = unique_values(
        PHONE_PATTERN.findall(text)
    )

    urls = []

    for match in URL_PATTERN.finditer(text):

        url = match.group().rstrip(".,;:!?)]}")

        if not url.lower().startswith(
            ("http://", "https://")
        ):

            url = "https://" + url

        if url not in urls:

            urls.append(url)

    github_links = []
    linkedin_links = []
    other_links = []

    for url in urls:

        try:

            hostname = (
                urlparse(url).hostname or ""
            ).lower()

        except ValueError:

            other_links.append(url)
            continue

        if (
            hostname == "github.com"
            or hostname.endswith(".github.com")
        ):

            github_links.append(url)

        elif (
            hostname == "linkedin.com"
            or hostname.endswith(".linkedin.com")
        ):

            linkedin_links.append(url)

        else:

            other_links.append(url)

    return {
        "email": emails[0] if emails else None,

        "emails": emails,

        "phone": (
            phone_numbers[0]
            if phone_numbers
            else None
        ),

        "phone_numbers": phone_numbers,

        "github": github_links,

        "linkedin": linkedin_links,

        "other_links": other_links,
    }


# ==========================================================
# CANDIDATE NAME EXTRACTION
# ==========================================================

def extract_name(header_lines: list[str]) -> str | None:
    """Estimate candidate name from the resume header."""

    ignored_headings = {
        "resume",
        "curriculum vitae",
        "cv",
        "portfolio",
        "contact",
        "contact information",
    }

    blocked_terms = {
        "engineer",
        "developer",
        "student",
        "intern",
        "manager",
        "analyst",
        "scientist",
        "consultant",
        "university",
        "college",
        "institute",
        "technology",
        "engineering",
        "science",
        "address",
        "email",
        "phone",
    }

    # First preference: explicitly labeled candidate name.

    for line in header_lines[:10]:

        match = re.match(
            r"^name\s*:\s*(.+)$",
            line,
            flags=re.IGNORECASE,
        )

        if match:

            name = match.group(1).strip()

            if (
                name
                and len(name) <= 100
                and any(c.isalpha() for c in name)
                and not any(c.isdigit() for c in name)
                and not EMAIL_PATTERN.search(name)
                and not URL_PATTERN.search(name)
            ):

                return name

    # Second preference: header-based name heuristic.

    for line in header_lines[:6]:

        candidate = line.strip()

        if candidate.casefold() in ignored_headings:
            continue

        if EMAIL_PATTERN.search(candidate):
            continue

        if URL_PATTERN.search(candidate):
            continue

        if any(c.isdigit() for c in candidate):
            continue

        if any(c in candidate for c in ":|@/"):
            continue

        words = candidate.split()

        if not 2 <= len(words) <= 5:
            continue

        if any(
            word.casefold().strip(".") in blocked_terms
            for word in words
        ):
            continue

        if all(
            any(c.isalpha() for c in word)
            and all(
                c.isalpha() or c in "-'.’"
                for c in word
            )
            for word in words
        ):

            return candidate

    return None


# ==========================================================
# TECHNICAL SKILL EXTRACTION
# ==========================================================

def skill_matches(
    text: str,
    alias: str,
    canonical_skill: str,
) -> bool:
    """Check whether a skill alias occurs independently."""

    escaped_alias = re.escape(alias)

    # Prevent C from incorrectly matching C++ or C#.

    if canonical_skill == "C":

        pattern = (
            r"(?<!\w)"
            + escaped_alias
            + r"(?![\w+#])"
        )

    # Recognize both Transformer and Transformers.

    elif (
        canonical_skill == "Transformers"
        and alias.casefold() in {
            "transformer",
            "transformers",
        }
    ):

        pattern = r"(?<!\w)transformers?(?!\w)"

    else:

        pattern = (
            r"(?<!\w)"
            + escaped_alias
            + r"(?!\w)"
        )

    flags = (
        0
        if canonical_skill in AMBIGUOUS_SKILLS
        else re.IGNORECASE
    )

    return bool(
        re.search(
            pattern,
            text,
            flags=flags,
        )
    )


def extract_skills(
    sections: dict,
) -> tuple[list[str], dict]:
    """Extract canonical skills and their evidence sections."""

    source_names = (
        "skills",
        "projects",
        "experience",
        "education",
        "summary",
        "certifications",
    )

    sources = {
        name: "\n".join(
            sections.get(name, [])
        )
        for name in source_names
    }

    skills = []
    evidence = {}

    for canonical_skill, aliases in SKILL_ALIASES.items():

        matched_sections = []

        for source_name, source_text in sources.items():

            if not source_text:
                continue

            # Ambiguous skills such as C, R and Go
            # are searched only in explicit skill sections.

            if (
                canonical_skill in AMBIGUOUS_SKILLS
                and source_name != "skills"
            ):

                continue

            if any(
                skill_matches(
                    source_text,
                    alias,
                    canonical_skill,
                )
                for alias in aliases
            ):

                matched_sections.append(source_name)

        if matched_sections:

            skills.append(canonical_skill)

            evidence[canonical_skill] = matched_sections

    return skills, evidence


# ==========================================================
# EDUCATION EXTRACTION
# ==========================================================

def extract_education(lines: list[str]) -> dict:
    """Extract recognized educational information."""

    text = "\n".join(lines)

    degrees = []

    for degree, pattern in DEGREE_PATTERNS.items():

        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE,
        )

        if match:

            degrees.append(
                (match.start(), degree)
            )

    degrees.sort()

    degree_names = [
        degree
        for _, degree in degrees
    ]

    # Specialization extraction.

    specialization = None

    match = re.search(
        r"^(?:specialization|specialisation|major)"
        r"\s*:\s*(.+)$",
        text,
        flags=re.IGNORECASE | re.MULTILINE,
    )

    if match:

        specialization = match.group(1).strip()

    # CGPA extraction.

    cgpa = None
    cgpa_scale = None

    cgpa_match = re.search(
        r"\bCGPA\s*[:=]?\s*"
        r"(\d+(?:\.\d+)?)"
        r"(?:\s*/\s*(\d+(?:\.\d+)?))?",
        text,
        flags=re.IGNORECASE,
    )

    if cgpa_match:

        value = float(cgpa_match.group(1))

        scale = (
            float(cgpa_match.group(2))
            if cgpa_match.group(2)
            else None
        )

        if value >= 0 and (
            scale is None
            or (scale > 0 and value <= scale)
        ):

            cgpa = value
            cgpa_scale = scale

    # Extract all mentioned years.

    years = unique_values(
        re.findall(
            r"\b(?:19|20)\d{2}\b",
            text,
        )
    )

    # Extract explicitly mentioned graduation year.

    graduation_match = re.search(
        r"\b(?:expected\s+graduation|"
        r"graduation(?:\s+year)?|graduating\s+in)"
        r"\s*[:\-]?\s*((?:19|20)\d{2})\b",
        text,
        flags=re.IGNORECASE,
    )

    graduation_year = (
        int(graduation_match.group(1))
        if graduation_match
        else None
    )

    return {
        "degree": (
            degree_names[0]
            if degree_names
            else None
        ),

        "degrees": degree_names,

        "specialization": specialization,

        "cgpa": cgpa,

        "cgpa_scale": cgpa_scale,

        "graduation_year": graduation_year,

        "mentioned_years": [
            int(year)
            for year in years
        ],

        "raw_lines": lines.copy(),
    }


# ==========================================================
# PROJECT TITLE DETECTION
# ==========================================================

def is_project_title(line: str) -> bool:
    """Identify a possible project heading."""

    if not line or len(line) > 120:
        return False

    if line.startswith(("-", "•", "*")):
        return False

    if ":" in line:
        return False

    if line.endswith((".", "!", "?")):
        return False

    words = line.split()

    if not 2 <= len(words) <= 12:
        return False

    if words[0].casefold() in DESCRIPTION_VERBS:
        return False

    capitalized_words = sum(
        word[:1].isupper()
        for word in words
    )

    return (
        capitalized_words >= 2
        and capitalized_words >= len(words) / 2
    )


# ==========================================================
# PROJECT EXTRACTION
# ==========================================================

def extract_projects(lines: list[str]) -> list[dict]:
    """Extract project titles, descriptions and technologies."""

    projects = []

    current_project = None

    def finalize_project():
        """Convert the current project into structured data."""

        if current_project is None:
            return

        description = " ".join(
            current_project["description_lines"]
        ).strip()

        technology_text = (
            current_project["title"]
            + "\n"
            + description
            + "\n"
            + " ".join(
                current_project["technology_lines"]
            )
        )

        technologies, _ = extract_skills({
            "projects": [technology_text],

            "skills": current_project[
                "technology_lines"
            ],
        })

        projects.append({
            "title": current_project["title"],

            "description": description,

            "technologies": technologies,
        })

    for raw_line in lines:

        line = raw_line.strip()

        if not line:
            continue

        # Format 1: Project: Project Name

        labeled_title = re.match(
            r"^(?:project(?:\s+title)?|title)"
            r"\s*:\s*(.+)$",
            line,
            flags=re.IGNORECASE,
        )

        # Format 2: 1. Project Name

        numbered_title = re.match(
            r"^\d+[.)]\s+(.+)$",
            line,
        )

        title = None

        if labeled_title:

            title = labeled_title.group(1).strip()

        elif numbered_title:

            possible_title = (
                numbered_title.group(1).strip()
            )

            if is_project_title(possible_title):

                title = possible_title

        # Format 3: Standalone project heading.

        elif is_project_title(line):

            title = line

        # Start a new project.

        if title:

            finalize_project()

            current_project = {
                "title": title,
                "description_lines": [],
                "technology_lines": [],
            }

            continue

        if current_project is None:
            continue

        # Identify explicit technology labels.

        technology_match = re.match(
            r"^(?:technologies|technology|"
            r"tech stack|tools|skills)\s*:\s*(.+)$",
            line,
            flags=re.IGNORECASE,
        )

        if technology_match:

            current_project[
                "technology_lines"
            ].append(
                technology_match.group(1)
            )

        else:

            cleaned_line = re.sub(
                r"^description\s*:\s*",
                "",
                line,
                flags=re.IGNORECASE,
            )

            cleaned_line = cleaned_line.lstrip(
                "-•* "
            )

            current_project[
                "description_lines"
            ].append(cleaned_line)

    # Include the final project.

    finalize_project()

    return projects


# ==========================================================
# EXPERIENCE EXTRACTION
# ==========================================================

def extract_experience(lines: list[str]) -> dict:
    """Extract explicitly stated experience duration."""

    text = "\n".join(lines)

    experience_years = None

    # Format 1: Experience: 2 years

    match = re.search(
        r"\b(?:total\s+)?experience"
        r"\s*:\s*(\d+(?:\.\d+)?)"
        r"\s*(?:years?|yrs?)\b",
        text,
        flags=re.IGNORECASE,
    )

    # Format 2: 2 years of professional experience

    if not match:

        match = re.search(
            r"\b(\d+(?:\.\d+)?)"
            r"\s*(?:years?|yrs?)"
            r"\s+of\s+(?:professional\s+)?experience\b",
            text,
            flags=re.IGNORECASE,
        )

    # Format 3: 2 years

    if not match:

        match = re.fullmatch(
            r"\s*(\d+(?:\.\d+)?)"
            r"\s*(?:years?|yrs?)\s*",
            text,
            flags=re.IGNORECASE,
        )

    if match:

        experience_years = float(
            match.group(1)
        )

    # Format 4: Fresher

    elif re.search(
        r"^\s*fresher\s*$",
        text,
        flags=re.IGNORECASE | re.MULTILINE,
    ):

        experience_years = 0.0

    return {
        "experience_years": experience_years,

        "raw_lines": lines.copy(),
    }


# ==========================================================
# MAIN RESUME PARSER CLASS
# ==========================================================

class ResumeParser:
    """Convert resume text into structured information."""

    def parse(self, text: str) -> dict:
        """Parse resume text using deterministic rules."""

        # Step 1: Validate input.

        if not isinstance(text, str):

            raise TypeError(
                "Resume text must be a string."
            )

        # Step 2: Normalize extracted text.

        cleaned_text = normalize_pdf_text(text)

        if not cleaned_text:

            raise EmptyResumeTextError(
                "Resume contains no usable text."
            )

        # Step 3: Detect resume sections.

        sections = detect_sections(cleaned_text)

        # Step 4: Extract candidate name.

        name = extract_name(
            sections.get("header", [])
        )

        # Step 5: Extract contact information.

        contact = extract_contact_information(
            cleaned_text
        )

        # Step 6: Extract technical skills.

        skills, skill_evidence = extract_skills(
            sections
        )

        # Step 7: Extract educational information.

        education = extract_education(
            sections.get("education", [])
        )

        # Support education fields appearing in the header.

        header_education = extract_education(
            sections.get("header", [])
        )

        if education["specialization"] is None:

            education["specialization"] = (
                header_education["specialization"]
            )

        if education["degree"] is None:

            education["degree"] = (
                header_education["degree"]
            )

            education["degrees"] = (
                header_education["degrees"]
            )

        # Step 8: Extract projects.

        projects = extract_projects(
            sections.get("projects", [])
        )

        # Step 9: Extract experience.

        experience = extract_experience(
            sections.get("experience", [])
        )

        # Experience may also appear in the summary.

        if experience["experience_years"] is None:

            summary_experience = extract_experience(
                sections.get("summary", [])
            )

            experience["experience_years"] = (
                summary_experience["experience_years"]
            )

        # Step 10: Generate warnings.

        warnings = []

        if name is None:

            warnings.append(
                "Candidate name could not be identified."
            )

        if not skills:

            warnings.append(
                "No recognized technical skills were found."
            )

        if education["degree"] is None:

            warnings.append(
                "Degree could not be identified."
            )

        if experience["experience_years"] is None:

            warnings.append(
                "Experience duration requires confirmation."
            )

        if sections.get("projects") and not projects:

            warnings.append(
                "Project titles could not be identified."
            )

        # Step 11: Return structured resume information.

        return {
            "name": name,

            "contact": contact,

            "skills": skills,

            "skill_evidence": skill_evidence,

            "education": education,

            "projects": projects,

            "experience": experience,

            "certifications": sections.get(
                "certifications", []
            ),

            "achievements": sections.get(
                "achievements", []
            ),

            "sections": sections,

            "warnings": warnings,
        }
