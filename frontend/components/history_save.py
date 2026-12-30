"""Explicit opt-in persistence from an already completed evaluation."""
import streamlit as st
from backend.models.history import SavedInterview
from backend.repositories.history_repository import HistoryRepository, HistoryStorageError
from frontend.utils.session_state import go_to

def render_save_history(interview, report):
    with st.container(key="history-save"):
        st.subheader("Keep a record of this practice")
        st.write("Save interview settings, topic labels and numerical coaching indicators. The resume, name, question text, answers and written feedback are not saved by this feature.")
        st.caption("Your target role and topic labels can still contain personal information. Use this single-user feature only with a database you control. Saving again replaces the same interview's snapshot.")
        if st.button("Save or update interview history", key="save-history", type="primary"):
            try:
                record = SavedInterview.from_report(interview, report, st.session_state.review_data or {},
                                                    st.session_state.interview_config or {})
                repo = HistoryRepository.from_env()
                repo.save(record)
                st.success(f"Interview summary saved · {repo.backend_label}")
            except HistoryStorageError as exc:
                st.error(str(exc))
            except (ValueError, KeyError, TypeError):
                st.error("The current interview profile or report is inconsistent. Finish a new interview before saving.")
        if st.button("Open performance studio", key="results-history"):
            go_to("history")
