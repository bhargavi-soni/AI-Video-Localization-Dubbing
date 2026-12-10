"""
2_My_Jobs.py — View all dubbing jobs and their status.
"""

import streamlit as st
from services.db import get_all_jobs, get_outputs
from services.storage import get_public_url
from config import JobStatus

st.set_page_config(page_title="My Jobs — DubFlow", page_icon="📋")
st.title("📋 My Jobs")

if st.button("🔄 Refresh"):
    st.rerun()

jobs = get_all_jobs()

if not jobs:
    st.info("No jobs yet. Go to **New Job** to get started.")
else:
    for job in jobs:
        status = job["status"]

        # Pick an icon for the status
        icon = {
            JobStatus.QUEUED:       "⏳",
            JobStatus.INGESTING:    "📥",
            JobStatus.TRANSCRIBING: "🎤",
            JobStatus.TRANSLATING:  "🌍",
            JobStatus.DUBBING:      "🔊",
            JobStatus.ASSEMBLING:   "🎬",
            JobStatus.DONE:         "✅",
            JobStatus.FAILED:       "❌",
        }.get(status, "❓")

        with st.expander(f"{icon} Job `{job['id'][:8]}...` — {status} ({job['progress']}%)"):
            st.write(f"**Created:** {job['created_at']}")
            st.write(f"**Languages:** {job['target_languages']}")
            st.write(f"**Source:** {job['source_ref']}")

            if status == JobStatus.FAILED:
                st.error(f"Error: {job['error_message']}")

            if status == JobStatus.DONE:
                outputs = get_outputs(job["id"])
                for out in outputs:
                    lang = out["language"]
                    st.write(f"**{lang.upper()} outputs:**")
                    try:
                        video_url = get_public_url(out["video_path"])
                        srt_url   = get_public_url(out["srt_path"])
                        st.markdown(f"[📥 Download dubbed video]({video_url})")
                        st.markdown(f"[📄 Download SRT subtitles]({srt_url})")
                    except Exception as e:
                        st.warning(f"Could not get download link: {e}")