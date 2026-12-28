"""Only this module knows the Phase 1 backend's public interface.

No resume parsing, candidate validation, or storage is reimplemented here.
If the existing class/constructor differs, adjust _profile_storage() only.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE_PROFILE_DIR = ROOT / "data" / "private" / "profiles"

def _resume_service():
    from backend.services.resume_service import ResumeService
    return ResumeService()

def _profile_storage():
    # Integration assumption: the existing storage class takes a directory
    # argument. Check your actual backend/services/profile_storage.py.
    from backend.services.profile_storage import ProfileStorage
    PRIVATE_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    return ProfileStorage(PRIVATE_PROFILE_DIR)

def analyse_resume(content, filename, *, service=None):
    if not filename.lower().endswith(".pdf"):
        raise ValueError("Choose a PDF resume.")
    if not content:
        raise ValueError("The selected file is empty.")
    if len(content) > 10 * 1024 * 1024:
        raise ValueError("Select a PDF smaller than 10 MB.")
    service = service if service is not None else _resume_service()
    return service.process_bytes(content, filename)

def create_candidate(parsed_resume, review, preferences=None, *, service=None):
    service = service if service is not None else _resume_service()
    prefs = preferences or {}
    return service.create_profile(
        parsed_resume,
        target_role=review["target_role"],
        name=review["name"],
        skills=review["skills"],
        degree=review["degree"],
        specialization=review["specialization"],
        experience_years=review["experience_years"],
        projects=review["projects"],
        difficulty=prefs.get("difficulty", "Medium"),
        interview_type=prefs.get("interview_type", "Technical"),
        answer_mode=prefs.get("answer_mode", "Text"),
        confirmed=True,
    )

def save_candidate(candidate, *, service=None, storage=None):
    service = service if service is not None else _resume_service()
    storage = storage if storage is not None else _profile_storage()
    return service.save_confirmed_profile(candidate, storage, overwrite=False)
