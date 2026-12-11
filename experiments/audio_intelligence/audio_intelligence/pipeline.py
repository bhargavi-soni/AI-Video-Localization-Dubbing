"""Orchestration for standalone audio intelligence experiments."""
from .emotion import classify_emotion
from .quality import analyze_quality


def analyze_audio(audio_path: str) -> dict:
    quality = analyze_quality(audio_path)
    emotion = classify_emotion(audio_path)
    warnings = list(quality.get("warnings", []))
    if not emotion.get("available"):
        warnings.append("Emotion analysis is unavailable or not configured.")

    return {
        "audio_quality": quality,
        "emotion_analysis": emotion,
        "separation": {
            "available": False,
            "note": (
                "Vocal separation is an explicit optional operation. "
                "Call separate_vocals() separately when Demucs is installed."
            ),
        },
        "warnings": warnings + [
            "Signal metrics are not a full intelligibility or perceptual quality score."
        ],
    }
