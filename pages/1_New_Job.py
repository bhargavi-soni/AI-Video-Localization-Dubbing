"""
1_New_Job.py — Upload a video and start a new dubbing job.
"""

import os
import streamlit as st
from config import SUPPORTED_LANGUAGES
from services.db import create_job, update_job_status, create_tables
from services.storage import upload_file
from pipeline.orchestrator import run_pipeline

st.set_page_config(page_title="New Job — DubFlow", page_icon="📤")
st.title("📤 New Dubbing Job")

# Make sure DB tables exist
create_tables()

uploaded_file = st.file_uploader(
    "Upload your video (MP4, max 10 minutes)",
    type=["mp4", "mov", "avi"],
)

target_languages = st.multiselect(
    "Target languages",
    options=list(SUPPORTED_LANGUAGES.keys()),
    format_func=lambda k: SUPPORTED_LANGUAGES[k],
    default=["es"],
)

if uploaded_file and target_languages:
    if st.button("🚀 Start Dubbing", type="primary"):
        # Save uploaded file locally
        os.makedirs("uploads", exist_ok=True)
        local_path = os.path.join("uploads", uploaded_file.name)
        with open(local_path, "wb") as f:
            f.write(uploaded_file.read())

        # Create job in DB
        job_id = create_job("upload", uploaded_file.name, target_languages)
        st.success(f"Job created! ID: `{job_id}`")

        # Run pipeline with live progress
        progress_bar = st.progress(0, text="Starting pipeline...")
        status_text  = st.empty()

        def progress_callback(status: str, pct: int):
            progress_bar.progress(pct / 100, text=f"{status} ({pct}%)")
            status_text.write(f"**Current stage:** {status}")

        with st.spinner("Processing your video..."):
            result = run_pipeline(
                job_id=job_id,
                video_path=local_path,
                target_languages=target_languages,
            )

        if result["success"]:
            st.balloons()
            st.success("✅ Dubbing complete!")
            st.write("Go to **My Jobs** to download your dubbed videos.")
        else:
            st.error(f"❌ Pipeline failed: {result.get('error')}")
elif not target_languages:
    st.info("Please select at least one target language.")