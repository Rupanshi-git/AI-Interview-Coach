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
            ("progress", "Preparation progress"),
        ]
        for page, title in pages:
            if st.button(
                title, key=f"nav-{page}",
                type="primary" if st.session_state.page == page else "secondary",
                width="stretch",
            ):
                go_to(page)
        st.divider()
        st.caption("Your resume stays in this session unless you explicitly save the profile.")
        with st.expander("Privacy controls"):
            st.write("Clear your current session. Profiles already saved to disk will not be deleted.")
            if st.button("Clear session", key="clear-session"):
                clear_session()
                st.rerun()
