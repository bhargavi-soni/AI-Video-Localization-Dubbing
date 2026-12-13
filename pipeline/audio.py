"""Production audio coordinator for the DubFlow pipeline.

Keeps extraction, optional source separation, speaker diarization, and emotion
analysis behind one stable interface. Existing stage modules remain reusable.
"""

from __future__ import annotations

import os
from typing import Any


def prepare_audio(video_path: str, work_dir: str) -> dict[str, Any]:
    """Extract source audio and optionally separate dialogue/music/effects.

    Separation is deliberately optional: if the model or its dependencies fail,
    the original extracted audio remains the dialogue source.
    """
    from pipeline.ingest import extract_audio

    os.makedirs(work_dir, exist_ok=True)
    audio_path = os.path.join(work_dir, "audio.wav")
    ingest_result = extract_audio(video_path, audio_path)
    duration_sec = float(ingest_result["duration_sec"])

    result: dict[str, Any] = {
        "audio_path": audio_path,
        "dialogue_path": audio_path,
        "music_path": None,
        "effects_path": None,
        "duration_sec": duration_sec,
        "separation_used": False,
    }

    try:
        from pipeline.separate import separate_audio

        separation_dir = os.path.join(work_dir, "separated")
        separated = separate_audio(audio_path, separation_dir) or {}
        dialogue = separated.get("dialogue")

        if dialogue and os.path.isfile(dialogue) and os.path.getsize(dialogue) > 0:
            result["dialogue_path"] = dialogue
            result["separation_used"] = True
            for key in ("music", "effects"):
                stem = separated.get(key)
                if stem and os.path.isfile(stem) and os.path.getsize(stem) > 0:
                    result[f"{key}_path"] = stem
            print("[Audio] Source separation completed.")
        else:
            print("[Audio] No valid dialogue stem; using original audio.")
    except Exception as exc:
        print(f"[Audio] Separation unavailable; using original audio. Reason: {exc}")

    return result


def analyze_audio(
    original_audio_path: str,
    dialogue_audio_path: str,
    segments: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Attach speaker and emotion metadata without making optional models fatal."""
    if not segments:
        return []

    # Diarize the original mix so speaker timing is not lost if separation
    # suppresses a voice. Whisper transcript segments are matched to diarization.
    try:
        from experiments.speech_intelligence.diarization import (
            diarize_audio,
            assign_speakers_to_segments,
        )

        diarization = diarize_audio(original_audio_path)
        print(f"[Audio] Diarization model: {diarization.get('model')}")
        print(f"[Audio] Detected speakers: {diarization.get('speakers', [])}")
        print(f"[Audio] Detected turns: {len(diarization.get('segments', []))}")

        for warning in diarization.get("warnings", []):
            print(f"[Audio] DIARIZATION WARNING: {warning}")

        segments = assign_speakers_to_segments(
            segments,
            diarization,
            min_overlap_ratio=0.2,
        )
        counts: dict[str, int] = {}
        for segment in segments:
            speaker = segment.get("speaker_id") or "UNKNOWN"
            counts[speaker] = counts.get(speaker, 0) + 1
        print(f"[Audio] Transcript speaker distribution: {counts}")
    except Exception as exc:
        print(f"[Audio] Diarization unavailable; using default voice. Reason: {exc}")
        for segment in segments:
            segment["speaker"] = None
            segment["speaker_id"] = None

    # Keep emotion analysis non-fatal as well. The analyzer itself returns
    # neutral metadata when its optional model cannot be loaded.
    try:
        from pipeline.emotion import analyze_emotions
        segments = analyze_emotions(dialogue_audio_path, segments)
    except Exception as exc:
        print(f"[Audio] Emotion analysis unavailable; using neutral. Reason: {exc}")
        for segment in segments:
            segment.update(
                emotion="neutral",
                emotion_confidence=0.0,
                emotion_scores={},
                emotion_source="unavailable",
            )

    return segments
