import streamlit as st
from frontend.utils.session_state import go_to, clear_session

def render_navigation():
    with st.sidebar:
        st.markdown('<div class="brand"><span class="brand-icon">✦</span>'
                    '<div><strong>AI Interview</strong><br>Coach</div></div>',
                    unsafe_allow_html=True)
        st.caption("Your preparation workspace")
        pages = [
            ("home", "Home"),
            ("resume", "Resume analysis"),
            ("review", "Candidate profile"),
            ("setup", "Interview setup"),
            ("interview", "Mock interview"),
            ("results", "Results & feedback"),
            ("progress", "Preparation progress"),
            ("history", "Performance studio"),
        ]
        for page, title in pages:
            if st.button(
                title, key=f"nav-{page}",
                type="primary" if st.session_state.page == page else "secondary",
                width="stretch",
            ):
                go_to(page)
        st.divider()
        st.caption("Practice stays in this session unless you save a profile or interview summary.")
        with st.expander("Privacy controls"):
            st.write("Clear your current resume, draft profile, interview questions, answers and evaluation report. Saved profiles and interview history will not be deleted. Manage saved interviews in Performance studio.")
            if st.button("Clear session", key="clear-session"):
                clear_session()
                st.rerun()
