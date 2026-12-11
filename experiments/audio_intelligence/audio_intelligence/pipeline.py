from .quality import analyze_quality
from .emotion import classify_emotion

def analyze_audio(audio_path: str) -> dict:
    return {
        "audio_quality": analyze_quality(audio_path),
        "emotion_analysis": classify_emotion(audio_path),
        "separation": {
            "available": False,
            "note": "Run separate_vocals() separately when Demucs is installed."
        },
        "warnings": [
            "Emotion predictions require human review.",
            "Quality metrics are signal indicators, not a full intelligibility score."
        ]
    }