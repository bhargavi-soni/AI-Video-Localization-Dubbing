"""
3_Review_Chamber.py — DubFlow | The Review Chamber
Side-by-side QA: original video vs dubbed video, plus downloads.
Same dark crimson + gold drama theme as the rest of DubFlow.
"""

import os
import streamlit as st
from config import JobStatus, SUPPORTED_LANGUAGES
from services.db import get_all_jobs, get_outputs
from services.auth import require_user
from services.storage import get_public_url

st.set_page_config(
    page_title="Review Chamber — DubFlow",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@700;900&family=Nunito:wght@400;700&display=swap');

html, body, .stApp { background: #080408; font-family: 'Nunito', sans-serif; }
header, footer { visibility: hidden; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #110508 0%, #080408 100%);
    border-right: 1px solid #3d0a0a;
}
[data-testid="stSidebar"] * { color: #d4a853 !important; }

.page-header { text-align: center; padding: 2.5rem 1rem 1rem; }
.page-title {
    font-family: 'Cinzel', serif;
    font-size: clamp(1.8rem, 4vw, 3rem);
    font-weight: 900;
    background: linear-gradient(135deg, #f5d060, #d4a853, #fff8e7, #d4a853);
    background-size: 200% 200%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    animation: goldShimmer 4s ease infinite;
    letter-spacing: 0.05em;
}
@keyframes goldShimmer { 0%,100% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } }
.page-sub {
    font-family: 'Cinzel', serif; color: #5a3d10; letter-spacing: 0.25em;
    font-size: 0.8rem; text-transform: uppercase; margin-top: 0.4rem;
}
.ink-line {
    width: 40%; height: 1px; margin: 1.2rem auto 2rem;
    background: linear-gradient(90deg, transparent, #d4a853, transparent);
}

.panel {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00; border-radius: 4px; padding: 1rem 1.2rem 0.4rem; position: relative;
}
.panel::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #8b2020, #d4a853, #8b2020);
}
.panel-label {
    font-family: 'Cinzel', serif; font-size: 0.8rem; letter-spacing: 0.2em;
    color: #8b6914; text-transform: uppercase; margin-bottom: 0.6rem;
}
.note { color: #8b6914; font-size: 0.85rem; padding: 2rem 0.5rem; text-align: center; }

label, [data-testid="stWidgetLabel"] * {
    font-family: 'Cinzel', serif !important; color: #8b6914 !important;
    letter-spacing: 0.12em; font-size: 0.8rem !important; text-transform: uppercase;
}
[data-baseweb="select"] > div { background: #0d0308 !important; border-color: #3d1a00 !important; color: #d4a853 !important; }

.dl { text-align: center; margin-top: 1.5rem; }
.dl a {
    display: inline-block; font-family: 'Cinzel', serif; font-size: 0.8rem; letter-spacing: 0.15em;
    text-transform: uppercase; text-decoration: none; color: #080408 !important;
    background: linear-gradient(135deg, #f5d060, #d4a853); padding: 0.7rem 1.8rem;
    margin: 0.3rem 0.5rem; border-radius: 2px;
}
.dl a.alt { background: transparent; color: #d4a853 !important; border: 1px solid #d4a853; }

.empty {
    max-width: 700px; margin: 2rem auto; text-align: center; padding: 2.5rem;
    border: 1px dashed #3d1a00; color: #8b6914; font-family: 'Cinzel', serif; letter-spacing: 0.1em;
}
</style>

<div class="page-header">
    <div class="page-title">✦ The Review Chamber ✦</div>
    <div class="page-sub">Compare the original with the dub</div>
    <div class="ink-line"></div>
</div>
""", unsafe_allow_html=True)


user = require_user()


def empty(msg: str) -> None:
    """Show a themed empty-state box and stop the page."""
    st.markdown(f'<div class="empty">✦ {msg} ✦</div>', unsafe_allow_html=True)
    st.stop()


try:
    jobs = get_all_jobs(user['id'])
except Exception as e:
    st.error(f"The chamber could not be opened: {e}")
    st.stop()

done_jobs = [j for j in jobs if j["status"] == JobStatus.DONE]
if not done_jobs:
    empty("No finished scrolls yet. Complete a dub in the Dubbing Chamber first.")


def job_label(j: dict) -> str:
    created = j.get("created_at")
    when = created.strftime("%d %b %H:%M") if hasattr(created, "strftime") else ""
    return f"{j['id'][:8]} · {j.get('source_ref', '')} · {when}"


job_map = {job_label(j): j for j in done_jobs}
pick_a, pick_b = st.columns(2)
with pick_a:
    job = job_map[st.selectbox("Scroll", list(job_map.keys()))]

outputs = get_outputs(job["id"])
if not outputs:
    empty("This scroll has no outputs.")

lang_map = {SUPPORTED_LANGUAGES.get(o["language"], o["language"]): o for o in outputs}
with pick_b:
    lang_name = st.selectbox("Language", list(lang_map.keys()))
output = lang_map[lang_name]

st.markdown("<br>", unsafe_allow_html=True)
left, right = st.columns(2)

with left:
    st.markdown('<div class="panel"><div class="panel-label">✦ Original</div>', unsafe_allow_html=True)
    # Uploads made in the Dubbing Chamber are saved locally under uploads/<filename>.
    local_original = os.path.join("uploads", str(job.get("source_ref", "")))
    try:
        if os.path.isfile(local_original):
            st.video(local_original)
        else:
            st.video(get_public_url(job["source_ref"]))
    except Exception:
        st.markdown('<div class="note">Original video is not available for preview.</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

dubbed_url = None
with right:
    st.markdown(f'<div class="panel"><div class="panel-label">✦ Dubbed · {lang_name}</div>', unsafe_allow_html=True)
    try:
        dubbed_url = get_public_url(output["video_path"])
        st.video(dubbed_url)
    except Exception:
        st.markdown('<div class="note">Dubbed video is not available for preview.</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

links = ""
try:
    links += f'<a href="{get_public_url(output["video_path"])}" target="_blank">Download dubbed video</a>'
except Exception:
    pass
try:
    links += f'<a class="alt" href="{get_public_url(output["srt_path"])}" target="_blank">Download SRT subtitles</a>'
except Exception:
    pass
if links:
    st.markdown(f'<div class="dl">{links}</div>', unsafe_allow_html=True)
