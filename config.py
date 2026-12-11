"""
config.py — Central settings for DubFlow.
Every module imports constants from here. Never hardcode these elsewhere.
"""

# ── Groq models ────────────────────────────────────────────
WHISPER_MODEL        = "whisper-large-v3-turbo"
TRANSLATION_MODEL    = "openai/gpt-oss-120b"
TRANSLATION_FALLBACK = "openai/gpt-oss-20b"

# ── Pipeline limits ────────────────────────────────────────
MAX_VIDEO_MINUTES  = 120         # hard cap 2 hours (Pro tier)
AUDIO_CHUNK_SEC    = 300         # 5 min chunks for Groq Whisper
TRANSLATION_BATCH  = 10          # segments per LLM call
MAX_ATEMPO         = 1.25        # max speed-up factor (sounds natural)
AUDIO_SAMPLE_RATE  = 44100       # Hz for final dubbed track

# ── Plan limits ────────────────────────────────────────────
FREE_MAX_DURATION_SECONDS = 2700   # 45 minutes
FREE_MAX_JOBS_PER_DAY     = 3
PRO_MAX_DURATION_SECONDS  = 7200   # 2 hours
PRO_PRICE_INR             = 299

# No login yet, so everyone is on the free plan. Switch to PRO_MAX_DURATION_SECONDS
# for Emperor users once Supabase login is added.
ACTIVE_MAX_DURATION_SECONDS = FREE_MAX_DURATION_SECONDS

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
    "ta": "Tamil",
    "te": "Telugu",
    "bn": "Bengali",
    "mr": "Marathi",
    "ur": "Urdu",
    "nl": "Dutch",
    "sv": "Swedish",
    "tr": "Turkish",
    "vi": "Vietnamese",
    "th": "Thai",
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
    "ta": "ta-IN-ValluvarNeural",
    "te": "te-IN-MohanNeural",
    "bn": "bn-IN-BashkarNeural",
    "mr": "mr-IN-AarohiNeural",
    "ur": "ur-PK-AsadNeural",
    "nl": "nl-NL-ColetteNeural",
    "sv": "sv-SE-SofieNeural",
    "tr": "tr-TR-EmelNeural",
    "vi": "vi-VN-HoaiMyNeural",
    "th": "th-TH-PremwadeeNeural",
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
