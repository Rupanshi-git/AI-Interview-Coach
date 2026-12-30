import streamlit as st
from frontend.components.ui import page_heading
from frontend.utils.profile_fields import preparation_steps
from frontend.utils.session_state import go_to

def render():
    page_heading("Your preparation journey", "Track your actual preparation steps. Interview scores will appear after the AI evaluation module is implemented.")
    steps = preparation_steps(
        st.session_state.resume_result is not None,
        st.session_state.review_data is not None,
        st.session_state.interview_config is not None,
    )
    done = sum(complete for _, complete in steps)
    with st.container(key="progress-card"):
        st.metric("Preparation steps completed", f"{done} / {len(steps)}")
        st.progress(done / len(steps))
        for label, complete in steps:
            if complete:
                st.success(label)
            else:
                st.info(f"{label} — not completed")
        if done < len(steps):
            destinations = ["resume", "review", "setup"]
            if st.button("Continue preparation", type="primary", key="continue-progress"):
                go_to(destinations[done])
        else:
            st.success("Your preparation is complete.")
            if st.button("Start or resume mock interview", type="primary", key="progress-interview"):
                go_to("interview")
            if st.button("Review interview preferences", key="progress-setup"):
                go_to("setup")
    with st.container(key="results-empty"):
        st.subheader("Interview performance")
        interview = st.session_state.interview_session
        if interview is None:
            st.write("No practice session yet. Start a mock interview after configuring your preferences.")
        else:
            st.write("Interview completed." if interview.completed else "Interview in progress.")
            st.caption(f"{interview.answered_count} answered · {interview.skipped_count} skipped · {len(interview.questions)} total")
            st.progress(interview.progress)
            if st.button("Review session" if interview.completed else "Resume interview", key="progress-current-interview"):
                go_to("interview")
        st.caption("AI scores and feedback will be added after the evaluation backend is implemented.")
