import streamlit as st
from frontend.components.ui import page_heading, backend_error
from frontend.utils.backend_adapter import analyse_resume
from frontend.utils.session_state import accept_resume, go_to

def render():
    page_heading("Let's get to know you.", "Upload a PDF resume to build the foundation for personalised interview preparation.")
    main, aside = st.columns([1.65, 1], gap="large")
    with main:
        with st.container(key="upload-card"):
            st.subheader("Upload your resume")
            st.caption("PDF only · Maximum 10 MB · Text-based resumes work best")
            uploaded = st.file_uploader("Choose your PDF resume", type=["pdf"],
                                        key=f"resume-upload-{st.session_state.resume_version}")
            if st.button("Analyse resume", type="primary", disabled=uploaded is None, key="analyse"):
                try:
                    with st.spinner("Extracting text and identifying skills…"):
                        result = analyse_resume(uploaded.getvalue(), uploaded.name)
                    accept_resume(result, uploaded.name)
                    go_to("review")
                except Exception as exc:
                    backend_error(exc)
            if st.session_state.resume_result is not None:
                st.success("A resume has already been analysed in this session.")
                st.caption(st.session_state.resume_filename)
                if st.button("Review existing analysis", key="existing-analysis"):
                    go_to("review")
    with aside:
        with st.container(key="info-card"):
            st.subheader("What we extract")
            st.markdown("- Name and education\n- Technical skills\n- Projects and technologies\n- Experience")
            st.divider()
            st.write("You will review and correct the extracted details before creating your candidate profile.")
            st.caption("This is rule-based extraction at this stage, not an AI-generated assessment.")
