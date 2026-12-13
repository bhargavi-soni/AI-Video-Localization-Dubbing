"""
2_Scroll_Archive.py — DubFlow | The Scroll Archive
All dubbing jobs, their progress, and download links.
Same dark crimson + gold drama theme as the intro, app.py and the Dubbing Chamber.
"""

import streamlit as st
from config import JobStatus, SUPPORTED_LANGUAGES
from services.db import get_all_jobs, get_outputs
from services.auth import require_user
from services.storage import get_public_url

st.set_page_config(
    page_title="Scroll Archive — DubFlow",
    page_icon="📜",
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

/* Stat tiles */
.stat-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; max-width: 900px; margin: 0 auto 2rem; }
.stat {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00; border-radius: 4px;
    padding: 1rem 0.5rem; text-align: center; position: relative; overflow: hidden;
}
.stat::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #8b2020, #d4a853, #8b2020);
}
.stat-num {
    font-family: 'Cinzel', serif; font-size: 1.8rem; font-weight: 900;
    background: linear-gradient(135deg, #f5d060, #d4a853);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
}
.stat-lbl { font-family: 'Cinzel', serif; color: #5a3d10; font-size: 0.65rem; letter-spacing: 0.15em; text-transform: uppercase; }

/* Job card */
.job-card {
    background: linear-gradient(135deg, #110508, #0d0308);
    border: 1px solid #3d1a00; border-radius: 4px;
    padding: 1.2rem 1.5rem; max-width: 900px; margin: 1rem auto 0.2rem; position: relative;
}
.job-card::before {
    content: ''; position: absolute; top: 0; left: 0; bottom: 0; width: 3px;
    background: linear-gradient(180deg, #8b2020, #d4a853);
}
.job-card.done::before   { background: linear-gradient(180deg, #d4a853, #f5d060); }
.job-card.failed::before { background: #c0392b; }
.job-top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; }
.job-id { font-family: 'Cinzel', serif; color: #d4a853; letter-spacing: 0.1em; font-size: 0.95rem; }
.badge {
    font-family: 'Cinzel', serif; font-size: 0.65rem; letter-spacing: 0.2em; text-transform: uppercase;
    padding: 0.25rem 0.8rem; border: 1px solid #d4a853; color: #d4a853; border-radius: 2px;
}
.badge.done   { background: rgba(212,168,83,0.15); color: #f5d060; }
.badge.failed { border-color: #c0392b; color: #e8806f; background: rgba(192,57,43,0.12); }
.job-meta { color: #8b6914; font-size: 0.85rem; margin-top: 0.5rem; }
.bar { height: 6px; background: #1a0a0a; border-radius: 3px; margin-top: 0.8rem; overflow: hidden; }
.bar > div { height: 100%; background: linear-gradient(90deg, #8b2020, #d4a853); }

/* Expander + buttons */
[data-testid="stExpander"] { background: #0d0308; border: 1px solid #2d0d0d; border-radius: 4px; max-width: 900px; margin: 0 auto; }
[data-testid="stExpander"] * { color: #d4a853; }
.dl a {
    display: inline-block; font-family: 'Cinzel', serif; font-size: 0.75rem; letter-spacing: 0.15em;
    text-transform: uppercase; text-decoration: none; color: #080408 !important;
    background: linear-gradient(135deg, #f5d060, #d4a853); padding: 0.5rem 1.2rem;
    margin: 0.3rem 0.5rem 0.3rem 0; border-radius: 2px;
}
.dl a.alt { background: transparent; color: #d4a853 !important; border: 1px solid #d4a853; }
.lang-title { font-family: 'Cinzel', serif; color: #8b6914; letter-spacing: 0.2em; font-size: 0.8rem; margin-top: 0.8rem; }

.stButton > button {
    font-family: 'Cinzel', serif !important; letter-spacing: 0.15em !important;
    color: #d4a853 !important; background: transparent !important;
    border: 1px solid #d4a853 !important; border-radius: 2px !important; text-transform: uppercase !important;
}
.stButton > button:hover { background: rgba(212,168,83,0.12) !important; }

.empty {
    max-width: 700px; margin: 2rem auto; text-align: center; padding: 2.5rem;
    border: 1px dashed #3d1a00; color: #8b6914; font-family: 'Cinzel', serif; letter-spacing: 0.1em;
}
@media (max-width: 700px) { .stat-row { grid-template-columns: 1fr 1fr; } }
</style>

<div class="page-header">
    <div class="page-title">✦ The Scroll Archive ✦</div>
    <div class="page-sub">Every scroll you have dubbed</div>
    <div class="ink-line"></div>
</div>
""", unsafe_allow_html=True)

user = require_user()

STATUS_ICON = {
    JobStatus.QUEUED: "⏳", JobStatus.INGESTING: "📥", JobStatus.TRANSCRIBING: "👂",
    JobStatus.TRANSLATING: "🗺️", JobStatus.DUBBING: "🔔", JobStatus.ASSEMBLING: "🎬",
    JobStatus.DONE: "🏆", JobStatus.FAILED: "✖",
}

_, mid, _ = st.columns([2, 1, 2])
with mid:
    if st.button("✦ Refresh ✦"):
        st.rerun()

try:
    jobs = get_all_jobs(user['id'])
except Exception as e:
    st.error(f"The archive could not be opened: {e}")
    st.stop()

if not jobs:
    st.markdown('<div class="empty">✦ The archive is empty ✦<br><br>'
                'Visit the Dubbing Chamber to create your first scroll.</div>', unsafe_allow_html=True)
    st.stop()

done_n = sum(1 for j in jobs if j["status"] == JobStatus.DONE)
failed_n = sum(1 for j in jobs if j["status"] == JobStatus.FAILED)
running_n = len(jobs) - done_n - failed_n

st.markdown(f"""
<div class="stat-row">
    <div class="stat"><div class="stat-num">{len(jobs)}</div><div class="stat-lbl">Scrolls</div></div>
    <div class="stat"><div class="stat-num">{done_n}</div><div class="stat-lbl">Completed</div></div>
    <div class="stat"><div class="stat-num">{running_n}</div><div class="stat-lbl">In Progress</div></div>
    <div class="stat"><div class="stat-num">{failed_n}</div><div class="stat-lbl">Failed</div></div>
</div>
""", unsafe_allow_html=True)

for job in jobs:
    status = job["status"]
    pct = int(job.get("progress") or 0)
    css = "done" if status == JobStatus.DONE else "failed" if status == JobStatus.FAILED else ""
    langs = ", ".join(SUPPORTED_LANGUAGES.get(c, c) for c in (job.get("target_languages") or []))
    created = job.get("created_at")
    created_txt = created.strftime("%d %b %Y, %H:%M") if hasattr(created, "strftime") else str(created)

    st.markdown(f"""
    <div class="job-card {css}">
        <div class="job-top">
            <div class="job-id">✦ Scroll {job['id'][:8]}</div>
            <div class="badge {css}">{STATUS_ICON.get(status, '?')} {status} · {pct}%</div>
        </div>
        <div class="job-meta">{job.get('source_ref', '')} &nbsp;·&nbsp; {langs} &nbsp;·&nbsp; {created_txt}</div>
        <div class="bar"><div style="width:{pct}%"></div></div>
    </div>
    """, unsafe_allow_html=True)

    if status == JobStatus.FAILED:
        with st.expander("Why did this fail?"):
            st.write(job.get("error_message") or "No error message was recorded.")

    if status == JobStatus.DONE:
        with st.expander("Download your dubbed scrolls"):
            try:
                outputs = get_outputs(job["id"])
            except Exception as e:
                outputs = []
                st.warning(f"Could not load outputs: {e}")
            for out in outputs:
                lang_name = SUPPORTED_LANGUAGES.get(out["language"], out["language"])
                st.markdown(f'<div class="lang-title">✦ {lang_name}</div>', unsafe_allow_html=True)
                try:
                    v = get_public_url(out["video_path"])
                    s = get_public_url(out["srt_path"])
                    st.markdown(
                        f'<div class="dl"><a href="{v}" target="_blank">Dubbed video</a>'
                        f'<a class="alt" href="{s}" target="_blank">SRT subtitles</a></div>',
                        unsafe_allow_html=True,
                    )
                except Exception as e:
                    st.warning(f"Could not create a download link: {e}")
