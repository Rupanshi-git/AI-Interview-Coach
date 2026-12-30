"""Transparent, session-local coaching report with a local-first evaluation."""
from html import escape
import streamlit as st
from backend.models.evaluation import DIMENSION_LABELS, WEIGHTS, LOCAL_EVALUATION, LLM_EVALUATION
from backend.services.evaluation_service import EvaluationService
from frontend.components.ui import page_heading, unavailable
from frontend.utils.session_state import go_to
from frontend.components.history_save import render_save_history

def _plain(value):
    st.html(f'<div class="report-copy">{escape(str(value))}</div>')

def _score_bar(label, value, detail=""):
    width = max(0, min(100, float(value)))
    st.html(
        f'<div class="report-bar-row"><div class="report-bar-label">'
        f'<strong>{escape(label)}</strong><span>{value:g}/100</span></div>'
        f'<div class="report-track" role="img" aria-label="{escape(label)}: {value:g} out of 100">'
        f'<div class="report-fill" style="width:{width:.2f}%"></div></div>'
        f'<div class="report-bar-detail">{escape(detail)}</div></div>'
    )

def _score_ring(value):
    value = max(0, min(100, float(value)))
    st.html(
        f'<div class="score-ring" style="--ring-score:{value:.2f}%" '
        f'role="img" aria-label="Coaching score {value:g} out of 100">'
        f'<div class="score-ring-inner"><strong>{value:g}</strong><span>out of 100</span></div></div>'
    )

def _report(interview, engine=LOCAL_EVALUATION, consent=False):
    try:
        with st.spinner("Evaluating your responses…"):
            report = EvaluationService().evaluate(interview, engine=engine, consent=consent)
        st.session_state.evaluation_report = report
        return report
    except ValueError as exc:
        st.error(str(exc))
    except Exception:
        st.error("Evaluation could not be completed. Check the answer rubric file and dependencies.")
    return None

def render():
    interview = st.session_state.interview_session
    if interview is None or not interview.completed:
        page_heading("Results & feedback", "Complete an interview to receive a personalized coaching report.")
        unavailable("Your report is not ready yet", "Finish a mock interview first.",
                    "Go to mock interview", "interview")
        return
    page_heading("Your interview insights.", "Understand your answer indicators and make your next practice session more focused.")
    report = st.session_state.evaluation_report
    if report is None or report.interview_id != interview.id:
        report = _report(interview)
    if report is None:
        if st.button("Retry local evaluation", key="retry-evaluation"):
            st.rerun()
        return
    if report.warning:
        st.warning(report.warning)
    if report.overall_score is None:
        with st.container(key="evaluation-empty"):
            st.subheader("No answered questions")
            st.write(f"{report.skipped_count} questions were skipped. No coaching score has been assigned.")
            render_save_history(interview, report)
            if st.button("Return to interview summary", type="primary", key="results-back"):
                go_to("interview")
        return
    _dashboard(report)
    _question_feedback(interview, report)
    _optional_evaluation(interview, report)
    render_save_history(interview, report)
    if st.button("Back to interview summary", key="results-back"):
        go_to("interview")
    if st.button("View preparation progress", key="results-progress"):
        go_to("progress")

def _dashboard(report):
    with st.container(key="evaluation-hero"):
        left, right = st.columns([1, 1.8], gap="large")
        with left:
            _score_ring(report.overall_score)
        with right:
            st.subheader("Your coaching score")
            st.caption(f"Based on {report.answered_count} answered question(s) · {report.engine}")
            st.markdown("**A starting point for your next practice session.**")
            st.write("This is a learning indicator, not an accuracy percentage, placement prediction or hiring assessment.")
            st.caption("The local method measures phrase coverage, lexical relevance, detail and structure; it cannot verify factual correctness.")
            if report.engine == LLM_EVALUATION:
                st.caption("AI-generated judgments can be incomplete or incorrect. Review the evidence and technical claims yourself.")
        a, b, c = st.columns(3)
        a.metric("Answered", f"{report.answered_count}/{report.total_questions}")
        b.metric("Skipped", report.skipped_count)
        c.metric("Answer rate", f"{report.answer_rate:g}%")
    st.subheader("Your answer dimensions")
    cols = st.columns(4)
    for col, (key, value) in zip(cols, report.dimension_averages.items()):
        with col:
            with st.container(key=f"dimension-{key}"):
                st.caption(DIMENSION_LABELS[key])
                st.metric("Score", f"{value:g}/100", label_visibility="collapsed")
                st.progress(value / 100)
                st.caption(f"{WEIGHTS[key]:.0%} scoring weight")
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        with st.container(key="evaluation-topics"):
            st.subheader("Topic performance")
            st.caption("Mean coaching score of answered questions by topic.")
            for topic in report.topics:
                _score_bar(topic.topic, topic.score, f"{topic.questions} answered question(s)")
    with right:
        with st.container(key="evaluation-strengths"):
            st.subheader("What is working")
            strong = [(DIMENSION_LABELS[k], v) for k, v in report.dimension_averages.items() if v >= 70]
            if strong:
                for label, value in sorted(strong, key=lambda row: -row[1]):
                    st.write(f"• {label}: {value:g}/100")
                st.caption("Higher coaching indicators in this session, not verified competencies.")
            else:
                st.write("No dimension reached the initial 70-point coaching threshold. Use the specific feedback below as a starting point.")
        with st.container(key="evaluation-practice"):
            st.subheader("Your next practice focus")
            for topic in report.practice_priorities:
                st.markdown(f"**{escape(topic.topic)}** — {topic.score:g}/100")
                st.caption("Revisit the corresponding question feedback and practise an improved response.")
            if report.skipped_count:
                st.caption("Also revisit your skipped questions; they were not included in the score.")
    st.caption("The scoring weights and 70-point threshold are prototype coaching choices, not calibrated hiring benchmarks.")

def _question_feedback(interview, report):
    st.subheader("Question-by-question feedback")
    st.caption("Open each response to see why its coaching indicators were assigned.")
    for index, q in enumerate(interview.questions, 1):
        item = report.for_question(q.id)
        label = f"Question {index} · {q.topic} · " + ("Skipped" if item is None else f"{item.scores.total:g}/100")
        with st.expander(label):
            _plain(q.text)
            if item is None:
                st.info("This question was skipped and excluded from the score.")
                continue
            st.caption(f"{item.source} · {item.rubric_kind}")
            st.markdown("**Your response**")
            _plain(interview.answers[q.id])
            for key, score in item.scores.as_dict().items():
                _score_bar(DIMENSION_LABELS[key], score)
            st.markdown("**Detected local rubric cues**")
            _plain("; ".join(item.matched) if item.matched else "No listed cues detected.")
            st.markdown("**Rubric cues not detected**")
            _plain("; ".join(item.missing) if item.missing else "All listed cues detected.")
            st.caption("Cue matching checks phrases, not whether those phrases are used correctly.")
            st.markdown("**Feedback**")
            _plain(item.feedback)
            if item.evidence:
                st.markdown("**Quoted answer evidence**")
                _plain(item.evidence)
            a, b = st.columns(2)
            with a:
                st.markdown("**Strength indicators**")
                for strength in item.strengths:
                    _plain("• " + strength)
            with b:
                st.markdown("**Improve your answer**")
                for improvement in item.improvements:
                    _plain("• " + improvement)

def _optional_evaluation(interview, report):
    with st.expander("Optional AI-assisted evaluation"):
        st.warning("If you opt in, the question text (which may include your project title), submitted answers, "
                   "question IDs, difficulty/category and rubric criteria are sent to OpenAI. Your raw resume and "
                   "separate profile fields are not included. Answers may themselves contain personal information. "
                   "Review them first. API usage may incur charges; the provider's data-use policies apply.")
        consent = st.checkbox("I agree to send these questions and answers for this evaluation request.",
                              key=f"evaluation-consent-{interview.id}")
        if st.button("Run AI-assisted evaluation", key="run-ai-evaluation", disabled=not consent):
            if _report(interview, LLM_EVALUATION, consent=consent) is not None:
                st.rerun()
        if report.engine == LLM_EVALUATION:
            if st.button("Use local evaluation instead", key="use-local-evaluation"):
                if _report(interview) is not None:
                    st.rerun()
        st.caption("Optional requirements and API environment setup are explained in the Phase 4 setup guide.")
