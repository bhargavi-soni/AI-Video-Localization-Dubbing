"""
app.py — DubFlow
Minimal home — same dark gold theme, single button to start dubbing.
The cinematic intro (dubflow-intro.html) is the real landing experience.
"""

import streamlit as st

st.set_page_config(
    page_title="DubFlow 🎬",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@700;900&display=swap');

html, body, .stApp { background: #080408; }
header, footer { visibility: hidden; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #110508 0%, #080408 100%);
    border-right: 1px solid #3d0a0a;
}
[data-testid="stSidebar"] * { color: #d4a853 !important; }

.wrap {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: 80vh;
    text-align: center;
}
.title {
    font-family: 'Cinzel', serif;
    font-size: clamp(3rem, 9vw, 7rem);
    font-weight: 900;
    background: linear-gradient(135deg, #f5d060 0%, #d4a853 30%, #fff8e7 50%, #d4a853 70%, #c8960c 100%);
    background-size: 200% 200%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    animation: goldShimmer 4s ease infinite;
    letter-spacing: 0.05em;
}
@keyframes goldShimmer {
    0%,100% { background-position: 0% 50%; }
    50%      { background-position: 100% 50%; }
}
.sub {
    font-family: 'Cinzel', serif;
    color: #5a3d10;
    letter-spacing: 0.3em;
    font-size: 0.9rem;
    text-transform: uppercase;
    margin: 0.5rem 0 2rem;
}
.line {
    width: 300px; height: 1px;
    background: linear-gradient(90deg, transparent, #d4a853, transparent);
    margin: 1rem auto 2.5rem;
}
.btn {
    font-family: 'Cinzel', serif;
    font-size: 1rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    color: #080408;
    background: linear-gradient(135deg, #f5d060, #d4a853, #f5d060);
    background-size: 200% 200%;
    padding: 1rem 3.5rem;
    border-radius: 2px;
    text-decoration: none;
    text-transform: uppercase;
    display: inline-block;
    animation: glow 2s ease-in-out infinite;
}
@keyframes glow {
    0%,100% { box-shadow: 0 0 20px rgba(212,168,83,0.6); background-position: 0% 50%; }
    50%      { box-shadow: 0 0 50px rgba(212,168,83,1);   background-position: 100% 50%; }
}
</style>

<div class="wrap">
    <div class="title">DubFlow</div>
    <div class="sub">✦ &nbsp; AI Video Localization &nbsp; ✦</div>
    <div class="line"></div>
    <a href="/Dubbing_Chamber" class="btn" target="_self">✦ Begin Dubbing ✦</a>
</div>
""", unsafe_allow_html=True)
