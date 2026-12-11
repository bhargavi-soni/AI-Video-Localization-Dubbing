"""Composition layer for the standalone audio intelligence experiments."""
from .emotion import classify_emotion
from .quality import analyze_quality


def analyze_audio(audio_path: str) -> dict:
    """Run lightweight quality checks and report optional modules as separate."""
    quality = analyze_quality(audio_path)
    emotion = classify_emotion(audio_path)
    return {
        "audio_quality": quality,
        "emotion_analysis": emotion,
        "separation": {
            "available": False,
            "note": "Vocal/accompaniment separation is opt-in; call separate_vocals() explicitly.",
        },
        "warnings": [
            "Signal metrics are indicators, not a full intelligibility or perceptual-quality score.",
            "Emotion labels depend on the selected checkpoint and require human validation.",
            "Vocal/accompaniment separation does not guarantee dialogue/music/SFX isolation.",
        ],
    }
