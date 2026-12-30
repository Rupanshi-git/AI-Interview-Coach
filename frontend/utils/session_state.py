"""Session-local state; never put resume content in a shared cache."""
import streamlit as st

DEFAULTS = {
    "page": "home",
    "resume_result": None,
    "resume_filename": None,
    "resume_version": 0,
    "review_data": None,
    "candidate": None,
    "interview_config": None,
    "saved_profile": None,
    "interview_session": None,
    "evaluation_report": None,
    "recent_question_sets": (),
}

def initialize_state():
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value

def go_to(page):
    st.session_state.page = page
    st.rerun()

def accept_resume(result, filename):
    """A successful new upload invalidates downstream decisions."""
    st.session_state.resume_result = result
    st.session_state.resume_filename = filename
    st.session_state.resume_version += 1
    clear_interview()
    for key in ("review_data", "candidate", "interview_config", "saved_profile"):
        st.session_state[key] = None

def accept_review(review_data, candidate):
    st.session_state.review_data = review_data
    st.session_state.candidate = candidate
    st.session_state.interview_config = None
    st.session_state.saved_profile = None
    clear_interview()

def accept_setup(candidate, config):
    st.session_state.candidate = candidate
    st.session_state.interview_config = config
    st.session_state.saved_profile = None
    clear_interview()

def remember_question_set(fingerprints):
    """Retain up to 12 generated sets across uploads and new interviews, in RAM."""
    recent = st.session_state.get("recent_question_sets", ())
    st.session_state.recent_question_sets = (*recent, tuple(fingerprints))[-12:]


def clear_interview():
    st.session_state.interview_session = None
    st.session_state.evaluation_report = None
    for key in list(st.session_state.keys()):
        if isinstance(key, str) and key.startswith("answer-"):
            del st.session_state[key]

def clear_session():
    """Clear private session data, not any intentionally saved disk profiles."""
    next_version = st.session_state.get("resume_version", 0) + 1
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    initialize_state()
    st.session_state.resume_version = next_version
