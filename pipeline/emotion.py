"""
emotion.py — Speech emotion analysis for DubFlow.

Uses Alibaba's emotion2vec+ large pretrained speech emotion recognizer.
The model analyses the ORIGINAL audio, not translated text.

Install:
    pip install -U funasr

The model is downloaded automatically on first use. CPU inference is supported.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

MODEL_ID = "iic/emotion2vec_plus_large"
MIN_SEGMENT_SECONDS = 0.80
MIN_EMOTION_CONFIDENCE = 0.55

# emotion2vec+ classes: angry, disgusted, fearful, happy, neutral,
# other, sad, surprised, unknown.
LABEL_ALIASES = {
    "angry": "angry",
    "disgusted": "disgusted",
    "fearful": "fearful",
    "happy": "happy",
    "neutral": "neutral",
    "other": "neutral",
    "sad": "sad",
    "surprised": "surprised",
    "unknown": "neutral",
    "<unk>": "neutral",
}

_MODEL = None


def _load_model():
    global _MODEL
    if _MODEL is None:
        try:
            from funasr import AutoModel
        except ImportError as exc:
            raise RuntimeError(
                "Speech emotion analysis requires FunASR. Install it with: "
                "pip install -U funasr"
            ) from exc

        # The model is multilingual-oriented and runs on CPU; no NVIDIA GPU needed.
        _MODEL = AutoModel(
            model=MODEL_ID,
            hub="hf",
            device="cpu",
            disable_update=True,
        )
    return _MODEL


def _extract_segment(
    source_audio: str,
    start: float,
    end: float,
    output_path: str,
) -> None:
    """Extract one speech interval as 16 kHz mono PCM for emotion2vec."""
    duration = end - start
    command = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{max(0.0, start):.3f}",
        "-i", source_audio,
        "-t", f"{duration:.3f}",
        "-vn", "-ac", "1", "-ar", "16000",
        "-c:a", "pcm_s16le", output_path,
    ]
    result = subprocess.run(
        command, capture_output=True, text=True, timeout=60
    )
    if result.returncode != 0 or not os.path.isfile(output_path):
        raise RuntimeError(
            f"Could not extract audio segment ({start:.2f}-{end:.2f}s): "
            f"{result.stderr[-1200:]}"
        )


def _classify(model: Any, wav_path: str) -> tuple[str, float, dict[str, float]]:
    result = model.generate(
        input=wav_path,
        granularity="utterance",
        extract_embedding=False,
    )
    if not result or not isinstance(result, list):
        raise RuntimeError("emotion2vec returned no prediction.")

    prediction = result[0]
    labels = prediction.get("labels", [])
    scores = prediction.get("scores", [])
    if not labels or len(labels) != len(scores):
        raise RuntimeError("emotion2vec returned malformed labels/scores.")

    probabilities: dict[str, float] = {}
    for raw_label, raw_score in zip(labels, scores):
        label = str(raw_label).split("/")[-1].strip().lower()
        label = re.sub(r"[^a-z<>]", "", label)
        try:
            score = float(raw_score)
        except (TypeError, ValueError):
            continue
        if 0.0 <= score <= 1.0:
            probabilities[label] = score

    if not probabilities:
        raise RuntimeError("emotion2vec returned no usable emotion scores.")

    top_label = max(probabilities, key=probabilities.get)
    confidence = probabilities[top_label]
    normalized = LABEL_ALIASES.get(top_label, "neutral")

    # Low-confidence or fallback classes are deliberately treated as neutral.
    if confidence < MIN_EMOTION_CONFIDENCE or normalized == "neutral":
        normalized = "neutral"

    return normalized, confidence, probabilities


def analyze_emotions(
    audio_path: str,
    segments: list[dict],
) -> list[dict]:
    """
    Attach acoustic emotion predictions to transcript segments.

    Adds:
        emotion: normalized label (neutral/happy/sad/angry/fearful/
                 surprised/disgusted)
        emotion_confidence: model confidence in [0, 1]
        emotion_scores: full model score distribution
        emotion_source: emotion2vec_plus_large, skipped, or unavailable

    This detects emotion categories, not speaker identity or exact vocal
    mechanics such as whispering/shouting. Those require separate analysis.
    """
    if not segments:
        return []

    if not os.path.isfile(audio_path):
        raise FileNotFoundError(f"Original audio not found: {audio_path}")

    prepared = []
    for index, segment in enumerate(segments):
        item = dict(segment)
        try:
            start = float(item["start"])
            end = float(item["end"])
        except (KeyError, TypeError, ValueError):
            item.update(
                emotion="neutral",
                emotion_confidence=0.0,
                emotion_scores={},
                emotion_source="skipped",
            )
            prepared.append(item)
            continue

        if start < 0 or end <= start or end - start < MIN_SEGMENT_SECONDS:
            item.update(
                emotion="neutral",
                emotion_confidence=0.0,
                emotion_scores={},
                emotion_source="skipped",
            )
        else:
            prepared.append(item)

    eligible = [
        item for item in prepared
        if item.get("emotion_source") != "skipped"
    ]
    if not eligible:
        print("[Emotion] No segments long enough for reliable emotion analysis.")
        return prepared

    try:
        model = _load_model()
    except Exception as exc:
        print(f"[Emotion] WARNING: model unavailable; using neutral cues. {exc}")
        for item in eligible:
            item.update(
                emotion="neutral",
                emotion_confidence=0.0,
                emotion_scores={},
                emotion_source="unavailable",
            )
        return prepared

    print(
        f"[Emotion] Analysing {len(eligible)} original speech segments "
        f"with {MODEL_ID} (CPU)..."
    )
    with tempfile.TemporaryDirectory(prefix="dubflow_emotion_") as temp_dir:
        for index, item in enumerate(prepared):
            if item.get("emotion_source") == "skipped":
                continue
            start, end = float(item["start"]), float(item["end"])
            wav_path = os.path.join(temp_dir, f"segment_{index:05d}.wav")
            try:
                _extract_segment(audio_path, start, end, wav_path)
                emotion, confidence, scores = _classify(model, wav_path)
                item.update(
                    emotion=emotion,
                    emotion_confidence=round(confidence, 4),
                    emotion_scores={
                        key: round(value, 4) for key, value in scores.items()
                    },
                    emotion_source=MODEL_ID,
                )
            except Exception as exc:
                print(
                    f"[Emotion] Segment {item.get('id', index)} failed: {exc}"
                )
                item.update(
                    emotion="neutral",
                    emotion_confidence=0.0,
                    emotion_scores={},
                    emotion_source="unavailable",
                )

            print(
                f"  Segment {index + 1}/{len(prepared)}: "
                f"{item.get('emotion', 'neutral')} "
                f"({item.get('emotion_confidence', 0.0):.2f})"
            )

    return prepared
