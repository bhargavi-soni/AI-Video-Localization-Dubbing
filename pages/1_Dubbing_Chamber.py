"""
1_Dubbing_Chamber.py — DubFlow | The Dubbing Chamber
Same dark crimson + gold drama theme as app.py and the cinematic intro.
"""

import os
import base64
from pathlib import Path
import streamlit as st
from config import SUPPORTED_LANGUAGES
from services.db import create_job, create_tables
from services.auth import require_user
from services.usage import check_daily_allowance
from services.storage import upload_file
from pipeline.orchestrator import run_pipeline

st.set_page_config(
    page_title="Dubbing Chamber — DubFlow",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@700;900&family=Nunito:wght@400;700&display=swap');

html, body, .stApp {
    background: #080408;
    font-family: 'Nunito', sans-serif;
}
header, footer { visibility: hidden; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #110508 0%, #080408 100%);
    border-right: 1px solid #3d0a0a;
}
[data-testid="stSidebar"] * { color: #d4a853 !important; }

/* Page title */
.page-header {
    text-align: center;
    padding: 2.5rem 1rem 1rem;
}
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
@keyframes goldShimmer {
    0%,100% { background-position: 0% 50%; }
    50%      { background-position: 100% 50%; }
}
.page-sub {
    font-family: 'Cinzel', serif;
    color: #5a3d10;
    letter-spacing: 0.25em;
    font-size: 0.8rem;
    text-transform: uppercase;
    margin-top: 0.4rem;
}
.ink-line {
    width: 40%;
    height: 1px;
    background: linear-gradient(90deg, transparent, #d4a853, transparent);
    margin: 1.2rem auto 2rem;
}

/* Upload card */
.upload-card {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00;
    border-radius: 4px;
    padding: 2rem;
    max-width: 760px;
    margin: 0 auto 1.5rem;
    position: relative;
}
.upload-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #8b2020, #d4a853, #8b2020);
}
.card-label {
    font-family: 'Cinzel', serif;
    font-size: 0.8rem;
    letter-spacing: 0.2em;
    color: #8b6914;
    text-transform: uppercase;
    margin-bottom: 0.8rem;
}

/* Override Streamlit widget colors */
[data-testid="stFileUploader"] {
    background: #0d0308 !important;
    border: 1px dashed #3d1a00 !important;
    border-radius: 4px !important;
}
[data-testid="stFileUploader"] * { color: #8b6914 !important; }

[data-testid="stMultiSelect"] > div {
    background: #0d0308 !important;
    border-color: #3d1a00 !important;
    color: #d4a853 !important;
}

/* Start button */
.stButton > button {
    font-family: 'Cinzel', serif !important;
    font-weight: 700 !important;
    letter-spacing: 0.15em !important;
    color: #080408 !important;
    background: linear-gradient(135deg, #f5d060, #d4a853, #f5d060) !important;
    background-size: 200% 200% !important;
    border: none !important;
    border-radius: 2px !important;
    padding: 0.8rem 3rem !important;
    text-transform: uppercase !important;
    animation: goldPulse 2s ease-in-out infinite !important;
    width: 100% !important;
    margin-top: 1rem !important;
}
@keyframes goldPulse {
    0%,100% { box-shadow: 0 0 20px rgba(212,168,83,0.5); }
    50%      { box-shadow: 0 0 40px rgba(212,168,83,1); }
}

/* Progress area */
.stProgress > div > div {
    background: linear-gradient(90deg, #8b2020, #d4a853) !important;
}

/* Success / error boxes */
.stSuccess, .stError, .stInfo {
    font-family: 'Cinzel', serif !important;
    background: #0d0308 !important;
    border-color: #3d1a00 !important;
    color: #d4a853 !important;
}


/* Bordered containers act as the gold-topped cards */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00 !important;
    border-top: 2px solid #d4a853 !important;
    border-radius: 4px !important;
    padding: 0.5rem 1rem 1rem;
    max-width: 760px;
    margin: 0 auto 1.5rem;
}


/* Page links (Scroll Archive / Review Chamber) */
[data-testid="stPageLink"] a {
    font-family: 'Cinzel', serif;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #d4a853 !important;
    background: transparent;
    border: 1px solid #d4a853;
    border-radius: 2px;
    justify-content: center;
}
[data-testid="stPageLink"] a:hover { background: rgba(212,168,83,0.12); }
[data-testid="stPageLink"] a * { color: #d4a853 !important; }

/* Steps row */
.steps-row {
    display: flex;
    justify-content: center;
    gap: 1rem;
    max-width: 760px;
    margin: 0 auto 2rem;
    flex-wrap: wrap;
}
.step-pill {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00;
    border-radius: 2px;
    padding: 0.6rem 1.2rem;
    text-align: center;
    flex: 1;
    min-width: 100px;
}
.step-pill .ico { font-size: 1.3rem; display: block; }
.step-pill .lbl {
    font-family: 'Cinzel', serif;
    font-size: 0.65rem;
    color: #5a3d10;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-top: 0.3rem;
}

/* Quiet royal companion — compact, refined, and responsive */
.royal-result {
    width: min(100%, 900px);
    margin: 1.25rem auto 1.75rem;
    padding: 1rem 1.5rem;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 1.1rem;
    background: linear-gradient(110deg, rgba(39,13,25,.72), rgba(13,3,8,.92));
    border: 1px solid rgba(212,168,83,.34);
    border-left: 2px solid #c99a4a;
    border-radius: 8px;
    box-shadow: 0 12px 32px rgba(0,0,0,.2);
}
.royal-cat-wrap {
    flex: 0 0 150px;
    width: 150px;
    line-height: 0;
    filter: drop-shadow(0 8px 14px rgba(212,168,83,.13));
}
.royal-cat {
    display: block;
    width: 100%;
    height: auto;
    overflow: visible;
}
.royal-message { flex: 1; min-width: 0; text-align: left; }
.royal-kicker {
    color: #c99a4a;
    font: 700 .68rem 'Cinzel', serif;
    letter-spacing: .19em;
    text-transform: uppercase;
}
.royal-title {
    color: #f1dfbd;
    font: 700 clamp(1.15rem, 2.5vw, 1.65rem) 'Cinzel', serif;
    margin: .35rem 0;
}
.royal-note {
    color: #b9a58e;
    margin-top: .35rem;
    font: .92rem 'Nunito', sans-serif;
}
@media (max-width: 560px) {
    .royal-result { gap: .55rem; padding: .85rem .7rem; }
    .royal-cat-wrap { flex-basis: 112px; width: 112px; }
    .royal-message { text-align: left; }
}
@media (prefers-reduced-motion: reduce) {
    .royal-cat { animation: none !important; }
}

</style>

<div class="page-header">
    <div class="page-title">✦ New Dubbing Scroll ✦</div>
    <div class="page-sub">Upload · Translate · Dub · Download</div>
    <div class="ink-line"></div>
</div>

<div class="steps-row">
    <div class="step-pill"><span class="ico">📜</span><div class="lbl">Upload</div></div>
    <div class="step-pill"><span class="ico">👂</span><div class="lbl">Transcribe</div></div>
    <div class="step-pill"><span class="ico">🗺️</span><div class="lbl">Translate</div></div>
    <div class="step-pill"><span class="ico">🔔</span><div class="lbl">Dub</div></div>
    <div class="step-pill"><span class="ico">🏆</span><div class="lbl">Download</div></div>
</div>
""", unsafe_allow_html=True)

user = require_user()
allowed, used, limit = check_daily_allowance(user['id'], user['is_guest'])
st.info('Daily allowance: ' + str(used) + '/' + str(limit) + ' jobs used.')
if not allowed:
    st.warning('You have used today’s dubbing allowance. Please try again tomorrow.')
    st.stop()

# ── Ensure DB tables exist ──────────────────────────────────
try:
    create_tables()
except Exception:
    pass  # DB may not be set up yet during dev

# ── Upload form ─────────────────────────────────────────────
with st.container(border=True):
    st.markdown('<div class="card-label">📜 &nbsp; Your Video Scroll</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Upload your video (MP4 · MOV · AVI · max 200 MB)",
        type=["mp4", "mov", "avi"],
        label_visibility="collapsed",
    )

with st.container(border=True):
    st.markdown('<div class="card-label">🌏 &nbsp; Target Kingdoms (Languages)</div>', unsafe_allow_html=True)
    target_languages = st.multiselect(
        "Choose languages",
        options=list(SUPPORTED_LANGUAGES.keys()),
        format_func=lambda k: f"{SUPPORTED_LANGUAGES[k]}",
        default=["es"],
        label_visibility="collapsed",
    )

# ── Start button ────────────────────────────────────────────
if uploaded_file and target_languages:
    if st.button("✦ Begin Dubbing ✦", type="primary"):
        os.makedirs("uploads", exist_ok=True)
        local_path = os.path.join("uploads", uploaded_file.name)
        with open(local_path, "wb") as f:
            f.write(uploaded_file.read())

        job_id = create_job("upload", uploaded_file.name, target_languages, user["id"])
        st.success(f"✦ Scroll received — Job ID: {job_id[:8]}...")

        progress_bar = st.progress(0, text="Preparing the pipeline...")
        status_box   = st.empty()

        with st.spinner("The pipeline is running — this takes a few minutes..."):
            result = run_pipeline(
                job_id=job_id,
                video_path=local_path,
                target_languages=target_languages,
            )

        if result["success"]:
            st.balloons()
            st.success("✦ Dubbing complete! Your scroll is waiting in the Scroll Archive.")
            mascot_path = Path(__file__).resolve().parent.parent / "assets" / "dubflow_royal_cat.svg"
            with mascot_path.open("rb") as mascot_file:
                mascot_data = base64.b64encode(mascot_file.read()).decode("ascii")
            st.markdown(f"""
            <section class="royal-result">
                <div class="royal-cat-wrap">
                    <img class="royal-cat" src="data:image/svg+xml;base64,{mascot_data}" alt="An elegant crowned cat giving a quiet royal nod">
                </div>
                <div class="royal-message">
                    <div class="royal-kicker">✦ The Royal Seal ✦</div>
                    <div class="royal-title">Your dub is ready.</div>
                    <div class="royal-note">Approved by the court. Ready for its next journey.</div>
                </div>
            </section>
            """, unsafe_allow_html=True)
            link_a, link_b = st.columns(2)
            with link_a:
                st.page_link("pages/2_Scroll_Archive.py", label="✦ Open the Scroll Archive ✦", use_container_width=True)
            with link_b:
                st.page_link("pages/3_Review_Chamber.py", label="✦ Compare in the Review Chamber ✦", use_container_width=True)
        else:
            st.error(f"Pipeline failed: {result.get('error')}")

elif uploaded_file and not target_languages:
    st.info("✦ Select at least one target language to continue.")
elif not uploaded_file:
    st.info("✦ Upload a video scroll to begin your journey.")
