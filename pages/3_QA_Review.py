"""
3_QA_Review.py — Side-by-side QA dashboard for reviewing dubbed segments.
"""

import streamlit as st
from services.db import get_all_jobs, get_outputs
from services.storage import get_public_url
from config import JobStatus, SUPPORTED_LANGUAGES

st.set_page_config(page_title="QA Review — DubFlow", page_icon="🔍", layout="wide")
st.title("🔍 QA Review Dashboard")

# Pick a completed job
jobs = get_all_jobs()
done_jobs = [j for j in jobs if j["status"] == JobStatus.DONE]

if not done_jobs:
    st.info("No completed jobs yet. Run a job first from **New Job**.")
    st.stop()

job_options = {f"{j['id'][:8]}... ({j['created_at'].strftime('%d %b %H:%M')})": j for j in done_jobs}
selected_label = st.selectbox("Select a completed job", list(job_options.keys()))
job = job_options[selected_label]

outputs = get_outputs(job["id"])
if not outputs:
    st.warning("No outputs found for this job.")
    st.stop()

# Pick a language
lang_options = {SUPPORTED_LANGUAGES.get(o["language"], o["language"]): o for o in outputs}
selected_lang_label = st.selectbox("Select language", list(lang_options.keys()))
output = lang_options[selected_lang_label]

# Show side-by-side video players
st.subheader("Original vs Dubbed")
col1, col2 = st.columns(2)

with col1:
    st.write("**Original video**")
    try:
        orig_url = get_public_url(job["source_ref"])
        st.video(orig_url)
    except Exception:
        st.info("Original video not available for preview.")

with col2:
    st.write(f"**Dubbed: {selected_lang_label}**")
    try:
        dubbed_url = get_public_url(output["video_path"])
        st.video(dubbed_url)
    except Exception:
        st.info("Dubbed video not available for preview.")

# Download buttons
st.divider()
col3, col4 = st.columns(2)
with col3:
    try:
        video_url = get_public_url(output["video_path"])
        st.markdown(f"[📥 Download dubbed video]({video_url})")
    except Exception:
        pass
with col4:
    try:
        srt_url = get_public_url(output["srt_path"])
        st.markdown(f"[📄 Download SRT subtitles]({srt_url})")
    except Exception:
        pass