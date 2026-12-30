import pandas as pd
import streamlit as st
from frontend.components.ui import page_heading, skill_chips, unavailable, backend_error
from frontend.utils.backend_adapter import create_candidate
from frontend.utils.profile_fields import review_defaults, project_table_rows, build_review
from frontend.utils.session_state import accept_review, go_to

def render():
    page_heading("Make it yours.", "Check the extracted details. Your confirmed profile will guide your interview preparation.")
    result = st.session_state.resume_result
    if result is None:
        unavailable("Upload a resume first", "We need your resume to build your candidate profile.", "Upload resume", "resume")
        return
    parsed = result["parsed_resume"]
    defaults = st.session_state.review_data or review_defaults(parsed)
    version = st.session_state.resume_version
    for warning in result.get("warnings", []):
        st.warning(str(warning))
    with st.container(key="review-summary"):
        st.caption(f"Analysed file: {st.session_state.resume_filename}")
        st.subheader("Extracted skills")
        skill_chips(parsed.get("skills", []))
    with st.form(f"review-form-{version}"):
        st.subheader("Candidate details")
        left, right = st.columns(2)
        with left:
            name = st.text_input("Full name", value=defaults["name"])
            degree = st.text_input("Degree", value=defaults["degree"])
            years = st.number_input("Experience (years)", min_value=0.0,
                                    value=max(0.0, defaults["experience_years"]), step=0.5)
        with right:
            role = st.text_input("Target job role", value=defaults["target_role"],
                                 placeholder="e.g. Machine Learning Engineer")
            specialization = st.text_input("Specialisation", value=defaults["specialization"])
        skills = st.text_area("Skills", value=", ".join(defaults["skills"]),
                              help="Separate skills using commas or new lines.")
        st.subheader("Projects")
        st.caption("Edit, add or remove projects. Separate technologies with commas.")
        rows = pd.DataFrame(project_table_rows(defaults["projects"]),
                            columns=["title", "description", "technologies"]).astype(str)
        edited = st.data_editor(
            rows, hide_index=True, num_rows="dynamic", width="stretch",
            column_config={
                "title": st.column_config.TextColumn("Project title"),
                "description": st.column_config.TextColumn("Description", width="large"),
                "technologies": st.column_config.TextColumn("Technologies", width="medium"),
            },
            key=f"projects-{version}",
        )
        if st.session_state.interview_session is not None:
            st.caption("Confirming an edited profile will reset your current practice session.")
        confirmed = st.checkbox("I have reviewed the details and confirm that they are accurate.",
                               value=False)
        submit = st.form_submit_button("Confirm profile and continue", type="primary")
    if submit:
        if not confirmed:
            st.error("Please confirm the details before continuing.")
            return
        try:
            review = build_review(name, role, skills, degree, specialization, years,
                                  edited.fillna("").to_dict("records"))
            candidate = create_candidate(parsed, review)
            accept_review(review, candidate)
            go_to("setup")
        except Exception as exc:
            backend_error(exc)
    if st.button("Back to resume", key="review-back"):
        go_to("resume")
