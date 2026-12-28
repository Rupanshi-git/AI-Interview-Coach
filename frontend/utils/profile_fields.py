"""Pure helpers for adapting parser output to editable form values."""
from copy import deepcopy
import math
import re

def clean_text(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    return str(value).strip()

def split_skills(value):
    """Accept comma, semicolon, or newline separators; keep first spelling."""
    if isinstance(value, (list, tuple)):
        tokens = value
    else:
        tokens = re.split(r"[,;\n]+", clean_text(value))
    result = []
    seen = set()
    for token in tokens:
        token = clean_text(token)
        if token and token.casefold() not in seen:
            result.append(token)
            seen.add(token.casefold())
    return result

def normalize_projects(rows):
    result = []
    for row in rows:
        title = clean_text(row.get("title"))
        description = clean_text(row.get("description"))
        technologies = split_skills(row.get("technologies"))
        if not (title or description or technologies):
            continue
        if not title:
            raise ValueError("Each project needs a title.")
        result.append({
            "title": title,
            "description": description,
            "technologies": technologies,
        })
    return result

def review_defaults(parsed):
    education = parsed.get("education") or {}
    experience = parsed.get("experience") or {}
    return {
        "name": clean_text(parsed.get("name")),
        "target_role": "",
        "skills": split_skills(parsed.get("skills") or []),
        "degree": clean_text(education.get("degree")),
        "specialization": clean_text(education.get("specialization")),
        "experience_years": float(experience.get("experience_years") or 0),
        "projects": deepcopy(parsed.get("projects") or []),
    }

def project_table_rows(projects):
    return [
        {
            "title": clean_text(p.get("title")),
            "description": clean_text(p.get("description")),
            "technologies": ", ".join(split_skills(p.get("technologies") or [])),
        }
        for p in projects
    ]

def build_review(name, target_role, skills, degree, specialization,
                 experience_years, projects):
    result = {
        "name": clean_text(name),
        "target_role": clean_text(target_role),
        "skills": split_skills(skills),
        "degree": clean_text(degree),
        "specialization": clean_text(specialization),
        "experience_years": float(experience_years),
        "projects": normalize_projects(projects),
    }
    if not result["name"]:
        raise ValueError("Enter your name.")
    if not result["target_role"]:
        raise ValueError("Enter the role you want to prepare for.")
    if not result["skills"]:
        raise ValueError("Enter at least one skill.")
    if not math.isfinite(result["experience_years"]) or result["experience_years"] < 0:
        raise ValueError("Experience must be a non-negative number.")
    return result

def preparation_steps(has_resume, has_review, has_setup):
    return [
        ("Resume analysed", bool(has_resume)),
        ("Profile confirmed", bool(has_review)),
        ("Interview configured", bool(has_setup)),
    ]
