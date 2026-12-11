"""Optional model-driven audio classification.

The configured checkpoint determines its own label set. Labels must not be
assumed to represent a universal or clinically valid emotion taxonomy.
"""
import os
from pathlib import Path

import numpy as np
import soundfile as sf


def classify_emotion(audio_path: str) -> dict:
    """Classify audio with an explicitly configured Hugging Face checkpoint."""
    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(path)

    model_id = os.getenv("AUDIO_EMOTION_MODEL")
    if not model_id:
        return {
            "available": False,
            "label": "unknown",
            "scores": [],
            "warning": "Set AUDIO_EMOTION_MODEL to a reviewed audio-classification checkpoint.",
        }

    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError(
            "Install the optional dependencies with "
            "'pip install -r requirements-emotion.txt'."
        ) from exc

    audio, sample_rate = sf.read(path, dtype="float32", always_2d=True)
    if audio.size == 0:
        raise ValueError("Audio file is empty")
    if sample_rate <= 0 or not np.isfinite(audio).all():
        raise ValueError("Audio contains invalid samples or sample rate")

    mono = np.mean(audio, axis=1)
    classifier = pipeline(task="audio-classification", model=model_id)
    predictions = classifier({"array": mono, "sampling_rate": int(sample_rate)})

    if not isinstance(predictions, list):
        raise RuntimeError("The configured model returned an unsupported prediction format")

    scores = [
        {"label": str(item["label"]), "score": float(item["score"])}
        for item in predictions
        if isinstance(item, dict) and "label" in item and "score" in item
    ]
    scores.sort(key=lambda item: item["score"], reverse=True)

    return {
        "available": bool(scores),
        "model": model_id,
        "label": scores[0]["label"] if scores else "unknown",
        "scores": scores,
        "warning": (
            "Labels are checkpoint-specific audio classifications, not guaranteed "
            "ground-truth emotions. Validate with human listening."
        ),
    }
