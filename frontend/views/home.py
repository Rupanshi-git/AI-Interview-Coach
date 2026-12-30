from textwrap import dedent
import streamlit as st
from frontend.components.ui import feature_card
from frontend.utils.session_state import go_to

def render():
    with st.container(key="hero"):
        left, right = st.columns([1.25, 1], gap="large")
        with left:
            st.markdown('<p class="eyebrow">Your AI career preparation space</p>', unsafe_allow_html=True)
            st.markdown('<h1 class="hero-title">Your next interview starts with <span>confidence.</span></h1>', unsafe_allow_html=True)
            st.markdown('<p class="hero-copy">Build a personalised candidate profile, prepare for your target role and take the next step in your interview journey.</p>', unsafe_allow_html=True)
            if st.button("Start Mock Interview  →", type="primary", key="hero-start"):
                if st.session_state.interview_config is not None:
                    go_to("interview")
                elif st.session_state.review_data is not None:
                    go_to("setup")
                elif st.session_state.resume_result is not None:
                    go_to("review")
                else:
                    go_to("resume")
            st.caption("Start with resume preparation, then practise answering personalised questions.")
        with right:
            st.markdown(dedent("""
            <div class="hero-art" role="img" aria-label="Illustration of a resume, conversation and preparation journey">
              <div class="art-orb"></div>
              <div class="art-window">
                <div class="art-dots"><i></i><i></i><i></i></div>
                <div class="art-paper"><div class="art-avatar">✦</div><div class="art-lines"><b></b><i></i><i></i></div></div>
                <div class="art-line"></div><div class="art-line short"></div>
                <div class="art-tags"><i></i><i></i><i></i></div>
              </div>
              <div class="art-chat"><span>✦</span><div><b>Prepare with purpose</b><i></i><i></i></div></div>
              <div class="art-spark">✧</div>
            </div>
            """), unsafe_allow_html=True)
    st.subheader("Prepare your way")
    first, second = st.columns([1.3, 1], gap="medium")
    with first:
        feature_card("◫", "Resume analysis", "Extract skills, education and projects from your PDF resume.", "Available", "resume", "resume")
    with second:
        feature_card("◎", "Interview setup", "Choose your role and interview preferences after reviewing your profile.", "Available", "setup", "setup")
    a, b, c = st.columns(3, gap="medium")
    with a:
        feature_card("✦", "Personalised questions", "Questions adapted to your skills and target role.", "Available", "questions", "interview")
    with b:
        feature_card("◈", "Mock interviews", "A focused room for answering and reviewing interview questions.", "Available", "interview", "interview")
    with c:
        feature_card("↗", "AI feedback", "Review coaching scores, strengths and concrete next steps.", "Available", "feedback", "results")
    feature_card("↗", "Performance studio", "Save your coaching indicators and revisit your practice history.", "Available", "history", "history")
    with st.container(key="journey"):
        st.subheader("Your preparation journey")
        st.write("Upload your resume → Review your profile → Configure your interview → Practise → Review feedback")
        if st.button("View preparation progress", key="home-progress"):
            go_to("progress")
