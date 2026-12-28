"""Shared styling and small, reusable presentation components."""
from html import escape
from pathlib import Path
import streamlit as st

CSS_FILE = Path(__file__).resolve().parents[1] / "styles" / "main.css"

def load_styles():
    st.html(f"<style>{CSS_FILE.read_text(encoding='utf-8')}</style>")

def page_heading(title, description):
    st.markdown(f"# {title}")
    st.markdown(f'<p class="page-intro">{escape(description)}</p>', unsafe_allow_html=True)

def feature_card(icon, title, description, status, key, destination=None):
    from frontend.utils.session_state import go_to
    with st.container(key=f"feature-{key}"):
        st.markdown(
            f'<div class="feature-icon" aria-hidden="true">{escape(icon)}</div>'
            f'<h3 class="feature-title">{escape(title)}</h3>'
            f'<p class="feature-text">{escape(description)}</p>'
            f'<span class="status-pill {"available" if destination else "planned"}">{escape(status)}</span>',
            unsafe_allow_html=True,
        )
        if destination and st.button(f"Open {title}", key=f"open-{key}", width="stretch"):
            go_to(destination)

def skill_chips(skills):
    if not skills:
        st.caption("No skills detected yet.")
        return
    chips = "".join(f'<span class="skill-chip">{escape(str(skill))}</span>' for skill in skills)
    st.markdown(f'<div class="skill-list">{chips}</div>', unsafe_allow_html=True)

def unavailable(title, description, button="Back to home", destination="home"):
    from frontend.utils.session_state import go_to
    with st.container(key="empty-state"):
        st.subheader(title)
        st.write(description)
        if st.button(button, type="primary", key="empty-action"):
            go_to(destination)

def backend_error(error):
    # Validation errors are useful; unexpected errors may contain private data.
    try:
        from backend.exceptions import ResumeValidationError
        validation_errors = (ValueError, ResumeValidationError)
    except ImportError:
        validation_errors = (ValueError,)
    if isinstance(error, validation_errors):
        st.error(str(error))
    elif isinstance(error, (ImportError, AttributeError, TypeError)):
        st.error("The frontend could not connect to the expected Phase 1 backend interface. "
                 "Check frontend/utils/backend_adapter.py against your backend files.")
    else:
        st.error("Something went wrong. Check your local terminal and try again.")
