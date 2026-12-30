"""Streamlit entry point. Run from the repository root."""
import streamlit as st

from frontend.components.navigation import render_navigation
from frontend.utils.session_state import initialize_state
from frontend.components.ui import load_styles
from frontend.views import home, resume_upload, candidate_review, interview_setup, progress, mock_interview, results, history

st.set_page_config(
    page_title="AI Interview Coach",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

initialize_state()
load_styles()
render_navigation()

PAGES = {
    "home": home.render,
    "resume": resume_upload.render,
    "review": candidate_review.render,
    "setup": interview_setup.render,
    "progress": progress.render,
    "interview": mock_interview.render,
    "results": results.render,
    "history": history.render,
}

PAGES.get(st.session_state.page, home.render)()
