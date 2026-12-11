"""Optional audio emotion adapter with explicit label validation.

A generic audio classifier is not automatically an emotion classifier. Configure
AUDIO_EMOTION_MODEL and AUDIO_EMOTION_LABEL_MAP before treating its output as
emotion. The label map must be a JSON object mapping model labels to canonical
labels such as neutral, happy, sad, angry, fearful, disgusted, or surprised.
"""
import json
import os
from pathlib import Path

import numpy as np
import soundfile as sf

CANONICAL_EMOTIONS = {
    "neutral", "happy", "sad", "angry", "fearful", "disgusted", "surprised"
}


def classify_emotion(audio_path: str) -> dict:
    model_id = os.getenv("AUDIO_EMOTION_MODEL")
    label_map_raw = os.getenv("AUDIO_EMOTION_LABEL_MAP")

    if not model_id or not label_map_raw:
        return {
            "available": False,
            "label": "unknown",
            "scores": [],
            "warning": (
                "Emotion analysis is disabled. Configure a reviewed emotion model "
                "and AUDIO_EMOTION_LABEL_MAP; arbitrary audio-classifier labels "
                "must not be presented as emotions."
            ),
        }

    try:
        label_map = json.loads(label_map_raw)
    except json.JSONDecodeError as exc:
        raise ValueError("AUDIO_EMOTION_LABEL_MAP must be valid JSON") from exc
    if not isinstance(label_map, dict) or not label_map:
        raise ValueError("AUDIO_EMOTION_LABEL_MAP must be a non-empty JSON object")

    normalized_map = {str(key).casefold(): str(value).casefold() for key, value in label_map.items()}
    invalid = set(normalized_map.values()) - CANONICAL_EMOTIONS
    if invalid:
        raise ValueError(f"Unsupported canonical emotion labels: {sorted(invalid)}")

    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(f"Audio file not found: {path}")
    audio, sample_rate = sf.read(path, dtype="float32", always_2d=True)
    if audio.size == 0 or audio.shape[0] == 0:
        raise ValueError("Audio file is empty")
    if not np.isfinite(audio).all():
        raise ValueError("Audio contains NaN or infinite samples")

    mono = np.mean(audio, axis=1)
    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError(
            "Install the optional emotion dependencies from requirements-emotion.txt."
        ) from exc

    classifier = pipeline(task="audio-classification", model=model_id)
    predictions = classifier({"array": mono, "sampling_rate": int(sample_rate)})
    if not isinstance(predictions, list):
        raise RuntimeError("Emotion model returned an unexpected prediction format")

    scores = []
    for item in predictions:
        raw_label = str(item.get("label", "")).casefold()
        if raw_label not in normalized_map:
            continue
        scores.append({
            "label": normalized_map[raw_label],
            "score": float(item.get("score", 0.0)),
            "model_label": item.get("label"),
        })

    scores.sort(key=lambda item: item["score"], reverse=True)
    return {
        "available": bool(scores),
        "label": scores[0]["label"] if scores else "unknown",
        "scores": scores,
        "warning": (
            "Model predictions are uncertain audio cues, not ground truth about a speaker's feelings. "
            "Validate with human listening and never infer emotion from this output alone."
        ),
    }
