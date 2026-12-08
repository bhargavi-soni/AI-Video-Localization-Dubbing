"""
config.py — Central settings for DubFlow.
Every module imports constants from here. Never hardcode these elsewhere.
"""

# ── Groq models ────────────────────────────────────────────
WHISPER_MODEL        = "whisper-large-v3-turbo"
TRANSLATION_MODEL    = "llama-3.3-70b-versatile"
TRANSLATION_FALLBACK = "llama-3.1-8b-instant"

# ── Pipeline limits ────────────────────────────────────────
MAX_VIDEO_MINUTES  = 10          # hard cap; configurable via .env
AUDIO_CHUNK_SEC    = 300         # 5 min chunks for Groq Whisper
TRANSLATION_BATCH  = 10          # segments per LLM call
MAX_ATEMPO         = 1.25        # max speed-up factor (sounds natural)
AUDIO_SAMPLE_RATE  = 44100       # Hz for final dubbed track

# ── Supported languages ────────────────────────────────────
SUPPORTED_LANGUAGES = {
    "es": "Spanish",
    "hi": "Hindi",
    "fr": "French",
    "de": "German",
    "pt": "Portuguese",
    "it": "Italian",
    "ja": "Japanese",
    "zh": "Chinese (Simplified)",
    "ar": "Arabic",
    "ko": "Korean",
}

# ── TTS voices (edge-tts) ──────────────────────────────────
# Full list: https://github.com/rany2/edge-tts#voices
TTS_VOICES = {
    "es": "es-ES-AlvaroNeural",
    "hi": "hi-IN-MadhurNeural",
    "fr": "fr-FR-HenriNeural",
    "de": "de-DE-ConradNeural",
    "pt": "pt-BR-AntonioNeural",
    "it": "it-IT-DiegoNeural",
    "ja": "ja-JP-KeitaNeural",
    "zh": "zh-CN-YunxiNeural",
    "ar": "ar-SA-HamedNeural",
    "ko": "ko-KR-InJoonNeural",
    "en": "en-US-ChristopherNeural",
}

# ── Job status values ──────────────────────────────────────
# These are the exact strings stored in the Neon database.
class JobStatus:
    QUEUED       = "queued"
    INGESTING    = "ingesting"
    TRANSCRIBING = "transcribing"
    TRANSLATING  = "translating"
    DUBBING      = "dubbing"
    ASSEMBLING   = "assembling"
    DONE         = "done"
    FAILED       = "failed"
    