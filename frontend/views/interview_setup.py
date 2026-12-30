import streamlit as st
from frontend.components.ui import page_heading, skill_chips, unavailable, backend_error
from frontend.utils.backend_adapter import create_candidate, save_candidate
from frontend.utils.session_state import accept_setup, go_to

def render():
    page_heading("Set your interview up for success.", "Choose your preferences. You can save your confirmed candidate profile locally.")
    review = st.session_state.review_data
    if review is None:
        unavailable("Confirm your profile first", "Review your resume details before selecting interview preferences.", "Review profile", "review")
        return
    existing = st.session_state.interview_config or {}
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        with st.form("interview-setup"):
            st.subheader("Interview preferences")
            # Defaults match Phase 1. Check allowed values in candidate_profile.py
            # if the backend rejects a nondefault option.
            difficulties = ["Easy", "Medium", "Hard"]
            types = ["Technical", "HR", "Behavioral", "Mixed"]
            difficulty = st.selectbox("Difficulty", difficulties,
                                      index=difficulties.index(existing.get("difficulty", "Medium")))
            interview_type = st.selectbox("Interview type", types,
                                           index=types.index(existing.get("interview_type", "Technical")))
            st.selectbox("Answer mode", ["Text"], help="Voice input will be added later.")
            if st.session_state.interview_session is not None:
                st.caption("Confirming preferences again will reset your current practice session.")
            submit = st.form_submit_button("Confirm interview preferences", type="primary")
        if submit:
            prefs = {"difficulty": difficulty, "interview_type": interview_type, "answer_mode": "Text"}
            try:
                candidate = create_candidate(st.session_state.resume_result["parsed_resume"], review, prefs)
                accept_setup(candidate, prefs)
                st.success("Interview preferences confirmed.")
            except Exception as exc:
                backend_error(exc)
        if st.session_state.interview_config is not None:
            st.info("Your preparation is ready. Start a text interview with questions tailored to your profile. After finishing, review your coaching report.")
            if st.session_state.saved_profile is None:
                st.caption("Saving creates a local profile file containing personal information. Keep data/private/ out of Git.")
                if st.button("Save confirmed profile", key="save-profile"):
                    try:
                        save_candidate(st.session_state.candidate)
                        st.session_state.saved_profile = True
                        st.success("Profile saved locally.")
                    except Exception as exc:
                        backend_error(exc)
            else:
                st.success("Your current confirmed profile is saved.")
            if st.button("Start mock interview", type="primary", key="setup-interview"):
                go_to("interview")
            if st.button("View preparation progress", key="setup-progress"):
                go_to("progress")
    with right:
        with st.container(key="candidate-preview"):
            st.subheader("Your confirmed profile")
            st.write(review["name"])
            st.write(review["target_role"])
            st.caption(f'{review["experience_years"]:g} years of experience')
            skill_chips(review["skills"])
            if st.button("Edit candidate profile", key="setup-edit"):
                go_to("review")
