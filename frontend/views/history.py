"""Persistent, cohort-aware coaching analytics for the personal local app."""
from html import escape
import altair as alt
import pandas as pd
import streamlit as st

from backend.models.evaluation import DIMENSION_LABELS
from backend.repositories.history_repository import HistoryRepository, HistoryStorageError
from backend.services.history_analytics import summarize, export_csv
from frontend.components.ui import page_heading
from frontend.utils.session_state import go_to

def _score(value):
    return "Not scored" if value is None else f"{value:g}/100"

def _caption_cohort(cohort):
    role, difficulty, kind, engine, questions, version, count = cohort
    return f"{role} · {difficulty} · {kind} · {engine} · {questions} · {count} questions · {version}"

def _bar(label, value, detail):
    st.html(f'<div class="report-bar-row"><div class="report-bar-label"><strong>{escape(label)}</strong>'
            f'<span>{escape(_score(value))}</span></div>'
            + (f'<div class="report-track" role="img" aria-label="{escape(label)}: {value:g} out of 100"><div class="report-fill" style="width:{value:.1f}%"></div></div>'
               if value is not None else "")
            + f'<div class="report-bar-detail">{escape(detail)}</div></div>')

def render():
    page_heading("Your practice journey.", "Review saved interviews, spot patterns and plan your next practice.")
    try:
        repo = HistoryRepository.from_env()
        records = repo.list_all()
    except HistoryStorageError as exc:
        st.error(str(exc))
        st.caption("Your existing interview session is unaffected. Check the Phase 5 database setup.")
        return
    st.caption(f"Personal workspace · {repo.backend_label} · {len(records)} saved interview(s)")
    st.caption("Saved summaries exclude raw resumes and answers. Anyone with access to this configured database can see its history; do not expose this single-user app publicly.")
    if not records:
        with st.container(key="history-empty"):
            st.subheader("Your progress starts with one interview.")
            st.write("Complete a mock interview, open its feedback, then save the interview summary. Your actual practice data will appear here.")
            if st.button("Open results & feedback", key="history-empty-results", type="primary"):
                go_to("results")
            if st.button("Start mock interview", key="history-empty-interview"):
                go_to("interview")
        return

    cohorts = sorted({r.cohort for r in records})
    default = cohorts.index(records[-1].cohort)
    selected = st.selectbox("Compare interviews with matching settings", cohorts, index=default,
                            format_func=_caption_cohort, key="history-cohort")
    subset = [r for r in records if r.cohort == selected]
    summary = summarize(subset)
    with st.container(key="history-hero"):
        st.subheader("Your progress at a glance")
        cells = st.columns(4)
        cards = [("Sessions", str(summary.sessions), "sessions"),
                 ("Average score", _score(summary.average), "average"),
                 ("Personal best", _score(summary.best), "best"),
                 ("Latest change", "—" if summary.latest_change is None else f"{summary.latest_change:+g} pts", "change")]
        for col, (label, value, key) in zip(cells, cards):
            with col, st.container(key=f"history-kpi-{key}"):
                st.metric(label, value)
        st.progress(summary.answer_rate / 100, text=f"Answer completion · {summary.answer_rate:g}%")
        st.caption(f"{summary.scored_sessions} scored session(s). Scores are coaching estimates, not validated knowledge or hiring assessments.")

    left, right = st.columns([1.3, 1], gap="large")
    with left, st.container(key="history-trend"):
        st.subheader("Coaching score trend")
        chart_data = [{"Session": i, "Score": r.score, "Completed (UTC)": r.completed_at.strftime("%Y-%m-%d %H:%M")}
                      for i, r in enumerate(subset, 1) if r.score is not None]
        if not chart_data:
            st.info("No scored answers in this group yet.")
        else:
            # Use actual saved session numbers and a fixed score range; missing
            # scores are excluded and are never treated as zero.
            chart = alt.Chart(pd.DataFrame(chart_data)).mark_line(
                color="#7050A6", point=alt.OverlayMarkDef(filled=True, size=85)
            ).encode(
                x=alt.X("Session:Q", axis=alt.Axis(tickMinStep=1, format="d"), title="Saved session"),
                y=alt.Y("Score:Q", scale=alt.Scale(domain=[0, 100]), title="Coaching score /100"),
                tooltip=["Session:Q", "Completed (UTC):N", alt.Tooltip("Score:Q", format=".1f")],
            ).properties(height=265)
            st.altair_chart(chart, width="stretch")
            st.caption("Unscored sessions are excluded from the trend. Different question content can affect the score even within matching settings.")
    with right, st.container(key="history-dimensions"):
        st.subheader("Answer dimensions")
        if not summary.dimensions:
            st.caption("Answer a question to receive dimension indicators.")
        for key, value in summary.dimensions.items():
            _bar(DIMENSION_LABELS[key], value, "Mean across answered questions")

    left, right = st.columns([1.3, 1], gap="large")
    with left, st.container(key="history-topics"):
        st.subheader("Topic performance")
        for topic in summary.topics:
            _bar(topic.topic, topic.score, f"{topic.answered} answered · {topic.skipped} skipped")
    with right, st.container(key="history-focus"):
        st.subheader("Your next practice focus")
        scored = [t for t in summary.topics if t.score is not None]
        for topic in scored[:3]:
            st.html(f'<strong>{escape(topic.topic)}</strong> · {escape(_score(topic.score))}')
            st.caption("Review this topic and practise a clear explanation with a concrete example.")
        skipped = [t.topic for t in summary.topics if t.skipped]
        if skipped:
            st.text("Revisit skipped topics: " + ", ".join(skipped))
        low_sample = [t.topic for t in summary.topics if t.answered < 2]
        if low_sample:
            st.caption("Limited evidence in: " + ", ".join(low_sample) + ". Practise more before drawing conclusions.")
        if not scored:
            st.info("Complete some answered questions to generate score-based priorities.")
        if st.button("Go to mock interview", key="history-practice", type="primary"):
            go_to("interview")

    with st.container(key="history-records"):
        st.subheader("Saved interviews")
        st.caption("Table and export include the selected comparison group. Switch groups above to see other sessions.")
        table = [{"Completed (UTC)": r.completed_at.strftime("%Y-%m-%d %H:%M"),
                  "Answered": f"{r.answered}/{r.total}", "Skipped": r.skipped,
                  "Coaching score": r.score, "Interview ID": r.id}
                 for r in reversed(subset)]
        st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch",
                     column_config={"Coaching score": st.column_config.NumberColumn(format="%.1f")})
        st.download_button("Export group summary (CSV)", export_csv(subset), "interview-history.csv",
                           mime="text/csv", key="history-export")
        by_id = {r.id: r for r in subset}
        chosen = st.selectbox("Review a saved interview", list(reversed(by_id)),
                              format_func=lambda rid: f"{by_id[rid].completed_at:%Y-%m-%d %H:%M UTC} · {_score(by_id[rid].score)} · {rid[:8]}",
                              key="history-record-choice")
        # Changing the cohort can invalidate a widget selection; use a safe fallback.
        record = by_id.get(chosen, subset[-1])
        with st.expander("Saved question-level indicators"):
            st.caption("Only topic labels and numerical scores were stored; written responses and feedback cannot be recovered.")
            for metric in record.metrics:
                _bar(f"Q{metric.number} · {metric.topic}", metric.scores.total if metric.scores else None,
                     "Skipped" if metric.scores is None else metric.category)
                if metric.scores:
                    st.caption(" · ".join(f"{DIMENSION_LABELS[k]}: {v}" for k, v in metric.scores.as_dict().items()))
        with st.expander("Delete this saved interview"):
            consent = st.checkbox("Permanently remove this saved summary and its metrics.", key=f"history-delete-confirm-{record.id}")
            if st.button("Delete saved interview", key=f"history-delete-{record.id}", disabled=not consent):
                try:
                    repo.delete(record.id)
                    st.rerun()
                except HistoryStorageError as exc:
                    st.error(str(exc))
