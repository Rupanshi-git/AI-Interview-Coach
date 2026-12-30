"""Local-first, session-only mock interview room."""
import streamlit as st
from backend.models.question import CandidateContext, QuestionRequest, QUESTION_COUNTS
from backend.models.interview_session import MAX_ANSWER_LENGTH
from backend.services.question_service import QuestionService, LOCAL, HYBRID, question_fingerprint
from frontend.components.ui import page_heading, unavailable, skill_chips
from frontend.utils.session_state import go_to, clear_interview, remember_question_set

SOURCE_LABELS = {"bank": "Question bank", "project": "Resume project", "llm": "AI-generated"}

def render():
    if st.session_state.review_data is None or st.session_state.interview_config is None:
        page_heading("Mock interview", "Complete your confirmed candidate profile and preferences first.")
        unavailable("Your interview needs a profile", "Review your resume and choose interview preferences.",
                    "Go to interview setup", "setup")
        return
    interview = st.session_state.interview_session
    if interview is None:
        _lobby()
    elif interview.completed:
        _summary(interview)
    else:
        _room(interview)

def _lobby():
    page_heading("Ready when you are.", "Practise questions matched to your resume and target role.")
    review = st.session_state.review_data
    prefs = st.session_state.interview_config
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        with st.container(key="interview-lobby"):
            st.subheader("Build your practice session")
            count = st.selectbox("Number of questions", list(QUESTION_COUNTS), index=1, key="question-count")
            engine = st.radio("Question source", [LOCAL, HYBRID], key="question-engine",
                              help="The local question bank uses TF-IDF and skill/role matching. It does not call an API.")
            st.caption("Questions rotate by relevance and recent practice. Unseen eligible questions are preferred; "
                       "when the pool is exhausted, older questions return for revision.")
            consent = False
            if engine == HYBRID:
                st.warning("Optional external API: your target role, up to 25 skill names and requested question settings "
                           "are sent to OpenAI. Review those fields for private information. API charges may apply. "
                           "Your raw resume, project details, name and answers are not sent by this code.")
                consent = st.checkbox("I agree to send these limited fields to OpenAI for this request.",
                                      key="question-api-consent")
            if st.button("Generate questions and start", type="primary", key="generate-interview",
                         disabled=engine == HYBRID and not consent):
                try:
                    context = CandidateContext.from_review(review)
                    request = QuestionRequest.from_config(prefs, count)
                    with st.spinner("Preparing your questions…"):
                        plan = QuestionService().generate(
                            context, request, engine=engine, consent=consent,
                            recent_question_sets=st.session_state.recent_question_sets, vary=True,
                        )
                    st.session_state.interview_session = plan.start()
                    remember_question_set(question_fingerprint(q) for q in plan.questions)
                    # Consent is only checked at the actual generation click.
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("Question generation could not start. Check the question bank and Phase 3 dependencies.")
            st.caption("Local evaluation is available after completion. Answers remain session-local unless you explicitly choose optional external evaluation.")
    with right:
        with st.container(key="interview-context"):
            st.subheader("Your interview")
            st.write(review["target_role"])
            st.caption(f'{prefs["difficulty"]} · {prefs["interview_type"]} · Text answers')
            skill_chips(review["skills"])
            if st.button("Change preferences", key="interview-edit-setup"):
                go_to("setup")

def _room(interview):
    q = interview.current_question
    page_heading("Mock interview", "Focus on one question at a time. Coaching feedback is available after you finish.")
    total = len(interview.questions)
    if interview.warning:
        st.warning(interview.warning)
    with st.container(key="interview-progress"):
        a, b, c = st.columns(3)
        a.metric("Question", f"{interview.current_index + 1} / {total}")
        b.metric("Answered", interview.answered_count)
        c.metric("Skipped", interview.skipped_count)
        st.progress(interview.progress)
        st.caption(f"Question engine: {interview.engine}")
    with st.container(key="question-card"):
        st.caption(f"{q.category} · {q.difficulty} · {q.topic}")
        st.subheader(q.text, anchor=False)
        st.caption(f"Source: {SOURCE_LABELS[q.source]}")
        if q.id in interview.skipped:
            st.info("You previously skipped this question. You can still answer it.")
        # Widget identity includes the interview ID and question ID. Submitted
        # answers live in the model, not only in the widget.
        with st.form(f"answer-form-{interview.id}-{q.id}"):
            answer = st.text_area("Your answer", value=interview.answers.get(q.id, ""),
                                  key=f"answer-{interview.id}-{q.id}", height=190,
                                  max_chars=MAX_ANSWER_LENGTH,
                                  placeholder="Explain your reasoning and include examples where relevant.")
            last = interview.current_index == total - 1
            save = st.form_submit_button("Save answer and finish" if last else "Save answer and next", type="primary")
            skip = st.form_submit_button("Skip and finish" if last else "Skip question")
            back = st.form_submit_button("Previous question", disabled=interview.current_index == 0)
        st.caption("Saving records your answer; skipping replaces any previous answer for this question. "
                   "Unsaved changes are not recorded when you go back or navigate away.")
        if save or skip or back:
            try:
                if save:
                    interview.submit_answer(answer)
                elif skip:
                    interview.skip()
                else:
                    interview.previous()
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    if st.button("Pause and return to preparation", key="pause-interview"):
        go_to("progress")
    with st.expander("Discard this session"):
        st.write("Discard the questions and all answers for this practice session.")
        if st.button("Discard session", key="discard-interview"):
            clear_interview()
            st.rerun()

def _summary(interview):
    page_heading("Practice completed.", "Review your responses and discover what to practise next.")
    if interview.warning:
        st.warning(interview.warning)
    with st.container(key="interview-summary"):
        a, b, c = st.columns(3)
        a.metric("Questions", len(interview.questions))
        b.metric("Answered", interview.answered_count)
        c.metric("Skipped", interview.skipped_count)
        st.progress(interview.progress)
        st.caption("Completion measures answered or skipped questions, not answer quality.")
        if interview.answered_count:
            if st.button("View results and feedback", type="primary", key="evaluate-interview"):
                go_to("results")
        else:
            st.info("All questions were skipped. There are no answers to score.")
            if st.button("View session report", key="evaluate-interview"):
                go_to("results")
    st.subheader("Your responses")
    for index, q in enumerate(interview.questions, 1):
        with st.expander(f"Question {index} · {q.category} · {q.topic}"):
            st.write(q.text)
            st.caption("Your answer")
            if q.id in interview.answers:
                st.text(interview.answers[q.id])
            else:
                st.caption("Skipped")
    with st.expander("Start another practice session"):
        st.write("Starting again discards this session's questions, responses and evaluation report.")
        if st.button("Start a new interview", type="primary", key="new-interview"):
            clear_interview()
            st.rerun()
    if st.button("Back to preparation progress", key="summary-progress"):
        go_to("progress")
