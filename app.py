"""
app.py — DubFlow Streamlit entry point.
This is the page users see first.
"""

import streamlit as st

st.set_page_config(
    page_title="DubFlow",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🎬 DubFlow")
st.subheader("AI-powered video dubbing — free, fast, multilingual")

st.markdown("""
Welcome to **DubFlow**! Upload a video and get it dubbed into multiple languages
using AI transcription, translation, and neural voice synthesis.

### How it works
1. 📤 **Upload** your video (MP4, up to 10 minutes)
2. 🌍 **Choose** your target languages
3. ⚙️ **DubFlow processes** it through the AI pipeline
4. 📥 **Download** your dubbed video + SRT subtitles

### Get started
👈 Click **New Job** in the sidebar to upload your first video.
""")

st.divider()
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Supported Languages", "10+")
with col2:
    st.metric("Cost", "$0")
with col3:
    st.metric("Processing Time", "~2 min/min of video")